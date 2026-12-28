# Rencana Implementasi SCOPELINE

Rencana ini menjadi urutan kerja sampai seluruh item `progres.md` dan
`Usulan_Fitur_SCOPELINE.md` selesai. Setiap tahap wajib memiliki implementasi
backend/UI/migrasi, test, commit, dan pembaruan status di `progres.md`.

## Prinsip

- Tidak menandai fitur selesai jika masih stub, hardcoded, atau belum diuji.
- Tidak menghapus data dan tidak melakukan deploy tanpa izin.
- Kredensial, layanan berbayar, atau keputusan desain besar dicatat sebagai
  blocker dan dikerjakan setelah keputusan tersedia.
- Dokumen REVIEW tidak tersedia; gap PM–AP disinkronkan berdasarkan model,
  migrasi, router, dan kontrak yang ada saat ini.

## Tahap

### Tahap 0 — Baseline Stabil
- Simpan kondisi kerja yang sudah berfungsi: core VAPT, migrasi 0001–0018,
  otomasi MoM→Action Item→Ticket, SLA sweep, remediation/regression otomatis,
  review sign-off, perbaikan IDOR/double approval/shadowing, UI yang tersambung.
- Verifikasi: pytest, migration drift, E2E jsdom.
- Commit baseline.

### Tahap 1 — Sinkronisasi PM–AP (ERD & Kontrak API)
- Petakan seluruh model/tabel dan router/endpoint aktual.
- Buat ERD dan kamus data kanonik di `docs/` serta kontrak API per area.
- Identifikasi dan perbaiki ketidaksesuaian nyata antara model, migrasi,
  schema, response, dan dokumentasi API.
- Tambah test kontrak/route yang mengunci kesesuaian.
- Commit dan update status di `progres.md`.

### Tahap 2 — Usulan Fitur 1: Registri Aset Scope dan Validasi Target Finding
- Tambah skema/migrasi aset scope dan relasi target finding.
- Endpoint registri aset scope dan validasi finding terhadap aset in-scope.
- Reset approval RoE saat daftar aset berubah.
- UI registri aset dan pemilihan target finding.
- Test validasi in-scope/out-of-scope/lintas engagement, audit, UI.
- Deliverable PM/AP: CR dampak/WBS, risk register, user story + test
  traceability, ERD, kontrak API, flowchart, estimasi jam konsisten.

### Tahap 3 — Usulan Fitur 2: Penjadwalan Penguji & Deteksi Bentrok
- Tambah tabel periode tidak tersedia dan perubahan `engagement_members`.
- Endpoint availability, cek bentrok, force override beralasan + audit,
  kalender beban penguji.
- UI kalender/peringatan bentrok.
- Test bentrok jadwal, override, audit, UI.
- Deliverable PM/AP.

### Tahap 4 — Usulan Fitur 3: Tautan Unduh Laporan Final Klien
- Tambah tabel link unduh final, token/kode akses, expiry, max download,
  revocation, audit.
- Endpoint create/list/revoke/public download tanpa akun klien.
- UI PM untuk membuat/mencabut link; klien mengunduh lewat halaman publik.
- Test expiry, kuota, kode akses, revoke, audit, UI.
- Deliverable PM/AP.

### Tahap 5 — Fase 0–1: Fondasi & Tata Kelola/Komunikasi
- Lengkapi gap kickoff, change request diff/apply/notify, decision immutable,
  MoM template/version, recurring meeting, signature, chat realtime,
  notification multi-channel, WebSocket/SSE.
- UI dan test tiap fitur.

### Tahap 6 — Fase 2: Tracker & Sumber Daya
- Program/portfolio, Gantt/milestone, Kanban WIP/swimlane, burndown/velocity,
  milestone gate, RAG/health/risk radar, executive feed, workload mingguan,
  skill matching, on-call, assignment history, delegation operasional.
- UI dan test.

### Tahap 7 — Fase 3: Finding & Evidence
- Template versioning + mapping standar, CVSS Threat/Environmental/custom score,
  PoC lengkap, evidence vault (checksum/scan/preview/version/retensi/log),
  duplicate/merge/split, false positive/accepted risk, relation graph,
  severity override approval.
- UI dan test.

### Tahap 8 — Fase 4: Retest & Remediation
- Remediation portal, retest planner, fix verification matrix lengkap,
  regression final-round otomatis, delta report tren/SLA.
- UI dan test.

### Tahap 9 — Fase 5: Reporting & Client Portal
- Report composer, multiple report kinds, live collaboration, exec summary auto,
  white-label, publishing pipeline, client portal nyata, acknowledgement/risk
  acceptance, ticket submission klien, guest reviewer, SSO/SCIM bila
  kredensial tersedia.
- UI dan test.

### Tahap 10 — Fase 6: Analitik & Integrasi
- Analytics nyata (heatmap, benchmark, predictive, dashboard builder, audit
  analytics/SIEM), webhook HMAC/retry/log, integrasi eksternal, API token,
  service account, OpenAPI/SDK, scheduler, scanner import, plugin.
- Blocker eksternal dicatat per item; adapter diuji dengan mock/local server.

### Tahap 11 — Fase 7: Keamanan & Komersial
- ABAC, MFA semua role/WebAuthn, session/SSO, DLP, KMS/BYOK, compliance mapping,
  immutable ledger, retention/DSR/consent, security self-test, commercial
  contracts/quote/invoice/costing/SLA contract.
- Blocker layanan berbayar dicatat; fitur lokal diuji.

### Tahap 12 — Fase 8: Platform & Skala
- Multi-tenant, Redis/S3/R2 adapter, async queue, vector/FTS search,
  observability, backup/DR, feature flags, i18n, A11y WCAG, density, command
  palette, dokumentasi/ADR.
- Blocker infrastruktur dicatat; komponen lokal diuji.

## Gate Per Tahap

1. Implementasi backend + UI + migrasi.
2. Test baru + seluruh test lama lulus.
3. Migration drift bersih (`test_drift.py` = `[]`).
4. E2E lulus bila UI terdampak.
5. Commit dengan pesan tahap.
6. Update `progres.md` (dan status deliverable usulan) hanya untuk item teruji.
