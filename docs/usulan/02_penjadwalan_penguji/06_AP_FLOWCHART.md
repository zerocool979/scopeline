# Flowchart Fitur 2

## Pencatatan ketersediaan

```mermaid
flowchart TD
    A[Penguji membuka halaman Ketersediaan] --> B[Isi start, end, jenis, alasan]
    B --> C{end >= start?}
    C -- tidak --> D[422 validasi]
    C -- ya --> E[Simpan tester_unavailability + AuditLog]
    E --> F[201 tampil di daftar]
    F --> G[Penguji/lead dapat menghapus]
```

## Penambahan anggota dan deteksi bentrok

```mermaid
flowchart TD
    A[PM/reviewer menyimpan daftar anggota] --> B[Hitung anggota baru]
    B --> C{role = tester?}
    C -- bukan --> H[Langsung tambahkan]
    C -- ya --> D[Cek overlap unavailability + engagement lain + assignment]
    D --> E{ada konflik?}
    E -- tidak --> H
    E -- ya --> F{force=true?}
    F -- tidak --> G[409 tampilkan daftar bentrok]
    F -- ya --> I{override_reason diisi?}
    I -- tidak --> J[422 alasan wajib]
    I -- ya --> K[Simpan metadata konflik + AuditLog override]
    K --> H
    H --> L[200 daftar anggota + notes penguji]
```
