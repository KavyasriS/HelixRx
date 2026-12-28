import os
import json
import time
import random
import re
from abc import ABC, abstractmethod


GEMINI_RESPONSE_CACHE = {}


def discard_cached_response(cache_key: tuple) -> None:
    """Remove a cached response that failed caller-specific validation."""
    GEMINI_RESPONSE_CACHE.pop(cache_key, None)


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    def generate_clinical_recommendation(self, prompt: str) -> dict:
        """Generate clinical recommendation from prompt."""
        pass


class GeminiProvider(LLMProvider):
    """Google Gemini LLM provider."""
    
    def __init__(self, api_key: str = None):
        """Initialize Gemini provider.
        
        Parameters:
        -----------
        api_key : str
            Google API key (if None, will look for GOOGLE_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("GOOGLE_API_KEY not provided or set in environment")
        
        self.model = (
            os.getenv("GEMINI_MODEL") or "gemini-3.5-flash"
        ).rsplit("/", 1)[-1]
        self.fallback_model = (
            os.getenv("GEMINI_BACKUP_MODEL") or "gemini-3.5-flash-lite"
        ).rsplit("/", 1)[-1]
        self.base_url = "https://generativelanguage.googleapis.com/v1beta/models"
    
    def generate_clinical_recommendation(
        self,
        prompt: str,
        cache_key: tuple = None,
        fallback_summary: str = None
    ) -> dict:
        """
        Generate clinical recommendation using Google Gemini with retry logic.
        
        Parameters:
        -----------
        prompt : str
            The prompt for the LLM
            
        Returns:
        --------
        dict
            Structured response with clinical_recommendation and llm_generated_explanation
        """
        if cache_key is not None and cache_key in GEMINI_RESPONSE_CACHE:
            print("Gemini path: cache")
            return GEMINI_RESPONSE_CACHE[cache_key]

        import requests

        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0}
        }
        retry_waits = (2, 4, 8)
        terminal_status = None

        for attempt in range(3):
            try:
                response = requests.post(
                    f"{self.base_url}/{self.model}:generateContent?key={self.api_key}",
                    json=payload,
                    timeout=30
                )
                if response.ok:
                    result = self._parse_gemini_response(response)
                    if result is not None:
                        print(f"Gemini path: main model ({self.model})")
                        return self._cache_result(cache_key, result)
                    print("Gemini main model returned an unparseable response.")
                    break

                error_body = response.text.replace(self.api_key, "[REDACTED]")
                print(
                    f"Gemini API HTTP error: status={response.status_code}, "
                    f"body={error_body}"
                )
                terminal_status = response.status_code
                if response.status_code == 429:
                    retry_delay = response.headers.get("Retry-After")
                    if retry_delay is None:
                        try:
                            retry_delay = response.json().get("error", {}).get(
                                "details", [{}]
                            )[0].get("retryDelay")
                        except (ValueError, TypeError, IndexError, AttributeError):
                            retry_delay = None
                    if retry_delay is not None:
                        try:
                            delay_seconds = min(
                                10,
                                float(str(retry_delay).removesuffix("s"))
                            )
                            if delay_seconds > 0:
                                print(
                                    f"Gemini rate-limit wait: {delay_seconds:g}s "
                                    "before backup model"
                                )
                                time.sleep(delay_seconds)
                        except ValueError:
                            pass
                    break
                if response.status_code == 404:
                    break
                if response.status_code != 503:
                    break
            except requests.exceptions.Timeout as error:
                error_message = str(error).replace(self.api_key, "[REDACTED]")
                print(f"Gemini timeout ({type(error).__name__}): {error_message}")
            except requests.exceptions.RequestException as error:
                error_message = str(error).replace(self.api_key, "[REDACTED]")
                print(f"Gemini request exception ({type(error).__name__}): {error_message}")
                break

            wait = retry_waits[attempt]
            print(f"Gemini main model retry wait: {wait}s (attempt {attempt + 1}/3)")
            time.sleep(wait)

        if terminal_status not in (400, 401, 403):
            try:
                response = requests.post(
                    f"{self.base_url}/{self.fallback_model}:generateContent?key={self.api_key}",
                    json=payload,
                    timeout=30
                )
                if response.ok:
                    result = self._parse_gemini_response(response)
                    if result is not None:
                        print(f"Gemini path: backup model ({self.fallback_model})")
                        return self._cache_result(cache_key, result)
                else:
                    error_body = response.text.replace(self.api_key, "[REDACTED]")
                    print(
                        f"Gemini backup HTTP error: status={response.status_code}, "
                        f"body={error_body}"
                    )
            except requests.exceptions.RequestException as error:
                error_message = str(error).replace(self.api_key, "[REDACTED]")
                print(f"Gemini backup exception ({type(error).__name__}): {error_message}")

        print("Gemini path: fallback")
        return self._fallback_response(fallback_summary)

    def _cache_result(self, cache_key: tuple, result: dict) -> dict:
        if cache_key is not None:
            GEMINI_RESPONSE_CACHE[cache_key] = result
        return result

    @staticmethod
    def _parse_gemini_response(response) -> dict:
        try:
            result = response.json()
        except (ValueError, TypeError):
            return None
        candidates = result.get("candidates", [])
        if not candidates:
            return None
        text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text")
        if not text:
            return None
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    return None
        return None

    @staticmethod
    def _fallback_response(summary: str = None) -> dict:
        return {
            "fallback": True,
            "dosage_adjustment": "Not specified in guideline",
            "monitoring": "Not specified in guideline",
            "summary": summary or "Review the guideline recommendation.",
            "mechanism": "Not specified in guideline",
            "evidence_quote": "Not specified in guideline"
        }
    
    def _default_response(self) -> dict:
        """Return complete default response if API call fails."""
        return {
            "clinical_recommendation": {
                "dosage_adjustment": "Consult healthcare provider for personalized guidance",
                "monitoring": "Standard monitoring recommended",
                "alternative_drugs": [],
                "urgency": "routine"
            },
            "llm_generated_explanation": {
                "summary": "Your genetic profile has been analyzed for this medication. Consult with your healthcare provider for personalized dosing guidance.",
                "mechanism": "Your body's ability to process this medication depends on your genetic makeup. This has been analyzed and will be discussed with your doctor.",
                "interaction_notes": [
                    "Always inform your doctor about genetic test results",
                    "Discuss any medication changes with your pharmacist",
                    "Report any unusual side effects immediately"
                ],
                "evidence_basis": "Based on published clinical guidelines and genetic research"
            }
        }


class OpenAIProvider(LLMProvider):
    """OpenAI LLM provider."""
    
    def __init__(self, api_key: str = None):
        """Initialize OpenAI provider.
        
        Parameters:
        -----------
        api_key : str
            OpenAI API key (if None, will look for OPENAI_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not provided or set in environment")
        
        self.model = "gpt-4"
        self.base_url = "https://api.openai.com/v1"
    
    def generate_clinical_recommendation(self, prompt: str) -> dict:
        """
        Generate clinical recommendation using OpenAI.
        
        Parameters:
        -----------
        prompt : str
            The prompt for the LLM
            
        Returns:
        --------
        dict
            Structured response with clinical_recommendation and llm_generated_explanation
        """
        try:
            import requests
            
            url = f"{self.base_url}/chat/completions"
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "messages": [
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7
            }
            
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            
            result = response.json()
            
            if "choices" in result and len(result["choices"]) > 0:
                choice = result["choices"][0]
                if "message" in choice:
                    text = choice["message"]["content"]
                    
                    # Try to parse as JSON
                    try:
                        parsed_response = json.loads(text)
                        return parsed_response
                    except json.JSONDecodeError:
                        # If not JSON, structure it
                        return {
                            "clinical_recommendation": {
                                "dosage_adjustment": text[:200],
                                "monitoring": "Refer to clinical guidelines"
                            },
                            "llm_generated_explanation": {
                                "summary": text
                            }
                        }
            
            return self._default_response()
        
        except Exception as e:
            print(f"Error calling OpenAI API: {e}")
            return self._default_response()
    
    def _default_response(self) -> dict:
        """Return complete default response if API call fails."""
        return {
            "clinical_recommendation": {
                "dosage_adjustment": "Consult healthcare provider for personalized guidance",
                "monitoring": "Standard monitoring recommended",
                "alternative_drugs": [],
                "urgency": "routine"
            },
            "llm_generated_explanation": {
                "summary": "Your genetic profile has been analyzed for this medication. Consult with your healthcare provider for personalized dosing guidance.",
                "mechanism": "Your body's ability to process this medication depends on your genetic makeup. This has been analyzed and will be discussed with your doctor.",
                "interaction_notes": [
                    "Always inform your doctor about genetic test results",
                    "Discuss any medication changes with your pharmacist",
                    "Report any unusual side effects immediately"
                ],
                "evidence_basis": "Based on published clinical guidelines and genetic research"
            }
        }


def get_llm_provider(provider_name: str = "gemini", api_key: str = None) -> LLMProvider:
    """
    Factory function to get an LLM provider instance.
    
    Parameters:
    -----------
    provider_name : str
        Name of the provider ("gemini" or "openai")
    api_key : str
        API key for the provider
        
    Returns:
    --------
    LLMProvider
        Instance of the specified provider
    """
    provider_name = provider_name.lower()
    
    if provider_name == "gemini":
        return GeminiProvider(api_key)
    elif provider_name == "openai":
        return OpenAIProvider(api_key)
    else:
        raise ValueError(f"Unknown LLM provider: {provider_name}")
