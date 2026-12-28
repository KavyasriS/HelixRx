# HelixRx deployment guide

This guide covers running the HelixRx research prototype locally and deploying a controlled demonstration.

**Do not expose real patient or genetic data to this application.** Before deploying beyond a local environment, implement authentication, request limits, secure logging, privacy controls and independent validation. Use verified synthetic data only.

## Local setup

```bash
git clone https://github.com/KavyasriS/HelixRx.git
cd HelixRx
python -m venv venv
```

Activate the environment on Windows PowerShell with `.\venv\Scripts\Activate.ps1`, or on macOS/Linux with `source venv/bin/activate`.

```bash
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` (PowerShell: `Copy-Item .env.example .env`; macOS/Linux: `cp .env.example .env`). Set an optional `GOOGLE_API_KEY`, and leave it blank to disable AI explanations. Specify model overrides only if needed and available to your API account.

```bash
python app.py
```

Visit http://localhost:5000. The direct Python entry point uses Flask development mode and is not suitable for public deployment.

## Run with Gunicorn (Linux/macOS)

Run from the repository root so relative reference-data paths resolve.

```bash
gunicorn --bind 0.0.0.0:5000 --timeout 180 app:app
```

The supplied `Procfile` starts Gunicorn. Configure the platform's port, timeouts and resources as appropriate.

## Render deployment

1. Connect the GitHub repository `KavyasriS/HelixRx` to a new Python web service.
2. Choose the `main` branch and Python 3.11.
3. Set the build command to `pip install -r requirements.txt`.
4. Set the start command to `gunicorn app:app`.
5. Configure `GOOGLE_API_KEY` as a private environment variable only if Gemini explanations are required. Optional model overrides are `GEMINI_MODEL` and `GEMINI_BACKUP_MODEL`.
6. Deploy to a controlled environment and verify that the home page loads. The existing `render.yaml` provides initial configuration; review platform requirements before using it.

Do not publish a real API key in a configuration file or repository. Do not assume that availability of the demo establishes clinical safety.

## Deployment verification

- Confirm that dependencies install and the CPIC Excel and JSON data files are available.
- Verify the home page, inhibitor list, synthetic VCF analysis and report generation.
- Test the application with no Gemini API key as well as with a valid configured key (if using AI).
- Verify the 5 MB upload limit and error handling.
- Review logs for sensitive data and avoid recording filenames, identifiers, variants or medication histories.
- Implement authentication, per-user rate limits, safe rendering of untrusted content and appropriate consent before shared deployment.
- Verify AI model access and account-specific usage limits; do not rely on an unverified model fallback.

## Troubleshooting

- **Missing modules:** Activate the correct virtual environment and reinstall requirements.
- **Reference data not found:** Start the application from the repository root; verify the data directory.
- **AI explanations unavailable:** Review private environment settings, available model identifiers and API quota.
- **Upload failures:** Verify file size and the annotated VCF format expected by the parser.
- **Gateway timeout:** Check platform timeouts and external API latency; consider operating without optional AI.

## Further information

See [README.md](README.md) for the architecture, analysis scope, research publication and limitations. Report repository issues at [GitHub Issues](https://github.com/KavyasriS/HelixRx/issues).
