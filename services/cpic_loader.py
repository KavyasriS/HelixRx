import pandas as pd
import json
from pathlib import Path


CPIC_RECOMMENDATIONS_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "cpic_recommendations.json"
)


def load_cpic_data(filepath: str) -> dict:
    """
    Load CPIC data from an Excel file.
    
    Parameters:
    -----------
    filepath : str
        Path to the Excel file containing CPIC data
        
    Returns:
    --------
    dict
        Dictionary with drug names (uppercase) as keys and gene/cpic_level/guideline_url as values
        Example: {
            "CODEINE": {
                "gene": "CYP2D6", 
                "cpic_level": "A",
                "guideline_url": "https://cpicpgx.org/guidelines/..."
            }
        }
        
    Raises:
    -------
    FileNotFoundError
        If the Excel file does not exist
    ValueError
        If required columns (Drug, Gene) are missing from the file
    """
    
    # Convert to Path object for better file handling
    file_path = Path(filepath)
    
    # Check if file exists
    if not file_path.exists():
        raise FileNotFoundError(f"Excel file not found: {filepath}")
    
    # Load the Excel file
    try:
        df = pd.read_excel(filepath)
    except Exception as e:
        raise ValueError(f"Error reading Excel file: {e}")
    
    # Check for required columns
    required_columns = {"Drug", "Gene"}
    available_columns = set(df.columns)
    
    if not required_columns.issubset(available_columns):
        missing = required_columns - available_columns
        raise ValueError(f"Required columns missing: {missing}. Available columns: {available_columns}")
    
    # Initialize result dictionary
    cpic_data = {}
    columns_by_name = {str(column).strip().casefold(): column for column in df.columns}
    
    # Process each row
    for idx, row in df.iterrows():
        drug = row["Drug"]
        gene = row["Gene"]
        
        # Skip rows with missing Drug or Gene
        if pd.isna(drug) or pd.isna(gene):
            continue
        
        # Convert drug name to uppercase and strip whitespace
        drug_key = str(drug).strip().upper()
        gene_value = str(gene).strip()
        
        # Only add if this drug hasn't been added yet (keep first entry)
        if drug_key not in cpic_data:
            # Build the entry
            entry = {"gene": gene_value}
            
            # Add CPIC Level if it exists and is not null
            if "CPIC Level" in df.columns and pd.notna(row["CPIC Level"]):
                entry["cpic_level"] = str(row["CPIC Level"]).strip()
                entry["classification"] = str(row["CPIC Level"]).strip()

            optional_cpic_fields = {
                "recommendation_text": (
                    "Recommendation Text",
                    "CPIC Recommendation",
                    "Recommendation",
                ),
                "implication": ("Implication", "Clinical Implication"),
                "classification": (
                    "Classification of Recommendation",
                    "Recommendation Classification",
                ),
            }
            for field, columns in optional_cpic_fields.items():
                for column in columns:
                    actual_column = columns_by_name.get(column.casefold())
                    if actual_column is not None and pd.notna(row[actual_column]):
                        value = str(row[actual_column]).strip()
                        if value and value.lower() not in ["nan", "none", ""]:
                            entry[field] = value
                            break
            
            # Add Guideline URL if it exists and is not null
            # Try different possible column names for the guideline/URL
            guideline_columns = ["Guideline", "Guideline URL", "Guideline_URL", "URL", "Link"]
            for col in guideline_columns:
                if col in df.columns and pd.notna(row[col]):
                    guideline_value = str(row[col]).strip()
                    if guideline_value and guideline_value.lower() not in ["nan", "none", ""]:
                        entry["guideline_url"] = guideline_value
                        break
            
            cpic_data[drug_key] = entry
    
    # Print confirmation message
    print(f"Loaded {len(cpic_data)} drugs from CPIC data")
    
    return cpic_data


def get_recommendation(drug: str, gene: str, effective_phenotype: str) -> dict:
    """Return CPIC recommendation fields matching a drug, gene, and phenotype."""
    with CPIC_RECOMMENDATIONS_PATH.open(encoding="utf-8") as recommendations_file:
        recommendation_rows = json.load(recommendations_file)

    drug_key = str(drug).strip().lower()
    gene_key = str(gene).strip().upper()
    phenotype_key = str(effective_phenotype).strip().upper()

    cpic_phenotypes = {
        "PM": "poor metabolizer",
        "IM": "intermediate metabolizer",
        "NM": "normal metabolizer",
        "RM": "rapid metabolizer",
        "UM": "ultrarapid metabolizer",
        "URM": "ultrarapid metabolizer",
    }
    target_phenotype = cpic_phenotypes.get(
        phenotype_key, str(effective_phenotype).strip().casefold()
    )

    # Codeine recommendations are keyed by CYP2D6 activity score, not phenotype.
    activity_score_by_phenotype = {
        "PM": "0.0",
        "IM": "0.25",
        "NM": "1.25",
        "RM": "2.5",
        "UM": "≥3.0",
        "URM": "≥3.0",
    }
    if drug_key == "codeine" and gene_key == "CYP2D6":
        target_phenotype = activity_score_by_phenotype.get(phenotype_key)
        if target_phenotype is None:
            return None
    elif drug_key == "simvastatin" and gene_key == "SLCO1B1":
        target_phenotype = {
            "PM": "Poor Function",
            "IM": "Decreased Function",
            "NM": "Normal Function",
            "RM": "Increased Function",
        }.get(phenotype_key)
        if target_phenotype is None:
            return None
    elif drug_key == "fluorouracil" and gene_key == "DPYD":
        target_phenotype = {
            "PM": "0.0",
            "IM": "1.0",
            "NM": "2.0",
        }.get(phenotype_key)
        if target_phenotype is None:
            return None

    for row in recommendation_rows:
        if (
            (row.get("drug") or "").strip().lower() == drug_key
            and (row.get("gene") or "").strip().upper() == gene_key
            and (row.get("phenotype") or "").strip().casefold()
            == target_phenotype.casefold()
        ):
            return {
                "drugrecommendation": row.get("drugrecommendation"),
                "implication": row.get("implication"),
                "classification": row.get("classification"),
                "comments": row.get("comments"),
                "guideline_url": row.get("guideline_url"),
            }

    return None


if __name__ == "__main__":
    print("codeine + CYP2D6 + PM:", get_recommendation("codeine", "CYP2D6", "PM"))
    print("codeine + CYP2D6 + NM:", get_recommendation("codeine", "CYP2D6", "NM"))
