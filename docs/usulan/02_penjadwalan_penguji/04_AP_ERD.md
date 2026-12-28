# ERD Fitur 2 — Penjadwalan Penguji dan Bentrok

```mermaid
erDiagram
    USERS ||--o{ TESTER_UNAVAILABILITY : "mencatat"
    USERS ||--o{ ENGAGEMENT_MEMBERS : "anggota"
    ENGAGEMENTS ||--o{ ENGAGEMENT_MEMBERS : "memiliki"
    USERS ||--o{ ENGAGEMENT_MEMBERS : "added_by"
    ENGAGEMENTS ||--o{ TESTER_UNAVAILABILITY : "periode konflik"

    TESTER_UNAVAILABILITY {
        int id PK
        int user_id FK
        date start_date
        date end_date
        string period_type
        text reason
        int created_by_id FK
        datetime created_at
        datetime updated_at
    }

    ENGAGEMENT_MEMBERS {
        int engagement_id PK,FK
        int user_id PK,FK
        bool conflict_warning
        text conflict_override_reason
        text conflict_details
        int added_by_id FK
        datetime added_at
    }
```

## Kamus data

### `tester_unavailability`

| Kolom | Tipe | Null | Keterangan |
|---|---|---|---|
| `id` | integer | NO | Primary key |
| `user_id` | integer | NO | FK `users.id` CASCADE |
| `start_date` | date | NO | Awal periode tidak tersedia |
| `end_date` | date | NO | Akhir periode; wajib >= start |
| `period_type` | varchar(24) | NO | `leave`, `training`, `other_assignment`, `other` |
| `reason` | text | NO | Alasan |
| `created_by_id` | integer | YES | FK `users.id` |
| `created_at` / `updated_at` | datetime | NO | Timestamp |

### Perubahan `engagement_members`

| Kolom | Tipe | Null | Keterangan |
|---|---|---|---|
| `conflict_warning` | boolean | NO | Apakah penambahan memiliki konflik |
| `conflict_override_reason` | text | NO | Alasan force override |
| `conflict_details` | text | NO | JSON detail konflik saat penambahan |
| `added_by_id` | integer | YES | FK `users.id` |
| `added_at` | datetime | YES | Waktu penambahan |

Relasi `Engagement.members` tetap menggunakan `engagement_id` dan `user_id`;
`added_by_id` adalah FK kedua ke `users` sehingga ditetapkan `foreign_keys` eksplisit.
