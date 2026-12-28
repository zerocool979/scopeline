# Kontrak API — Fitur 1 Registri Aset Scope

Base path: `/api`. Autentikasi: Bearer JWT. Error: `{"detail":"..."}`.

## 1. GET `/api/engagements/{eid}/scope-assets`

Role: semua member engagement. Query: `in_scope: bool?`, `asset_type: domain|url|ip|cidr?`.

Response `200`: array `ScopeAssetOut`:
```json
[{"id": 1, "engagement_id": 2, "asset_type": "domain", "value": "app.example.test",
  "in_scope": true, "notes": "", "created_by_id": 4,
  "created_at": "2026-01-01T00:00:00", "updated_at": "2026-01-01T00:00:00"}]
```
Status: `200`, `401`, `403`, `404` (engagement tidak dapat diakses).

## 2. POST `/api/engagements/{eid}/scope-assets`

Role: `lead` (Project Manager). Request:
```json
{"asset_type": "domain", "value": "app.example.test", "in_scope": true, "notes": "target utama"}
```
Response `201`: `ScopeAssetOut`. Efek: menormalkan nilai; membuat AuditLog;
membatalkan approval RoE; engagement aktif kembali `draft`; AuditLog `roe_approval_reset`.
Status: `201`, `403` (bukan PM), `409` (duplikat/engagement selesai), `422` (tipe/nilai invalid).

## 3. GET `/api/engagements/{eid}/scope-assets/{aid}`

Role: semua member. Response `200`: `ScopeAssetOut`.
Status: `200`, `401`, `404` (tidak ada atau milik engagement lain).

## 4. PATCH `/api/engagements/{eid}/scope-assets/{aid}`

Role: `lead`. Request field opsional: `asset_type`, `value`, `in_scope`, `notes`.
Response `200`: `ScopeAssetOut`.
Status: `200`, `403`, `404`, `409` (duplikat/engagement selesai), `422` (nilai invalid).
Efek perubahan: AuditLog `scope_asset_updated` dan reset approval RoE.

## 5. DELETE `/api/engagements/{eid}/scope-assets/{aid}`

Role: `lead`. Response `204` tanpa body.
Status: `204`, `403`, `404`, `409` (aset sudah dipakai finding atau engagement selesai).
Efek: AuditLog `scope_asset_deleted`; reset approval RoE.

## 6. Perubahan POST `/api/engagements/{eid}/findings`

Role: `tester`. Field baru: `target_asset_id: int | null` (alias kompatibel:
`asset_id`). Jika engagement memiliki aset scope, field ini wajib.

Request tambahan:
```json
{"title":"SQLi","description":"...","impact":"...","recommendation":"...",
 "cvss_vector":"CVSS:4.0/...","target_asset_id": 12}
```
Response `201` memuat `target_asset_id` dan `target_asset`:
```json
{"id": 21, "code": "F-001", "target_asset_id": 12,
 "target_asset": {"id": 12, "asset_type": "domain", "value": "app.example.test", "in_scope": true}}
```
Status: `201`, `403` (bukan tester), `409` (engagement tidak aktif/RoE belum disetujui),
`422` (target tidak dipilih saat registry aktif; aset out-of-scope; aset milik engagement lain).

## Error matrix

| Kondisi | Status | Pesan |
|---|---:|---|
| Bukan PM untuk mutasi aset | 403 | Role tidak diizinkan |
| Duplikat `(engagement_id, asset_type, value)` | 409 | Aset scope sudah terdaftar |
| Domain/URL/IP/CIDR invalid | 422 | Pesan validasi tipe aset |
| Aset dipakai finding | 409 | Aset scope sudah digunakan oleh finding |
| Finding tanpa target saat registry aktif | 422 | Aset target in-scope wajib dipilih |
| Target out-of-scope | 422 | Aset target berada di luar scope |
| Target milik engagement lain | 422 | Aset target bukan milik engagement ini |
