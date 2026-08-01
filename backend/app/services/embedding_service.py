"""
embedding_service.py

Generates dense vector embeddings for cleaned/chunked contract text using
the BAAI/bge-base-en-v1.5 sentence-transformers model.

The model is loaded lazily via a module-level singleton so that:
    - Importing this module has no side effects / startup cost.
    - The (relatively large) model weights are loaded into memory only
      once, the first time an embedding is actually requested.
    - Subsequent calls reuse the already-loaded model.

This module intentionally does NOT persist embeddings anywhere or talk to
a vector database - it only converts text chunks into vectors and returns
them to the caller.
"""

import logging
from typing import List, Optional

from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

# Model identifier on the HuggingFace Hub.
EMBEDDING_MODEL_NAME = "BAAI/bge-base-en-v1.5"

# Module-level singleton holder for the lazily-loaded model.
_model: Optional[SentenceTransformer] = None


def _get_model() -> SentenceTransformer:
    """
    Lazily initialize and return the singleton SentenceTransformer model.

    The model is only loaded from disk/HuggingFace on the first call.
    Every subsequent call reuses the same in-memory instance.

    Returns:
        The loaded SentenceTransformer model instance.

    Raises:
        RuntimeError: If the model fails to load (e.g. missing weights,
            no internet access on first download, corrupted cache,
            insufficient memory, etc.). The original exception is chained
            for debugging.
    """
    global _model

    if _model is None:
        logger.info("Loading embedding model '%s' (first use)...", EMBEDDING_MODEL_NAME)
        try:
            _model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        except Exception as e:
            logger.exception(
                "Failed to load embedding model '%s'.", EMBEDDING_MODEL_NAME
            )
            raise RuntimeError(
                f"Could not load embedding model '{EMBEDDING_MODEL_NAME}'. "
                "Ensure the model is available (internet access for first "
                "download, or a populated local HuggingFace cache) and that "
                "sentence-transformers is installed correctly."
            ) from e
        logger.info("Embedding model '%s' loaded successfully.", EMBEDDING_MODEL_NAME)

    return _model


def generate_embeddings(chunks: List[str]) -> List[List[float]]:
    """
    Generate dense vector embeddings for a list of text chunks.

    Uses the BAAI/bge-base-en-v1.5 sentence-transformers model, loaded
    lazily on first use via a module-level singleton. Chunk order is
    preserved: the embedding at index i corresponds to chunks[i].

    Args:
        chunks: A list of text chunks (e.g. produced by
            app.services.chunk_service.chunk_document). Each element
            should be a non-empty string.

    Returns:
        A list of embeddings, one per input chunk, in the same order as
        the input. Each embedding is a list of floats. Returns an empty
        list if `chunks` is empty.

    Raises:
        RuntimeError: If the embedding model fails to load.
        ValueError: If `chunks` contains a non-string element.

    Example:
        >>> generate_embeddings(["Clause 1. Definitions", "Clause 2. Term"])
        [[0.0123, -0.0456, ...], [0.0342, 0.0011, ...]]
    """
    if not chunks:
        logger.warning("generate_embeddings called with empty chunk list.")
        return []

    for i, chunk in enumerate(chunks):
        if not isinstance(chunk, str):
            raise ValueError(
                f"chunks[{i}] is not a string (got {type(chunk).__name__}). "
                "All chunks must be strings."
            )

    model = _get_model()

    logger.info("Generating embeddings for %d chunk(s)...", len(chunks))
    try:
        embeddings = model.encode(
            chunks,
            convert_to_numpy=True,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
    except Exception as e:
        logger.exception("Embedding generation failed for %d chunk(s).", len(chunks))
        raise RuntimeError(
            f"Failed to generate embeddings for {len(chunks)} chunk(s) "
            f"using model '{EMBEDDING_MODEL_NAME}'."
        ) from e

    result = embeddings.tolist()

    logger.info(
        "Generated %d embedding(s), dimension=%d.",
        len(result), len(result[0]) if result else 0,
    )

    return result