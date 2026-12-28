import json
from datetime import datetime
import uuid
from .alternatives_engine import build_alternatives_list
from .food_interaction_data import FOOD_INTERACTIONS


def build_response_json(
    drug: str,
    gene: str,
    phenotype: str,
    diplotype: str,
    variant_count: int,
    variants: list,
    vcf_parsing_success: bool,
    cpic_level: str = None,
    patient_id: str = None,
    clinical_recommendation: dict = None,
    llm_explanation: dict = None,
    guideline_url: str = None,
    dietary_precautions: list = None,
    phenoconversion: dict = None
) -> dict:
    """
    Build the structured JSON response matching the required schema.
    
    Parameters:
    -----------
    drug : str
        Drug name (uppercase)
    gene : str
        Primary gene symbol
    phenotype : str
        Metabolic phenotype (PM, IM, NM, RM, URM, Unknown)
    diplotype : str
        Diplotype string (e.g., "*1/*4")
    variant_count : int
        Number of detected variants
    variants : list
        List of variant dictionaries with rsid, star, etc.
    vcf_parsing_success : bool
        Whether VCF parsing was successful
    cpic_level : str
        CPIC evidence level (A, B, C)
    patient_id : str
        Patient ID (auto-generated if not provided)
    clinical_recommendation : dict
        Clinical recommendation from LLM
    llm_explanation : dict
        LLM-generated explanation
    guideline_url : str
        Link to clinical guideline for this drug
    dietary_precautions : list
        Food and supplement interactions for this drug
    phenoconversion : dict
        Genotype and effective phenotypes with the inhibitors responsible
        
    Returns:
    --------
    dict
        Structured JSON matching the required schema
    """
    
    # Generate patient ID if not provided
    if not patient_id:
        patient_id = f"PATIENT_{uuid.uuid4().hex[:8].upper()}"
    
    # Get current timestamp in ISO8601 format
    timestamp = datetime.utcnow().isoformat() + "Z"
    
    if phenoconversion is None:
        phenoconversion = {
            "gene": gene,
            "genotype_phenotype": phenotype,
            "effective_phenotype": phenotype,
            "converted": False,
            "inhibitors": []
        }

    effective_phenotype = phenoconversion["effective_phenotype"]

    # Determine risk assessment based on the effective phenotype
    risk_assessment = _determine_risk_assessment(
        effective_phenotype, cpic_level, drug, gene
    )
    
    # Build pharmacogenomic profile
    pharmacogenomic_profile = {
        "primary_gene": gene,
        "diplotype": diplotype,
        "phenotype": phenotype,
        "phenoconversion": phenoconversion,
        "detected_variants": variants if variants else []
    }
    
    # Build quality metrics
    quality_metrics = {
        "vcf_parsing_success": vcf_parsing_success,
        "variant_count": variant_count,
        "data_completeness": "high" if variant_count > 0 else "low"
    }
    
    # Prepare clinical recommendation with enhanced alternatives
    final_clinical_recommendation = clinical_recommendation or {
        "dosage_adjustment": "Pending LLM analysis",
        "monitoring": "Standard monitoring recommended",
        "alternative_drugs": [],
        "urgency": "routine"
    }
    
    # Enhance alternatives with reasoning if not already detailed
    if final_clinical_recommendation and "alternative_drugs" in final_clinical_recommendation:
        existing_alts = final_clinical_recommendation.get("alternative_drugs", [])
        # If alternatives are just strings, keep as-is (LLM provided structured response)
        # If alternatives are empty or simple, add detailed alternatives with reasoning
        if isinstance(existing_alts, list) and (len(existing_alts) == 0 or all(isinstance(a, str) for a in existing_alts)):
            detailed_alternatives = build_alternatives_list(drug, effective_phenotype, risk_assessment.get("risk_label", "Unknown"))
            if detailed_alternatives:
                final_clinical_recommendation["alternative_drugs"] = detailed_alternatives

    if (
        (drug or "").upper() in {"CODEINE", "TRAMADOL"}
        and (gene or "").upper() == "CYP2D6"
        and effective_phenotype == "PM"
    ):
        final_clinical_recommendation["alternative_drugs"] = [
            {
                "drug_name": "MORPHINE",
                "reason": "Not dependent on CYP2D6 activation.",
                "why_suitable": "Not dependent on CYP2D6 activation."
            },
            {
                "drug_name": "ACETAMINOPHEN",
                "reason": "Not dependent on CYP2D6 activation.",
                "why_suitable": "Not dependent on CYP2D6 activation."
            }
        ]

    interaction_source = dietary_precautions
    if interaction_source is None:
        interaction_source = FOOD_INTERACTIONS.get((drug or "").upper(), [])
    final_dietary_precautions = []
    for interaction in interaction_source:
        interaction_copy = dict(interaction)
        if phenotype in {"PM", "IM"}:
            advice = interaction_copy.get("advice", "")
            if "Increased caution advised" not in advice:
                interaction_copy["advice"] = f"{advice} Increased caution advised".strip()
        final_dietary_precautions.append(interaction_copy)
    
    # Build main response in exact field order as required by schema
    llm_generated_explanation = llm_explanation or {
        "summary": "Awaiting LLM analysis",
        "mechanism": "Not available",
        "interaction_notes": [],
        "evidence_basis": "Pending"
    }
    if phenoconversion.get("converted"):
        llm_generated_explanation = dict(llm_generated_explanation)
        interaction_notes = list(llm_generated_explanation.get("interaction_notes") or [])
        for inhibitor in phenoconversion.get("inhibitors", []):
            note = (
                f"{inhibitor['drug'].capitalize()} inhibits "
                f"{phenoconversion['gene']} ({inhibitor['strength']})"
            )
            if note not in interaction_notes:
                interaction_notes.append(note)
        llm_generated_explanation["interaction_notes"] = interaction_notes

    response = {
        "patient_id": patient_id,
        "drug": drug,
        "timestamp": timestamp,
        "risk_assessment": risk_assessment,
        "pharmacogenomic_profile": pharmacogenomic_profile,
        "clinical_recommendation": final_clinical_recommendation,
        "dietary_precautions": final_dietary_precautions,
        "llm_generated_explanation": llm_generated_explanation,
        "quality_metrics": quality_metrics,
        "cpic_evidence_level": cpic_level or "N/A"
    }
    
    # Add guideline_url at end if available (optional field)
    if guideline_url:
        response["guideline_url"] = guideline_url
    
    return response


