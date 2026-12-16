"""
cleanup_data_layout.py

Repeatable migration & deduplication script for Legal AI backend data layout.
Supports --dry-run (default) to generate a manifest before any modification,
and --apply to execute the migration safely.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import (
    DOCUMENT_CLEANED_DIR,
    EXTRACTED_TMP_DIR,
    LEGAL_CLEANED_DIR,
    LEGAL_REGISTRY_PATH,
    LEGAL_SOURCES_DIR,
)
from app.database.session import SessionLocal
from app.models.document import Document
from app.models.legal_source import LegalKnowledgeSource
from app.services.text_cleaner import clean_text

LEGACY_LEGAL_SOURCES_DIR = BACKEND_ROOT / "indian_labour_law_sources"
LEGACY_LEGAL_EXTRACTED_DIR = BACKEND_ROOT / "extracted" / "labour_laws"
LEGACY_EXTRACTED_DIR = BACKEND_ROOT / "extracted"
LEGACY_CLEANED_DIR = BACKEND_ROOT / "cleaned"
LEGACY_REGISTRY_PATH = BACKEND_ROOT / "labour_law_registry.json"

TEST_STUB_HASH_PREFIXES = ("mock_hash", "idempotent_hash", "gratuity_hash")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def legal_slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", Path(name).stem.lower()).strip("_")[:80] or "legal_doc"


def rel_backend(path: Path) -> str:
    return str(path.resolve().relative_to(BACKEND_ROOT.resolve()))


def build_plan() -> Dict[str, Any]:
    plan: Dict[str, Any] = {
        "legal_sources_move": [],
        "legal_sources_dedupe_delete": [],
        "legal_stub_delete": [],
        "legal_cleaned_create": [],
        "legal_raw_delete": [],
        "registry_migration": {},
        "legal_db_delete": [],
        "legal_db_update": [],
        "document_cleaned_create": [],
        "document_db_update": [],
        "document_legacy_delete": [],
        "legacy_dirs_remove": [],
        "warnings": [],
    }

    # 1. Legal Source PDFs
    canonical_by_hash: Dict[str, Dict[str, Any]] = {}
    if LEGACY_LEGAL_SOURCES_DIR.exists():
        all_pdfs = sorted(LEGACY_LEGAL_SOURCES_DIR.rglob("*.pdf"))
        # Sort root files before automated/ and manual_uploads/ so canonical prefers root names
        all_pdfs.sort(key=lambda p: (len(p.relative_to(LEGACY_LEGAL_SOURCES_DIR).parts), p.name))
        for pdf in all_pdfs:
            size = pdf.stat().st_size
            rel_str = rel_backend(pdf)
            if size < 2000:
                plan["legal_stub_delete"].append({"path": rel_str, "size": size, "reason": "Test-generated stub PDF (<2KB)"})
                continue
            fhash = sha256_file(pdf)
            if fhash not in canonical_by_hash:
                target_name = pdf.name
                # Normalize automated Maharashtra filename if needed
                target_path = LEGAL_SOURCES_DIR / target_name
                canonical_by_hash[fhash] = {
                    "src": pdf,
                    "dst": target_path,
                    "hash": fhash,
                    "size": size,
                }
                plan["legal_sources_move"].append({
                    "from": rel_str,
                    "to": rel_backend(target_path),
                    "hash": fhash[:12],
                    "size": size,
                })
            else:
                plan["legal_sources_dedupe_delete"].append({
                    "path": rel_str,
                    "duplicate_of": rel_backend(canonical_by_hash[fhash]["dst"]),
                    "hash": fhash[:12],
                    "size": size,
                })

    # Also include already-migrated sources if script re-run
    if LEGAL_SOURCES_DIR.exists():
        for pdf in sorted(LEGAL_SOURCES_DIR.glob("*.pdf")):
            fhash = sha256_file(pdf)
            if fhash not in canonical_by_hash:
                canonical_by_hash[fhash] = {"src": pdf, "dst": pdf, "hash": fhash, "size": pdf.stat().st_size}

    # 2. Legacy Registry & Legal Extracted -> Legal Cleaned
    legacy_registry: Dict[str, Any] = {}
    if LEGACY_REGISTRY_PATH.exists():
        legacy_registry = json.loads(LEGACY_REGISTRY_PATH.read_text(encoding="utf-8"))
    elif LEGAL_REGISTRY_PATH.exists():
        legacy_registry = json.loads(LEGAL_REGISTRY_PATH.read_text(encoding="utf-8"))

    new_registry: Dict[str, Any] = {}
    removed_reg_keys: List[str] = []
    for key, entry in legacy_registry.items():
        sh = entry.get("sha256", "")
        if any(sh.startswith(p) for p in TEST_STUB_HASH_PREFIXES):
            removed_reg_keys.append(key)
            continue
        if sh not in canonical_by_hash:
            plan["warnings"].append(f"Registry entry '{key}' hash {sh[:12]} has no matching PDF; keeping metadata.")
        canon = canonical_by_hash.get(sh)
        canon_name = canon["dst"].name if canon else entry.get("filename", key)
        cleaned_dst = LEGAL_CLEANED_DIR / f"{legal_slug(canon_name)}_{sh[:8]}.cleaned.txt"
        new_entry = dict(entry)
        new_entry["filename"] = canon_name
        new_entry["source_origin"] = entry.get("source_origin", "BUNDLED")
        new_entry["source_path"] = rel_backend(canon["dst"]) if canon else entry.get("source_path")
        new_entry["cleaned_text_path"] = rel_backend(cleaned_dst)
        new_registry[canon_name] = new_entry

    plan["registry_migration"] = {
        "from": rel_backend(LEGACY_REGISTRY_PATH) if LEGACY_REGISTRY_PATH.exists() else None,
        "to": rel_backend(LEGAL_REGISTRY_PATH),
        "kept_entries": len(new_registry),
        "removed_test_entries": removed_reg_keys,
    }

    # Map canonical legal hashes to cleaned files from legacy extracted/labour_laws
    cleaned_by_legal_hash: Dict[str, Path] = {}
    if LEGACY_LEGAL_EXTRACTED_DIR.exists():
        txt_files = sorted(LEGACY_LEGAL_EXTRACTED_DIR.glob("*.txt"))
        for fhash, info in canonical_by_hash.items():
            dst_pdf = info["dst"]
            src_pdf = info["src"]
            cleaned_dst = LEGAL_CLEANED_DIR / f"{legal_slug(dst_pdf.name)}_{fhash[:8]}.cleaned.txt"
            cleaned_by_legal_hash[fhash] = cleaned_dst
            # Find matching raw extracted txt
            candidates = [
                LEGACY_LEGAL_EXTRACTED_DIR / f"labourlaw_{src_pdf.stem}.txt",
                LEGACY_LEGAL_EXTRACTED_DIR / f"labourlaw_{dst_pdf.stem}.txt",
            ]
            # Also match underscore variants
            norm_stem = re.sub(r"[^a-z0-9]", "", src_pdf.stem.lower())
            for tf in txt_files:
                if tf.stat().st_size > 100 and norm_stem[:30] in re.sub(r"[^a-z0-9]", "", tf.stem.lower()):
                    candidates.append(tf)
            matched_txt = next((c for c in candidates if c.exists() and c.stat().st_size > 100), None)
            if matched_txt:
                plan["legal_cleaned_create"].append({
                    "from_raw": rel_backend(matched_txt),
                    "to_cleaned": rel_backend(cleaned_dst),
                    "hash": fhash[:12],
                })
            elif not cleaned_dst.exists():
                plan["warnings"].append(f"No raw extracted txt found for legal PDF {dst_pdf.name}; will extract if needed.")

        for tf in txt_files:
            plan["legal_raw_delete"].append({"path": rel_backend(tf), "size": tf.stat().st_size})

    # 3. DB legal_sources audit/plan + User Documents audit/plan
    db = SessionLocal()
    try:
        for src in db.query(LegalKnowledgeSource).order_by(LegalKnowledgeSource.id).all():
            sh = src.content_hash or ""
            if (
                any(sh.startswith(p) for p in TEST_STUB_HASH_PREFIXES)
                or sh.startswith("3878d95fc134")
                or src.document_title in ("test.pdf", "gratuity.pdf")
            ):
                plan["legal_db_delete"].append({"id": src.id, "title": src.document_title, "hash": sh[:12]})
                continue
            if sh in canonical_by_hash:
                canon_pdf = canonical_by_hash[sh]["dst"]
                canon_clean = cleaned_by_legal_hash.get(
                    sh, LEGAL_CLEANED_DIR / f"{legal_slug(canon_pdf.name)}_{sh[:8]}.cleaned.txt"
                )
                plan["legal_db_update"].append({
                    "id": src.id,
                    "title": src.document_title,
                    "new_file_path": rel_backend(canon_pdf),
                    "new_cleaned_path": rel_backend(canon_clean),
                })

        # User documents: migrate/dedupe cleaned files referenced by DB
        seen_doc_cleaned_hashes: Dict[str, Path] = {}
        referenced_legacy_files = set()
        for doc in db.query(Document).order_by(Document.id).all():
            candidates: List[Path] = []
            if doc.filename:
                candidates.append(LEGACY_CLEANED_DIR / f"{doc.filename}.cleaned.txt")
            if doc.text_file_path:
                p = Path(doc.text_file_path)
                if not p.is_absolute():
                    p = BACKEND_ROOT / p
                candidates.append(p)
            source_txt = next((c for c in candidates if c.exists() and c.stat().st_size > 0), None)
            if not source_txt:
                continue
            referenced_legacy_files.add(source_txt.resolve())
            raw_or_clean = source_txt.read_text(encoding="utf-8")
            cleaned_text = clean_text(raw_or_clean)
            if not cleaned_text.strip():
                continue
            chash = sha256_text(cleaned_text)
            if chash not in seen_doc_cleaned_hashes:
                dst = DOCUMENT_CLEANED_DIR / f"doc_{chash[:12]}.cleaned.txt"
                seen_doc_cleaned_hashes[chash] = dst
                plan["document_cleaned_create"].append({
                    "from": rel_backend(source_txt),
                    "to": rel_backend(dst),
                    "hash": chash[:12],
                })
            canonical_dst = seen_doc_cleaned_hashes[chash]
            new_rel = rel_backend(canonical_dst)
            if doc.text_file_path != new_rel:
                plan["document_db_update"].append({
                    "doc_id": doc.id,
                    "old_text_file_path": doc.text_file_path,
                    "new_text_file_path": new_rel,
                })

        for legacy_dir in (LEGACY_EXTRACTED_DIR, LEGACY_CLEANED_DIR):
            if legacy_dir.exists():
                for f in sorted(legacy_dir.iterdir()):
                    if f.is_file():
                        reason = (
                            "Unreferenced/dummy legacy file"
                            if f.resolve() not in referenced_legacy_files
                            else "Replaced by deduplicated canonical cleaned file in data/documents/cleaned"
                        )
                        plan["document_legacy_delete"].append({
                            "path": rel_backend(f),
                            "size": f.stat().st_size,
                            "reason": reason,
                        })
    finally:
        db.close()

    for d in (LEGACY_LEGAL_EXTRACTED_DIR, LEGACY_EXTRACTED_DIR, LEGACY_CLEANED_DIR, LEGACY_LEGAL_SOURCES_DIR):
        if d.exists():
            plan["legacy_dirs_remove"].append(rel_backend(d))

    plan["_new_registry"] = new_registry
    return plan


def apply_plan(plan: Dict[str, Any]) -> None:
    LEGAL_SOURCES_DIR.mkdir(parents=True, exist_ok=True)
    LEGAL_CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    DOCUMENT_CLEANED_DIR.mkdir(parents=True, exist_ok=True)
    EXTRACTED_TMP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Move canonical legal PDFs
    for item in plan["legal_sources_move"]:
        src = BACKEND_ROOT / item["from"]
        dst = BACKEND_ROOT / item["to"]
        if src.exists() and not dst.exists():
            shutil.move(str(src), str(dst))

    # 2. Delete duplicate & stub legal PDFs
    for item in plan["legal_sources_dedupe_delete"] + plan["legal_stub_delete"]:
        p = BACKEND_ROOT / item["path"]
        if p.exists():
            p.unlink()

    # 3. Create cleaned legal text files, verify non-empty
    for item in plan["legal_cleaned_create"]:
        src = BACKEND_ROOT / item["from_raw"]
        dst = BACKEND_ROOT / item["to_cleaned"]
        if src.exists():
            raw_text = src.read_text(encoding="utf-8")
            cleaned = clean_text(raw_text)
            if not cleaned.strip():
                raise RuntimeError(f"Refusing to delete raw legal file; cleaned text empty for {src}")
            dst.write_text(cleaned, encoding="utf-8")
            if not dst.exists() or dst.stat().st_size == 0:
                raise RuntimeError(f"Failed verifying cleaned legal file {dst}")

    # 4. Delete raw extracted legal txt files
    for item in plan["legal_raw_delete"]:
        p = BACKEND_ROOT / item["path"]
        if p.exists():
            p.unlink()

    # 5. Write canonical registry
    new_registry = plan["_new_registry"]
    LEGAL_REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp_reg = LEGAL_REGISTRY_PATH.with_suffix(".json.tmp")
    tmp_reg.write_text(json.dumps(new_registry, indent=2, sort_keys=True), encoding="utf-8")
    tmp_reg.replace(LEGAL_REGISTRY_PATH)
    if LEGACY_REGISTRY_PATH.exists() and LEGAL_REGISTRY_PATH.exists():
        LEGACY_REGISTRY_PATH.unlink()

    # 6. Create deduplicated canonical cleaned user document files FIRST
    for item in plan["document_cleaned_create"]:
        src = BACKEND_ROOT / item["from"]
        dst = BACKEND_ROOT / item["to"]
        if src.exists():
            cleaned = clean_text(src.read_text(encoding="utf-8"))
            if not cleaned.strip():
                raise RuntimeError(f"Cleaned text unexpectedly empty for {src}")
            dst.write_text(cleaned, encoding="utf-8")
            if not dst.exists() or dst.stat().st_size == 0:
                raise RuntimeError(f"Failed verifying cleaned doc file {dst}")

    # 7. Update PostgreSQL records in a single transaction
    db = SessionLocal()
    try:
        for item in plan["legal_db_delete"]:
            row = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == item["id"]).first()
            if row:
                db.delete(row)

        for item in plan["legal_db_update"]:
            row = db.query(LegalKnowledgeSource).filter(LegalKnowledgeSource.id == item["id"]).first()
            if row:
                row.file_path = item["new_file_path"]
                row.extracted_text_path = item["new_cleaned_path"]

        for item in plan["document_db_update"]:
            doc = db.query(Document).filter(Document.id == item["doc_id"]).first()
            if doc:
                doc.text_file_path = item["new_text_file_path"]

        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

    # 8. Delete legacy extracted/ and cleaned/ files ONLY after DB & canonical files succeed
    for item in plan["document_legacy_delete"]:
        p = BACKEND_ROOT / item["path"]
        if p.exists():
            p.unlink()

    # 9. Remove empty legacy subdirectories & dirs
    for d in (LEGACY_LEGAL_EXTRACTED_DIR, LEGACY_EXTRACTED_DIR, LEGACY_CLEANED_DIR, LEGACY_LEGAL_SOURCES_DIR):
        if d.exists():
            for sub in sorted([x for x in d.rglob("*") if x.is_dir()], reverse=True):
                try:
                    sub.rmdir()
                except OSError:
                    pass
            try:
                d.rmdir()
            except OSError:
                pass


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean up and migrate backend data layout.")
    parser.add_argument("--apply", action="store_true", help="Apply migration (default is dry-run).")
    parser.add_argument("--manifest", type=str, default=None, help="Optional JSON path to write manifest.")
    args = parser.parse_args()

    plan = build_plan()
    summary = {k: (len(v) if isinstance(v, list) else v) for k, v in plan.items() if k not in ("_new_registry",)}
    print("MODE:", "APPLY" if args.apply else "DRY-RUN")
    print(json.dumps(summary, indent=2))

    if args.manifest:
        manifest_out = {k: v for k, v in plan.items() if k != "_new_registry"}
        Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
        Path(args.manifest).write_text(json.dumps(manifest_out, indent=2), encoding="utf-8")
        print(f"Manifest written to {args.manifest}")

    if args.apply:
        apply_plan(plan)
        print("Migration applied successfully.")


if __name__ == "__main__":
    main()
