# Risk Register — Fitur 3 Tautan Laporan Final Klien

| ID | Risiko | Likelihood (1–5) | Impact (1–5) | Skor | Level | Pemilik | Mitigasi | Status |
|---|---|---:|---:|---:|---|---|---|---|
| R-01 | Link/akses bocor sehingga laporan final diunduh pihak tidak berwenang | 3 | 5 | 15 | High | Project Manager | Token acak 256-bit, kode akses terpisah HMAC, expiry, batas unduhan, revoke | Open → ditutup setelah test lulus |
| R-02 | Link kedaluwarsa/dicabut tetap dapat diunduh | 3 | 4 | 12 | High | Analis Program | Validasi status setiap request; test expired/revoked/quota | Open → ditutup setelah test lulus |
| R-03 | Laporan berubah setelah link dibuat tetapi link tetap menyajikan versi lama | 2 | 4 | 8 | Medium | Analis Program | Simpan `approval_fingerprint`; cek fingerprint saat download | Open → ditutup setelah test/laporan berubah |
| R-04 | Race condition dua unduhan bersamaan melampaui kuota | 2 | 3 | 6 | Medium | Project Manager | Counter diperiksa dan diupdate dalam transaksi; monitoring audit | Open |
| R-05 | Kode akses tersimpan plaintext di database | 2 | 4 | 8 | Medium | Analis Program | Simpan HMAC-SHA256 dengan `secret_key`, plaintext hanya dikembalikan sekali | Open → ditutup setelah test lulus |
