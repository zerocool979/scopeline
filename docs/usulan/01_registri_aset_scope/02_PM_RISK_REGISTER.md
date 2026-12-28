# Risk Register — Fitur 1 Registri Aset Scope

| ID | Risiko | Likelihood (1–5) | Impact (1–5) | Skor | Level | Pemilik | Mitigasi | Status |
|---|---|---:|---:|---:|---|---|---|---|
| R-01 | Finding dibuat pada aset out-of-scope karena validasi hanya di UI | 3 | 5 | 15 | High | Project Manager | Validasi wajib di server `_resolve_target_asset`; test out-of-scope dan cross-engagement | Open → ditutup setelah test lulus |
| R-02 | Approval RoE tetap aktif setelah daftar aset berubah | 4 | 4 | 16 | High | Project Manager / Analis Program | Reset approval RoE di create/update/delete aset; test status engagement kembali draft | Open → ditutup setelah test lulus |
| R-03 | Ketidaksesuaian relasi ERD, model, migrasi, dan kontrak API | 2 | 4 | 8 | Medium | Analis Program | Migration drift test, `test_docs_contract.py`, review ERD/API | Open → ditutup setelah CI test lulus |
| R-04 | Aset yang sudah dipakai finding terhapus sehingga histori hilang | 2 | 4 | 8 | Medium | Project Manager | FK `finding_target_assets.scope_asset_id` `RESTRICT` + penolakan delete 409 | Open → ditutup setelah test lulus |
