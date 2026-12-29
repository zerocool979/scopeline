"""Tahap 12 (Fase 8): platform — observability, multi-tenancy, feature flags,
backup/DR, i18n & a11y metadata.

- GET /api/platform/health — liveness (tanpa auth).
- GET /api/platform/ready — readiness: cek DB + evidence dir (tanpa auth).
- GET /api/platform/metrics — metrik aplikasi nyata dari database (Prometheus-style text).
- GET /api/platform — status platform nyata (tenant, flags, backup terakhir, DB backend).
- CRUD /api/platform/feature-flags — peluncuran bertahap (admin).
- CRUD /api/platform/tenants — organisasi penyewa + penugasan engagement (admin/lead).
- POST /api/platform/backups — snapshot SQLite (checksum); GET daftar; POST restore-drill.
"""
import hashlib
import shutil
import sqlite3
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from .. import audit
from ..config import settings
from ..database import get_db
from ..deps import current_user, require_roles
from ..models import (
    BackupRecord,
    Engagement,
    Evidence,
    FeatureFlag,
    Finding,
    Tenant,
    User,
    utcnow,
)
from ..schemas import FeatureFlagIn, TenantIn

router = APIRouter(prefix="/api/platform", tags=["platform"])

DEFAULT_FLAGS = {
    "live_collab": "Editing kolaboratif laporan",
    "scanner_import": "Impor hasil scanner otomatis",
    "webhook_outbound": "Webhook outbound",
    "client_portal": "Portal klien",
}


def _db_backend() -> str:
    return "postgresql" if settings.database_url.startswith("postgresql") else "sqlite"


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/ready")
def ready(db: Session = Depends(get_db)):
    checks = {}
    try:
        db.execute(text("SELECT 1"))
        checks["database"] = "ok"
    except Exception:  # noqa: BLE001
        checks["database"] = "unavailable"
    checks["evidence_dir"] = "ok" if settings.evidence_dir.is_dir() else "missing"
    ok = all(v == "ok" for v in checks.values())
    return {"status": "ready" if ok else "degraded", "checks": checks}


@router.get("/metrics")
def metrics(db: Session = Depends(get_db), user: User = Depends(current_user)):
    """Metrik aplikasi nyata dalam format Prometheus text."""
    engagements = db.query(func.count(Engagement.id)).scalar() or 0
    findings = db.query(func.count(Finding.id)).scalar() or 0
    open_findings = db.query(func.count(Finding.id)).filter(
        Finding.status.in_(("open", "fixed"))).scalar() or 0
    evidence = db.query(func.count(Evidence.id)).scalar() or 0
    evidence_bytes = db.query(func.coalesce(func.sum(Evidence.size), 0)).scalar() or 0
    lines = [
        "# HELP scopeline_engagements_total Jumlah engagement",
        "# TYPE scopeline_engagements_total gauge",
        f"scopeline_engagements_total {engagements}",
        "# HELP scopeline_findings_total Jumlah temuan",
        "# TYPE scopeline_findings_total gauge",
        f"scopeline_findings_total {findings}",
        "# HELP scopeline_findings_open Temuan terbuka",
        "# TYPE scopeline_findings_open gauge",
        f"scopeline_findings_open {open_findings}",
        "# HELP scopeline_evidence_total Jumlah bukti",
        "# TYPE scopeline_evidence_total gauge",
        f"scopeline_evidence_total {evidence}",
        "# HELP scopeline_evidence_bytes Total ukuran bukti (byte)",
        "# TYPE scopeline_evidence_bytes gauge",
        f"scopeline_evidence_bytes {evidence_bytes}",
    ]
    return Response("\n".join(lines) + "\n", media_type="text/plain; version=0.0.4")


