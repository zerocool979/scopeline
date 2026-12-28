"""Seed data dummy untuk mencerminkan hasil rombakan UI/UX SCOPELINE.
Menghasilkan users, engagements, findings (banyak severity/status/review),
retest, evidence, finding templates, dan notes agar demo UI terasa hidup.

Jalankan (setelah server dijalankan sekali agar secret.key tercipta):
  ADMIN_PASSWORD='Admin-Password-123' DATA_DIR='./data_demo' \
  DATABASE_URL='sqlite:///./data_demo/scopeline.db' python scripts/seed_demo.py
"""
import os
import sys
import uuid
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ.setdefault("ADMIN_PASSWORD", "Admin-Password-123")
os.environ.setdefault("DATA_DIR", "./data_demo")
os.environ.setdefault("DATABASE_URL", "sqlite:///./data_demo/scopeline.db")

import pyotp

from app.audit import log as audit_log  # noqa: E402
from app.config import settings  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    User, Engagement, engagement_members, Finding, Evidence, Retest,
    FindingTemplate, Note, NoteTemplate, utcnow,
)
from app.security import encrypt_totp_secret, hash_password  # noqa: E402
from app.cvss import calculate, normalize_vector  # noqa: E402

PW = "Password-Uji-12345"
MFA_SECRET = "JBSWY3DPEHPK3PXP"  # rahasia TOTP demo (32-bit base32, 80-bit)

# CVSS v4.0 vectors bervariasi severity
CVSS = {
    "critical": "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H",
    "high":     "CVSS:4.0/AV:N/AC:H/AT:N/PR:L/UI:P/VC:H/VI:H/VA:L/SC:L/SI:L/SA:N",
    "medium":   "CVSS:4.0/AV:L/AC:L/AT:N/PR:H/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N",
    "low":      "CVSS:4.0/AV:P/AC:H/AT:P/PR:H/UI:A/VC:N/VI:N/VA:N/SC:N/SI:N/SA:L",
    "none":     "CVSS:4.0/AV:N/AC:H/AT:N/PR:N/UI:N/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N",
}

USERS = [
    ("admin", "Administrator", "admin", PW),
    ("lead", "Budi Santoso", "lead", PW),            # Project Manager
    ("reviewer", "Dewi Lestari", "reviewer", PW),     # Engineer-Head Offensive Security
    ("tester", "Rina Wulandari", "tester", PW),        # Engineer-Red Team
    ("tester2", "Andi Pratama", "tester", PW),        # tester kedua (tidak selalu anggota)
    ("writer", "Siti Rahayu", "writer", PW),          # Engineer-Lead Technical Writer
]

ENGAGEMENTS = [
    ("Audit Keamanan Perbankan Digital", "PT Bank Nusantara (fiktif)",
     "2026-01-05", "2026-03-31", "active", True),
    ("Penetration Test Aplikasi Kesehatan", "Klinik Sehat Sejahtera (fiktif)",
     "2026-04-01", "2026-06-30", "completed", True),
    ("Assessment Jaringan Perusahaan", "CV Logistik Cepat (fiktif)",
     "2026-07-01", "2026-09-30", "draft", False),
]

FINDINGS_BY_ENGAGEMENT = {
    1: [  # active engagement - banyak finding bervariasi
        ("SQL Injection pada halaman login",
         "Parameter username tidak disanitasi sebelum dikirim ke query database.",
         "Serangan dapat menembus autentikasi dan mengambil data seluruh nasabah.",
         "Gunakan prepared statement / parameterized query dan validasi input.",
         "critical", "open", "approved", "2026-02-15"),
        ("XSS Reflected pada fitur pencarian",
         "Input query ditampilkan kembali tanpa encoding, memungkinkan eksekusi skrip berbahaya.",
         "Penyerang dapat mencuri session cookie atau mengalihkan halaman.",
         "Lakukan output encoding dan gunakan Content Security Policy.",
         "high", "open", "in_review", "2026-02-20"),
        ("Kebijakan sandi lemah",
         "Sistem menerima sandi dengan panjang kurang dari 8 karakter tanpa kompleksitas.",
         "Akun rentan terhadap serangan brute force dan credential stuffing.",
         "Terapkan kebijakan sandi minimal 12 karakter dengan kombinasi huruf, angka, simbol.",
         "medium", "fixed", "approved", "2026-02-10"),
        ("Informasi sensitif bocor melalui header HTTP",
         "Server menampilkan versi web server dan teknologi backend pada header respons.",
         "Memberikan penyerang informasi mengenai stack teknologi untukMen-targetisasi eksploitasi.",
         "Sembunyikan atau hilangkan versi pada header Server dan X-Powered-By.",
         "low", "open", "draft", None),
        ("Tidak terdapat rate limiting pada endpoint autentikasi",
         "Endpoint login tidak dibatasi jumlah permintaan per waktu.",
         "Memungkinkan serangan brute force terhadap kata sandi pengguna.",
         "Tambahkan rate limiting dan CAPTCHA setelah beberapa kali gagal login.",
         "medium", "open", "changes_requested", "2026-02-25"),
    ],
    2: [  # completed engagement
        ("Jaringan Wi-Fi tamu tidak terisolasi",
         "Jaringan tamu dapat mengakses subnet internal karyawan.",
         "Penyerang dari jaringan tamu bisa menyerang aset internal perusahaan.",
         "Konfigurasikan VLAN terpisah dan firewall antar jaringan.",
         "high", "retest_passed", "approved", None),
        ("Port SSH terbuka untuk seluruh alamat IP",
         "Layanan SSH dipublikasikan tanpa pembatasan alamat IP sumber.",
         "Permukaan serangan terhadap layanan SSH diperbesar.",
         "Batasi akses SSH hanya dari alamat IP kantor atau VPN.",
         "medium", "fixed", "approved", None),
    ],
    3: [  # draft engagement - belum ada temuan
    ],
}