def _determine_risk_assessment(
    phenotype: str,
    cpic_level: str = None,
    drug: str = None,
    gene: str = None
) -> dict:
    """
    Determine risk assessment based on phenotype and CPIC level.
    
    Parameters:
    -----------
    phenotype : str
        Metabolic phenotype
    cpic_level : str
        CPIC evidence level
    drug : str
        Drug name (optional, for context)
        
    Returns:
    --------
    dict
        Risk assessment with risk_label, confidence_score, severity
    """
    
    # Risk mapping based on phenotype
    phenotype_risk_map = {
        "PM": {"label": "Toxic", "severity": "critical", "confidence": 0.95},
        "IM": {"label": "Adjust Dosage", "severity": "moderate", "confidence": 0.85},
        "NM": {"label": "Safe", "severity": "none", "confidence": 0.90},
        "RM": {"label": "Adjust Dosage", "severity": "low", "confidence": 0.80},
        "URM": {"label": "Ineffective", "severity": "high", "confidence": 0.85},
        "Unknown": {"label": "Unable to determine", "severity": "low", "confidence": 0.60},
        "No variants detected": {"label": "No variants detected in VCF", "severity": "low", "confidence": 0.30}
    }
    
    # Get default risk
    risk_data = phenotype_risk_map.get(phenotype, phenotype_risk_map["Unknown"])
    if (drug or "").upper() in {"CODEINE", "TRAMADOL"} and (gene or "").upper() == "CYP2D6":
        if phenotype == "PM":
            risk_data = {"label": "Ineffective", "severity": "high", "confidence": 0.95}
        elif phenotype == "URM":
            risk_data = {"label": "Toxic", "severity": "critical", "confidence": 0.85}
    
    # Adjust confidence based on CPIC level
    confidence = risk_data["confidence"]
    if cpic_level == "A":
        confidence = min(0.99, confidence + 0.05)
    elif cpic_level == "B":
        confidence = min(0.95, confidence + 0.03)
    elif cpic_level == "C":
        confidence = max(0.70, confidence - 0.10)
    
    return {
        "risk_label": risk_data["label"],
        "confidence_score": round(confidence, 2),
        "severity": risk_data["severity"]
    }


