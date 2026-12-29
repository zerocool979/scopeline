# ADR — Keputusan Arsitektur SCOPELINE

Kumpulan keputusan arsitektur penting beserta konteks dan konsekuensinya.
Diperbarui seiring perkembangan proyek (Tahap 12, dokumen `progres.md`).

## ADR-001 — Backend FastAPI + SQLAlchemy + SQLite/PostgreSQL

**Konteks:** Platform manajemen engagement VAPT butuh API cepat, typed, dan mudah
di-deploy (termasuk serverless di Vercel).

**Keputusan:** FastAPI + SQLAlchemy 2.x. SQLite untuk lokal/CI, PostgreSQL untuk
produksi (`DATABASE_URL`). Alembic untuk migrasi; setiap fitur wajib punya
migrasi + test drift bersih.

**Konsekuensi:** Admin bawaan Django tidak tersedia (UI dibangun sendiri);
migrasi SQLite memakai batch mode untuk perubahan constraint.

## ADR-002 — Frontend vanilla JS + jsdom E2E

**Konteks:** UI SPA sederhana tanpa build step; pengujian E2E harus berjalan di CI
tanpa browser penuh.

**Keputusan:** `app.js` vanilla (helper `h()`), CSS tema; E2E jsdom menjalankan
`app.js` asli terhadap server sungguhan (`e2e/run.sh`, 25 langkah).

**Konsekuensi:** Tidak ada CRDT/Y.js asli untuk live-editing (fitur
`live_collab` berupa flag; editor kolaboratif memakai polling komentar).
Keputusan lanjutan menunggu kebutuhan nyata multi-editor simultan.

## ADR-003 — Peran & otorisasi

**Konteks:** Lima peran dari analisis sistem: admin, lead (PM), tester (Red Team),
reviewer (Head Offensive), writer (Technical Writer).

**Keputusan:** RBAC di `deps.py` (STAFF/REVIEWERS/WRITERS/TEXT_EDITORS) +
guard empat mata pada approval penting (RoE, laporan, override severity).
ABAC praktis: akses engagement hanya untuk anggota; writer tidak melihat
bukti mentah; klasifikasi data per engagement (public/internal/confidential/
restricted) mengubah metadata & audit.

**Konsekuensi:** Field-level permission granular (per kolom) belum; kebutuhan
berikutnya dapat memakai klasifikasi + clearance per pengguna.

## ADR-004 — Keamanan: MFA TOTP, enkripsi, rantai audit

**Konteks:** Data engagement sangat sensitif (temuan, bukti, laporan klien).

**Keputusan:**
- MFA TOTP wajib lead & reviewer; secret disimpan terenkripsi Fernet.
- Evidence dienkripsi at-rest (file atau DB, `EVIDENCE_IN_DB=1` di Vercel).
- Log audit dirantai hash (`entry_hash = SHA-256(prev|payload)`) dengan
  endpoint verifikasi dan deteksi tampering.
- Webhook outbound: rahasia terenkripsi, HMAC-SHA256 signature, retry + log;
  SSRF guard memblokir host privat (`WEBHOOK_ALLOW_PRIVATE` untuk uji).

**Konsekuensi:** WebAuthn/FIDO2 dan SSO OIDC/SAML menunggu kredensial
eksternal (blocker di `progres.md`).

## ADR-005 — Otomasi lintas-router di automation_service

**Konteks:** Aturan otomatis (MoM→tiket, remediation, regression, SLA) awalnya
tersebar di beberapa router dan mudah inkonsisten.

**Keputusan:** Satu modul `automation_service.py`; router memanggil fungsi
idempoten (`ensure_*`, `upsert_*`, `sla_sweep`).

**Konsekuensi:** Perubahan aturan cukup di satu tempat; unit test
`test_automation.py` mengunci perilaku.

## ADR-006 — Multi-tenancy shared-schema + tenant_id

**Konteks:** Satu instansi melayani beberapa organisasi klien.

**Keputusan:** Tabel `tenants` + kolom `engagements.tenant_id` (shared schema).
Isolasi penuh per tenant menunggu kebutuhan nyata; untuk sekarang tenant
adalah atribut organisasi (laporan/portal tetap scoped per engagement).

**Konsekuensi:** Query lintas-tenant mudah (benchmark portofolio); isolasi
ketat berikutnya dapat menambah filter `tenant_id` di `accessible_engagements`.

## ADR-007 — Observability & backup

**Konteks:** Hosting Vercel tanpa disk persisten; butuh probe dan backup.

**Keputusan:** `/api/platform/health` (liveness), `/ready` (DB + evidence dir),
`/metrics` (Prometheus text dari DB). Backup: VACUUM INTO SQLite ber-checksum
+ restore drill; PostgreSQL memakai PITR eksternal (blocker infrastruktur).

**Konsekuensi:** Metrik aplikasi (bukan metrik proses); tracing/error tracking
eksternal (Sentry dkk.) menunggu keputusan penyedia.

## ADR-008 — Feature flags

**Konteks:** Fitur baru (portal, webhook, scanner) perlu peluncuran bertahap.

**Keputusan:** Tabel `feature_flags` + endpoint admin; `DEFAULT_FLAGS`
mendokumentasikan kunci standar.

**Konsekuensi:** Flag dibaca per request; caching bisa ditambah bila latensi
menjadi masalah.

## Hal terbuka (blocker menunggu keputusan/kredensial)

| Item | Penundaan |
|---|---|
| SSO OIDC/SAML + SCIM | Kredensial IdP klien |
| WebAuthn/FIDO2 | Perangkat authenticator + pustaka |
| Gateway pembayaran (Xendit/Midtrans) | Akun merchant & kredensial API |
| Jira/Slack/GitHub/SIEM | Kredensial workspace klien |
| PostgreSQL PITR + object storage (S3/R2) | Infrastruktur produksi |
| Sentry/APM | Keputusan penyedia observability |
