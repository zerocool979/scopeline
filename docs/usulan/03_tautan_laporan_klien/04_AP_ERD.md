# ERD Fitur 3 — Tautan Unduh Laporan Final

```mermaid
erDiagram
    ENGAGEMENTS ||--o{ REPORT_SHARE_LINKS : "memiliki"
    USERS ||--o{ REPORT_SHARE_LINKS : "membuat"
    REPORT_APPROVALS }o--|| ENGAGEMENTS : "final approval"
    REPORT_SHARE_LINKS }o--|| ENGAGEMENTS : "report_kind + fingerprint"

    REPORT_SHARE_LINKS {
        int id PK
        int engagement_id FK
        string report_kind
        string token
        string access_code_hash
        string approval_fingerprint
        datetime expires_at
        int max_downloads
        int download_count
        datetime revoked_at
        datetime last_downloaded_at
        int created_by_id FK
        datetime created_at
    }
```

## Kamus data `report_share_links`

| Kolom | Tipe | Null | Keterangan |
|---|---|---|---|
| `id` | integer | NO | Primary key |
| `engagement_id` | integer | NO | FK `engagements.id` CASCADE |
| `report_kind` | varchar(16) | NO | `pretest` / `retest` |
| `token` | varchar(64) | NO | Token acak unik untuk URL |
| `access_code_hash` | varchar(128) | NO | HMAC-SHA256 kode akses dengan `secret_key` |
| `approval_fingerprint` | varchar(64) | NO | Fingerprint laporan final saat link dibuat |
| `expires_at` | datetime | NO | Batas masa berlaku |
| `max_downloads` | integer | NO | Kuota unduhan |
| `download_count` | integer | NO | Jumlah unduhan sukses |
| `revoked_at` | datetime | YES | Waktu dicabut |
| `last_downloaded_at` | datetime | YES | Unduhan terakhir |
| `created_by_id` | integer | YES | FK `users.id` |
| `created_at` | datetime | NO | Waktu dibuat |

Link tidak menyimpan file laporan; isi dibuat ulang dari data final yang fingerprint-nya
cocok saat unduhan.
