"""Fetch CPIC recommendation_view rows for the application-supported drugs."""

import json
from collections import Counter
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parents[1]
API_URL = "https://api.cpicpgx.org/v1/recommendation_view"
DRUGS = ("codeine", "clopidogrel", "simvastatin", "fluorouracil", "warfarin")
OUTPUT_PATH = ROOT / "data" / "cpic_recommendations.json"


def _gene_implication(implications, gene):
    if isinstance(implications, dict):
        return implications.get(gene)
    return implications


def main():
    response = requests.get(
        API_URL,
        params={
            "drugname": f"in.({','.join(DRUGS)})",
            "select": "drugname,lookupkey,drugrecommendation,implications,comments,classification,guidelineurl",
        },
        timeout=30,
    )
    response.raise_for_status()
    api_rows = response.json()

    field_names = sorted({field for row in api_rows for field in row})
    print(f"Fields returned: {field_names}")

    rows = []
    counts = Counter()
    for api_row in api_rows:
        drug = (api_row.get("drugname") or "").lower()
        lookup_key = api_row.get("lookupkey")
        if isinstance(lookup_key, dict) and lookup_key:
            gene_phenotypes = lookup_key.items()
        else:
            gene_phenotypes = [(None, lookup_key)]

        for gene, phenotype in gene_phenotypes:
            rows.append({
                "gene": gene,
                "drug": drug,
                "phenotype": phenotype,
                "lookup_key": lookup_key,
                "drugrecommendation": api_row.get("drugrecommendation"),
                "implication": _gene_implication(api_row.get("implications"), gene),
                "comments": api_row.get("comments"),
                "classification": api_row.get("classification"),
                "guideline_url": api_row.get("guidelineurl"),
            })
            counts[drug] += 1

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")

    for drug in DRUGS:
        count = counts[drug]
        if drug == "warfarin" and count == 0:
            print("warfarin: 0 rows (uses a dosing algorithm)")
        else:
            print(f"{drug}: {count} rows")
    print(f"Saved {len(rows)} rows to {OUTPUT_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
