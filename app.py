from flask import Flask, render_template, request, jsonify, send_file
from services.cpic_loader import load_cpic_data
from cpic_engine import initialize_cpic_engine
from services.vcf_parser import parse_vcf, SUPPORTED_PHARMACOGENOMIC_GENES
from services.nutrigenomics_engine import analyze_nutrigenomics
from services.drug_gene_matcher import match_drug_with_vcf
from services.phenotype_engine import determine_phenotype
from services.phenoconversion import apply_phenoconversion
from services.cpic_loader import get_recommendation
from services.inhibitors import CYP_INHIBITORS
from services.response_builder import build_response_json, prepare_llm_prompt, format_response_for_json_output, _determine_risk_assessment
from services.llm_service import discard_cached_response, get_llm_provider
import os
from dotenv import load_dotenv
from datetime import datetime
import json
from io import BytesIO

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)

# Set maximum file upload size to 5MB
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024  # 5MB in bytes

# Preserve JSON field order (Flask 3.0+ style)
app.json.sort_keys = False

# Load CPIC data at startup
try:
    CPIC_ENGINE = initialize_cpic_engine("data/cpic_gene-drug_pairs.xlsx")
except Exception as e:
    print(f"Fatal error: Could not load CPIC data - {e}")
    raise

# Initialize LLM provider (optional)
LLM_PROVIDER = None
try:
    api_key = os.getenv("GOOGLE_API_KEY")
    if api_key:
        LLM_PROVIDER = get_llm_provider("gemini", api_key)
        print("✓ Google Gemini API initialized")
    else:
        print("⚠ GOOGLE_API_KEY not found. LLM features disabled. Set GOOGLE_API_KEY environment variable to enable.")
except Exception as e:
    print(f"⚠ Warning: Could not initialize LLM provider - {e}")
    print("LLM features will be disabled. Set GOOGLE_API_KEY environment variable to enable.")


@app.route('/')
def hello_world():
    return render_template('index.html')


@app.route('/api/inhibitors', methods=['GET'])
def get_inhibitors():
    inhibitors = []
    for drug, gene_inhibitors in CYP_INHIBITORS.items():
        strengths = {item["strength"] for item in gene_inhibitors}
        strength = "strong" if "strong" in strengths else "moderate"
        inhibitors.append({"drug": drug, "strength": strength})
    return jsonify(sorted(inhibitors, key=lambda item: item["drug"]))


def _generate_lifestyle_guidance(gene, genotype_phenotype, effective_phenotype):
    if not LLM_PROVIDER:
        return None

    prompt = f"""Return only valid JSON in this exact format:
{{"suggestions": [{{"activity": "...", "reason": "..."}}], "note": "..."}}

Provide 2 to 3 suggestions at most. These are general wellness suggestions only, not medical advice.
Do not name any drugs or doses. Do not claim that a gene or phenotype requires, prevents, or treats anything.
Phrase reasons cautiously, using wording such as "may help" or "research suggests".
The note must state that evidence linking these genes to exercise is limited.
Do not repeat or contradict any CPIC dosage text.

Gene: {gene}
Genotype phenotype: {genotype_phenotype}
Effective phenotype: {effective_phenotype}"""
    cache_key = (
        "lifestyle_guidance",
        gene,
        genotype_phenotype,
        effective_phenotype,
        prompt
    )

    try:
        result = LLM_PROVIDER.generate_clinical_recommendation(
            prompt,
            cache_key=cache_key
        )
    except Exception as error:
        print(f"Lifestyle guidance generation failed: {error}")
        return None

    suggestions = result.get("suggestions") if isinstance(result, dict) else None
    is_valid = (
        isinstance(result, dict)
        and not result.get("fallback")
        and set(result) == {"suggestions", "note"}
        and isinstance(suggestions, list)
        and 2 <= len(suggestions) <= 3
        and all(
            isinstance(suggestion, dict)
            and set(suggestion) == {"activity", "reason"}
            and all(
                isinstance(suggestion[field], str) and suggestion[field].strip()
                for field in ("activity", "reason")
            )
            for suggestion in suggestions
        )
        and isinstance(result.get("note"), str)
        and bool(result["note"].strip())
    )
    if not is_valid:
        discard_cached_response(cache_key)
        print("Lifestyle guidance response failed JSON/schema validation.")
        return None
    return result


