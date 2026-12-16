import logging
import os
from pathlib import Path
from typing import Union

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Change this to False before production/demo.
DEV_MODE = False

DEV_USER_ID = 3

BACKEND_ROOT = Path(__file__).resolve().parents[2]
REPO_ROOT = BACKEND_ROOT.parent

DATA_DIR = Path(os.getenv("DATA_DIR", str(BACKEND_ROOT / "data")))
LEGAL_DATA_DIR = DATA_DIR / "legal"
LEGAL_SOURCES_DIR = Path(os.getenv("LEGAL_SOURCES_DIR", str(LEGAL_DATA_DIR / "sources")))
LEGAL_CLEANED_DIR = Path(os.getenv("LEGAL_CLEANED_DIR", str(LEGAL_DATA_DIR / "cleaned")))
LEGAL_REGISTRY_PATH = Path(os.getenv("LEGAL_REGISTRY_PATH", str(LEGAL_DATA_DIR / "registry.json")))

DOCUMENTS_DATA_DIR = DATA_DIR / "documents"
DOCUMENT_UPLOADS_DIR = Path(os.getenv("DOCUMENT_UPLOADS_DIR", str(DOCUMENTS_DATA_DIR / "uploads")))
DOCUMENT_CLEANED_DIR = Path(os.getenv("DOCUMENT_CLEANED_DIR", str(DOCUMENTS_DATA_DIR / "cleaned")))

EXTRACTED_TMP_DIR = Path(os.getenv("EXTRACTED_TMP_DIR", str(DATA_DIR / "tmp" / "extracted")))
CHROMA_PERSIST_DIR = Path(os.getenv("CHROMA_PERSIST_DIR", str(BACKEND_ROOT / "chroma_db")))

TEST_RESULTS_DIR = Path(os.getenv("TEST_RESULTS_DIR", str(REPO_ROOT / "test-results")))

KEEP_RAW_EXTRACTED = os.getenv("KEEP_RAW_EXTRACTED", "false").strip().lower() in ("1", "true", "yes")


def resolve_backend_path(path_value: Union[str, Path]) -> Path:
    """
    Resolve a stored relative or absolute backend path cleanly regardless of CWD.
    Checks the literal path first (when existing or absolute), then relative to BACKEND_ROOT.
    """
    candidate = Path(path_value)
    if candidate.is_absolute() or candidate.exists():
        return candidate
    rooted = BACKEND_ROOT / candidate
    if rooted.exists():
        return rooted
    return candidate


def cleanup_raw_extracted_file(raw_path: Union[str, Path, None], stage: str = "pipeline") -> bool:
    """
    Delete a temporary raw extracted text file unless KEEP_RAW_EXTRACTED is enabled.
    Returns True if a file was deleted, False otherwise.
    """
    if not raw_path or KEEP_RAW_EXTRACTED:
        return False
    target = resolve_backend_path(raw_path)
    if target.exists() and target.is_file():
        try:
            target.unlink()
            logger.info("Auto-deleted raw extracted temp file after %s: %s", stage, target)
            return True
        except OSError as exc:
            logger.warning("Failed to auto-delete raw extracted temp file %s: %s", target, exc)
    return False