@router.get("")
def platform_status(db: Session = Depends(get_db), user: User = Depends(current_user)):
    tenants = db.query(func.count(Tenant.id)).scalar() or 0
    last_backup = (db.query(BackupRecord).order_by(BackupRecord.id.desc()).first())
    flags = dict(DEFAULT_FLAGS)
    for f in db.query(FeatureFlag).all():
        flags[f.key] = f.enabled
    return {
        "db_backend": _db_backend(),
        "evidence_in_db": settings.evidence_in_db,
        "multi_tenancy": {"tenants": tenants,
                          "mode": "shared-schema-tenant-id"},
        "feature_flags": flags,
        "backup": {
            "last_backup": last_backup.created_at.isoformat() if last_backup else None,
            "records": db.query(func.count(BackupRecord.id)).scalar() or 0,
            "note": "PITR/DR penuh menunggu infrastruktur (PostgreSQL + object storage)",
        },
        "observability": {
            "metrics_endpoint": "/api/platform/metrics",
            "health": "/api/platform/health",
            "ready": "/api/platform/ready",
            "audit_chain": "/api/security/audit-chain/verify",
        },
        "i18n": {"default_locale": "id", "supported": ["id", "en"]},
        "a11y": {"target": "WCAG 2.2 AA",
                 "notes": "Navigasi keyboard, kontras tema, label ARIA pada form"},
    }


# ---------- Feature flags ----------

@router.get("/feature-flags")
def list_flags(db: Session = Depends(get_db), user: User = Depends(current_user)):
    rows = db.query(FeatureFlag).order_by(FeatureFlag.key).all()
    return [{"key": f.key, "enabled": f.enabled, "description": f.description,
             "updated_at": f.updated_at.isoformat()} for f in rows]


@router.put("/feature-flags/{key}")
def set_flag(key: str, data: FeatureFlagIn, db: Session = Depends(get_db),
             user: User = Depends(require_roles("admin", "lead"))):
    f = db.query(FeatureFlag).filter(FeatureFlag.key == key).first()
    if not f:
        f = FeatureFlag(key=key[:64], description=data.description[:500])
        db.add(f)
    f.enabled = data.enabled
    if data.description:
        f.description = data.description[:500]
    f.updated_by_id = user.id
    audit.log(db, user, "feature_flag_updated", "feature_flag", None,
              f"{key}={data.enabled}")
    db.commit()
    return {"key": f.key, "enabled": f.enabled, "description": f.description}


def is_flag_enabled(db: Session, key: str) -> bool:
    f = db.query(FeatureFlag).filter(FeatureFlag.key == key).first()
    return bool(f and f.enabled)


# ---------- Tenants ----------

@router.get("/tenants")
def list_tenants(db: Session = Depends(get_db), user: User = Depends(require_roles("admin", "lead"))):
    rows = db.query(Tenant).order_by(Tenant.id).all()
    out = []
    for t in rows:
        engs = db.query(Engagement).filter(Engagement.tenant_id == t.id).count()
        out.append({"id": t.id, "name": t.name, "slug": t.slug, "is_active": t.is_active,
                    "engagements": engs})
    return out


@router.post("/tenants", status_code=201)
def create_tenant(data: TenantIn, db: Session = Depends(get_db),
                  user: User = Depends(require_roles("admin"))):
    slug = data.slug.strip().lower()
    if not slug.replace("-", "").replace("_", "").isalnum():
        raise HTTPException(422, "Slug hanya huruf/angka/-/_")
    if db.query(Tenant).filter(Tenant.slug == slug).first():
        raise HTTPException(409, "Slug tenant sudah dipakai")
    t = Tenant(name=data.name.strip()[:200], slug=slug)
    db.add(t)
    db.flush()
    audit.log(db, user, "tenant_created", "tenant", t.id, t.slug)
    db.commit()
    return {"id": t.id, "name": t.name, "slug": t.slug, "is_active": t.is_active}


