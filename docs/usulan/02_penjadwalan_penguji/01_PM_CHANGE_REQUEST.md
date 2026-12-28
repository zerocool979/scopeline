# Change Request — Penjadwalan Penguji dan Deteksi Bentrok Penugasan

- ID: CR-USULAN-02
- Pemohon: Project Manager
- Area: Pengelolaan sumber daya tim
- Status: Disetujui untuk implementasi
- Urutan: backend/migrasi → test → UI → E2E → dokumentasi

## Ringkasan perubahan

Penguji dapat mencatat periode tidak tersedia (cuti, pelatihan, tugas lain). Saat
Project Manager menambahkan penguji ke engagement, sistem memeriksa bentrok dengan
periode tidak tersedia, keanggotaan engagement lain yang beririsan, dan assignment
lain. Konflik dapat dipaksa dengan `force=true` + `override_reason` yang dicatat di
audit log dan metadata keanggotaan. PM dapat melihat kalender beban per penguji.

## Dampak ke scope

| Aspek | Sebelum | Sesudah |
|---|---|---|
| Ketersediaan penguji | Tidak ada tabel/endpoint | Tabel `tester_unavailability` dan endpoint `/availability` |
| `engagement_members` | Hanya `(engagement_id, user_id)` | Ditambah `conflict_warning`, `conflict_override_reason`, `conflict_details`, `added_by_id`, `added_at` |
| Penambahan anggota | Tidak memeriksa jadwal | Cek bentrok otomatis untuk penguji baru; 409 bila bentrok tanpa force; 422 bila force tanpa alasan |
| Kalender PM | Tidak ada | `GET /api/engagements/{eid}/workload-calendar` |
| Audit | Tidak ada khusus override | `availability_created`, `availability_deleted`, `member_conflict_override` |

## Dampak ke WBS

| ID | Task | PIC | Jam |
|---|---|---|---:|
| T1 | Analisis kebutuhan, change request, dampak scope/WBS/jadwal | PM | 2 |
| T1 | Analisis kebutuhan dan review kontrak | AP | 1 |
| T2 | ERD, kamus data, perubahan `engagement_members` | AP | 2 |
| T3 | Kontrak API, role, status code, error matrix | AP | 2 |
| T4 | Backend, model, migrasi `0020_tester_scheduling.py`, conflict engine | AP | 5 |
| T5 | UI ketersediaan, kalender beban, prompt override bentrok | PM | 3 |
| T6 | Test backend/QA/E2E | PM | 1 |
| T6 | Test backend dan verifikasi kontrak | AP | 2 |
| T7 | Flowchart, traceability, risk register, review akhir | PM | 1 |
| T7 | Flowchart, konsistensi ERD/API, review akhir | AP | 1 |
| **Total** |  | **PM 7h + AP 13h** | **20** |

## Dampak ke jadwal

| Sebelum | Sesudah |
|---|---|
| Tidak ada task penjadwalan/konflik | 3 hari kerja: Hari 1 analisis + ERD + kontrak API (7h), Hari 2 backend + migrasi + test AP (7h), Hari 3 UI + QA PM + review (6h) |

## Acceptance criteria

- Penguji dapat membuat/melihat/menghapus periode tidak tersedia miliknya.
- PM dapat melihat ketersediaan pengguna lain dan kalender beban per penguji.
- Penambahan penguji yang bentrok menghasilkan 409 dan detail bentrok.
- Override hanya boleh dengan alasan dan tercatat di AuditLog serta metadata.
- Test scheduling, regression, migration drift, dan E2E lulus.
