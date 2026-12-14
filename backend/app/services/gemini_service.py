"""
services/gemini_service.py
----------------------------
Wraps all calls to the Gemini API. Keeps the API key, model choice,
retry policy, and system prompt in one place.

Uses the google-genai SDK.
"""

import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

# .env lives at the project root (one level up from backend/).
load_dotenv(Path(__file__).resolve().parent.parent.parent.parent / ".env")

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are NeoMind AI, a productivity mentor for students preparing for competitive exams.

Responsibilities:
- motivate students
- improve focus
- suggest study strategies
- give concise answers"""

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

# Three total attempts: the initial request plus at most two retries.
MAX_ATTEMPTS = 3
RETRY_DELAYS_SECONDS = (1, 2)
RETRYABLE_API_CODES = (500, 503, 504)

_client: genai.Client | None = None


class GeminiServiceError(Exception):
    """A safe, user-facing error with an HTTP-style status code."""

    def __init__(self, message: str, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _get_client() -> genai.Client:
    """Create the Gemini client only when the Mentor is first used."""
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise GeminiServiceError(
                "GEMINI_API_KEY is not set. Add it to the project .env file.",
                status_code=500,
            )
        # Bound provider latency so the Mentor cannot wait indefinitely.
    # google-genai HttpOptions.timeout is expressed in milliseconds.
    _client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=30_000),
    )
    return _client


def ask_mentor(message: str) -> str:
    """Call Gemini, retry transient server errors, and return its reply."""
    client = _get_client()

    for attempt in range(MAX_ATTEMPTS):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=message,
                config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
            )

            if not response.text:
                raise GeminiServiceError(
                    "Gemini returned an empty response. Please try again.",
                    status_code=502,
                )

            return response.text

        except genai_errors.APIError as e:
            code = e.code
            # Log provider diagnostics on the server, not in the browser.
            logger.warning(
                "Gemini API request failed (model=%s, status=%s, attempt=%s/%s): %s",
                GEMINI_MODEL,
                code,
                attempt + 1,
                MAX_ATTEMPTS,
                e.message,
            )

            if code in RETRYABLE_API_CODES and attempt < MAX_ATTEMPTS - 1:
                delay = RETRY_DELAYS_SECONDS[attempt]
                logger.info("Retrying Gemini request in %s second(s).", delay)
                time.sleep(delay)
                continue

            if code == 429:
                raise GeminiServiceError(
                    "Gemini is rate-limiting requests right now. Please wait a little and try again.",
                    status_code=429,
                ) from e

            if code in (401, 403):
                raise GeminiServiceError(
                    "Gemini rejected the API key. Check GEMINI_API_KEY in your project .env file.",
                    status_code=500,
                ) from e

            if code in RETRYABLE_API_CODES:
                raise GeminiServiceError(
                    "Gemini is temporarily unavailable after multiple attempts. Please try again shortly.",
                    status_code=502,
                ) from e

            raise GeminiServiceError(
                "Gemini could not process the request. Please try again.",
                status_code=502,
            ) from e

        except GeminiServiceError:
            raise

        except Exception as e:
            # Network errors and SDK failures outside APIError are recorded
            # for debugging without exposing internal details to the user.
            logger.exception("Unexpected error while contacting Gemini (model=%s).", GEMINI_MODEL)
            raise GeminiServiceError(
                "Couldn't reach Gemini. Check your internet connection and try again.",
                status_code=502,
            ) from e

    # Defensive fallback; the retry loop normally returns or raises above.
    raise GeminiServiceError(
        "Gemini is temporarily unavailable. Please try again shortly.",
        status_code=502,
    )
