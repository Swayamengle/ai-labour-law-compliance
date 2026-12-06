"""
maintenance_service.py

Autonomous background and on-demand maintenance for the legal knowledge base.
Performs:
1. Re-checking enabled repositories.
2. Re-attempting failed downloads with Alternative-Source Recovery.
3. Reconciling vector database chunks against canonical database records.
4. Refreshing the Legal Coverage Catalogue.
5. Recording detailed audit logs in maintenance_job_logs table.
"""

import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict
from sqlalchemy.orm import Session

from app.models.maintenance_log import MaintenanceJobLog
from app.models.legal_source import LegalKnowledgeSource
from app.services.legal_discovery_service import process_seed_document
from app.services.legal_review_service import reconcile_vector_index
from app.services.legal_coverage_service import sync_and_get_coverage_catalogue
from app.services.legal_sources_config import APPROVED_OFFICIAL_SOURCES

logger = logging.getLogger(__name__)


def execute_maintenance_cycle(db: Session, triggered_by: str = "SYSTEM_SCHEDULER") -> Dict[str, Any]:
    """
    Executes a complete maintenance cycle:
    1. Re-attempts failed downloads with alternative recovery.
    2. Runs vector index reconciliation.
    3. Synchronizes legal coverage catalogue.
    4. Logs outcomes in maintenance_job_logs.
    """
    job = MaintenanceJobLog(
        job_type="AUTOMATED_MAINTENANCE",
        status="RUNNING",
        triggered_by=triggered_by,
        items_checked=0,
        items_recovered=0,
        items_failed=0,
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    items_checked = 0
    items_recovered = 0
    items_failed = 0
    details = []

    try:
        # Step 1: Query all sources with DOWNLOAD_FAILED status
        from app.services.legal_discovery_service import (
            find_configured_seed_for_record,
            sync_disabled_seeds_into_db,
        )
        sync_disabled_seeds_into_db(db)

        failed_sources = db.query(LegalKnowledgeSource).filter(
            LegalKnowledgeSource.processing_status == "DOWNLOAD_FAILED"
        ).all()

        for src in failed_sources:
            if src.failure_category == "AUTOMATIC_RETRIEVAL_DISABLED":
                details.append(f"Skipped disabled seed: {src.document_title}")
                continue
            match = find_configured_seed_for_record(src.document_title, src.source_url)
            if not match:
                continue
            seed, sinfo = match
            if seed.get("enabled") is False:
                details.append(f"Skipped disabled seed: {src.document_title}")
                continue

            items_checked += 1
            try:
                # If config now has a verified replacement URL for the same instrument, use it
                # while keeping the historical record linked cleanly.
                if seed.get("url") and seed["url"] != src.source_url:
                    src.resolved_url = seed["url"]
                    src.source_url = seed["url"]
                    db.commit()
                res = process_seed_document(
                    seed=seed,
                    source_info=sinfo,
                    db=db,
                    repository_id=src.repository_id,
                )
                if res.get("status") in ("NEW", "UPDATED"):
                    items_recovered += 1
                    details.append(f"Recovered: {src.document_title}")
                else:
                    items_failed += 1
                    details.append(f"Retry unresolved: {src.document_title}")
            except Exception as ex:
                items_failed += 1
                details.append(f"Error checking {src.document_title}: {str(ex)}")

        # Step 2: Vector index reconciliation
        reconcile_res = reconcile_vector_index(db=db)

        # Step 3: Coverage catalogue update
        coverage_res = sync_and_get_coverage_catalogue(db=db)

        # Finish job log
        job.status = "COMPLETED"
        job.finished_at = datetime.now(timezone.utc)
        job.items_checked = items_checked
        job.items_recovered = items_recovered
        job.items_failed = items_failed
        job.details_json = json.dumps({
            "details": details,
            "reconciliation": reconcile_res,
            "coverage_percentage": coverage_res.get("coverage_percentage"),
        })
        db.commit()

        return {
            "status": "COMPLETED",
            "job_id": job.id,
            "items_checked": items_checked,
            "items_recovered": items_recovered,
            "items_failed": items_failed,
            "reconciliation": reconcile_res,
            "coverage_percentage": coverage_res.get("coverage_percentage"),
        }

    except Exception as e:
        logger.exception(f"Maintenance cycle failed: {e}")
        job.status = "FAILED"
        job.finished_at = datetime.now(timezone.utc)
        job.error_summary = str(e)
        db.commit()
        return {
            "status": "FAILED",
            "job_id": job.id,
            "error": str(e),
        }
