from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func

from app.database.base import Base


class MaintenanceJobLog(Base):
    """
    Audit log for scheduled and manual legal knowledge base maintenance jobs,
    including periodic source rechecking, failed URL retry, and vector index reconciliation.
    """
    __tablename__ = "maintenance_job_logs"

    id = Column(Integer, primary_key=True, index=True)
    job_type = Column(String(64), nullable=False)  # "SCHEDULED_DISCOVERY", "FAILED_URL_RETRY", "INDEX_RECONCILIATION", "MANUAL_MAINTENANCE"
    status = Column(String(64), nullable=False, default="RUNNING")  # "RUNNING", "COMPLETED", "FAILED"
    triggered_by = Column(String(128), nullable=False, default="SYSTEM_SCHEDULER")
    
    started_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    finished_at = Column(DateTime(timezone=True), nullable=True)

    items_checked = Column(Integer, nullable=False, default=0)
    items_recovered = Column(Integer, nullable=False, default=0)
    items_failed = Column(Integer, nullable=False, default=0)

    error_summary = Column(Text, nullable=True)
    details_json = Column(Text, nullable=True)