@app.errorhandler(413)
def file_too_large(e):
    """Handle file size limit exceeded error."""
    return jsonify({
        "error": "File too large",
        "details": "The uploaded file exceeds the 5MB size limit. Please upload a smaller VCF file."
    }), 413


@app.route('/analyze', methods=['POST'])
def analyze():
    """
    Analyze VCF file and drugs for pharmacogenomic variants and phenotypes.
    """
    try:
        # Get uploaded VCF file
        if 'vcf_file' not in request.files:
            return render_template('index.html', error="No VCF file provided")
        
        vcf_file = request.files['vcf_file']
        vcf_file.stream.seek(0, 2)
        received_size = vcf_file.stream.tell()
        vcf_file.stream.seek(0)
        print(f"Received VCF upload: filename={vcf_file.filename!r}, size={received_size} bytes")
        if vcf_file.filename == '':
            return render_template('index.html', error="No VCF file selected")
        
        # Get drug input
        drugs_input = request.form.get('drugs', '')
        if not drugs_input:
            return render_template('index.html', error="No drugs provided")
        
        # Parse VCF file
        print("=" * 60)
        print("Starting VCF analysis...")
        vcf_content = vcf_file.read()
        vcf_file.seek(0)
        vcf_data = parse_vcf(vcf_file)
        nutrigenomic_profile = analyze_nutrigenomics(BytesIO(vcf_content))
        pharmacogenomic_vcf_data = dict(vcf_data)
        pharmacogenomic_vcf_data["variants"] = {
            gene: variants for gene, variants in vcf_data.get("variants", {}).items()
            if gene in SUPPORTED_PHARMACOGENOMIC_GENES
        }
        print(f"VCF parsing success: {vcf_data.get('vcf_parsing_success')}")
        
        # Check if VCF parsing was successful
        if not vcf_data.get('vcf_parsing_success'):
            error_msg = vcf_data.get('error', 'Unknown VCF parsing error')
            print(f"VCF parsing failed: {error_msg}")
            return render_template('index.html', error=f"VCF parsing error: {error_msg}")
        
        # Print parsed genes
        parsed_genes = list(vcf_data.get('variants', {}).keys())
        genes_with_variants = [g for g in parsed_genes if vcf_data['variants'][g]]
        print(f"Genes found in VCF: {genes_with_variants}")
        
        # Split drugs by comma and strip whitespace
        drug_list = [d.strip() for d in drugs_input.split(',') if d.strip()]
        print(f"Analyzing {len(drug_list)} drug(s): {drug_list}")
        
        # Build results
        results = []
        json_responses = []
        
        for drug in drug_list:
            print(f"\n--- Processing drug: {drug} ---")
            
            # Match drug with VCF data
            match_result = match_drug_with_vcf(drug, pharmacogenomic_vcf_data, CPIC_ENGINE)
            print(f"Drug match result: {match_result}")
            
            # Check if drug is valid and gene found in VCF
            if match_result.get('valid') and match_result.get('gene_found_in_vcf'):
                gene = match_result.get('gene')
                variant_count = match_result.get('variant_count', 0)
                
                # Get variants for this gene
                gene_variants = vcf_data['variants'].get(gene, [])
                print(f"Found {variant_count} variant(s) for gene {gene}")
                
                # Determine phenotype
                phenotype_result = determine_phenotype(gene, gene_variants)
                print(f"Phenotype result: {phenotype_result}")
                
                # Build result entry
                result_entry = {
                    "drug": match_result.get('drug'),
                    "gene": gene,
                    "phenotype": phenotype_result.get('phenotype'),
                    "diplotype": phenotype_result.get('diplotype'),
                    "variant_count": variant_count,
                    "cpic_level": match_result.get('cpic_level')
                }
                results.append(result_entry)
                print(f"Added to results: {result_entry}")
                
                # Build structured JSON response
                json_response = build_response_json(
                    drug=match_result.get('drug'),
                    gene=gene,
                    phenotype=phenotype_result.get('phenotype'),
                    diplotype=phenotype_result.get('diplotype'),
                    variant_count=variant_count,
                    variants=gene_variants,
                    vcf_parsing_success=vcf_data.get('vcf_parsing_success'),
                    cpic_level=match_result.get('cpic_level'),
                    patient_id=vcf_data.get('patient_id'),
                    dietary_precautions=CPIC_ENGINE.get(match_result.get('drug'), {}).get('dietary_precautions')
                )
                json_responses.append(json_response)
                
                # Prepare LLM prompt (for future LLM integration)
                llm_prompt = prepare_llm_prompt(
                    drug=match_result.get('drug'),
                    gene=gene,
                    phenotype=phenotype_result.get('phenotype'),
                    diplotype=phenotype_result.get('diplotype'),
                    cpic_level=match_result.get('cpic_level'),
                    variants=gene_variants,
                    guideline_url=match_result.get('guideline_url'),
                    risk_assessment=json_response.get('risk_assessment') if json_response else None
                )
                print(f"LLM Prompt prepared for {drug}")
                
                print(f"JSON Response: {json_response}")
            
            elif match_result.get('valid'):
                # Drug is valid but gene not found in VCF
                print(f"Drug {drug} is valid but no variants found in VCF")
                result_entry = {
                    "drug": match_result.get('drug'),
                    "gene": match_result.get('gene'),
                    "phenotype": "Not available in VCF",
                    "diplotype": None,
                    "variant_count": 0,
                    "cpic_level": match_result.get('cpic_level')
                }
                results.append(result_entry)
            
            else:
                # Drug not valid
                print(f"Drug {drug} not valid: {match_result.get('error')}")
                result_entry = {
                    "drug": match_result.get('drug'),
                    "error": match_result.get('error'),
                    "phenotype": "Error"
                }
                results.append(result_entry)
        
        print(f"\n{'=' * 60}")
        print(f"Analysis complete. Total results: {len(results)}")
        print(f"Total JSON responses: {len(json_responses)}")
        
        # Print all JSON responses
        for i, json_resp in enumerate(json_responses, 1):
            print(f"\nJSON Response {i}:")
            print(format_response_for_json_output(json_resp))
        
        # Pass results to template
        return render_template('index.html', results=results, vcf_parsed=True, json_responses=json_responses, nutrigenomic_profile=nutrigenomic_profile)
    
    except Exception as e:
        print(f"Unexpected error in /analyze: {str(e)}")
        return render_template('index.html', error=f"Analysis error: {str(e)}")


