"""Drug-gene inhibitor data and lookup helpers."""

CYP_INHIBITORS = {
    "bupropion": [{"gene": "CYP2D6", "strength": "strong"}],
    "paroxetine": [{"gene": "CYP2D6", "strength": "strong"}],
    "quinidine": [{"gene": "CYP2D6", "strength": "strong"}],
    "fluoxetine": [
        {"gene": "CYP2D6", "strength": "strong"},
        {"gene": "CYP2C19", "strength": "strong"},
    ],
    "duloxetine": [{"gene": "CYP2D6", "strength": "moderate"}],
    "terbinafine": [{"gene": "CYP2D6", "strength": "moderate"}],
    "fluvoxamine": [{"gene": "CYP2C19", "strength": "strong"}],
    "ticlopidine": [{"gene": "CYP2C19", "strength": "strong"}],
    "fluconazole": [
        {"gene": "CYP2C19", "strength": "strong"},
        {"gene": "CYP2C9", "strength": "moderate"},
    ],
}


def find_inhibitors(gene: str, other_drugs: list) -> list:
    """Return known inhibitors of gene among other_drugs, ignoring case and unknowns."""
    target_gene = str(gene).strip().upper()
    inhibitors = []

    for drug in other_drugs:
        drug_name = str(drug).strip().lower()
        for inhibitor in CYP_INHIBITORS.get(drug_name, []):
            if inhibitor["gene"].upper() == target_gene:
                inhibitors.append(
                    {"drug": drug_name, "strength": inhibitor["strength"]}
                )

    return inhibitors


if __name__ == "__main__":
    assert find_inhibitors("CYP2D6", ["Paroxetine", "Aspirin"]) == [
        {"drug": "paroxetine", "strength": "strong"}
    ]
