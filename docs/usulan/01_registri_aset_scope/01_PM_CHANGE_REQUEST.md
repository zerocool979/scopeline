# Change Request — Registri Aset Scope dan Validasi Target Finding

- ID: CR-USULAN-01
- Pemohon: Project Manager
- Area: Kepatuhan RoE dan integritas data finding
- Status: Disetujui untuk implementasi
- Urutan pengerjaan: backend/migrasi → test → UI → E2E → dokumentasi

## Ringkasan perubahan

Project Manager dapat mendaftarkan aset target (domain, URL, IP, CIDR) dengan status
in scope/out of scope. Perubahan daftar aset membatalkan approval RoE. Red Team wajib
memilih aset in-scope saat membuat finding; server menolak target yang tidak dipilih,
out of scope, atau milik engagement lain. Tidak ada pemindaian dalam fitur ini.

## Dampak ke scope

| Aspek | Sebelum | Sesudah |
|---|---|---|
| Inventaris target | `assets` generik tanpa validasi target finding | Registry `scope_assets` dengan tipe domain/url/ip/cidr dan status scope |
| Finding | Tidak menyimpan target aset | `finding_target_assets` menyimpan target; response finding memuat `target_asset` |
| RoE | Perubahan scope/RoE via engagement membatalkan approval | Perubahan daftar aset scope juga membatalkan approval RoE dan mengembalikan engagement aktif ke draft |
| Validasi | Finding dapat dibuat tanpa target | Jika registry aktif, target wajib dipilih, harus milik engagement, dan harus in-scope |

## Dampak ke WBS

| ID | Task | PIC | Jam |
|---|---|---|---:|
| T1 | Analisis kebutuhan, change request, dampak scope/WBS/jadwal | PM | 2 |
| T1 | Analisis kebutuhan dan review kontrak | AP | 1 |
| T2 | ERD, kamus data, dan relasi tabel baru | AP | 2 |
| T3 | Kontrak API, role, status code, error matrix | AP | 3 |
| T4 | Backend, model, migrasi `0019_scope_assets.py`, validasi | AP | 5 |
| T5 | UI registri aset scope dan pemilih target finding | PM | 2 |
| T6 | Test backend, test kontrak, QA, E2E | PM | 1 |
| T6 | Test backend, test kontrak, QA | AP | 2 |
| T7 | Flowchart, traceability, risk register, review akhir | PM | 2 |
| T7 | Flowchart, konsistensi ERD/API, review akhir | AP | 1 |
| **Total** |  | **PM 7h + AP 14h** | **21** |

## Dampak ke jadwal

| Sebelum | Sesudah |
|---|---|
| Tidak ada task dan estimasi khusus fitur ini | 3 hari kerja; Hari 1 analisis + ERD + kontrak API (6h), Hari 2 backend + migrasi + test (8h), Hari 3 UI + QA + dokumentasi + review (7h) |

Ketergantungan: CR disetujui → kontrak API/ERD → migrasi + backend → test → UI → E2E.
Total PM 7 jam dan AP 14 jam wajib sama dengan `07_AP_ESTIMASI.md`.

## Acceptance criteria

- PM dapat CRUD aset scope domain/URL/IP/CIDR.
- Perubahan aset membatalkan approval RoE dan mengembalikan engagement aktif ke draft.
- Finding ditolak bila target tidak dipilih saat registry aktif, out of scope, atau
  milik engagement lain.
- Finding valid menyimpan target dan mengembalikannya di response.
- Semua test backend/E2E lulus dan migrasi bersih.
