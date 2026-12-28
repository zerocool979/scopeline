# Kontrak API — Fitur 2 Penjadwalan Penguji

Base path `/api`, Bearer JWT.

## 1. GET `/api/availability?user_id={uid}`

Role: semua user untuk miliknya; `lead` untuk user lain.
Response `200`: array `AvailabilityOut`.
Status: `200`, `401`, `403` (non-lead melihat user lain).

## 2. POST `/api/availability`

Role: semua user (mencatat untuk diri sendiri).
Request:
```json
{"start_date":"2026-02-01","end_date":"2026-02-03","period_type":"training","reason":"Pelatihan"}
```
Response `201`: `AvailabilityOut`. Status: `201`, `401`, `422` (tanggal terbalik/tipe invalid).
Efek: AuditLog `availability_created`.

## 3. DELETE `/api/availability/{aid}`

Role: pemilik atau `lead`.
Response `204`. Status: `204`, `401`, `403`, `404`.

## 4. GET `/api/engagements/{eid}/workload-calendar`

Role: `lead` atau `reviewer`.
Response `200`:
```json
{"engagement_id":2,"engagement_name":"...","start_date":"...","end_date":"...",
 "users":[{"user_id":3,"username":"tester","full_name":"Tester","role":"tester","is_member":true,
   "unavailability":[{"id":1,"period_type":"leave","start_date":"...","end_date":"...","reason":"..."}],
   "engagements":[{"id":2,"name":"...","client":"...","start_date":"...","end_date":"...","status":"active"}],
   "conflicts":[{"type":"unavailability","id":1,"start_date":"...","end_date":"..."}]}]}
```
Status: `200`, `401`, `403`, `404`.

## 5. Perubahan PUT `/api/engagements/{eid}/members`

Role: `lead` atau `reviewer`.
Request:
```json
{"user_ids":[3,4,5],"force":false,"override_reason":""}
```
Perilaku:
- Anggota baru berrole `tester` diperiksa terhadap `tester_unavailability`, membership
  engagement lain yang beririsan, dan assignment lain yang due date-nya berada dalam periode.
- Konflik tanpa `force`: `409` dengan detail `Bentrok jadwal untuk anggota baru: ...`.
- `force=true` tanpa `override_reason`: `422`.
- `force=true` dengan alasan: `200`; metadata `conflict_warning`, `conflict_override_reason`,
  `conflict_details`, `added_by_id`, `added_at` disimpan; AuditLog `member_conflict_override`.
- Anggota existing dipertahankan metadata-nya; anggota yang dihapus dari daftar akan
  dihapus dari tabel asosiasi.
