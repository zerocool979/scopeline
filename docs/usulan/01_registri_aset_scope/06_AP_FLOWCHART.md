# Flowchart Fitur 1

## Alur Project Manager mengubah aset scope

```mermaid
flowchart TD
    A[PM membuka registri aset scope] --> B{aksi}
    B -->|Tambah| C[Validasi tipe domain/url/ip/cidr dan nilai]
    B -->|Ubah| C
    B -->|Hapus| D{aset dipakai finding?}
    C --> E{valid?}
    E -- tidak --> F[422 nilai/tipe invalid]
    E -- ya --> G{duplikat?}
    G -- ya --> H[409 aset sudah terdaftar]
    G -- tidak --> I[Simpan aset + AuditLog]
    D -- ya --> J[409 aset sedang dipakai]
    D -- tidak --> I
    I --> K{RoE sudah pernah disetujui?}
    K -- ya --> L[Reset approval RoE; engagement aktif -> draft; AuditLog]
    K -- tidak --> M[201/200/204 selesai]
    L --> M
```

## Alur Red Team membuat finding

```mermaid
flowchart TD
    A[Tester mengirim POST finding] --> B[Validasi role dan engagement aktif/RoE]
    B -->|gagal| C[403/409]
    B -->|lolos| D{Apakah engagement punya scope asset?}
    D -->|tidak| H[Buat finding legacy tanpa target]
    D -->|ya| E{target_asset_id/asset_id diisi?}
    E -- tidak --> F[422 target wajib dipilih]
    E -- ya --> G{aset ada dan milik engagement?}
    G -- tidak --> I[422 aset bukan milik engagement]
    G -- ya --> J{in_scope = true?}
    J -- tidak --> K[422 out of scope]
    J -- ya --> L[Simpan finding + finding_target_assets + AuditLog]
    H --> M[201 finding created]
    L --> M
```

Cabang gagal dan ditolak tetap menghasilkan status error eksplisit dan tidak
membuat finding/relasi target.
