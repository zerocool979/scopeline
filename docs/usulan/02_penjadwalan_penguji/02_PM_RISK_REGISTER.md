# Risk Register — Fitur 2 Penjadwalan Penguji

| ID | Risiko | Likelihood (1–5) | Impact (1–5) | Skor | Level | Pemilik | Mitigasi | Status |
|---|---|---:|---:|---:|---|---|---|---|
| R-01 | Penguji dijadwalkan ganda sehingga terjadi beban/konflik operasional | 4 | 4 | 16 | High | Project Manager | Deteksi overlap unavailability, engagement lain, assignment; blokir default 409 | Open → ditutup setelah test lulus |
| R-02 | Override bentrok tanpa jejak alasan | 2 | 4 | 8 | Medium | Project Manager | Wajib `override_reason`; simpan `conflict_details`; AuditLog `member_conflict_override` | Open → ditutup setelah test lulus |
| R-03 | Metadata keanggotaan hilang saat update daftar anggota | 3 | 3 | 9 | Medium | Analis Program | Update tabel asosiasi secara manual (insert/delete per user) tanpa menimpa baris existing | Open → ditutup setelah test lulus |
| R-04 | Konflik reviewer/writer yang dapat mengikuti banyak engagement ikut terblokir | 3 | 3 | 9 | Medium | Analis Program | Conflict detection dibatasi untuk role `tester` | Open → ditutup setelah test lulus |
