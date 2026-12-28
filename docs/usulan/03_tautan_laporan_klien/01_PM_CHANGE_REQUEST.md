# Change Request — Tautan Unduh Laporan Final untuk Klien

- ID: CR-USULAN-03
- Pemohon: Project Manager
- Area: Keamanan distribusi laporan
- Status: Disetujui untuk implementasi
- Urutan: backend/migrasi → test → UI → halaman publik → E2E → dokumentasi

## Ringkasan perubahan

Setelah laporan final disetujui Project Manager dan Engineer-Head Offensive Security,
PM dapat membuat tautan unduh untuk klien dengan masa berlaku, batas jumlah unduhan,
dan kode akses terpisah. Tautan dapat dicabut kapan saja. Klien tidak memerlukan akun.
Setiap pembuatan, unduhan, dan pencabutan tautan tercatat di AuditLog.

## Dampak ke scope

| Aspek | Sebelum | Sesudah |
|---|---|---|
| Distribusi laporan | Hanya user yang login dapat mengunduh | Link publik `/share.html?token=...` + kode akses tanpa akun |
| Kontrol akses | Membership aplikasi | Token acak, HMAC hash kode akses, expiry, kuota unduhan, revoke |
| Integritas laporan | Approval fingerprint saat export | Link menyimpan fingerprint approval; perubahan laporan menolak unduhan |
| Audit | `report_exported` untuk user login | `report_link_created`, `report_link_downloaded`, `report_link_revoked` |
| UI | Hanya unduh laporan | Halaman PM kelola tautan + halaman publik unduh klien |

## Dampak ke WBS

| ID | Task | PIC | Jam |
|---|---|---|---:|
| T1 | Analisis kebutuhan, change request, dampak scope/WBS/jadwal | PM | 1 |
| T1 | Analisis kebutuhan dan review kontrak | AP | 1 |
| T2 | ERD, kamus data, relasi tabel link | AP | 1 |
| T3 | Kontrak API, role, status code, error matrix | AP | 2 |
| T4 | Backend, model, migrasi `0021_report_share_links.py`, token/kode/expiry/audit | AP | 5 |
| T5 | UI PM kelola tautan + halaman publik klien | PM | 3 |
| T6 | Test backend/QA/E2E | PM | 1 |
| T6 | Test backend dan verifikasi kontrak | AP | 2 |
| T7 | Flowchart, traceability, risk register, review akhir | PM | 1 |
| T7 | Flowchart, konsistensi ERD/API, review akhir | AP | 1 |
| **Total** |  | **PM 6h + AP 12h** | **18** |

## Dampak ke jadwal

| Sebelum | Sesudah |
|---|---|
| Tidak ada mekanisme distribusi final ke klien | 3 hari kerja × 6 jam: Hari 1 analisis + ERD + kontrak (6h), Hari 2 backend + migrasi + review (6h), Hari 3 UI + halaman publik + QA + dokumentasi (6h) |

## Acceptance criteria

- Link hanya dibuat oleh `lead` dan hanya jika laporan final sudah disetujui ganda.
- Kode akses tidak disimpan plaintext; kode salah → 403.
- Expired/revoked/quota habis → 410.
- Perubahan laporan setelah link dibuat → 409 dan minta link baru.
- Unduhan sukses menaikkan counter; audit tercatat untuk create/download/revoke.
- Test backend, migration drift, dan E2E lulus.