@router.put("/engagements/{eid}/tenant")
def assign_tenant(eid: int, data: TenantIn, db: Session = Depends(get_db),
                  user: User = Depends(require_roles("lead", "admin"))):
    e = db.get(Engagement, eid)
    if not e:
        raise HTTPException(404, "Engagement tidak ditemukan")
    slug = (data.slug or "").strip().lower()
    if slug in ("", "none"):
        e.tenant_id = None
        audit.log(db, user, "engagement_tenant_cleared", "engagement", e.id, "")
        db.commit()
        return {"engagement_id": e.id, "tenant_id": None}
    t = db.query(Tenant).filter(Tenant.slug == slug).first()
    if not t:
        raise HTTPException(404, "Tenant tidak ditemukan")
    e.tenant_id = t.id
    audit.log(db, user, "engagement_tenant_assigned", "engagement", e.id, f"tenant:{t.slug}")
    db.commit()
    return {"engagement_id": e.id, "tenant_id": t.id, "tenant_slug": t.slug}


# ---------- Backup & DR ----------

@router.post("/backups", status_code=201)
def create_backup(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    """Snapshot database (SQLite file copy) dengan checksum; PostgreSQL → pg_dump eksternal."""
    backup_dir = settings.data_dir / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = utcnow().strftime("%Y%m%d-%H%M%S")
    dest = backup_dir / f"scopeline-{stamp}.db"
    if settings.database_url.startswith("sqlite"):
        raw_path = settings.database_url.split("sqlite:///")[-1]
        src = Path(raw_path)
        if not src.is_file():
            raise HTTPException(503, "Berkas database SQLite tidak ditemukan")
        con = sqlite3.connect(str(src))
        con.execute("VACUUM INTO ?", (str(dest),))
        con.close()
    else:
        raise HTTPException(503, "Backup otomatis PostgreSQL menunggu infrastruktur (pg_dump); gunakan PITR")
    size = dest.stat().st_size
    checksum = hashlib.sha256(dest.read_bytes()).hexdigest()
    rec = BackupRecord(kind="snapshot", path=str(dest), checksum_sha256=checksum,
                       size_bytes=size, created_by_id=user.id)
    db.add(rec)
    audit.log(db, user, "backup_created", "backup_record", rec.id, f"{dest.name} {checksum[:12]}")
    db.commit()
    return {"id": rec.id, "path": str(dest), "size_bytes": size,
            "checksum_sha256": checksum, "created_at": rec.created_at.isoformat()}


@router.get("/backups")
def list_backups(db: Session = Depends(get_db), user: User = Depends(require_roles("admin"))):
    rows = db.query(BackupRecord).order_by(BackupRecord.id.desc()).limit(50).all()
    return [{"id": b.id, "kind": b.kind, "path": b.path, "size_bytes": b.size_bytes,
             "checksum_sha256": b.checksum_sha256,
             "created_at": b.created_at.isoformat()} for b in rows]


@router.post("/backups/{bid}/verify")
def verify_backup(bid: int, db: Session = Depends(get_db),
                  user: User = Depends(require_roles("admin"))):
    """Restore drill ringan: cek berkas ada + checksum cocok + SQLite terbaca."""
    rec = db.get(BackupRecord, bid)
    if not rec:
        raise HTTPException(404, "Backup tidak ditemukan")
    path = Path(rec.path)
    if not path.is_file():
        return {"id": bid, "status": "missing", "note": "berkas snapshot hilang"}
    checksum = hashlib.sha256(path.read_bytes()).hexdigest()
    if checksum != rec.checksum_sha256:
        return {"id": bid, "status": "checksum_mismatch", "note": "integritas berkas berubah"}
    try:
        con = sqlite3.connect(str(path))
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
        con.close()
    except sqlite3.DatabaseError as exc:
        return {"id": bid, "status": "corrupt", "note": str(exc)}
    return {"id": bid, "status": "restorable", "tables": len(tables),
            "note": "restore drill: berkas valid dan dapat dibuka"}
