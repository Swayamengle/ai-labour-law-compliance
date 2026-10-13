"""
legal_repository_service.py

Service layer for administering official Indian legal repositories.
Supports adding, editing, enabling, disabling, archiving, and verifying official sources.
All operations are database-backed and preserve document provenance.
"""

import logging
import re
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.legal_repository import LegalRepository
from app.models.legal_source import LegalKnowledgeSource
from app.schemas.legal_repository import LegalRepositoryCreate, LegalRepositoryUpdate

logger = logging.getLogger(__name__)

USER_AGENT = "LexJuris-LegalComplianceBot/1.0 (+https://lexjuris.gov.in/bot; source validation)"


def generate_repo_key(name: str, jurisdiction: str, db: Session) -> str:
    """Generate a clean, unique repo_key slug."""
    base_slug = re.sub(r'[^a-z0-9]+', '_', f"{jurisdiction}_{name}".lower()).strip('_')[:60]
    candidate = base_slug
    counter = 1
    while db.query(LegalRepository).filter(LegalRepository.repo_key == candidate).first():
        candidate = f"{base_slug}_{counter}"
        counter += 1
    return candidate


def verify_repository_url_reachability(url: str, timeout: int = 8) -> bool:
    """Safely check if the official repository URL is reachable via HTTP/HTTPS HEAD or GET."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ('http', 'https'):
        return False

    req = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/pdf,*/*"}
    )
    req.get_method = lambda: 'HEAD'
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            return response.status in (200, 301, 302, 303, 307, 308)
    except Exception:
        # Fallback to lightweight GET request
        try:
            req_get = urllib.request.Request(
                url,
                headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/pdf,*/*"}
            )
            with urllib.request.urlopen(req_get, timeout=timeout) as response:
                return response.status in (200, 301, 302, 303, 307, 308)
        except Exception as e:
            logger.info(f"Reachability check failed for '{url}': {e}")
            return False


def list_repositories(db: Session, include_archived: bool = False) -> List[Dict[str, Any]]:
    """List all official legal repositories with associated document counts."""
    query = db.query(
        LegalRepository,
        func.count(LegalKnowledgeSource.id).label("doc_count")
    ).outerjoin(
        LegalKnowledgeSource,
        (LegalKnowledgeSource.repository_id == LegalRepository.id) |
        (LegalKnowledgeSource.source_name == LegalRepository.name)
    )

    if not include_archived:
        query = query.filter(LegalRepository.is_archived == False)

    results = query.group_by(LegalRepository.id).order_by(LegalRepository.id).all()

    items = []
    for repo, count in results:
        items.append({
            "id": repo.id,
            "repo_key": repo.repo_key,
            "name": repo.name,
            "base_url": repo.base_url,
            "organization": repo.organization,
            "jurisdiction": repo.jurisdiction,
            "jurisdiction_region": repo.jurisdiction_region,
            "source_category": repo.source_category,
            "description": repo.description,
            "is_enabled": repo.is_enabled,
            "verification_status": repo.verification_status,
            "last_verified_at": repo.last_verified_at,
            "is_archived": repo.is_archived,
            "document_count": count,
            "created_at": repo.created_at,
            "updated_at": repo.updated_at,
        })
    return items


def create_repository(db: Session, data: LegalRepositoryCreate) -> LegalRepository:
    """Create a new database-backed official repository."""
    # Check for duplicate by base_url or name among non-archived repos
    normalized_url = data.base_url.rstrip('/').lower()
    existing = db.query(LegalRepository).filter(
        LegalRepository.is_archived == False,
        (func.lower(LegalRepository.base_url) == normalized_url) |
        (func.lower(LegalRepository.name) == data.name.strip().lower())
    ).first()

    if existing:
        raise ValueError(f"An official repository with this name or URL already exists (ID: {existing.id}).")

    repo_key = generate_repo_key(data.name, data.jurisdiction, db)
    
    # Check URL reachability
    is_reachable = verify_repository_url_reachability(data.base_url)
    verification_status = "VERIFIED" if is_reachable else "UNVERIFIED"
    verified_at = datetime.now(timezone.utc) if is_reachable else None

    repo = LegalRepository(
        repo_key=repo_key,
        name=data.name.strip(),
        base_url=data.base_url.strip(),
        organization=data.organization.strip(),
        jurisdiction=data.jurisdiction.strip(),
        jurisdiction_region=data.jurisdiction_region.strip() if data.jurisdiction_region else None,
        source_category=data.source_category.strip(),
        description=data.description.strip() if data.description else None,
        is_enabled=data.is_enabled,
        verification_status=verification_status,
        last_verified_at=verified_at,
        is_archived=False,
    )
    db.add(repo)
    db.commit()
    db.refresh(repo)
    logger.info(f"Created official repository '{repo.name}' (id={repo.id}, key={repo.repo_key})")
    return repo


def update_repository(db: Session, repo_id: int, data: LegalRepositoryUpdate) -> LegalRepository:
    """Update an existing official repository while preserving document provenance."""
    repo = db.query(LegalRepository).filter(LegalRepository.id == repo_id).first()
    if not repo:
        raise ValueError(f"Official repository with ID {repo_id} not found.")

    if data.name is not None and data.name.strip():
        # Check duplicate name
        existing = db.query(LegalRepository).filter(
            LegalRepository.id != repo_id,
            LegalRepository.is_archived == False,
            func.lower(LegalRepository.name) == data.name.strip().lower()
        ).first()
        if existing:
            raise ValueError(f"Another repository with name '{data.name.strip()}' already exists.")
        repo.name = data.name.strip()

    if data.base_url is not None and data.base_url.strip():
        new_url = data.base_url.strip()
        if new_url != repo.base_url:
            is_reachable = verify_repository_url_reachability(new_url)
            repo.verification_status = "VERIFIED" if is_reachable else "UNVERIFIED"
            repo.last_verified_at = datetime.now(timezone.utc) if is_reachable else None
            repo.base_url = new_url

    if data.organization is not None:
        repo.organization = data.organization.strip()
    if data.jurisdiction is not None:
        repo.jurisdiction = data.jurisdiction.strip()
    if data.jurisdiction_region is not None:
        repo.jurisdiction_region = data.jurisdiction_region.strip()
    if data.source_category is not None:
        repo.source_category = data.source_category.strip()
    if data.description is not None:
        repo.description = data.description.strip()
    if data.is_enabled is not None:
        repo.is_enabled = data.is_enabled

    db.commit()
    db.refresh(repo)
    return repo


def set_repository_enabled_status(db: Session, repo_id: int, is_enabled: bool) -> LegalRepository:
    """Enable or disable a repository for automated discovery."""
    repo = db.query(LegalRepository).filter(LegalRepository.id == repo_id).first()
    if not repo:
        raise ValueError(f"Official repository with ID {repo_id} not found.")

    repo.is_enabled = is_enabled
    db.commit()
    db.refresh(repo)
    logger.info(f"Repository {repo.id} ({repo.name}) enabled status set to {is_enabled}")
    return repo


def archive_repository(db: Session, repo_id: int) -> LegalRepository:
    """
    Soft-delete / archive an official repository.
    Disables future discovery while strictly preserving all historical documents,
    review records, version tracking, and ChromaDB vector chunks.
    """
    repo = db.query(LegalRepository).filter(LegalRepository.id == repo_id).first()
    if not repo:
        raise ValueError(f"Official repository with ID {repo_id} not found.")

    repo.is_archived = True
    repo.is_enabled = False
    db.commit()
    db.refresh(repo)
    logger.info(f"Repository {repo.id} ({repo.name}) archived successfully.")
    return repo


def verify_repository(db: Session, repo_id: int) -> Dict[str, Any]:
    """Test URL reachability and update verification status."""
    repo = db.query(LegalRepository).filter(LegalRepository.id == repo_id).first()
    if not repo:
        raise ValueError(f"Official repository with ID {repo_id} not found.")

    is_reachable = verify_repository_url_reachability(repo.base_url)
    repo.verification_status = "VERIFIED" if is_reachable else "UNVERIFIED"
    if is_reachable:
        repo.last_verified_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(repo)

    return {
        "verified": is_reachable,
        "message": "Repository website reachable and verified." if is_reachable else "Repository website could not be reached.",
        "repository_id": repo.id,
        "name": repo.name,
        "base_url": repo.base_url,
        "is_reachable": is_reachable,
        "verification_status": repo.verification_status,
        "last_verified_at": repo.last_verified_at,
        "repository": repo,
    }


def get_enabled_repositories(db: Session) -> List[LegalRepository]:
    """Retrieve all non-archived repositories enabled for automated discovery."""
    return (
        db.query(LegalRepository)
        .filter(
            LegalRepository.is_enabled == True,
            LegalRepository.is_archived == False,
        )
        .order_by(LegalRepository.id)
        .all()
    )


def seed_initial_repositories(db: Session) -> List[LegalRepository]:
    """
    Seed initial 6 official repositories idempotently if not already present.
    """
    from app.services.legal_sources_config import APPROVED_OFFICIAL_SOURCES

    seeded = []
    for cfg in APPROVED_OFFICIAL_SOURCES:
        key = cfg["id"]
        existing = db.query(LegalRepository).filter(
            (LegalRepository.repo_key == key) |
            (func.lower(LegalRepository.name) == cfg["name"].lower()) |
            (func.lower(LegalRepository.base_url) == cfg["base_url"].rstrip('/').lower())
        ).first()

        if not existing:
            repo = LegalRepository(
                repo_key=key,
                name=cfg["name"],
                base_url=cfg["base_url"],
                organization=cfg["authority"],
                jurisdiction=cfg["jurisdiction"],
                source_category=cfg.get("document_category", "statutory_repo"),
                description=cfg.get("description", ""),
                is_enabled=True,
                verification_status="OFFICIAL_DOMAIN",
                is_archived=False,
            )
            db.add(repo)
            seeded.append(repo)

    if seeded:
        db.commit()
        for r in seeded:
            db.refresh(r)
        logger.info(f"Seeded {len(seeded)} initial official repositories.")

    return db.query(LegalRepository).filter(LegalRepository.is_archived == False).all()


class LegalRepositoryService:
    """Class wrapper providing static access to repository administration methods."""

    @staticmethod
    def list_repositories(db: Session, include_archived: bool = False):
        return list_repositories(db=db, include_archived=include_archived)

    @staticmethod
    def get_repository(db: Session, repo_id: int):
        return db.query(LegalRepository).filter(LegalRepository.id == repo_id).first()

    @staticmethod
    def create_repository(db: Session, repo_in: LegalRepositoryCreate):
        return create_repository(db=db, data=repo_in)

    @staticmethod
    def update_repository(db: Session, repo_id: int, repo_in: LegalRepositoryUpdate):
        return update_repository(db=db, repo_id=repo_id, data=repo_in)

    @staticmethod
    def toggle_repository_status(db: Session, repo_id: int, is_enabled: bool):
        return set_repository_enabled_status(db=db, repo_id=repo_id, is_enabled=is_enabled)

    @staticmethod
    def archive_repository(db: Session, repo_id: int):
        return archive_repository(db=db, repo_id=repo_id)

    @staticmethod
    def verify_repository_url(db: Session, repo_id: int):
        return verify_repository(db=db, repo_id=repo_id)

    @staticmethod
    def get_enabled_repositories(db: Session):
        return get_enabled_repositories(db=db)

    @staticmethod
    def seed_initial_repositories(db: Session):
        return seed_initial_repositories(db=db)

