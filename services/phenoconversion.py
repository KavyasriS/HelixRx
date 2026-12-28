"""Simplified model for adjusting phenotype based on concomitant inhibitors."""

if __package__:
    from .inhibitors import find_inhibitors
else:
    from inhibitors import find_inhibitors


PHENOTYPE_ORDER = ("URM", "RM", "NM", "IM", "PM")


def apply_phenoconversion(gene: str, phenotype: str, other_drugs: list) -> dict:
    """Apply a simplified phenoconversion model using known enzyme inhibitors."""
    inhibitors = find_inhibitors(gene, other_drugs)
    effective_phenotype = phenotype
    causal_inhibitors = []

    if phenotype != "PM":
        strong_inhibitors = [
            inhibitor for inhibitor in inhibitors
            if inhibitor["strength"] == "strong"
        ]
        moderate_inhibitors = [
            inhibitor for inhibitor in inhibitors
            if inhibitor["strength"] == "moderate"
        ]

        if strong_inhibitors:
            effective_phenotype = "PM"
            causal_inhibitors = strong_inhibitors
        elif moderate_inhibitors and phenotype in PHENOTYPE_ORDER:
            phenotype_index = PHENOTYPE_ORDER.index(phenotype)
            effective_phenotype = PHENOTYPE_ORDER[phenotype_index + 1]
            causal_inhibitors = moderate_inhibitors

    return {
        "gene": gene,
        "genotype_phenotype": phenotype,
        "effective_phenotype": effective_phenotype,
        "converted": effective_phenotype != phenotype,
        "inhibitors": causal_inhibitors,
    }


if __name__ == "__main__":
    assert apply_phenoconversion("CYP2D6", "NM", ["Paroxetine"])[
        "effective_phenotype"
    ] == "PM"
    assert apply_phenoconversion("CYP2D6", "NM", ["Duloxetine"])[
        "effective_phenotype"
    ] == "IM"
    assert apply_phenoconversion("CYP2D6", "UM", ["Fluoxetine"])[
        "effective_phenotype"
    ] == "PM"

    already_pm = apply_phenoconversion("CYP2D6", "PM", ["Paroxetine"])
    assert already_pm["effective_phenotype"] == "PM"
    assert already_pm["converted"] is False

    no_inhibitor = apply_phenoconversion("CYP2D6", "NM", ["Aspirin"])
    assert no_inhibitor["effective_phenotype"] == "NM"
    assert no_inhibitor["converted"] is False
