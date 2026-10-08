"""
gemini_service.py

Thin wrapper around Google's Gemini API (google-genai) for generating
natural-language answers from a prompt (e.g. a RAG prompt assembled from
retrieved contract chunks + a user question).

The API key is read once from the GEMINI_API_KEY environment variable and
the client is configured lazily via a module-level singleton, mirroring
the pattern used in embedding_service.py and vector_store_service.py.

This module does NOT:
    - call ChromaDB or any retrieval logic
    - generate embeddings
    - define any API routes
It only knows how to send a prompt to Gemini and return the text response.
"""

import logging
import os
from typing import Optional, Type, TypeVar
from pydantic import BaseModel

from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

GEMINI_MODEL_NAME = "gemini-3.5-flash-lite"
GEMINI_FALLBACK_MODEL_NAME = "gemini-3.1-flash-lite"
GEMINI_TEMPERATURE = 0.2

# Module-level singleton holder, lazily initialized.
_client: Optional[genai.Client] = None


def _get_client() -> genai.Client:
    """
    Lazily initialize and return the singleton genai.Client, configured
    with the API key from the GEMINI_API_KEY environment variable. Runs
    at most once per process, guarded by the module-level `_client` flag.

    Returns:
        The initialized genai.Client instance.

    Raises:
        RuntimeError: If GEMINI_API_KEY is not set, or if client
            initialization fails for any other reason.
    """
    global _client

    if _client is None:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY environment variable is not set. "
                "Set it before calling generate_answer()."
            )

        logger.info("Initializing Gemini client (first use)...")
        try:
            _client = genai.Client(api_key=api_key)
        except Exception as e:
            logger.exception("Failed to initialize the Gemini client.")
            raise RuntimeError("Failed to initialize the Gemini client.") from e
        logger.info("Gemini client initialized successfully.")

    return _client


def generate_answer(prompt: str) -> str:
    """
    Generate a natural-language answer from Gemini for the given prompt.

    Lazily initializes the Gemini client on first use (reused as a
    singleton on subsequent calls), sends the prompt to the
    'gemini-3.5-flash' model at temperature=0.2, and returns the response
    text.

    Args:
        prompt: The full prompt to send to Gemini (e.g. a RAG prompt
            already assembled from retrieved contract chunks plus the
            user's question). Must be a non-empty string.

    Returns:
        The generated answer text (response.text).

    Raises:
        ValueError: If `prompt` is empty or not a string.
        RuntimeError: If client initialization or the generation call
            itself fails, or if Gemini returns a response with no usable
            text (e.g. blocked by safety filters).

    Example:
        >>> generate_answer("Summarize the termination clause: ...")
        'The termination clause allows either party to end the agreement...'
    """
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string.")
    prompt = prompt.strip()

    client = _get_client()

    logger.info("Sending prompt to Gemini (length=%d chars)...", len(prompt))
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=GEMINI_TEMPERATURE,
                max_output_tokens=1024,
            ),
        )
    except Exception as e:
        logger.exception("Gemini generation request failed.")
        raise RuntimeError("Failed to generate a response from Gemini.") from e

    try:
        answer_text = response.text
    except Exception as e:
        logger.exception(
            "Gemini response contained no usable text (possibly blocked)."
        )
        raise RuntimeError(
            "Gemini returned a response with no usable text. "
            "It may have been blocked by safety filters."
        ) from e

    if not answer_text:
        logger.error("Gemini returned an empty answer text.")
        raise RuntimeError("Gemini returned an empty response.")

    logger.info("Received Gemini response (length=%d chars).", len(answer_text))

    return answer_text

T = TypeVar("T", bound=BaseModel)

def generate_json(prompt: str, schema: Type[T], use_fallback: bool = False) -> T:
    """
    Generate structured JSON output from Gemini matching the provided Pydantic schema.
    Uses response_mime_type="application/json" and the response_schema config.
    """
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("prompt must be a non-empty string.")
    prompt = prompt.strip()

    client = _get_client()

    model_to_use = GEMINI_FALLBACK_MODEL_NAME if use_fallback else GEMINI_MODEL_NAME
    logger.info("Sending JSON prompt to Gemini (model=%s, length=%d chars)...", model_to_use, len(prompt))
    try:
        response = client.models.generate_content(
            model=model_to_use,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.0,  # Lower temperature for strict JSON determinism
                max_output_tokens=4096,
                response_mime_type="application/json",
                response_schema=schema,
            ),
        )
    except Exception as e:
        logger.exception("Gemini JSON generation request failed.")
        raise RuntimeError(f"Failed to generate a JSON response from Gemini: {e}") from e

    try:
        answer_text = response.text
    except Exception as e:
        logger.exception("Gemini response contained no usable text (possibly blocked).")
        raise RuntimeError("Gemini returned a response with no usable text.") from e

    if not answer_text:
        logger.error("Gemini returned an empty JSON text.")
        raise RuntimeError("Gemini returned an empty response.")

    logger.info("Received Gemini JSON response (length=%d chars).", len(answer_text))

    try:
        return schema.model_validate_json(answer_text)
    except Exception as e:
        logger.exception("Failed to parse Gemini JSON output into Pydantic schema: %s", answer_text)
        raise RuntimeError("Gemini returned malformed or non-compliant JSON.") from e