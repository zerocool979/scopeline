# User Story dan Traceability Matrix — Fitur 3

| ID | Sebagai | Saya ingin | Agar | Prioritas MoSCoW | Acceptance Criteria |
|---|---|---|---|---|---|
| US-01 | Project Manager | membuat tautan unduh final setelah approval ganda | klien dapat mengunduh tanpa akun | Must | Hanya lead; belum approval → 409; link berisi token, expiry, max download, access code |
| US-02 | Klien | mengunduh dengan kode akses | laporan hanya bisa diakses pemegang kode | Must | Kode salah → 403; kode benar → 200 DOCX; kode tersimpan HMAC |
| US-03 | Project Manager | mengatur masa berlaku, kuota, dan mencabut link | distribusi terkendali | Must | Expired/revoked/quota → 410; revoke 204 |
| US-04 | Auditor | melihat create/download/revoke di audit | distribusi dapat ditelusuri | Should | AuditLog memuat `report_link_created`, `report_link_downloaded`, `report_link_revoked` |
| US-05 | Project Manager | mengelola tautan lewat UI | tidak perlu API manual | Should | Halaman `#/engagements/:id/report-links` menampilkan form/daftar status |
| US-06 | Klien | membuka tautan dan memasukkan kode di halaman publik | tidak perlu instalasi/akun | Should | `/share.html?token=...` menampilkan form kode dan format |

## Traceability Matrix

| Test Case | User Story | Test | Status |
|---|---|---|---|
| TC-01 | US-01 | `backend/tests/test_report_links.py::test_report_link_create_requires_approval_and_role` | ✅ |
| TC-02 | US-02 | `backend/tests/test_report_links.py::test_report_link_download_quota_revoke_expiry_and_audit` | ✅ |
| TC-03 | US-03 | `backend/tests/test_report_links.py::test_report_link_download_quota_revoke_expiry_and_audit` | ✅ |
| TC-04 | US-04 | `backend/tests/test_report_links.py::test_report_link_download_quota_revoke_expiry_and_audit` | ✅ |
| TC-05 | US-05 | `e2e/ui.test.js` — langkah UI ketersediaan & kalender beban (navigasi halaman tautan laporan) | ✅ |
| TC-06 | US-06 | `/share.html` + `/share.js`; validasi API publik di `test_report_links.py` | ✅ |
