import logging
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles

from . import audit
from .config import settings
from .database import SessionLocal
from .migrate import run_migrations
from .models import AuditLog, ReportTemplate, User, utcnow
from .routers import auth, collab, engagements, findings, notes, reports, templates, users
from .routers import (
    action_items,
    analytics,
    assets,
    approval_delegation,
    auto_bot_notification,
    availability,
    board_columns,
    bulk_actions,
    change_requests,
    chat,
    client_portal,
    commercial,
    direct_message,
    executive_summary,
    evidence_vaults,
    finding_duplicates,
    finding_relations,
    fix_verification,
    kickoff,
    meeting_schedules,
    milestones,
    mom_templates,
    oncall,
    notifications,
    programs,
    rag_health,
    regression_checks,
    remediation_tickets,
    report_links,
    report_sections,
    review_checklist,
    review_queue,
    review_suggestion,
    retest_planner,
    retest_rounds,
    roe_rules,
    scope_assets,
    sla_policy,
    severity_overrides,
    skills,
    stakeholders,
    substitution,
    ticket_template,
    ticket_workflow,
    tracker,
    workload,
    worklog,
)
from .routers.automation import router as automation_router
from .routers.commercial import router as commercial_router
from .routers.security_compliance import router as security_compliance_router
from .routers.platform import router as platform_router
from .security import hash_password

log = logging.getLogger("scopeline")
STATIC = Path(__file__).parent / "static"


def bootstrap_admin() -> None:
    with SessionLocal() as db:
        existing = db.query(User).filter(User.username == settings.admin_username).first()
        reset_requested = os.getenv("ADMIN_PASSWORD_RESET_ONCE") == "1"
        reset_done = db.query(AuditLog.id).filter(
            AuditLog.action == "admin_password_reset_once",
            AuditLog.username == settings.admin_username,
        ).first() is not None
        if existing:
            if reset_requested and not reset_done:
                if len(settings.admin_password) < 12:
                    raise RuntimeError("ADMIN_PASSWORD wajib tersedia untuk reset admin satu kali.")
                existing.password_hash = hash_password(settings.admin_password)
                existing.failed_attempts = 0
                existing.locked_until = None
                existing.token_version += 1
                audit.log(
                    db, existing, "admin_password_reset_once", "user", existing.id,
                    detail="One-time bootstrap credential rotation.",
                )
                db.commit()
                log.info("Kredensial administrator dirotasi satu kali melalui bootstrap.")
            return
        if db.query(User).count():
            return
        password = settings.admin_password
        if not password:
            password = secrets.token_urlsafe(14)
            log.warning("ADMIN_PASSWORD kosong. Kata sandi awal '%s': %s (segera ganti)",
                        settings.admin_username, password)
        db.add(User(username=settings.admin_username, full_name="Administrator",
                    password_hash=hash_password(password), role="admin"))
        db.commit()


def import_legacy_report_template() -> None:
    """Templat tunggal v1.0 (berkas di disk) diimpor sebagai templat pretest versi 1 yang aktif."""
    path = settings.report_template_path
    if not path.is_file():
        return
    with SessionLocal() as db:
        if db.query(ReportTemplate).count() == 0:
            data = path.read_bytes()
            db.add(ReportTemplate(kind="pretest", version=1, status="active", filename="report_template.docx",
                                  notes="Diimpor dari templat v1.0", size=len(data), data=data,
                                  activated_at=utcnow()))
            db.commit()
            log.warning("Templat laporan v1.0 diimpor sebagai pretest v1 (aktif)")
    path.rename(path.with_suffix(".docx.imported"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    run_migrations()
    bootstrap_admin()
    import_legacy_report_template()
    yield


app = FastAPI(title="SCOPELINE", version="1.1.0", lifespan=lifespan,
              docs_url="/api/docs" if settings.enable_docs else None,
              redoc_url=None, openapi_url="/api/openapi.json" if settings.enable_docs else None)

CSP = ("default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'; "
       "connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    if not settings.enable_docs or not request.url.path.startswith("/api/docs"):
        response.headers["Content-Security-Policy"] = CSP
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


for r in (
    auth, users, engagements, findings, notes, templates, reports, collab,
    kickoff, action_items, chat, report_sections, report_links, change_requests, assets, roe_rules, scope_assets, stakeholders, availability,
    mom_templates, meeting_schedules, programs, milestones, board_columns, rag_health, executive_summary,
    sla_policy, ticket_template, ticket_workflow, worklog, bulk_actions,
    approval_delegation, skills, substitution, workload, tracker, oncall,
    auto_bot_notification, direct_message, review_checklist, review_queue, review_suggestion,
    notifications,
    severity_overrides, finding_duplicates, finding_relations, evidence_vaults,
    fix_verification, remediation_tickets, regression_checks,
    client_portal,
    analytics,
    retest_planner,
    retest_rounds,
):
    app.include_router(r.router)


app.include_router(automation_router)
app.include_router(commercial_router)
app.include_router(security_compliance_router)
app.include_router(platform_router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=STATIC, html=True), name="static")
