# Usulan Fitur Baru SCOPELINE

**Dokumen Usulan**

Manajemen Engagement Penetration Testing

Untuk: Project Manager (PM) dan Analis Program (AP) kelompok SCOPELINE

---

## 1. Ketentuan Umum

Dokumen ini memuat tiga fitur baru yang diusulkan untuk SCOPELINE. Latar belakang lengkap dan kriteria penilaian tetap mengacu pada dokumen REVIEW kelompok.

1. Kerjakan ketiga fitur yang diusulkan dalam dokumen ini.
2. Urutan pengerjaan dan pembagian tugas ditetapkan bersama oleh PM dan AP, lalu dicatat dalam change request.
3. Kerjakan setelah gap PM–AP diperbaiki, karena fitur baru dirancang di atas ERD dan kontrak API yang sudah sinkron.

### Deliverable setiap fitur

| Peran | Deliverable |
|---|---|
| Project Manager | • Change request dengan analisis dampak ke scope, WBS, dan jadwal (tabel sebelum vs sesudah).<br>• Pembaruan risk register: minimal 2 risiko baru beserta skor dan pemilik.<br>• User story dengan prioritas MoSCoW dan test case yang ditambahkan ke Traceability Matrix. |
| Analis Program | • Pembaruan ERD dalam bentuk diagram, konsisten dengan kamus data.<br>• Kontrak API baru lengkap: request, response, kode status, dan role.<br>• Flowchart alur fitur, termasuk cabang gagal atau ditolak.<br>• Estimasi jam yang sama dengan angka di WBS PM. |

### Ringkasan fitur

| No | Fitur | Area | Dampak rancangan |
|---|---|---|---|
| 1 | Registri Aset Scope dan Validasi Target Finding | Kepatuhan RoE dan integritas data finding | 2 tabel baru, 5 endpoint (termasuk perubahan data yang dikirim saat membuat finding) |
| 2 | Penjadwalan Penguji dan Deteksi Bentrok Penugasan | Pengelolaan sumber daya tim | 1 tabel baru, perubahan `engagement_members`, 4 endpoint |
| 3 | Tautan Unduh Laporan Final untuk Klien | Keamanan distribusi laporan | 1 tabel baru, 4 endpoint |

---

## 2. Detail Usulan Fitur

### Fitur 1: Registri Aset Scope dan Validasi Target Finding

**Area:** Kepatuhan RoE dan integritas data finding

**Deskripsi:** Project Manager mendaftarkan aset target (domain, URL, IP, CIDR) dengan status *in scope* atau *out of scope*. Perubahan daftar aset membatalkan persetujuan RoE. Saat membuat finding, Red Team wajib memilih aset *in scope*; server menolak finding pada aset *out of scope* atau milik engagement lain. Fitur ini hanya mencatat data, tanpa pemindaian.

**Dampak rancangan:** 2 tabel baru, 5 endpoint (termasuk perubahan data yang dikirim saat membuat finding)

### Fitur 2: Penjadwalan Penguji dan Deteksi Bentrok Penugasan

**Area:** Pengelolaan sumber daya tim

**Deskripsi:** Penguji mencatat periode tidak tersedia (cuti, pelatihan, tugas lain). Saat anggota ditambahkan ke engagement, sistem memeriksa apakah periode engagement bertabrakan dengan penugasan lain atau periode tidak tersedia anggota, lalu menampilkan peringatan bentrok. Penugasan bisa dipaksakan dengan alasan yang tercatat di audit log. PM melihat kalender beban per penguji.

**Dampak rancangan:** 1 tabel baru, perubahan `engagement_members`, 4 endpoint

### Fitur 3: Tautan Unduh Laporan Final untuk Klien

**Area:** Keamanan distribusi laporan

**Deskripsi:** Setelah laporan final disetujui, PM membuat tautan unduh untuk klien dengan masa berlaku, batas jumlah unduhan, dan kode akses terpisah. Tautan bisa dicabut kapan saja; setiap pembuatan, unduhan, dan pencabutan tercatat di audit log. Klien tidak mendapat akun.

**Dampak rancangan:** 1 tabel baru, 4 endpoint
