"""List Gemini models available to GOOGLE_API_KEY that support generateContent."""

import os
from pathlib import Path

import requests
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
load_dotenv()

API_KEY = os.getenv("GOOGLE_API_KEY")
MODELS_URL = "https://generativelanguage.googleapis.com/v1beta/models"


def main():
    if not API_KEY:
        raise RuntimeError("GOOGLE_API_KEY is not set")

    page_token = None
    while True:
        params = {"key": API_KEY, "pageSize": 1000}
        if page_token:
            params["pageToken"] = page_token

        try:
            response = requests.get(MODELS_URL, params=params, timeout=30)
        except requests.exceptions.RequestException as error:
            message = str(error).replace(API_KEY, "[REDACTED]")
            raise RuntimeError(f"Gemini model-list request failed: {message}") from None

        if not response.ok:
            body = response.text.replace(API_KEY, "[REDACTED]")
            raise RuntimeError(
                f"Gemini model-list request failed: HTTP {response.status_code}: {body}"
            )

        result = response.json()
        for model in result.get("models", []):
            if "generateContent" in model.get("supportedGenerationMethods", []):
                print(f"{model.get('name', '')}\t{model.get('displayName', '')}")

        page_token = result.get("nextPageToken")
        if not page_token:
            break


if __name__ == "__main__":
    main()
