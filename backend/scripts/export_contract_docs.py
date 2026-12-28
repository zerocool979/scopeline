"""Generate canonical ERD, data dictionary, and API contract from the application.

Usage (from backend dir):
    ../.venv/bin/python scripts/export_contract_docs.py

Outputs are written to ../docs/.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

# Keep doc generation deterministic and side-effect free (no real secret/key file).
os.environ.setdefault("SECRET_KEY", "doc-generator-secret-key-0123456789abcdef")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("ADMIN_PASSWORD", "Doc-Generator-Password-123")

from fastapi.routing import APIRoute  # noqa: E402
from sqlalchemy import UniqueConstraint  # noqa: E402

from app import models  # noqa: E402,F401
from app.database import Base  # noqa: E402
from app.main import app  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"


def _mermaid_type(col) -> str:
    name = col.type.__class__.__name__.lower()
    mapping = {
        "string": "string",
        "varchar": "string",
        "text": "text",
        "integer": "int",
        "biginteger": "bigint",
        "smallinteger": "smallint",
        "float": "float",
        "boolean": "bool",
        "datetime": "datetime",
        "date": "date",
        "largebinary": "blob",
        "numeric": "numeric",
        "json": "json",
    }
    return mapping.get(name, name or "any")


def render_erd() -> str:
    lines = [
        "# ERD SCOPELINE",
        "",
        "Dokumen ini di-generate dari `backend/app/models.py` dan harus sinkron",
        "dengan migrasi Alembic (`backend/app/migrations/versions`) serta kamus data.",
        "",
        "```mermaid",
        "erDiagram",
    ]
    for table in Base.metadata.sorted_tables:
        lines.append(f"    {table.name} {{")
        for col in table.columns:
            flags = []
            if col.primary_key:
                flags.append("PK")
            if col.foreign_keys:
                flags.append("FK")
            key = f" {','.join(flags)}" if flags else ""
            lines.append(f"        {_mermaid_type(col)} {col.name}{key}")
        lines.append("    }")
    for table in Base.metadata.sorted_tables:
        for col in table.columns:
            for fk in col.foreign_keys:
                parent = fk.column.table.name
                target = fk.target_fullname
                lines.append(f'    {parent} ||--o{{ {table.name} : "{col.name} -> {target}"')
    lines.extend(["```", ""])
    return "\n".join(lines)


def render_data_dictionary() -> str:
    lines = [
        "# Kamus Data SCOPELINE",
        "",
        "Di-generate dari metadata SQLAlchemy. Tipe mengikuti model; constraint",
        "dan index mengikuti migrasi/model aktual.",
        "",
    ]
    for table in Base.metadata.sorted_tables:
        lines.append(f"## `{table.name}`")
        lines.append("")
        lines.append("| Kolom | Tipe | Null | Default | PK | FK / On Delete | Index |")
        lines.append("|---|---|---|---|---|---|---|")
        index_names = {}
        for idx in table.indexes:
            for col in idx.columns:
                index_names.setdefault(col.name, []).append(idx.name)
        for col in table.columns:
            fk_parts = []
            for fk in col.foreign_keys:
                fk_parts.append(f"`{fk.target_fullname}` / {fk.ondelete or 'NO ACTION'}")
            index_text = ", ".join(index_names.get(col.name, [])) or ("column.index" if col.index else "-")
            default = "-"
            if col.default is not None:
                default = str(col.default.arg) if hasattr(col.default, "arg") else str(col.default)
            if col.server_default is not None:
                default = str(col.server_default.arg)
            lines.append(
                f"| `{col.name}` | `{col.type}` | {'NO' if not col.nullable else 'YES'} | "
                f"`{default}` | {'YES' if col.primary_key else 'NO'} | "
                f"{'<br>'.join(fk_parts) if fk_parts else '-'} | {index_text} |"
            )
        unique_constraints = [c for c in table.constraints if isinstance(c, UniqueConstraint)]
        if unique_constraints:
            uniques = "; ".join(", ".join(c.name for c in uc.columns) for uc in unique_constraints)
            lines.append("")
            lines.append(f"Unique constraints: {uniques}")
        lines.append("")
    return "\n".join(lines)


def _flatten_routes(routes):
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        elif hasattr(route, "original_router"):
            yield from _flatten_routes(route.original_router.routes)


def render_api_contract() -> str:
    lines = [
        "# Kontrak API SCOPELINE",
        "",
        "Di-generate dari route FastAPI yang aktif di `app.main`. Route yang tidak",
        "di-import ke `main.py` tidak muncul di kontrak ini.",
        "",
        "## Konvensi",
        "",
        "- Base path: `/api`.",
        "- Autentikasi default: `Authorization: Bearer <JWT>`.",
        "- Error mengikuti format FastAPI: `{\"detail\": \"...\"}`.",
        "- Endpoint publik yang memakai link klien memiliki aturan tersendiri bila",
        "  fitur tersebut diaktifkan.",
        "",
        "## Daftar Endpoint Aktif",
        "",
        "| Method | Path | Handler | Tags | Response model |",
        "|---|---|---|---|---|",
    ]
    routes = []
    for route in _flatten_routes(app.routes):
        methods = "/".join(sorted(route.methods or []))
        response_model = getattr(route, "response_model", None)
        response_name = getattr(response_model, "__name__", "") if response_model else ""
        tags = ", ".join(route.tags or [])
        endpoint = route.endpoint
        handler = f"{endpoint.__module__.split('.')[-1]}.{endpoint.__name__}"
        routes.append((route.path, methods, handler, tags, response_name))
    for path, methods, handler, tags, response_name in sorted(routes):
        lines.append(f"| {methods} | `{path}` | `{handler}` | {tags or '-'} | {response_name or '-'} |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / "ERD.md").write_text(render_erd(), encoding="utf-8")
    (DOCS / "DATA_DICTIONARY.md").write_text(render_data_dictionary(), encoding="utf-8")
    (DOCS / "API_CONTRACT.md").write_text(render_api_contract(), encoding="utf-8")
    print(f"Wrote docs to {DOCS}")


if __name__ == "__main__":
    main()