RETESSES = {
    1: {
        1: [("passed", date(2026, 2, 18), "Perbaikan diverifikasi; prepared statement sudah diterapkan.")],
        3: [("passed", date(2026, 2, 12), "Kebijakan sandi diperketat sesuai standar.")],
    },
    2: {
        1: [("passed", date(2026, 6, 20), "VLAN terpisah dan firewall sudah aktif.")],
        2: [("passed", date(2026, 6, 22), "SSH dibatasi dari alamat IP kantor.")],
    },
}

TEMPLATES = [
    ("SQL Injection", "Masalah injeksi SQL pada parameter input.",
     "Serangan dapat menembus autentikasi dan mengambil data.",
     "Gunakan prepared statement dan validasi input.",
     "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H"),
    ("XSS Reflected", "Input ditampilkan kembali tanpa encoding.",
     "Penyerang dapat mencuri session cookie.",
     "Lakukan output encoding dan terapkan CSP.",
     "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:P/VC:L/VI:L/VA:N/SC:L/SI:L/SA:N"),
]

NOTES_CONTENT = {
    "team": "# Catatan Tim Engagement\n\n- Scope telah disetujui klien.\n- Pengujian berjalan sesuai jadwal.\n- Temuan kritis sudah diajukan review.",
    "personal": "# Catatan Pribadi Penguji\n\n- Perlu verifikasi ulang pada temuan XSS.\n- Menunggu tanggapan klien terkait jaringan Wi-Fi.",
}


