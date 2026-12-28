"""Check selected Gemini models using the application's Gemini client."""

import os
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import requests
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))
load_dotenv()

from services.llm_service import get_llm_provider


MODELS = (
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-3.5-flash",
)


def sanitized_url(url, api_key):
    parts = urlsplit(url)
    query = "&".join(
        item for item in parts.query.split("&")
        if not item.startswith("key=")
    )
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))


def main():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is not set")

    provider = get_llm_provider("gemini", api_key)
    original_post = requests.post

    for model in MODELS:
        provider.model = model

        def logged_post(url, *args, **kwargs):
            safe_url = sanitized_url(url, api_key)
            print(f"Request URL: {safe_url}")
            try:
                response = original_post(url, *args, **kwargs)
            except requests.exceptions.RequestException as error:
                message = str(error).replace(api_key, "[REDACTED]")
                print(f"HTTP status: unavailable; error: {message}")
                raise

            print(f"HTTP status: {response.status_code}")
            if response.ok:
                try:
                    candidates = response.json().get("candidates", [])
                    text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text")
                    if text:
                        print(f"Gemini reply: {text}")
                except (ValueError, IndexError, KeyError, TypeError):
                    pass
            return response

        requests.post = logged_post
        print(f"\nModel: {model}")
        try:
            result = provider.generate_clinical_recommendation("Say OK")
            print(f"Reply or client fallback: {result}")
        except Exception as error:
            message = str(error).replace(api_key, "[REDACTED]")
            print(f"Error ({type(error).__name__}): {message}")
        finally:
            requests.post = original_post


if __name__ == "__main__":
    main()
