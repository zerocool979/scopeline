from pathlib import Path

from fastapi.routing import APIRoute

from app import models  # noqa: F401
from app.database import Base
from app.main import app

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"


def _flatten_routes(routes):
    for route in routes:
        if isinstance(route, APIRoute):
            yield route
        elif hasattr(route, "original_router"):
            yield from _flatten_routes(route.original_router.routes)


def test_erd_and_data_dictionary_cover_all_tables():
    erd = (DOCS / "ERD.md").read_text(encoding="utf-8")
    dictionary = (DOCS / "DATA_DICTIONARY.md").read_text(encoding="utf-8")
    for table in Base.metadata.sorted_tables:
        assert f"    {table.name} {{" in erd
        assert f"## `{table.name}`" in dictionary
        for col in table.columns:
            assert f"`{col.name}`" in dictionary


def test_api_contract_covers_all_live_routes():
    contract = (DOCS / "API_CONTRACT.md").read_text(encoding="utf-8")
    for route in _flatten_routes(app.routes):
        methods = "/".join(sorted(route.methods or []))
        assert f"| {methods} | `{route.path}` |" in contract
