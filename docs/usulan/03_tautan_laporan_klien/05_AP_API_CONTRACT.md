# Kontrak API — Fitur 3 Tautan Laporan Final Klien

Base path `/api`. Endpoint publik tidak memakai Bearer JWT.

## 1. POST `/api/engagements/{eid}/report-links`

Role: `lead` (Project Manager).
Request:
```json
{"report_kind":"pretest","expires_in_hours":24,"max_downloads":2,"access_code":"opsional-min-6"}
```
`expires_at` (ISO datetime) dapat menggantikan `expires_in_hours`.
Response `201` (`ReportLinkCreatedOut`):
```json
{"id":1,"engagement_id":2,"report_kind":"pretest","token":"...",
 "expires_at":"2026-01-02T00:00:00","max_downloads":2,"download_count":0,
 "revoked_at":null,"last_downloaded_at":null,"created_by_id":4,"created_at":"...",
 "share_url":"/share.html?token=...","access_code":"..."}
```
Status: `201`, `403` bukan lead, `409` laporan belum disetujui final / tidak aktif,
`422` expiry kosong, expiry lampau, kode < 6, max invalid.
Efek: AuditLog `report_link_created`; plaintext kode hanya dikembalikan sekali.

## 2. GET `/api/engagements/{eid}/report-links`

Role: `lead` atau `reviewer`.
Response `200`: array `ReportLinkOut` (tanpa access code; menyertakan `share_url`).
Status: `200`, `401`, `403`, `404`.

## 3. DELETE `/api/engagements/{eid}/report-links/{lid}`

Role: `lead`.
Response `204`. Status: `204`, `401`, `403`, `404`.
Efek: set `revoked_at`; AuditLog `report_link_revoked` (idempoten bila sudah dicabut).

## 4. POST `/api/public/report-links/{token}/download?format=docx|pdf`

Role: publik, tanpa akun. Request:
```json
{"access_code":"..."}
```
Response `200`: file DOCX/PDF final (`Content-Disposition: attachment`).
Status:
- `403` kode akses salah
- `404` token tidak ditemukan
- `409` fingerprint laporan berubah atau approval final tidak berlaku
- `410` tautan dicabut / kedaluwarsa / kuota unduhan habis
- `503` PDF diminta tetapi `ENABLE_PDF=0` atau LibreOffice tidak tersedia

Efek sukses: `download_count += 1`, `last_downloaded_at`, AuditLog
`report_link_downloaded`.

## Halaman publik

`GET /share.html?token={token}` menampilkan form kode akses + format; `share.js`
memanggil endpoint download di atas. Halaman tidak memerlukan login.
