# User Story dan Traceability Matrix — Fitur 1

## User Stories

| ID | Sebagai | Saya ingin | Agar | Prioritas MoSCoW | Acceptance Criteria |
|---|---|---|---|---|---|
| US-01 | Project Manager | mengelola aset scope domain/URL/IP/CIDR dengan status in/out scope | target pengujian terdokumentasi | Must | CRUD berhasil; tipe/nilai invalid ditolak 422; duplikat 409; non-PM 403 |
| US-02 | Project Manager | perubahan daftar aset membatalkan approval RoE | tidak ada pengujian pada scope yang belum disetujui | Must | Create/update/delete aset mengosongkan approval RoE; engagement aktif kembali draft |
| US-03 | Tester | memilih aset in-scope saat membuat finding | finding terikat pada target yang sah | Must | Tanpa target (registry aktif) 422; out-of-scope 422; aset engagement lain 422; in-scope 201 |
| US-04 | Reviewer/PM | melihat target aset pada response finding | audit dan laporan tahu target pengujian | Must | `target_asset_id` dan `target_asset` ada di response create/get |
| US-05 | Auditor | melihat jejak perubahan aset dan reset RoE | perubahan dapat ditelusuri | Should | AuditLog mencatat `scope_asset_*` dan `roe_approval_reset` |
| US-06 | Project Manager | mengelola registry dan memilih target lewat UI | alur tidak bergantung API manual | Should | Halaman registri aset dan selector target finding tersedia |

## Traceability Matrix

| Test Case | User Story | Test | Jenis | Status |
|---|---|---|---|---|
| TC-01 | US-01 | `backend/tests/test_scope_assets.py::test_scope_asset_crud_and_roe_reset` | API | ✅ |
| TC-02 | US-02 | `backend/tests/test_scope_assets.py::test_scope_asset_crud_and_roe_reset` | API | ✅ |
| TC-03 | US-03 | `backend/tests/test_scope_assets.py::test_scope_asset_validation_and_finding_target` | API | ✅ |
| TC-04 | US-04 | `backend/tests/test_scope_assets.py::test_scope_asset_validation_and_finding_target` | API | ✅ |
| TC-05 | US-03 | `backend/tests/test_scope_assets.py::test_scope_asset_validation_and_finding_target` (alias `asset_id`) | API | ✅ |
| TC-06 | US-05 | `backend/tests/test_scope_assets.py::test_scope_asset_crud_and_roe_reset` (audit check) | API | ✅ |
| TC-07 | US-06 | `e2e/ui.test.js` — langkah UI registri aset scope | UI/E2E | ✅ |
