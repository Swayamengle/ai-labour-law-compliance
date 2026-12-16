import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
import uuid

from app.main import app
from app.database.base import Base
from app.auth.dependencies import get_db, get_current_user
from app.models.user import User
from app.auth.hashing import hash_password
from app.core.config import DEV_MODE

# In-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles

@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(type_, compiler, **kw):
    return "JSON"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def isolate_data_dirs(tmp_path, monkeypatch):
    """
    Isolate all filesystem data paths per test so pytest never modifies real
    backend/data/legal/registry.json, legal sources, uploads, or test-results/.
    """
    data_dir = tmp_path / "data"
    legal_dir = data_dir / "legal"
    legal_sources = legal_dir / "sources"
    legal_cleaned = legal_dir / "cleaned"
    legal_registry = legal_dir / "registry.json"
    doc_uploads = data_dir / "documents" / "uploads"
    doc_cleaned = data_dir / "documents" / "cleaned"
    extracted_tmp = data_dir / "tmp" / "extracted"
    for d in (legal_sources, legal_cleaned, doc_uploads, doc_cleaned, extracted_tmp):
        d.mkdir(parents=True, exist_ok=True)

    import app.core.config as cfg
    import app.services.pdf_extractor as pdf_extractor
    import app.services.document_service as doc_service
    import app.services.document_cleanup_service as cleanup_service
    import app.services.labour_law_ingest_service as ingest_service
    import app.services.legal_discovery_service as discovery_service
    import app.services.legal_review_service as review_service
    import app.api.admin_kb as admin_kb

    monkeypatch.setattr(cfg, "DATA_DIR", data_dir)
    monkeypatch.setattr(cfg, "LEGAL_DATA_DIR", legal_dir)
    monkeypatch.setattr(cfg, "LEGAL_SOURCES_DIR", legal_sources)
    monkeypatch.setattr(cfg, "LEGAL_CLEANED_DIR", legal_cleaned)
    monkeypatch.setattr(cfg, "LEGAL_REGISTRY_PATH", legal_registry)
    monkeypatch.setattr(cfg, "DOCUMENT_UPLOADS_DIR", doc_uploads)
    monkeypatch.setattr(cfg, "DOCUMENT_CLEANED_DIR", doc_cleaned)
    monkeypatch.setattr(cfg, "EXTRACTED_TMP_DIR", extracted_tmp)

    monkeypatch.setattr(pdf_extractor, "EXTRACTED_DIR", extracted_tmp)
    monkeypatch.setattr(doc_service, "UPLOAD_DIR", doc_uploads)
    monkeypatch.setattr(doc_service, "EXTRACTED_DIR", extracted_tmp)
    monkeypatch.setattr(doc_service, "CLEANED_DIR", doc_cleaned)
    monkeypatch.setattr(doc_service, "DOCUMENT_UPLOADS_DIR", doc_uploads)
    monkeypatch.setattr(doc_service, "DOCUMENT_CLEANED_DIR", doc_cleaned)
    monkeypatch.setattr(doc_service, "EXTRACTED_TMP_DIR", extracted_tmp)

    monkeypatch.setattr(cleanup_service, "DOCUMENT_UPLOADS_DIR", doc_uploads)
    monkeypatch.setattr(cleanup_service, "DOCUMENT_CLEANED_DIR", doc_cleaned)
    monkeypatch.setattr(cleanup_service, "EXTRACTED_TMP_DIR", extracted_tmp)

    monkeypatch.setattr(ingest_service, "LABOUR_LAW_SOURCE_DIR", legal_sources)
    monkeypatch.setattr(ingest_service, "LABOUR_LAW_CLEANED_DIR", legal_cleaned)
    monkeypatch.setattr(ingest_service, "LABOUR_LAW_EXTRACTED_DIR", extracted_tmp)
    monkeypatch.setattr(ingest_service, "LABOUR_LAW_REGISTRY_PATH", legal_registry)

    monkeypatch.setattr(discovery_service, "AUTOMATED_LEGAL_SOURCE_DIR", legal_sources)
    monkeypatch.setattr(discovery_service, "BUNDLED_LEGAL_SOURCE_DIR", legal_sources)
    monkeypatch.setattr(discovery_service, "LEGAL_CLEANED_DIR", legal_cleaned)
    monkeypatch.setattr(discovery_service, "LEGAL_REGISTRY_PATH", legal_registry)
    monkeypatch.setattr(discovery_service, "AUTOMATED_LEGAL_EXTRACTED_DIR", extracted_tmp)

    monkeypatch.setattr(review_service, "LEGAL_CLEANED_DIR", legal_cleaned)

    monkeypatch.setattr(admin_kb, "LEGAL_SOURCES_DIR", legal_sources)
    monkeypatch.setattr(admin_kb, "LEGAL_CLEANED_DIR", legal_cleaned)
    monkeypatch.setattr(admin_kb, "LABOUR_LAW_SOURCE_DIR", legal_sources)
    monkeypatch.setattr(admin_kb, "LABOUR_LAW_REGISTRY_PATH", legal_registry)
    monkeypatch.setattr(admin_kb, "LABOUR_LAW_EXTRACTED_DIR", extracted_tmp)
    monkeypatch.setattr(admin_kb, "AUTOMATED_LEGAL_SOURCE_DIR", legal_sources)
    monkeypatch.setattr(admin_kb, "AUTOMATED_LEGAL_EXTRACTED_DIR", extracted_tmp)


@pytest.fixture(scope="session")
def db_engine():
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db(db_engine):
    connection = db_engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    # We want to test real auth, so we don't override get_current_user generally, 
    # but we might mock DEV_MODE if needed.
    
    with TestClient(app) as test_client:
        yield test_client
        
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_user_a(db):
    user = User(
        full_name="User A",
        username="user_a",
        email="user.a@example.com",
        hashed_password=hash_password("password123")
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture(scope="function")
def test_user_b(db):
    user = User(
        full_name="User B",
        username="user_b",
        email="user.b@example.com",
        hashed_password=hash_password("password123")
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture(scope="function")
def admin_user(db):
    user = User(
        full_name="Admin",
        username="admin_user",
        email="admin@example.com",
        role="admin",
        hashed_password=hash_password("password123")
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
