# ERD Fitur 1 — Registri Aset Scope dan Validasi Target Finding

Dokumen ini melengkapi `docs/ERD.md` dan `docs/DATA_DICTIONARY.md` setelah migrasi
`0019_scope_assets.py`.

```mermaid
erDiagram
    ENGAGEMENTS ||--o{ SCOPE_ASSETS : "memiliki"
    USERS ||--o{ SCOPE_ASSETS : "membuat"
    FINDINGS ||--|| FINDING_TARGET_ASSETS : "memilih"
    SCOPE_ASSETS ||--o{ FINDING_TARGET_ASSETS : "digunakan"
    USERS ||--o{ FINDING_TARGET_ASSETS : "membuat"

    SCOPE_ASSETS {
        int id PK
        int engagement_id FK
        string asset_type
        string value
        bool in_scope
        text notes
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }

    FINDING_TARGET_ASSETS {
        int id PK
        int finding_id FK
        int scope_asset_id FK
        int created_by_id FK
        datetime created_at
    }
```

## Kamus data tabel baru

### `scope_assets`

| Kolom | Tipe | Null | Keterangan |
|---|---|---|---|
| `id` | integer | NO | Primary key |
| `engagement_id` | integer | NO | FK `engagements.id` ON DELETE CASCADE |
| `asset_type` | varchar(16) | NO | `domain`, `url`, `ip`, `cidr` |
| `value` | varchar(512) | NO | Nilai aset ternormalisasi |
| `in_scope` | boolean | NO | Status in scope/out of scope |
| `notes` | text | NO | Catatan opsional |
| `created_by_id` | integer | YES | FK `users.id` |
| `created_at` | datetime | NO | Waktu dibuat |
| `updated_at` | datetime | NO | Waktu diubah |

Constraint unik: `(engagement_id, asset_type, value)`.

### `finding_target_assets`

| Kolom | Tipe | Null | Keterangan |
|---|---|---|---|
| `id` | integer | NO | Primary key |
| `finding_id` | integer | NO | FK `findings.id` ON DELETE CASCADE, unik |
| `scope_asset_id` | integer | NO | FK `scope_assets.id` ON DELETE RESTRICT |
| `created_by_id` | integer | YES | FK `users.id` |
| `created_at` | datetime | NO | Waktu dibuat |

Hubungan ini menjaga integritas target finding dan mencegah penghapusan aset yang
sudah dipakai.