@app.route('/api/analysis', methods=['POST'])
def api_analysis():
    """
    API endpoint that returns structured JSON responses for VCF analysis.
    This endpoint is designed for programmatic access and LLM integration.
    """
    try:
        # Get uploaded VCF file
        if 'vcf_file' not in request.files:
            return jsonify({"error": "No VCF file provided"}), 400
        
        vcf_file = request.files['vcf_file']
        vcf_file.stream.seek(0, 2)
        received_size = vcf_file.stream.tell()
        vcf_file.stream.seek(0)
        print(f"Received VCF upload: filename={vcf_file.filename!r}, size={received_size} bytes")
        if vcf_file.filename == '':
            return jsonify({"error": "No VCF file selected"}), 400
        
        # Get drug input
        drugs_input = request.form.get('drugs', '')
        if not drugs_input:
            return jsonify({"error": "No drugs provided"}), 400
        
        # Parse VCF file
        vcf_content = vcf_file.read()
        vcf_file.seek(0)
        vcf_data = parse_vcf(vcf_file)
        nutrigenomic_profile = analyze_nutrigenomics(BytesIO(vcf_content))
        pharmacogenomic_vcf_data = dict(vcf_data)
        pharmacogenomic_vcf_data["variants"] = {
            gene: variants for gene, variants in vcf_data.get("variants", {}).items()
            if gene in SUPPORTED_PHARMACOGENOMIC_GENES
        }
        print(f"VCF Parse Result: {vcf_data.get('vcf_parsing_success')}")
        
        if not vcf_data.get('vcf_parsing_success'):
            return jsonify({
                "error": "VCF parsing failed",
                "details": vcf_data.get('error', 'Unknown error')
            }), 400
        
        # Split drugs by comma
        drug_list = [d.strip() for d in drugs_input.split(',') if d.strip()]
        other_medications = []
        form_other_medications = request.form.getlist('other_medications')
        if form_other_medications:
            other_medications = [
                medication.strip()
                for value in form_other_medications
                for medication in value.split(',')
                if medication.strip()
            ]
        else:
            request_data = request.get_json(silent=True)
            if isinstance(request_data, dict):
                medication_data = request_data.get('other_medications', [])
                if isinstance(medication_data, str):
                    other_medications = [
                        medication.strip()
                        for medication in medication_data.split(',')
                        if medication.strip()
                    ]
                elif isinstance(medication_data, list):
                    other_medications = medication_data

        print(f"Drug list to analyze: {drug_list}")
        print(f"CPIC_ENGINE keys: {list(CPIC_ENGINE.keys())}")
        print(f"VCF variants keys: {list(vcf_data.get('variants', {}).keys())}")
        
        # Build JSON responses
        json_responses = []
        
        for drug in drug_list:
            print(f"\n--- Processing drug: {drug} ---")
            print(f"Drug in CPIC_ENGINE: {drug in CPIC_ENGINE}")
            if drug in CPIC_ENGINE:
                print(f"CPIC data for {drug}: {CPIC_ENGINE[drug]}")
            
            # Match drug with VCF data
            match_result = match_drug_with_vcf(drug, pharmacogenomic_vcf_data, CPIC_ENGINE)
            print(f"Match result: {match_result}")
            print(f"  - valid: {match_result.get('valid')}")
            print(f"  - gene: {match_result.get('gene')}")
            print(f"  - gene_found_in_vcf: {match_result.get('gene_found_in_vcf')}")
            print(f"  - variant_count: {match_result.get('variant_count')}")
            
            if match_result.get('valid') and match_result.get('gene_found_in_vcf'):
                gene = match_result.get('gene')
                
                # Get variants for this gene
                gene_variants = vcf_data['variants'].get(gene, [])
                print(f"Gene variants: {gene_variants}")
                
                # Determine phenotype
                phenotype_result = determine_phenotype(gene, gene_variants)
                print(f"Phenotype: {phenotype_result}")
                phenoconversion = apply_phenoconversion(
                    gene,
                    phenotype_result.get('phenotype'),
                    other_medications
                )
                cpic_data = CPIC_ENGINE.get(match_result.get('drug'), {})
                cpic_recommendation = get_recommendation(
                    drug, gene, phenoconversion['effective_phenotype']
                )
                guideline_url = (
                    cpic_recommendation.get('guideline_url')
                    if cpic_recommendation else cpic_data.get('guideline_url')
                )
                recommendation_text = (
                    cpic_recommendation.get('drugrecommendation')
                    if cpic_recommendation
                    else "No recommendation table available. Refer to the CPIC guideline"
                )
                monitoring_text = (
                    cpic_recommendation.get('comments')
                    if cpic_recommendation and cpic_recommendation.get('comments')
                    else "Not specified in guideline"
                )
                classification = (
                    cpic_recommendation.get('classification')
                    if cpic_recommendation else None
                )
                guideline_context = None
                if cpic_recommendation:
                    context_fields = [
                        ('Recommendation', cpic_recommendation.get('drugrecommendation')),
                        ('Implication', cpic_recommendation.get('implication')),
                        ('Classification', classification),
                    ]
                    if phenoconversion.get('converted'):
                        context_fields.append((
                            'Phenoconversion',
                            f"Genotype phenotype {phenoconversion['genotype_phenotype']}; "
                            f"effective phenotype {phenoconversion['effective_phenotype']}; "
                            + ", ".join(
                                f"{item['drug']} ({item['strength']})"
                                for item in phenoconversion.get('inhibitors', [])
                            )
                        ))
                    guideline_context = "\n".join(
                        f"{label}: {value}"
                        for label, value in context_fields
                        if value
                    )
                inhibitors = phenoconversion.get('inhibitors', [])
                inhibitor_names = sorted(
                    inhibitor['drug'].lower() for inhibitor in inhibitors
                )
                cache_key = (
                    (drug or '').upper(),
                    gene.upper(),
                    phenoconversion['effective_phenotype'],
                    tuple(inhibitor_names),
                    recommendation_text
                )
                inhibitor_summary = ", ".join(
                    f"{inhibitor['drug'].lower()} "
                    f"({inhibitor['strength']} {gene} inhibitor)"
                    for inhibitor in inhibitors
                )
                fallback_summary = (
                    f"Genotype is {phenoconversion['genotype_phenotype']}, but "
                    f"{inhibitor_summary} makes the patient behave like "
                    f"{phenoconversion['effective_phenotype']} for "
                    f"{(drug or '').lower()}. Review the guideline recommendation."
                    if phenoconversion.get('converted') and inhibitor_summary
                    else (
                        f"Genotype is {phenoconversion['genotype_phenotype']} for "
                        f"{gene} and {(drug or '').lower()}. "
                        "Review the guideline recommendation."
                    )
                )
                llm_risk_assessment = _determine_risk_assessment(
                    phenoconversion['effective_phenotype'],
                    match_result.get('cpic_level'),
                    drug,
                    gene
                )
                
                # Generate clinical recommendation using LLM
                llm_result = None
                gemini_result = None
                if LLM_PROVIDER and cpic_recommendation and guideline_context is not None:
                    try:
                        print(f"Calling Gemini API for {drug}...")
                        llm_prompt = prepare_llm_prompt(
                            drug=match_result.get('drug'),
                            gene=gene,
                            phenotype=phenotype_result.get('phenotype'),
                            diplotype=phenotype_result.get('diplotype'),
                            cpic_level=match_result.get('cpic_level'),
                            variants=gene_variants,
                            guideline_url=guideline_url,
                            risk_assessment=llm_risk_assessment,
                            phenoconversion=phenoconversion,
                            guideline_context=guideline_context
                        )
                        gemini_result = LLM_PROVIDER.generate_clinical_recommendation(
                            llm_prompt,
                            cache_key=cache_key,
                            fallback_summary=fallback_summary
                        )
                        if isinstance(gemini_result, str):
                            gemini_result = json.loads(gemini_result)
                        if (
                            isinstance(gemini_result, dict)
                            and not gemini_result.get('fallback')
                            and all(
                                isinstance(gemini_result.get(field), str)
                                for field in (
                                    'summary',
                                    'mechanism',
                                    'evidence_quote'
                                )
                            )
                            and gemini_result['evidence_quote']
                            and len(gemini_result['evidence_quote']) >= 25
                            and gemini_result['evidence_quote'].casefold()
                            in guideline_context.casefold()
                        ):
                            llm_result = {
                                'clinical_recommendation': {
                                    'dosage_adjustment': recommendation_text,
                                    'monitoring': monitoring_text,
                                    'classification_of_recommendation': classification,
                                    'alternative_drugs': [],
                                    'urgency': 'routine'
                                },
                                'llm_generated_explanation': {
                                    'summary': gemini_result['summary'],
                                    'mechanism': gemini_result['mechanism'],
                                    'interaction_notes': [],
                                    'evidence_quote': gemini_result['evidence_quote'],
                                    'evidence_basis': match_result.get('cpic_level') or 'CPIC'
                                }
                            }
                        else:
                            print("Gemini response failed JSON/evidence validation; using CPIC fallback.")
                            if not (
                                isinstance(gemini_result, dict)
                                and gemini_result.get('fallback')
                            ):
                                print("Gemini path: fallback (response validation)")
                        print(f"LLM response: {llm_result}")
                    except Exception as e:
                        print(f"⚠ LLM API error: {e}")
                        llm_result = None
                elif not cpic_recommendation:
                    print("Gemini path: fallback (no recommendation table)")
                elif guideline_context is None:
                    print("Gemini path: fallback (no CPIC guideline context)")
                else:
                    print("Gemini path: fallback (LLM provider unavailable)")
                if llm_result is None:
                    fallback_evidence_quote = recommendation_text
                    if fallback_evidence_quote == "Not specified in guideline":
                        fallback_evidence_quote = (
                            cpic_data.get('classification')
                            or cpic_data.get('cpic_level')
                            or cpic_data.get('guideline_url')
                            or "Not specified in guideline"
                        )
                    llm_result = {
                        'clinical_recommendation': {
                            'dosage_adjustment': recommendation_text,
                            'monitoring': monitoring_text,
                            'classification_of_recommendation': classification,
                            **(
                                {'guideline_url': guideline_url}
                                if not cpic_recommendation else {}
                            ),
                            'alternative_drugs': [],
                            'urgency': 'routine'
                        },
                        'llm_generated_explanation': {
                            'summary': (
                                gemini_result.get('summary', fallback_summary)
                                if isinstance(gemini_result, dict)
                                and gemini_result.get('fallback')
                                else fallback_summary
                            ),
                            'mechanism': "Not specified in guideline",
                            'interaction_notes': [],
                            'evidence_quote': fallback_evidence_quote,
                            'evidence_basis': match_result.get('cpic_level') or 'CPIC'
                        }
                    }
                
                # Build structured JSON response
                json_response = build_response_json(
                    drug=match_result.get('drug'),
                    gene=gene,
                    phenotype=phenotype_result.get('phenotype'),
                    diplotype=phenotype_result.get('diplotype'),
                    variant_count=match_result.get('variant_count', 0),
                    variants=gene_variants,
                    vcf_parsing_success=vcf_data.get('vcf_parsing_success'),
                    cpic_level=match_result.get('cpic_level'),
                    patient_id=vcf_data.get('patient_id'),
                    clinical_recommendation=llm_result.get('clinical_recommendation') if llm_result else None,
                    llm_explanation=llm_result.get('llm_generated_explanation') if llm_result else None,
                    guideline_url=guideline_url,
                    dietary_precautions=CPIC_ENGINE.get(match_result.get('drug'), {}).get('dietary_precautions'),
                    phenoconversion=phenoconversion
                )
                json_response["lifestyle_guidance"] = _generate_lifestyle_guidance(
                    gene,
                    phenotype_result.get('phenotype'),
                    phenoconversion['effective_phenotype']
                )
                json_responses.append(json_response)
                print(f"Added response for {drug}")
            
            elif match_result.get('gemini_fallback'):
                # Drug not in CPIC - use Gemini for full analysis
                print(f"Using Gemini fallback for {drug}")
                
                # All available variants from VCF
                all_variants = []
                for gene_variants_list in vcf_data['variants'].values():
                    if isinstance(gene_variants_list, list):
                        all_variants.extend(gene_variants_list)
                
                # Build patient-friendly Gemini prompt for drug not in CPIC
                gemini_prompt = f"""You are a healthcare expert explaining medication genetics to a patient in simple, easy-to-understand language.

PATIENT'S GENETIC PROFILE FOR: {match_result.get('drug')}
Patient's identified genes and genetic markers: {', '.join(list(vcf_data.get('variants', {}).keys())) or 'Multiple genes detected'}
Total genetic variants found: {len(all_variants)}

IMPORTANT: This medication is not in our standard database, but we can still analyze it using the patient's genetic profile.

For alternative drugs: List SPECIFIC drugs and explain WHY each would be better for this patient's genetic profile.

Please provide information in this JSON format, using simple language that a patient can understand:
{{
  "clinical_recommendation": {{
    "dosage_adjustment": "In simple terms, whether the patient should take more, less, or standard amounts based on their genetics",
    "monitoring": "What the patient and their doctor should watch for or check regularly",
    "alternative_drugs": [
      {{
        "drug_name": "NAME",
        "reason": "Why this drug is better for this patient's genetics",
        "why_suitable": "How this drug works with this patient's genetic profile"
      }}
    ],
    "urgency": "routine|important|urgent - how urgent to discuss with doctor"
  }},
  "llm_generated_explanation": {{
    "summary": "A simple 1-2 sentence explanation of how the patient's genetics might affect {match_result.get('drug')}",
    "mechanism": "In plain English, how the patient's genetic profile affects how their body processes {match_result.get('drug')}",
    "interaction_notes": ["Important practical tips about taking {match_result.get('drug')}", "What to discuss with their doctor"],
    "evidence_basis": "How confident we are in this information based on the genetic variants found"
  }}
}}

Remember: Write for a patient with no medical background. Be supportive, encouraging, and clear. Explain WHY alternatives are recommended."""
                
                llm_result = None
                if LLM_PROVIDER:
                    try:
                        print(f"Calling Gemini API with fallback for {drug}...")
                        llm_result = LLM_PROVIDER.generate_clinical_recommendation(gemini_prompt)
                        print(f"LLM fallback response: {llm_result}")
                    except Exception as e:
                        print(f"⚠ LLM fallback error: {e}")
                        llm_result = None
                
                # Build response with Gemini data
                json_response = build_response_json(
                    drug=match_result.get('drug'),
                    gene="Unknown (Gemini analysis)",
                    phenotype="Analysis by Gemini",
                    diplotype=None,
                    variant_count=len(all_variants),
                    variants=all_variants,
                    vcf_parsing_success=vcf_data.get('vcf_parsing_success'),
                    cpic_level="Custom",
                    patient_id=vcf_data.get('patient_id'),
                    clinical_recommendation=llm_result.get('clinical_recommendation') if llm_result else None,
                    llm_explanation=llm_result.get('llm_generated_explanation') if llm_result else None,
                    guideline_url=match_result.get('guideline_url'),
                    dietary_precautions=CPIC_ENGINE.get(match_result.get('drug'), {}).get('dietary_precautions')
                )
                json_response["lifestyle_guidance"] = None
                json_responses.append(json_response)
                print(f"Added Gemini fallback response for {drug}")
            
            else:
                # Drug not valid
                print(f"Drug {drug} not valid: {match_result.get('error')}")
        
        print(f"\nTotal responses: {len(json_responses)}")
        
        return jsonify({
            "total_analyses": len(json_responses),
            "analyses": json_responses,
            "nutrigenomic_profile": nutrigenomic_profile
        }), 200
    
    except Exception as e:
        print(f"Unexpected error in /api/analysis: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            "error": "Analysis error",
            "details": str(e)
        }), 500


@app.route('/generate-report', methods=['POST'])
def generate_report():
    """
    Generate a comprehensive HTML report from analysis results.
    Expects JSON data with analyses array.
    """
    try:
        data = request.get_json()
        
        if not data or 'analyses' not in data:
            return jsonify({"error": "No analysis data provided"}), 400
        
        analyses = data.get('analyses', [])
        patient_id = data.get('patient_id', 'UNKNOWN')
        
        if not analyses:
            return jsonify({"error": "No analyses provided"}), 400
        
        # Get current timestamp
        timestamp = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        analysis_date = datetime.now().strftime("%B %d, %Y")
        
        # Render the report template
        report_html = render_template(
            'report.html',
            analyses=analyses,
            patient_id=patient_id,
            timestamp=timestamp,
            analysis_date=analysis_date
        )
        
        return report_html, 200, {'Content-Type': 'text/html'}
    
    except Exception as e:
        print(f"Error generating report: {str(e)}")
        return jsonify({
            "error": "Report generation error",
            "details": str(e)
        }), 500


if __name__ == '__main__':
    app.run(debug=True)