# HelixRx

**An Explainable Pharmacogenomics-Based Clinical Decision Support System for Precision Prescribing**

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-green)
![License](https://img.shields.io/badge/License-MIT-yellow)
![Status](https://img.shields.io/badge/Status-Research%20prototype-informational)

HelixRx is a research-oriented web application that explores how genetic variation, medication interactions and nutritional factors can inform precision prescribing. It combines pharmacogenomic variant analysis, CPIC reference data, rule-based phenotype interpretation and optional Google Gemini explanations in a single interface.

> **Research and educational use only.** HelixRx is not a clinically validated prescribing system. Its outputs must not be used to start, stop, switch or adjust medication without review by a qualified healthcare professional.

## Research publication

[HelixRx: An Explainable Pharmacogenomics-Based Clinical Decision Support System for Precision Prescribing](https://iarjset.com/papers/helixrx-an-explainable-pharmacogenomics-based-clinical-decision-support-system-for-precision-prescribing/) — International Advanced Research Journal in Science, Engineering and Technology (IARJSET).

## Key features

- **Pharmacogenomic analysis:** Upload an annotated Variant Call Format (VCF) file and inspect selected drug–gene relationships.
- **Phenotype interpretation:** Explore predicted metabolic phenotypes and diplotypes through rule-based mappings.
- **Guideline-linked recommendations:** Look up available CPIC recommendation data for supported drug–gene–phenotype combinations.
- **Phenoconversion:** Explore how selected concomitant enzyme inhibitors can influence effective metabolic phenotype.
- **Nutrigenomics:** Identify selected MTHFR and CYP1A2 markers and display exploratory nutritional context.
- **Food–drug interactions:** Present reference-based dietary precautions for supported medications.
- **Explainable AI:** Optional Gemini-generated explanations translate technical context into more accessible language; these are not independent clinical evidence.
- **Structured results:** Review genetic profiles, risk labels, supporting information and downloadable HTML reports.

## System architecture

```mermaid
flowchart TD
    A[Annotated VCF + medication input] --> B[Flask analysis API]
    B --> C[VCF parser]
    C --> D[Drug-gene matching]
    C --> E[Nutrigenomics engine]
    D --> F[Phenotype interpretation]
    F --> G[Phenoconversion engine]
    G --> H[CPIC recommendation lookup]
    H --> I[Structured response builder]
    H --> J[Optional Gemini explanation]
    J --> I
    E --> I
    I --> K[Web dashboard and downloadable report]
```

The deterministic analysis and optional generative explanations are separate components. Unsupported combinations or incomplete evidence require manual review rather than relying on an AI-generated recommendation.

## Technology stack

| Layer | Technology |
| --- | --- |
| Backend | Python, Flask, Gunicorn |
| Frontend | HTML, CSS, JavaScript, Tailwind CSS |
| Data processing | pandas, openpyxl |
| Pharmacogenomic reference | CPIC gene–drug pairs and recommendation data |
| Generative AI | Google Gemini via REST API (optional) |
| Configuration | python-dotenv |
| Deployment | Gunicorn, Render configuration |

## Getting started

### Prerequisites

- Python 3.11
- Git
- Optional Google Gemini API key for AI-generated explanations

### 1. Clone the repository

```bash
git clone https://github.com/KavyasriS/HelixRx.git
cd HelixRx
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

macOS or Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure the environment

For optional AI functionality, copy the example environment file:

```powershell
Copy-Item .env.example .env
```

On macOS or Linux, use `cp .env.example .env`.

Set `GOOGLE_API_KEY` in your local `.env` file. If you leave it empty, the app starts without Gemini integration. Optional `GEMINI_MODEL` and `GEMINI_BACKUP_MODEL` settings can select models available to your API account. Never commit the actual environment file or credentials.

### 5. Start the local development server

```bash
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser. The direct Python entry point is for local development only.

## Usage

1. Upload a small, verified synthetic VCF file with the annotations expected by the parser.
2. Select drugs for analysis and, optionally, concomitant medications.
3. Run the analysis.
4. Review the genetic profile, available guideline context and phenoconversion results.
5. Download an HTML report if needed.

The parser expects annotated records, including relevant INFO fields such as `GENE`, `RS` and `STAR`. The upload limit is 5 MB. Do not upload real patient genetic files to a public or unapproved deployment.

## Supported pharmacogenomic scope

The application configures six primary drugs for its CPIC lookup: codeine, warfarin, clopidogrel, simvastatin, azathioprine and fluorouracil. Supported gene identifiers include CYP2D6, CYP2C19, CYP2C9, SLCO1B1, TPMT and DPYD.

Actual recommendation coverage depends on available data and the supported phenotype combinations. The application also contains an experimental Gemini fallback for drugs outside the configured lookup; such outputs are not CPIC-validated recommendations.

## API overview

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/` | GET | Web interface |
| `/api/inhibitors` | GET | Supported inhibitor list |
| `/api/analysis` | POST | VCF and medication analysis as JSON |
| `/analyze` | POST | Server-rendered analysis |
| `/generate-report` | POST | Generate an HTML report from analysis JSON |

The analysis API accepts multipart form data with `vcf_file`, comma-separated `drugs` and optional `other_medications`.

For a local synthetic test:

```bash
curl -X POST http://localhost:5000/api/analysis \
  -F "vcf_file=@data/synthetic_cyp2d6_poor_metabolizer.vcf" \
  -F "drugs=CODEINE"
```

The response contains `total_analyses`, `analyses` and `nutrigenomic_profile`. Analysis items include risk assessment, pharmacogenomic profile, clinical recommendation, explanation and guideline context when available.

## Repository structure

```text
HelixRx/
├── app.py                       # Flask application and API routes
├── cpic_engine.py               # Supported drug/gene configuration
├── data/                        # Reference data and sample VCF files
├── scripts/
│   └── fetch_cpic_recommendations.py
├── services/
│   ├── cpic_loader.py
│   ├── vcf_parser.py
│   ├── drug_gene_matcher.py
│   ├── phenotype_engine.py
│   ├── phenoconversion.py
│   ├── inhibitors.py
│   ├── nutrigenomics_engine.py
│   ├── nutrigenomics_data.py
│   ├── food_interaction_data.py
│   ├── alternatives_engine.py
│   ├── response_builder.py
│   └── llm_service.py
├── static/                      # Frontend assets
├── templates/                   # Dashboard and HTML report
├── tests/                       # Integration and model-check scripts
├── .env.example
├── requirements.txt
├── render.yaml
└── DEPLOYMENT.md
```

## Testing

Run the local phenoconversion integration check:

```bash
python tests/check_phenoconversion.py
```

The repository also contains response-schema checks and optional Gemini diagnostics. The latter require valid API credentials and may incur usage charges. See `TEST_REPORT.html` for the saved test report; this is not evidence of independent clinical validation.

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for setup, configuration and deployment guidance. Deploy only with appropriate access controls, privacy protections and synthetic test data.

## Limitations and responsible use

- VCF annotation, genotype interpretation and phenotype mapping have limited coverage and require independent validation.
- Risk labels and confidence values are rule-based indicators, not calibrated clinical predictions.
- Phenoconversion and nutrigenomic rules are simplified exploratory models.
- Gemini may generate inaccurate or unsupported explanations; verify against authoritative clinical guidance.
- Genetic data and associated medication information are sensitive. Analysis details may be logged, and optional AI requests send selected analysis context to an external provider. Do not process identifiable patient data in the current prototype.
- Clinical decisions require qualified professional review and validated laboratory interpretation.

## License

Distributed under the [MIT License](LICENSE). The software license does not necessarily cover third-party reference data; consult the respective data providers' terms.
