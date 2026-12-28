# Flowchart Fitur 3

## Pembuatan tautan oleh Project Manager

```mermaid
flowchart TD
    A[PM membuka halaman Tautan Laporan Klien] --> B[Isi kind, expiry, max download, kode opsional]
    B --> C[POST report-links]
    C --> D{role lead?}
    D -- tidak --> E[403]
    D -- ya --> F[Ambil approval fingerprint final]
    F --> G{lead + reviewer approved?}
    G -- tidak --> H[409]
    G -- ya --> I{expiry valid & future?}
    I -- tidak --> J[422]
    I -- ya --> K[Generate token + HMAC access code]
    K --> L[Simpan link + AuditLog created]
    L --> M[201 tampil URL + kode sekali]
```

## Unduhan klien tanpa akun

```mermaid
flowchart TD
    A[Klien buka /share.html?token=...] --> B[Input kode akses + format]
    B --> C[POST /api/public/report-links/token/download]
    C --> D{token ditemukan?}
    D -- tidak --> E[404]
    D -- ya --> F{revoked / expired / quota habis?}
    F -- ya --> G[410]
    F -- tidak --> H{kode HMAC cocok?}
    H -- tidak --> I[403]
    H -- ya --> J{fingerprint laporan masih sama & approval berlaku?}
    J -- tidak --> K[409 minta link baru]
    J -- ya --> L[Generate DOCX/PDF final]
    L --> M[download_count++ + AuditLog downloaded]
    M --> N[200 file]
```
