Lanjutkan Project:

Berikut peta pengembangan komprehensif untuk SCOPELINE, dirancang di atas entitas yang sudah ada (Engagement, Finding, Evidence, Retest, Note, ReportTemplate, AuditLog) dan 5 peran (admin, lead, tester, reviewer, writer).
1. Kickoff & Onboarding Engagement
Kickoff Checklist berversi per engagement (template dari lead): tanda tangan RoE, konfirmasi scope, jadwal, kontak darurat, aturan komunikasi, jendela pengujian, SLA respons klien — tiap item punya owner, due_date, status, evidence_file.
Kickoff Meeting Record terhubung ke MoM (lihat #2), menghasilkan decision log yang mengunci scope & RoE.
Scope Baseline & Change Control: setiap perubahan scope/RoE memicu Change Request ber-approval ganda (sudah ada reset approval; diperluas ke workflow CR + riwayat diff + notifikasi + penyesuaian jadwal otomatis).
Asset Inventory & Attack Surface Register: domain/IP/aplikasi/API/kredensial uji dengan in_scope, owner, environment, criticality, last_tested, terhubung ke temuan via asset_id.
Rules of Engagement Machine-Readable: jadwal aktif (jam kerja), IP source allowlist, target larangan (DoS, produksi), auto-enforcement di pencatatan temuan/evidence.
Stakeholder Directory & RACI per engagement (PM, Head Offensive, Tester, Writer, Klien PIC, Klien Approver) dengan matriks RACI dan eskalasi.
2. Minutes of Meeting (MoM) & Governance
MoM Entity: title, date, attendees, agenda, decisions[], action_items[], attachments, status (draft → reviewed → published), version.
Action Item Tracker: turunan dari keputusan rapat → otomatis dibuat Ticket (#4) dengan assignee, due, priority; progres action item muncul di dashboard dan tracker.
Template MoM berversi (mirip ReportTemplate/NoteTemplate) dengan placeholder {{engagement}}, {{attendees}}, {{decisions}}.
Decision Log & ADR (Architecture/Engagement Decision Record): keputusan bersifat immutable + alasan + dampak ke scope/jadwal, bisa di-supersede.
Rapat Berkala Otomatis: jadwal weekly sync, daily standup, pre-report review, retest review; pengingat & agenda自动生成 dari open ticket/temuan kritis.
Tanda Tangan Digital / Persetujuan MoM oleh PM + klien (audit-trail hash, mirip ReportApproval).
3. Project Tracker (per Engagement / Program)
Program / Portfolio di atas Engagement: klien →若干 engagement → program OKR, budget, timeline Gantt.
Gantt & Timeline Interaktif: milestone (Kickoff, Recon, Exploitation, Draft Report, RoE Final, Retest, Handover), dependency, critical path, drag-reschedule.
Kanban / Sprint Board per engagement: kolom Backlog → To Do → In Progress → Review → Done, WIP limit, swimlane per role/aset.
Burndown & Velocity Chart: temuan dibuat vs diselesaikan, review throughput, aging temuan.
RAG Status (Red/Amber/Green) otomatis dari SLA, overdue, blocker, dan readiness score.
Milestone Gate: engagement tidak bisa lanjut fase tanpa gate approval (mis. tidak masuk Exploitation sebelum Kickoff & RoE approved).
Health Score & Risk Radar: kombinasi overdue, temuan kritis terbuka, ketidakseimbangan beban tim, persetujuan tertunda.
Executive Summary Feed real-time untuk lead/admin: satu layar lintas engagement.
4. Ticketing & Issue Workflow
Ticket Entity terpisah dari Finding (operasional, bukan kerentanan): code (T-###), type (task, blocker, change-request, evidence-request, infra, client-query), priority, severity, status, assignee, reporter, due_date, sla, labels, linked_finding_id, linked_asset_id, linked_mom_id.
Workflow Engine konfigurabel (status transisi + guard per role + conditional required field, mis. blocked wajib alasan).
SLA Policy per priority & per klien: countdown, breach alert, auto-escalation ke lead.
Ticket ↔ Finding Linkage: ticket "perbaiki X" terhubung ke Finding dan Retest; saat retest passed, ticket otomatis close.
Bulk Actions, Templates, Recurring Ticket, dan Import/Export JSON/CSV.
Time Tracking (worklog per ticket/finding: start-stop, durasi, kategori aktivitas) → laporan effort & billable hours.
5. Assignment & Resource Management
Assignment Entity generik: assignable_type (ticket, finding, action_item, milestone, evidence-review), assignee, reviewer, delegated_by, period, capacity_pct, status.
Workload Matrix & Capacity Planning: beban per tester/writer/reviewer per minggu vs kapasitas, deteksi over-allocation, saran redistribution.
Skill Tags & Roster: keahlian (Web, API, Mobile, Cloud, Active Directory, IoT, Forensics, Report Writing), pencocokan otomatis tugas ↔ skill.
Substitution / Backup Owner & On-call Rotation untuk insiden selama engagement.
Assignment History & Handover Note saat pergantian owner (wajib isi saat reassign).
Approval Delegation (out-of-office): lead/reviewer bisa mendelegasikan approval sementara dengan audit penuh.
6. Comment & Review Collaboration
Threaded Comments pada Finding, Ticket, MoM, Evidence, Report section, Note: @mention, reply, edit (dengan history), resolve/unresolve, pin, reaction.
Inline Review Annotation pada live DOCX-like preview (Finding Workspace): sorot paragraf → komentar terikat pada field + offset (description/impact/recommendation).
Review Decision with Structured Feedback: approve, request_changes, block, comment-only; wajib alasan untuk request_changes (sudah ada, diperkaya kategori: factual, severity, wording, evidence, compliance).
Review Queue & Four-Eyes Dashboard: antrean review dengan SLA, umur temuan, siapa peninjau, riwayat bolak-balik (review round #1, #2, ...).
Suggestion / Proposed Edit (seperti PR diff): reviewer mengusulkan perubahan teks, author accept/reject per hunk — bukan sekadar komentar.
Sign-off Trail: siapa menyetujui apa, kapan, hash konten yang disetujui (mencegah "approval drift" setelah edit).
Review Checklist (dasar: kelengkapan evidence, akurasi CVSS, reproduksi jelas, rekomendasi actionable, bahasa/netralitas).
7. ChatGroup & Real-time Communication
ChatGroup per Engagement (channel: #eng-<id>-general, #eng-<id>-critical, #eng-<id>-report, #eng-<id>-client), anggota mengikuti RACI/keanggotaan engagement.
Direct Message antar anggota tim + Client Shared Channel (terbatas, moderate-able, tidak menampilkan bukti mentah ke pihak tanpa izin).
Message ↔ Entity Linking: kirim kartu temuan/ticket/MoM di chat, klik langsung membuka detail; /command (/assign, /finding, /status, /sla).
Real-time Transport: WebSocket/SSE (sudah ada websockets di venv) dengan fallback polling; typing indicator, read receipt, presence/online status.
Thread Reply, Pinned Message, Poll, Reaction, Attachment (menggunakan evidence store terenkripsi yang sama).
Auto-bot Notifikasi: temuan kritis baru, SLA breach, approval diminta, retest gagal, migration gate — semua masuk channel terkait + spotlight.
Moderasi & Retensi: rate limit, audit seluruh pesan, export transkrip ke PDF/DOCX untuk arsip, auto-archive saat engagement completed.
E2EE opsional untuk channel sensitif (kunci turunan per engagement).
8. Notifications & Inbox
Unified Notification Center (in-app, email, WebPush/Telegram/Slack webhook) dengan preferensi per user & per peran.
Digest Harian/Mingguan: ringkasan temuan baru, approval tertunda, overdue, aktivitas klien.
Escalation Ladder: tak ada respons N jam → lead → reviewer → admin, tercatat di audit.
Notification Preferences & Do-Not-Disturb, grup per kategori (approval, mention, SLA, chat, system).
9. Finding & Evidence (pendalaman)
Finding Template Library berversi (per kategori OWASP/ASVS/CWE) + auto-map CWE, OWASP 2021, MITRE ATT&CK tactic/technique, NIST CSF.
CVSS v4.0 + Environmental/Threat Metrics Editor penuh (saat ini metrik tambahan dipertahankan tapi tidak diedit di UI), plus CVSS v3.1 side-by-side & skor kustom klien.
PoC Structured Field: langkah reproduksi bernomor, request/response HTTP, payload, screenshot, video, curl reproducible.
Evidence Vault: thumbnail, preview inline, checksum SHA-256, virus/type scan, versi bukti, retensi, encrypted at-rest (sudah ada), download log.
Finding Duplicate / Merge & Split, False Positive / Accepted Risk workflow (dengan approval klien + justification + expiry).
Finding Relation Graph: root cause → multiple symptoms, chain exploitation (CVSS SSVC/attack path).
Severity Override (klien/lead menaikkan/menurunkan dengan alasan + approval, selain skor CVSS).
10. Retest & Remediation
Remediation Ticket Otomatis dari temuan approved → klien/developer bisa lihat status via portal (lihat #13).
Retest Round Planner: jadwal, checklist per temuan, assignee, bukti before/after berdampingan.
Fix Verification Matrix: open → fixed → retest_passed / failed / partial / regression dengan alasan & bukti tiap ronde.
Regression Check otomatis: temuan yang sudah retest_passed ikut diverifikasi ulang di ronde akhir.
Pretest vs Retest Delta Report (sudah ada comparison, diperkaya grafik tren & SLA tertutup).
11. Reporting & Deliverables
Report Composer Modular: cover, executive summary, methodology, scope/RoE, findings (dengan live preview), appendix, per-setengah huruf/urgensi, draft vs final watermark.
Multiple Report Kinds: Pretest, Retest, Executive Brief, Technical Appendix, Remediation Plan, Letter of Attestation.
Live Collaboration Editing pada section laporan (CRDT/Y.js), komentar inline (#6), version diff, approve per section.
Auto-generated Executive Summary dari data (jumlah temuan, risiko tertinggi, tren, readiness) dengan tinjauan manusia.
White-label Branding per klien (logo, warna, header/footer) di ReportTemplate.
Publishing Pipeline: final approval ganda → PDF/DOCX + checksum + immutable archive + portal klien + expiry link.
Localization laporan (ID/EN) dengan glossary istilah keamanan konsisten.
12. Analytics, Risk & Decision Intelligence
Risk Heatmap (likelihood × impact) & Attack Surface Trend per klien/periode.
Portfolio Benchmark: rata-rata waktu tutup temuan, tingkatlolos retest, review round, SLA adherence per tim/klien.
Predictive Risk: proyeksi tanggal selesai, kemungkinan SLA breach, beban review mendatang (dari histori).
Custom Dashboard Builder (widget drag-drop, filter global, simpan view per user).
Audit Analytics: anomali akses, percobaan login, perubahan RoE/scope, export ke SIEM (JSON/webhook).
SSVC Decision Points (Stakeholder-Specific Vulnerability Categorization) sebagai pelengkap CVSS untuk prioritas eksekutif.
13. Client Portal & External Collaboration
Portal Klien (read-only + scoped): lihat engagement sendiri, temuan approved, progres retest, jadwal, MoM terpublikasi, unduh laporan final.
Client Acknowledgement & Risk Acceptance: tanda tangan/accept temuan, pilih fix vs accept risk, dengan expiry & audit.
Ticket Submission Klien (pertanyaan, klarifikasi, permintaan retest) masuk ke inbox tim dengan SLA.
Guest Reviewer (developer klien) dengan akses terbatas hanya ke temuan yang ditugangkan, tanpa bukti mentah lintas klien.
Single-Sign-On (OIDC/SAML) untuk klien korporat + SCIM provisioning.
14. Knowledge Base & Reusability
Playbook / Methodology Library: checklist recon, web, API, cloud, mobile, AD; langkah + referensi + template evidence.
Vulnerability Knowledge Base internal: CWE, remediasi terverifikasi, referensi, "cara menguji", cos IT risk.
Lessons Learned & Retrospective per engagement (what went well / improve / action items → ticket).
Reusable Report Sections & Boilerplate dengan variabel & versioning.
Full-text Search lintas finding, note, MoM, ticket, chat, evidence (Elasticsearch/SQLite FTS) + saved search + facets.
15. Automation, Integrations & Extensibility
Webhook Outbound (event: finding.created, review.requested, retest.passed, sla.breached, report.published) dengan signature HMAC + retry + delivery log.
Integrasi: Jira/Linear (ticket), Slack/Teams (notifikasi & chat), GitHub/GitLab (issue & PR link), SIEM (Splunk/Elastic), WhatsApp Business (klien, mirip pola PANDAI), Kalender (ICS/Google).
API Tokens & Scoped Service Accounts + GraphQL/REST v1 + OpenAPI spec + SDK (Python/TS).
Scheduled Jobs / Cron: digest, SLA sweep, arsip, backup, expiry link, cleanup evidence orphan.
CI/CD Pipeline untuk Pengujian: automated scanner (nuclei/zap) → import temuan sebagai draf untuk diverifikasi manusia (human-in-the-loop).
Plugin Architecture (custom metric, custom report placeholder, custom role permission) tanpa modifikasi core.
16. Security, Compliance & Platform Hardening (lanjutan dari yang sudah ada)
RBAC + ABAC: izin berbasis atribut (scope, client, engagement, classification) di luar 5 peran; field-level permission (writer tak lihat bukti mentah, sudah ada).
MFA Wajib + WebAuthn/Passkey (TOTP sudah di-enforce untuk lead/reviewer; diperluas ke semua peran + FIDO2).
SSO, Session Management (device list, revoke, idle timeout, IP allowlist per akun).
Data Classification & DLP: label public/internal/confidential/restricted, watermark, pencegahan ekspor lintas label.
Enkripsi at-rest penuh (evidence sudah; diperluas ke DB field sensitif, backup, laporan) + KMS/rotasi kunci + BYOK untuk klien.
Compliance Mapping & Evidence of Compliance: ISO 27001, SOC2, PCI DSS, OWASP ASVS — laporan otomatis "kontrol terpenuhi".
Immutable Audit Ledger (hash-chain / WORM) + e-Signature + timestamping untuk laporan & persetujuan.
Privacy / Retention Policy: auto-purge bukti & chatafter N hari pasca-engagement, DSR export/hapus, consent log.
Security Self-test: rate limit, CSRF (for cookie mode), session fixation, SSRF guard pada webhook/import URL, secret scanning pada upload.
17. Commercial & Operations (opsional untuk skala bisnis)
Client & Contract Management: kontrak, PO, milestone tagih, retention, NDA.
Quote & Proposal Builder dari scope + estimasi effort (dari historical velocity).
Invoicing & Billing (milestone-based, time & material), integrasi payment/Xendit/Midtrans.
Resource Costing & Margin per engagement (effort × rate vs kontrak).
SLA Contract Tracking per klien & pelaporan SLA bulanan.
18. Platform Engineering & Skalabilitas
Multi-tenancy (tenant = organisasi/perusahaan, isolasi data & branding) di atas model klien saat ini.
PostgreSQL + Redis production (sesuai TEST_DATABASE_URL, EVIDENCE_IN_DB=1), object storage (S3/R2) untuk evidence & laporan.
Async Task Queue (Celery/RQ) untuk DOCX/PDF generation, email, webhook, import besar, scan.
Full-text & Vector Search (RAG untuk asisten internal "tanya playbook/temuan serupa").
Observability: structured log, metrics (Prometheus), tracing, error tracking, health/readiness probe.
Backup & DR: snapshot otomatis, PITR, restore drill, replica read-only untuk analytics.
Feature Flags &Gradual Rollout, i18n penuh, A11y audit (WCAG 2.2 AA), theme & density setting, keyboard shortcut / command palette (⌘K, seperti PANDAI).
Rekomendasi urutan prioritas (dampak × ketergantungan)
Fondasi kolaborasi: Threaded Comments + Ticket + Assignment + Notification Center (membuka hampir semua ide lain).
Tata kelola: Kickoff Checklist + MoM + Action Item → otomatis jadi Ticket.
Komunikasi: ChatGroup + Real-time (WebSocket/SSE) + bot notifikasi.
Tracker: Kanban/Gantt + RAG Health + Workload Matrix.
Eksternal: Client Portal + Risk Acceptance + e-Signature.
Integrasi & Analitik: Webhook, Jira/Slack, Knowledge Base, Risk Heatmap, Command Palette.

19. Fase Implementasi & Roadmap Waktu
Fase 0 — Fondasi Kolaborasi (4 minggu): Threaded Comments, Ticket Entity, Assignment, Notification Center, AuditLog extend. Migration ticket/finding dari data lama.
Fase 1 — Tata Kelola & Komunikasi (6 minggu): Kickoff Checklist, MoM + Action Item → Ticket otomatis, ChatGroup + WebSocket, bot notifikasi. Gate Kickoff/RoE aktif.
Fase 2 — Tracker & Sumber Daya (5 minggu): Kanban/Gantt, RAG Health, Workload Matrix, Skill Tags, On-call Rotation. Milestone Gate enforcement.
Fase 3 — Finding & Evidence Pendalaman (4 minggu): Template Library, CVSS v4 editor, PoC Structured Field, Evidence Vault scan, Duplicate/Merge, Severity Override.
Fase 4 — Retest & Remediation (3 minggu): Remediation Ticket otomatis, Retest Round Planner, Fix Verification Matrix, Regression Check, Delta Report.
Fase 5 — Reporting & Client Portal (6 minggu): Report Composer, Live Collaboration, Executive Summary auto, White-label, Publishing Pipeline, Client Portal + Risk Acceptance + SSO.
Fase 6 — Analitik & Integrasi (4 minggu): Risk Heatmap, Portfolio Benchmark, Predictive, Custom Dashboard, Webhook, Jira/Slack/GitHub, SIEM, API v1 + OpenAPI.
Fase 7 — Keamanan & Komersial (5 minggu): RBAC/ABAC, MFA/WebAuthn, DLP, KMS/BYOK, Compliance Mapping, Immutable Ledger, Client/Contract, Invoicing.
Fase 8 — Platform & Skala (4 minggu): Multi-tenancy, PostgreSQL+Redis+S3, Celery/RQ, Vector Search/RAG, Observability, Backup/DR, Feature Flags, A11y.

20. Stack Teknis & Arsitektur
Backend: Django/DRF (atau FastAPI), PostgreSQL, Redis, Celery/RQ, WebSocket (Django Channels), OpenAPI/GraphQL, Celery Beat untuk cron.
Frontend: React/Vue + Y.js (CRDT live edit), WebSocket client, Tailwind, command palette (⌂K).
Storage: S3/R2 untuk evidence & laporan, encrypted at-rest, virus scan pada upload.
Search: Elasticsearch atau SQLite FTS + vector (pgvector) untuk RAG asisten internal.
Infra: Docker, Prometheus/Grafana, tracing, health probe, CI/CD (GitHub Actions), backup PITR.

21. Perpanjangan Skema Database (ringkas)
engagement_kickoff_item (engagement_id, item, owner, due_date, status, evidence_file, version)
mom (id, engagement_id, title, date, status, version, decisions_json, attachments)
action_item (id, mom_id, ticket_id, assignee, due, priority, status)
ticket (id, code T-###, type, priority, severity, status, assignee, reporter, due_date, sla, linked_finding_id, linked_asset_id, linked_mom_id)
assignment (id, assignable_type, assignable_id, assignee, reviewer, delegated_by, period, capacity_pct, status)
comment (id, entity_type, entity_id, parent_id, author, body, resolved, pinned, history)
review_round (id, entity_type, entity_id, round_no, decision, reason_category, suggested_diff, signed_hash, signed_at)
chat_message (id, channel_id, author, body, entity_link, read_receipt, edited_at)
notification (id, user_id, category, channel, read_at, escalation_level)
retest_round (id, finding_id, round_no, status before/after, assignee, evidence_before, evidence_after, verdict)
report_section (id, report_id, section, body, version, approved, watermark, published_at)

22. API Utama (ringkas)
POST/GET /api/engagements/{id}/kickoff-checklist
POST/GET /api/moms, /api/moms/{id}/action-items
POST/GET /api/tickets, POST /api/tickets/{id}/transition
GET /api/assignments/workload-matrix
POST/GET /api/comments, POST /api/comments/{id}/resolve
POST/GET /api/reviews, POST /api/reviews/{id}/sign-off
GET/POST /api/chat/{channel}/messages, GET /api/notifications
POST/GET /api/retests/{id}/rounds
POST /api/reports/{id}/publish, GET /api/reports/{id}/download
Webhook outbound: finding.created, review.requested, retest.passed, sla.breached, report.published (HMAC + retry)

23. Strategi Pengujian
Unit test: service layer, workflow engine guard, SLA countdown, CVSS perhitungan.
Integration test: API endpoint, WebSocket chat, email/webhook dispatch, publish pipeline checksum.
E2E (Playwright): kickoff → MoM → ticket → finding → review → retest → report publish → client portal download.
Load test: WebSocket koneksi simultan, generate laporan besar, import temuan bulk.
Security test: authz per role/field, rate limit, CSRF, SSRF guard webhook/import URL, secret scanning upload.

24. Checklist Langkah Segera (2 minggu depan)
[ ] Audit entitas & migrasi yang sudah ada (Engagement, Finding, Evidence, Retest, Note, ReportTemplate, AuditLog)
[ ] Pilih backend framework & siapkan proyek kosong dengan Docker + PostgreSQL + Redis
[ ] Buat skema awal: ticket, assignment, comment, notification, mom
[ ] Implementasi Notification Center + WebSocket dasar
[ ] Implementasi Kickoff Checklist + MoM → Action Item → Ticket
[ ] Uji coba manual satu engagement end-to-end
[ ] Dokumentasikan keputusan arsitektur (ADR) di docs/

25. Pertanyaan Terbuka & Keputusan Butuh
- Backend: Django vs FastAPI? (rekomendasi Django untuk admin bawaan + ORM matang)
- Frontend: React vs Vue? (rekomendasi React ekosistem Y.js lebih luas)
- Chat: WebSocket murni di backend vs layanan pihak ketiga (Ably/Pusher)?
- Search: Elasticsearch self-hosted vs managed vs SQLite FTS awal?
- Multitenancy: schema-per-tenant vs shared schema + tenant_id?
- Apakah progres.md ini akan jadi satu dokumen utama atau dibagi per modul?

---

## 26. Status Implementasi per Tahap

- Tahap 0 — Baseline stabil: ✅ (commit `4d4d706`; test backend `93 passed, 1 skipped`; E2E jsdom 15 langkah lulus).
- Tahap 1 — Sinkronisasi PM–AP: ✅ (ERD, kamus data, dan kontrak API aktif di `docs/ERD.md`, `docs/DATA_DICTIONARY.md`, `docs/API_CONTRACT.md`; generator `backend/scripts/export_contract_docs.py`; test sinkronisasi `backend/tests/test_docs_contract.py`; backend `95 passed, 1 skipped`).
- Tahap 2 — Usulan Fitur 1 (Registri Aset Scope & Validasi Target Finding): ✅ (migrasi `0019_scope_assets.py`, router `/scope-assets`, validasi target finding, UI registri + selector target, test `test_scope_assets.py`, deliverable PM/AP di `docs/usulan/01_registri_aset_scope/`; backend `97 passed, 1 skipped`; E2E 16 langkah; migration drift `[]`).
- Tahap 3 — Usulan Fitur 2 (Penjadwalan Penguji & Deteksi Bentrok): ✅ (migrasi `0020_tester_scheduling.py`, tabel `tester_unavailability`, kolom tambahan `engagement_members`, endpoint `/availability` dan `/workload-calendar`, force override beralasan + audit, UI ketersediaan/calendar, test `test_scheduling.py`, deliverable PM/AP di `docs/usulan/02_penjadwalan_penguji/`; backend `100 passed, 1 skipped`; E2E 17 langkah; DRIFT `[]`).
- Tahap 4 — Usulan Fitur 3 (Tautan Unduh Laporan Final Klien): ✅ (migrasi `0021_report_share_links.py`, tabel `report_share_links`, endpoint create/list/revoke/public download, token + HMAC kode akses + expiry + kuota + audit, UI PM dan halaman publik `share.html`/`share.js`, test `test_report_links.py`, deliverable PM/AP di `docs/usulan/03_tautan_laporan_klien/`; backend `102 passed, 1 skipped`; E2E 17 langkah; DRIFT `[]`).
- Tahap 5 — Fase 0–1: ✅ (kickoff gate, change request diff/apply/notify, decision immutable, MoM template/version & recurring meeting, e-sign MoM, chat realtime SSE + typing/presence/read receipt, fallback polling UI, notifikasi multi-channel email/webhook/slack/telegram + delivery log via migrasi `0022_notification_deliveries.py`, UI chat tim & stream notifikasi; backend `116 passed, 1 skipped`; E2E 18 langkah; DRIFT `[]`).
- Tahap 6 — Fase 2: ✅ (program/portofolio, milestone gate enforcement, Kanban kolom + WIP limit, burndown/velocity, RAG risk radar & ringkasan eksekutif, beban mingguan, matriks keahlian + rekomendasi penguji, jadwal on-call, riwayat penugasan, delegasi approval via migrasi `0023_tahap6_tracker_resources.py`, UI program/tracker/papan/sumber daya; backend `125 passed, 1 skipped`; E2E 23 langkah; DRIFT `[]`).
- Tahap 7 — Fase 3: ✅ (templat temuan berversi + pemetaan standar OWASP/ASVS/CWE/MITRE/NIST, breakdown CVSS base/threat/environmental + skor kustom klien + editor metrik opsional, PoC terstruktur langkah/request/response/screenshot/video, status `false_positive`/`accepted_risk` beralasan + kedaluwarsa risiko, override severity empat mata dengan kedaluwarsa & pemulihan severity, duplicate/merge/split + relation graph dengan deteksi siklus `depends_on`, evidence vault checksum SHA-256/scan/retensi/log aktivitas via migrasi `0024_tahap7_finding_evidence.py`, UI editor temuan & pustaka templat & vault & override & relasi, test `test_tahap7.py`; backend `139 passed, 1 skipped`; E2E 24 langkah; DRIFT `[]`).
- Tahap 8 — Fase 4: ✅ (retest planner `planned_at` + checklist JSON per ronde, endpoint `/retest-plan` per engagement dengan ringkasan kebutuhan retest, fix verification matrix diperkaya `verdict` passed/failed/partial/regression + alasan + bukti tiap ronde dan sinkron otomatis saat retest dicatat, regression sweep otomatis — temuan lain berstatus retest_passed ikut diverifikasi ulang pada ronde berikutnya, delta report tren verdict per ronde + SLA penutupan rata-rata/median hari + overdue lewat `/retest-delta` dan kartu UI Delta Report, migrasi `0025_tahap8_retest_planner.py`, test `test_tahap8.py`; backend `146 passed, 1 skipped`; E2E 24 langkah; DRIFT `[]`).
- Tahap 9 — Fase 5: ✅ (portal klien nyata via token tanpa akun — viewer & guest reviewer terbatas per temuan — dengan overview publik berisi temuan approved tanpa bukti mentah, progres retest, MoM terpublikasi, laporan final, branding; halaman publik `portal.html`/`portal.js`; acknowledgement & risk acceptance per temuan `fix_planned`/`accept_risk` + kedaluwarsa + audit + notifikasi; submission klien otomatis menjadi Tiket `client_query` di inbox tim; publish pipeline persetujuan ganda → checksum SHA-256 immutable di `published_reports`; white-label `brand_name/color/logo`; UI kartu Portal Klien untuk PM; migrasi `0026_tahap9_client_portal.py`, test `test_tahap9.py`; backend `152 passed, 1 skipped`; E2E 25 langkah; DRIFT `[]`. Blocker: SSO OIDC/SAML + SCIM menunggu kredensial IdP eksternal).
- Tahap 10 — Fase 6: ✅ (seluruh stub analytics diganti perhitungan nyata — risk heatmap dari temuan, portfolio benchmark pass-rate/waktu tutup/SLA adherence, predictive risk throughput/proyeksi/breach, custom dashboard + saved views per pengguna, audit analytics + ekspor SIEM, SSVC decision points; webhook outbound nyata dengan HMAC-SHA256 `X-SCOPELINE-Signature`, retry internal + replay + delivery log, rahasia terenkripsi, emit otomatis `finding.created`/`review.requested`/`retest.passed`/`report.published`/`client.acknowledged`/`client.submitted`; token API service account `sk_…` hash/expiry/revoke diterima auth; impor scanner nuclei JSON-lines sebagai draf human-in-the-loop; router analytics kini terdaftar di main; UI kartu Analitik + manajemen webhook/token di Log Audit; migrasi `0027_tahap10_integration.py`, test `test_tahap10.py`; backend `161 passed, 1 skipped`; E2E 25 langkah; DRIFT `[]`. Blocker: integrasi Jira/GitHub/SIEM pihak ketiga menunggu kredensial — infrastruktur webhook siap dipakai adapter).
- Tahap 11 — Fase 7: ✅ (status keamanan & compliance ISO 27001/SOC 2/PCI DSS dihitung dari sinyal nyata — MFA per peran, enkripsi evidence, dual approval, rate limit; immutable audit ledger hash-chain `entry_hash=SHA-256(prev|payload)` + endpoint verify + deteksi tampering + ekspor SIEM ber-hash; klasifikasi data DLP per engagement dengan audit perubahan; retensi bukti sweep dry-run/exec; security self-test; SSRF guard webhook; komersial nyata kontrak/milestone/invoice draft→sent→paid, costing margin worklog×rate card, SLA tracking per klien dari TicketSLA; migrasi `0028_tahap11_security_commercial.py`, test `test_tahap11.py`; backend `170 passed, 1 skipped`; E2E 25 langkah; DRIFT `[]`. Blocker: WebAuthn/FIDO2 dan gateway pembayaran Xendit/Midtrans menunggu kredensial/perangkat).
- Tahap 12 — Fase 8: ✅ (observability nyata: `/api/platform/health` liveness, `/ready` readiness DB+evidence, `/metrics` Prometheus-style dari data; status platform backend DB/tenants/flags/backup; feature flags CRUD dengan default terdokumentasi; multi-tenancy shared schema `tenants` + `engagements.tenant_id` + penugasan; backup SQLite `VACUUM INTO` ber-checksum + restore drill deteksi checksum-mismatch; **fix kritis migrasi**: `PRAGMA foreign_keys=OFF` saat online migration agar rebuild tabel induk tidak menghapus data anak; command palette ⌘K di UI; dokumentasi ADR di `docs/ADR.md` lengkap dengan tabel blocker; i18n metadata id/en + target WCAG 2.2 AA; migrasi `0029_tahap12_platform.py`, test `test_tahap12.py`; backend `175 passed, 1 skipped`; E2E 25 langkah; DRIFT `[]`. Blocker infrastruktur: PostgreSQL PITR + object storage S3/R2, Sentry/APM, Celery/RQ menunggu keputusan penyedia).
