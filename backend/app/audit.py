"""Log audit dengan rantai hash immutable (Tahap 11).

Setiap entri baru menghitung entry_hash = SHA-256(prev_entry_hash | payload).
`verify_chain` menghitung ulang seluruh rantai untuk deteksi tampering.
"""
import hashlib

from .models import AuditLog


def _entry_payload(row: AuditLog) -> str:
    return "|".join([
        str(row.id), row.created_at.isoformat() if row.created_at else "",
        row.username or "", row.action or "", row.entity or "",
        str(row.entity_id if row.entity_id is not None else ""), (row.detail or "")[:1000],
    ])


def compute_entry_hash(prev_hash: str | None, row: AuditLog) -> str:
    material = (prev_hash or "") + "|" + _entry_payload(row)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def log(db, user, action: str, entity: str = "", entity_id: int | None = None,
        detail: str = "", username: str | None = None):
    prev = (db.query(AuditLog).order_by(AuditLog.id.desc()).first())
    prev_hash = prev.entry_hash if prev else None
    row = AuditLog(
        user_id=user.id if user else None,
        username=(user.username if user else (username or "-"))[:64],
        action=action, entity=entity, entity_id=entity_id, detail=(detail or "")[:1000],
        prev_entry_hash=prev_hash,
    )
    db.add(row)
    db.flush()
    row.entry_hash = compute_entry_hash(prev_hash, row)
    return row


def verify_chain(db, limit: int = 2000) -> dict:
    """Verifikasi rantai hash dari awal; return status + posisi rusak pertama."""
    rows = db.query(AuditLog).order_by(AuditLog.id.asc()).limit(limit).all()
    expected_prev: str | None = None
    for row in rows:
        if row.entry_hash is None:
            continue  # baris lama sebelum fitur rantai
        if expected_prev is not None and row.prev_entry_hash != expected_prev:
            return {"valid": False, "broken_at_id": row.id,
                    "reason": "prev_entry_hash tidak menyambung"}
        if compute_entry_hash(row.prev_entry_hash, row) != row.entry_hash:
            return {"valid": False, "broken_at_id": row.id,
                    "reason": "entry_hash tidak cocok dengan isi entri"}
        expected_prev = row.entry_hash
    checked = sum(1 for r in rows if r.entry_hash is not None)
    return {"valid": True, "checked": checked,
            "last_hash": expected_prev,
            "note": "rantai berlanjut" if checked == limit else "sampai entri terakhir"}
