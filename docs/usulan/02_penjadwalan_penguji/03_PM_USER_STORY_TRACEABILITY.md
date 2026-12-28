# User Story dan Traceability Matrix — Fitur 2

| ID | Sebagai | Saya ingin | Agar | Prioritas MoSCoW | Acceptance Criteria |
|---|---|---|---|---|---|
| US-01 | Penguji | mencatat cuti/pelatihan/tugas lain | ketersediaan saya tercatat | Must | POST `/availability` 201; rentang invalid 422; hanya pemilik/lead yang dapat melihat/menghapus |
| US-02 | Project Manager | sistem mendeteksi bentrok saat menambah penguji | tidak terjadi double-booking | Must | Konflik unavailability/engagement lain/assignment → 409 dengan detail |
| US-03 | Project Manager | memaksa penugasan bentrok dengan alasan | kebutuhan operasional tetap bisa ditangani | Must | `force=true` tanpa alasan 422; dengan alasan 200; audit + metadata tersimpan |
| US-04 | Project Manager | melihat kalender beban per penguji | distribusi beban terkendali | Must | GET `/engagements/{eid}/workload-calendar` menampilkan user, unavailability, engagement, conflict count |
| US-05 | Auditor | melihat alasan override | keputusan dapat ditelusuri | Should | AuditLog memuat `member_conflict_override` dengan user, reason, jenis konflik |
| US-06 | Pengguna | mengelola ketersediaan lewat UI | tidak perlu API manual | Should | Halaman `#/availability` dan `#/engagements/:id/workload-calendar` berfungsi |

## Traceability Matrix

| Test Case | User Story | Test | Status |
|---|---|---|---|
| TC-01 | US-01 | `backend/tests/test_scheduling.py::test_availability_crud` | ✅ |
| TC-02 | US-02 | `backend/tests/test_scheduling.py::test_member_conflict_detection_force_and_calendar` | ✅ |
| TC-03 | US-02 | `backend/tests/test_scheduling.py::test_member_conflict_from_other_engagement` | ✅ |
| TC-04 | US-03 | `backend/tests/test_scheduling.py::test_member_conflict_detection_force_and_calendar` | ✅ |
| TC-05 | US-04 | `backend/tests/test_scheduling.py::test_member_conflict_detection_force_and_calendar` | ✅ |
| TC-06 | US-05 | `backend/tests/test_scheduling.py::test_member_conflict_detection_force_and_calendar` | ✅ |
| TC-07 | US-06 | `e2e/ui.test.js` — langkah UI ketersediaan & kalender beban | ✅ |
