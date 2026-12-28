"""Registri aset scope per engagement dan validasi target finding."""
from ipaddress import ip_address, ip_network
from urllib.parse import urlparse
import re

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import audit
from ..database import get_db
from ..deps import STAFF, current_user, load_engagement, require_roles
from ..models import FindingTargetAsset, ScopeAsset, User
from ..schemas import ScopeAssetIn, ScopeAssetOut, ScopeAssetUpdate

router = APIRouter(prefix="/api/engagements/{eid}/scope-assets", tags=["scope_assets"])
DOMAIN_RE = re.compile(r"^(?=.{1,253}$)(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[A-Za-z]{2,63}$")


def normalize_scope_value(asset_type: str, value: str) -> str:
    raw = (value or "").strip()
    if not raw:
        raise HTTPException(422, "Nilai aset wajib diisi")
    if asset_type == "domain":
        domain = raw.lower().rstrip(".")
        check = domain[2:] if domain.startswith("*.") else domain
        if not DOMAIN_RE.match(check):
            raise HTTPException(422, "Domain tidak valid")
        return domain
    if asset_type == "url":
        parsed = urlparse(raw)
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise HTTPException(422, "URL harus memakai http/https dan memiliki host")
        return raw
    if asset_type == "ip":
        try:
            return str(ip_address(raw))
        except ValueError as exc:
            raise HTTPException(422, "Alamat IP tidak valid") from exc
    if asset_type == "cidr":
        try:
            return str(ip_network(raw, strict=False))
        except ValueError as exc:
            raise HTTPException(422, "CIDR tidak valid") from exc
    raise HTTPException(422, "Jenis aset scope tidak valid")


def _ensure_not_completed(e) -> None:
    if e.status == "completed":
        raise HTTPException(409, "Aset scope tidak dapat diubah pada engagement yang sudah selesai")


def reset_roe_approval(db: Session, e, user: User, detail: str) -> bool:
    """Batalkan approval RoE bila daftar aset scope berubah."""
    had_approval = bool(
        e.roe_approved
        or e.roe_approved_by_id
        or e.roe_project_manager_approved_by_id
        or e.roe_head_approved_by_id
        or e.roe_project_manager_approved_at
        or e.roe_head_approved_at
    )
    if not had_approval:
        return False
    e.roe_approved = False
    e.roe_approved_by_id = None
    e.roe_approved_at = None
    e.roe_project_manager_approved_by_id = None
    e.roe_project_manager_approved_at = None
    e.roe_head_approved_by_id = None
    e.roe_head_approved_at = None
    if e.status == "active":
        e.status = "draft"
    audit.log(db, user, "roe_approval_reset", "engagement", e.id, detail)
    return True


def _duplicate(db: Session, eid: int, asset_type: str, value: str, exclude_id: int | None = None):
    q = db.query(ScopeAsset).filter(
        ScopeAsset.engagement_id == eid,
        ScopeAsset.asset_type == asset_type,
        ScopeAsset.value == value,
    )
    if exclude_id is not None:
        q = q.filter(ScopeAsset.id != exclude_id)
    return q.first()


@router.get("", response_model=list[ScopeAssetOut])
def list_scope_assets(
    eid: int,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
    in_scope: bool | None = Query(None),
    asset_type: str | None = Query(None),
):
    load_engagement(db, user, eid)
    q = db.query(ScopeAsset).filter(ScopeAsset.engagement_id == eid)
    if in_scope is not None:
        q = q.filter(ScopeAsset.in_scope == in_scope)
    if asset_type:
        q = q.filter(ScopeAsset.asset_type == asset_type)
    return [ScopeAssetOut.model_validate(a) for a in q.order_by(ScopeAsset.id.asc()).all()]


@router.post("", response_model=ScopeAssetOut, status_code=201)
def create_scope_asset(
    eid: int,
    data: ScopeAssetIn,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    _ensure_not_completed(e)
    value = normalize_scope_value(data.asset_type, data.value)
    if _duplicate(db, eid, data.asset_type, value):
        raise HTTPException(409, "Aset scope sudah terdaftar")
    asset = ScopeAsset(
        engagement_id=eid,
        asset_type=data.asset_type,
        value=value,
        in_scope=data.in_scope,
        notes=data.notes,
        created_by_id=user.id,
    )
    db.add(asset)
    db.flush()
    reset_roe_approval(db, e, user, f"scope asset created:{asset.id}")
    audit.log(db, user, "scope_asset_created", "scope_asset", asset.id, f"{asset.asset_type}:{asset.value}")
    db.commit()
    return ScopeAssetOut.model_validate(asset)


@router.get("/{aid}", response_model=ScopeAssetOut)
def get_scope_asset(eid: int, aid: int, db: Session = Depends(get_db), user: User = Depends(current_user)):
    load_engagement(db, user, eid)
    asset = db.get(ScopeAsset, aid)
    if not asset or asset.engagement_id != eid:
        raise HTTPException(404, "Aset scope tidak ditemukan")
    return ScopeAssetOut.model_validate(asset)


@router.patch("/{aid}", response_model=ScopeAssetOut)
def update_scope_asset(
    eid: int,
    aid: int,
    data: ScopeAssetUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    _ensure_not_completed(e)
    asset = db.get(ScopeAsset, aid)
    if not asset or asset.engagement_id != eid:
        raise HTTPException(404, "Aset scope tidak ditemukan")
    changes = data.model_dump(exclude_unset=True)
    new_type = changes.get("asset_type", asset.asset_type)
    new_value = normalize_scope_value(new_type, changes.get("value", asset.value)) if (
        "asset_type" in changes or "value" in changes
    ) else asset.value
    if "asset_type" in changes or "value" in changes:
        if _duplicate(db, eid, new_type, new_value, exclude_id=asset.id):
            raise HTTPException(409, "Aset scope sudah terdaftar")
    for field, value in changes.items():
        if value is not None:
            setattr(asset, field, value)
    asset.asset_type, asset.value = new_type, new_value
    audit.log(db, user, "scope_asset_updated", "scope_asset", asset.id, ", ".join(changes))
    if changes:
        reset_roe_approval(db, e, user, f"scope asset updated:{asset.id}")
    db.commit()
    return ScopeAssetOut.model_validate(asset)


@router.delete("/{aid}", status_code=204)
def delete_scope_asset(
    eid: int,
    aid: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(*STAFF)),
):
    e = load_engagement(db, user, eid)
    _ensure_not_completed(e)
    asset = db.get(ScopeAsset, aid)
    if not asset or asset.engagement_id != eid:
        raise HTTPException(404, "Aset scope tidak ditemukan")
    used = db.query(FindingTargetAsset.id).filter(FindingTargetAsset.scope_asset_id == aid).first()
    if used:
        raise HTTPException(409, "Aset scope sudah digunakan oleh finding dan tidak dapat dihapus")
    db.delete(asset)
    audit.log(db, user, "scope_asset_deleted", "scope_asset", aid, f"{asset.asset_type}:{asset.value}")
    reset_roe_approval(db, e, user, f"scope asset deleted:{aid}")
    db.commit()
    return None