def prepare_llm_prompt(
    drug: str,
    gene: str,
    phenotype: str,
    diplotype: str,
    cpic_level: str = None,
    variants: list = None,
    guideline_url: str = None,
    risk_assessment: dict = None,
    phenoconversion: dict = None,
    guideline_context: str = None
) -> str:
    """
    Prepare a structured prompt for LLM API to generate patient-friendly clinical recommendations.
    
    Parameters:
    -----------
    drug : str
        Drug name
    gene : str
        Gene symbol
    phenotype : str
        Metabolic phenotype
    diplotype : str
        Diplotype
    cpic_level : str
        CPIC evidence level
    variants : list
        Detected variants
        
    Returns:
    --------
    str
        Formatted prompt for LLM with patient-friendly language
    """
    
    risk_label = None
    risk_severity = None
    if isinstance(risk_assessment, dict):
        risk_label = risk_assessment.get("risk_label")
        risk_severity = risk_assessment.get("severity")

    phenoconversion_context = ""
    conversion_instruction = ""
    if phenoconversion and phenoconversion.get("converted"):
        inhibitors = ", ".join(
            f"{inhibitor['drug']} ({inhibitor['strength']})"
            for inhibitor in phenoconversion.get("inhibitors", [])
        )
        phenoconversion_context = (
            f"\nPhenoconversion: genotype phenotype "
            f"{phenoconversion['genotype_phenotype']}; effective phenotype "
            f"{phenoconversion['effective_phenotype']}; inhibitors {inhibitors}."
        )
        conversion_instruction = (
            f"- Explain in 2-3 plain sentences that the patient's genotype-based "
            f"phenotype is {phenoconversion['genotype_phenotype']}, but taking "
            f"{inhibitors} makes them behave like "
            f"{phenoconversion['effective_phenotype']} for {phenoconversion['gene']}.\n"
        )

    prompt = f"""Use ONLY the CPIC guideline context below as your source. Do not use outside knowledge or infer missing facts.
Drug: {drug}
Gene: {gene}
Effective phenotype: {phenoconversion.get('effective_phenotype', phenotype) if phenoconversion else phenotype}
Risk label: {risk_label or 'Unknown'} (severity: {risk_severity or 'unknown'})
{phenoconversion_context}

CPIC GUIDELINE CONTEXT:
{guideline_context or 'Not specified in guideline'}

Return valid JSON only with exactly these string fields:
{{
  "summary": "2-3 plain sentences",
  "mechanism": "Guideline-supported mechanism or Not specified in guideline",
  "evidence_quote": "A short exact phrase copied from the CPIC guideline context"
}}

Rules:
- Write "Not specified in guideline" for summary or mechanism information missing from the CPIC context.
- Do not invent doses, drugs, or numbers absent from the CPIC context.
- Do not change or contradict the risk label; it is already decided by CPIC rules.
{conversion_instruction}- State the clinical consequence for {drug}."""
    
    return prompt


def format_response_for_json_output(response_dict: dict) -> str:
    """
    Format the response dictionary as pretty JSON string.
    
    Parameters:
    -----------
    response_dict : dict
        The response dictionary
        
    Returns:
    --------
    str
        Formatted JSON string
    """
    return json.dumps(response_dict, indent=2)
