from .nutrigenomics_data import NUTRIGENOMIC_VARIANTS
from .vcf_parser import extract_nutrigenomic_variants


def analyze_nutrigenomics(vcf_records):
    """Build nutrigenomic profiles independently of drug selection."""
    extracted_variants = extract_nutrigenomic_variants(vcf_records)
    results = []

    for gene, variant_data in NUTRIGENOMIC_VARIANTS.items():
        rsid, details = next(iter(variant_data.items()))
        dosage = 0
        observed_genotype = None
        for variant in extracted_variants:
            if variant.get("rsid") != rsid:
                continue
            genotype = str(variant.get("genotype") or "").replace("|", "/")
            alt_alleles = [allele.strip().upper() for allele in str(variant.get("alt", "")).split(",")]
            risk_allele = details["risk_allele"].upper()
            risk_indexes = [index + 1 for index, allele in enumerate(alt_alleles) if allele == risk_allele]
            if genotype and risk_indexes:
                dosage += sum(int(allele) in risk_indexes for allele in genotype.split("/") if allele.isdigit())
                allele_values = [variant.get("ref", "").upper()]
                allele_values.extend(alt_alleles)
                observed_genotype = "".join(
                    allele_values[int(allele)]
                    for allele in genotype.split("/")
                    if allele.isdigit() and int(allele) < len(allele_values)
                )
            elif not genotype:
                dosage += 1

        if dosage == 0:
            results.append({
                "gene": gene,
                "genotype": "Homozygous reference",
                "phenotype": "No variant detected",
                "recommendation": None,
                "avoid": None
            })
            continue

        genotype = observed_genotype or ("Heterozygous" if dosage == 1 else "Homozygous variant")
        results.append({
            "gene": gene,
            "genotype": genotype,
            "phenotype": details["phenotype_if_present"],
            "recommendation": details["recommendation"],
            "avoid": details["avoid"]
        })

    return results