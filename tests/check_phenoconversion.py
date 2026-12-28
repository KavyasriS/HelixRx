"""Exercise phenoconversion through the Flask analysis API."""

import os
import sys
from io import BytesIO
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VCF_PATH = ROOT / "data" / "sample_normal_metabolizer.vcf"

os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import app as application
from services.cpic_loader import get_recommendation

LLM_PROVIDER = application.LLM_PROVIDER
application.LLM_PROVIDER = None


def run_analysis(client, vcf_content, other_medications=None):
    data = {
        "vcf_file": (BytesIO(vcf_content), VCF_PATH.name),
        "drugs": "CODEINE",
    }
    if other_medications is not None:
        data["other_medications"] = other_medications

    response = client.post(
        "/api/analysis",
        data=data,
        content_type="multipart/form-data",
    )
    if response.status_code != 200:
        raise AssertionError(
            f"API returned {response.status_code}: {response.get_data(as_text=True)}"
        )
    analyses = response.get_json()["analyses"]
    if not analyses:
        raise AssertionError("The API returned no analyses for CODEINE")
    return analyses[0]


def alternative_drug_names(analysis):
    alternatives = analysis.get("clinical_recommendation", {}).get(
        "alternative_drugs", []
    )
    return [
        alternative.get("drug_name", alternative.get("name", str(alternative)))
        if isinstance(alternative, dict)
        else alternative
        for alternative in alternatives
    ]


def print_result(label, analysis):
    profile = analysis["pharmacogenomic_profile"]
    phenoconversion = profile["phenoconversion"]
    print(label)
    print(f"  phenotype: {profile['phenotype']}")
    print(f"  effective_phenotype: {phenoconversion['effective_phenotype']}")
    print(f"  converted: {phenoconversion['converted']}")
    print(f"  risk_label: {analysis['risk_assessment']['risk_label']}")
    print(f"  alternative_drugs: {alternative_drug_names(analysis)}")
    recommendation = analysis["clinical_recommendation"]
    explanation = analysis["llm_generated_explanation"]
    print(f"  dosage_adjustment: {recommendation['dosage_adjustment']}")
    print(
        "  classification_of_recommendation: "
        f"{recommendation.get('classification_of_recommendation')}"
    )
    print(f"  monitoring: {recommendation['monitoring']}")
    print(f"  summary: {explanation['summary']}")
    print(f"  mechanism: {explanation.get('mechanism')}")
    print(f"  evidence_quote: {explanation.get('evidence_quote')}")


def main():
    if not VCF_PATH.is_file():
        raise FileNotFoundError(f"Normal-metabolizer sample VCF not found: {VCF_PATH}")

    vcf_content = VCF_PATH.read_bytes()
    # The VCF parser skips 0/0 calls, so make the sample's *1 rows observable.
    vcf_content = vcf_content.replace(b"\t0/0\t", b"\t0/1\t")
    with application.app.test_client() as client:
        without_inhibitor = run_analysis(client, vcf_content)
        if LLM_PROVIDER is None:
            raise RuntimeError("LLM provider is unavailable; configure GOOGLE_API_KEY")
        application.LLM_PROVIDER = LLM_PROVIDER
        with_inhibitor = run_analysis(client, vcf_content, "Paroxetine")

    if without_inhibitor["pharmacogenomic_profile"]["phenotype"] != "NM":
        raise AssertionError(f"{VCF_PATH.name} is not a normal-metabolizer sample")
    if with_inhibitor["pharmacogenomic_profile"]["phenotype"] != "NM":
        raise AssertionError("The genotype-based phenotype changed after conversion")

    print_result("Without other_medications:", without_inhibitor)
    print_result('With other_medications="Paroxetine":', with_inhibitor)
    for drug, gene, phenotype in (
        ("clopidogrel", "CYP2C19", "PM"),
        ("simvastatin", "SLCO1B1", "PM"),
        ("fluorouracil", "DPYD", "PM"),
        ("warfarin", "CYP2C9", "PM"),
    ):
        print(
            f"get_recommendation({drug}, {gene}, {phenotype}): "
            f"{get_recommendation(drug, gene, phenotype)}"
        )


if __name__ == "__main__":
    main()