def main():
    os.makedirs(settings.data_dir, exist_ok=True)
    os.makedirs(settings.evidence_dir, exist_ok=True)
    db = SessionLocal()
    try:
        # 1. Users
        user_objs = {}
        for username, full_name, role, password in USERS:
            u = db.query(User).filter_by(username=username).first()
            if not u:
                u = User(username=username, full_name=full_name, role=role,
                         password_hash=hash_password(password), is_active=True)
                db.add(u)
                db.flush()
                audit_log(db, u, "seed_user_created", "user", u.id, f"{username} ({role})")
            # Enforcing MFA untuk lead & reviewer
            if role in ("lead", "reviewer"):
                u.totp_secret = encrypt_totp_secret(MFA_SECRET)
                u.totp_enabled = True
            user_objs[username] = u
        db.commit()

        admin = user_objs["admin"]
        lead = user_objs["lead"]
        reviewer = user_objs["reviewer"]
        tester = user_objs["tester"]
        writer = user_objs["writer"]

        # 2. Finding templates
        for title, desc, impact, rec, vector in TEMPLATES:
            if not db.query(FindingTemplate).filter_by(title=title).first():
                t = FindingTemplate(title=title, description=desc, impact=impact,
                                    recommendation=rec, cvss_vector=vector,
                                    cvss_version="4.0")
                db.add(t)
        db.commit()

        # 3. Note templates
        if not db.query(NoteTemplate).filter_by(name="Catatan standar penguji").first():
            db.add(NoteTemplate(name="Catatan standar penguji",
                                content=NOTES_CONTENT["team"], is_default=True,
                                updated_by_id=lead.id))
        db.commit()

        # 4. Engagements + findings + retest + evidence
        for idx, (name, client, start, end, status, roe_approved) in enumerate(ENGAGEMENTS, start=1):
            e = db.query(Engagement).filter_by(name=name).first()
            if not e:
                e = Engagement(name=name, client=client, scope="Semua aset dalam scope",
                               start_date=date.fromisoformat(start),
                               end_date=date.fromisoformat(end),
                               roe_text="RoE uji demo untuk mencerminkan UI baru.",
                               roe_approved=roe_approved, status=status,
                               created_by_id=lead.id)
                db.add(e)
                db.flush()
                audit_log(db, lead, "seed_engagement_created", "engagement", e.id, name)
            # members
            members = [lead, reviewer, writer]
            if status == "active":
                members.append(tester)
            e.members = members
            if roe_approved:
                e.roe_project_manager_approved_by_id = lead.id
                e.roe_project_manager_approved_at = utcnow()
                e.roe_head_approved_by_id = reviewer.id
                e.roe_head_approved_at = utcnow()
                e.roe_approved_by_id = reviewer.id
                e.roe_approved_at = utcnow()
            db.flush()

            # team note
            existing = db.query(Note).filter_by(engagement_id=e.id, owner_id=None).first()
            if not existing:
                db.add(Note(engagement_id=e.id, owner_id=None, title="Catatan Tim",
                            content=NOTES_CONTENT["team"], version=1,
                            updated_by_id=lead.id))

            findings = FINDINGS_BY_ENGAGEMENT.get(idx, [])
            for fnum, (title, desc, impact, rec, sev, fstatus, review, due) in enumerate(findings, start=1):
                f = db.query(Finding).filter_by(engagement_id=e.id, number=fnum).first()
                if not f:
                    vector = CVSS[sev]
                    score, severity = calculate(vector)
                    f = Finding(engagement_id=e.id, number=fnum, title=title,
                                description=desc, impact=impact, recommendation=rec,
                                cvss_vector=normalize_vector(vector), cvss_version="4.0",
                                cvss_score=score, severity=severity,
                                status=fstatus, review_status=review,
                                due_date=date.fromisoformat(due) if due else None,
                                created_by_id=tester.id if status == "active" else lead.id)
                    db.add(f)
                    db.flush()
                    audit_log(db, tester if status == "active" else lead,
                              "seed_finding_created", "finding", f.id, title)

                    # evidence dummy (file teks kecil)
                    ev_name = f"bukti-{fnum:03d}.txt"
                    ev_path = settings.evidence_dir / (uuid.uuid4().hex + ".txt")
                    ev_path.write_text(f"Bukti fiktif untuk {title}.\nTanggal: {date.today().isoformat()}\n",
                                       encoding="utf-8")
                    ev = Evidence(finding_id=f.id, filename=ev_name,
                                  stored_name=ev_path.name, content_type="text/plain",
                                  size=ev_path.stat().st_size,
                                  data=ev_path.read_bytes() if settings.evidence_in_db else None,
                                  uploaded_by_id=tester.id)
                    db.add(ev)
                    db.flush()

                    # retest
                    for round_no, (result, tested, notes) in enumerate(RETESSES.get(idx, {}).get(fnum, []), start=1):
                        r = Retest(finding_id=f.id, round_no=round_no, result=result,
                                   tested_at=tested, notes=notes, tester_id=tester.id)
                        db.add(r)
                        db.flush()
                        # retest evidence
                        rev_name = f"retest-r{round_no}-f{fnum:03d}.txt"
                        rev_path = settings.evidence_dir / (uuid.uuid4().hex + ".txt")
                        rev_path.write_text(f"Hasil retest ronde {round_no}: {result}\n{notes}\n",
                                            encoding="utf-8")
                        rev = Evidence(finding_id=f.id, retest_id=r.id, filename=rev_name,
                                       stored_name=rev_path.name, content_type="text/plain",
                                       size=rev_path.stat().st_size,
                                       data=rev_path.read_bytes() if settings.evidence_in_db else None,
                                       uploaded_by_id=tester.id)
                        db.add(rev)
            db.commit()

        print("SEED_OK: data dummy berhasil dimasukkan ke", settings.database_url)
        print("Login admin:", USERS[0][0], "/", PW)
        print("Login lead:", USERS[1][0], "/", PW, "| MFA otp:", pyotp.TOTP(MFA_SECRET).now())
        print("Login reviewer:", USERS[2][0], "/", PW, "| MFA otp:", pyotp.TOTP(MFA_SECRET).now())
        print("Login tester:", USERS[3][0], "/", PW)
        print("Login writer:", USERS[5][0], "/", PW)
        print("Seed TOTP (Authenticator):", MFA_SECRET)
    finally:
        db.close()


if __name__ == "__main__":
    main()
