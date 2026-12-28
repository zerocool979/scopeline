from conftest import PW, login, mk_engagement


def test_mom_template_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # lead membuat templat MoM
    r = client.post(f"/api/engagements/{eng}/mom-templates", headers=lead, json={
        "name": "Weekly Sync Template",
        "content": "Rapat weekly sync untuk engagement {{engagement}}. Peserta: {{attendees}}. Keputusan: {{decisions}}.",
        "placeholders": '["engagement", "attendees", "decisions"]',
        "version": 1,
        "status": "active",
    })
    assert r.status_code == 201, r.text
    tid = r.json()["id"]
    assert r.json()["name"] == "Weekly Sync Template"
    assert r.json()["status"] == "active"
    assert r.json()["version"] == 1

    # tester tidak boleh membuat templat (bukan STAFF)
    r = client.post(f"/api/engagements/{eng}/mom-templates", headers=tester, json={
        "name": "Tester template",
    })
    assert r.status_code == 403

    # daftar templat (termasuk global)
    r = client.get(f"/api/engagements/{eng}/mom-templates", headers=lead)
    assert r.status_code == 200
    assert any(t["id"] == tid for t in r.json())

    # daftar hanya active
    r = client.get(f"/api/engagements/{eng}/mom-templates?status=active", headers=lead)
    assert r.status_code == 200
    assert all(t["status"] == "active" for t in r.json())

    # detail templat
    r = client.get(f"/api/engagements/{eng}/mom-templates/{tid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["name"] == "Weekly Sync Template"

    # update templat
    r = client.patch(f"/api/engagements/{eng}/mom-templates/{tid}", headers=lead,
                     json={"status": "archived", "content": "Updated content"})
    assert r.status_code == 200
    assert r.json()["status"] == "archived"
    assert r.json()["content"] == "Updated content"

    # hapus templat
    r = client.delete(f"/api/engagements/{eng}/mom-templates/{tid}", headers=lead)
    assert r.status_code == 204


def test_meeting_schedule_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # lead membuat jadwal rapat
    r = client.post(f"/api/engagements/{eng}/meeting-schedules", headers=lead, json={
        "title": "Weekly Sync",
        "meeting_type": "weekly_sync",
        "schedule_cron": "0 9 * * 1",
        "next_meeting_date": "2026-01-05",
        "is_active": True,
    })
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert r.json()["meeting_type"] == "weekly_sync"
    assert r.json()["is_active"] is True

    # tester tidak boleh membuat jadwal
    r = client.post(f"/api/engagements/{eng}/meeting-schedules", headers=tester, json={
        "title": "Tester schedule",
        "meeting_type": "daily_standup",
    })
    assert r.status_code == 403

    # daftar jadwal dengan filter
    r = client.get(f"/api/engagements/{eng}/meeting-schedules", headers=lead)
    assert r.status_code == 200
    assert any(s["id"] == sid for s in r.json())

    r = client.get(f"/api/engagements/{eng}/meeting-schedules?meeting_type=weekly_sync", headers=lead)
    assert r.status_code == 200
    assert all(s["meeting_type"] == "weekly_sync" for s in r.json())

    r = client.get(f"/api/engagements/{eng}/meeting-schedules?is_active=true", headers=lead)
    assert r.status_code == 200
    assert all(s["is_active"] for s in r.json())

    # update jadwal
    r = client.patch(f"/api/engagements/{eng}/meeting-schedules/{sid}", headers=lead,
                     json={"is_active": False, "title": "Weekly Sync (nonaktif)"})
    assert r.status_code == 200
    assert r.json()["is_active"] is False
    assert r.json()["title"] == "Weekly Sync (nonaktif)"

    # hapus jadwal
    r = client.delete(f"/api/engagements/{eng}/meeting-schedules/{sid}", headers=lead)
    assert r.status_code == 204


def test_mom_digital_signature(client, tokens, eng):
    lead = tokens["lead"]
    reviewer = tokens["reviewer"]

    # buat MoM terlebih dahulu
    r = client.post(f"/api/engagements/{eng}/moms", headers=lead, json={
        "title": "Rapat Akhir",
        "meeting_date": "2026-01-15",
        "attendees": "lead, reviewer",
        "agenda": "Penutupan engagement",
        "decisions": "Engagement selesai, semua temuan telah ditindaklanjuti",
        "action_items": "",
        "attachments": "",
    })
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    assert r.json()["signature_hash"] == ""
    assert r.json()["pm_approved_by_id"] is None

    # PM menandatangani MoM
    r = client.post(f"/api/engagements/{eng}/moms/{mid}/sign", headers=lead,
                    json={"approver_role": "pm"})
    assert r.status_code == 200, r.text
    assert r.json()["pm_approved_by_id"] == tokens["ids"]["lead"]
    assert r.json()["pm_approved_at"] is not None
    assert r.json()["signature_hash"] != ""

    # klien (reviewer sebagai client approver) menandatangani MoM
    r = client.post(f"/api/engagements/{eng}/moms/{mid}/sign", headers=reviewer,
                    json={"approver_role": "client"})
    assert r.status_code == 200
    assert r.json()["client_approved_by_id"] == tokens["ids"]["reviewer"]
    assert r.json()["client_approved_at"] is not None

    # role yang tidak valid ditolak
    r = client.post(f"/api/engagements/{eng}/moms/{mid}/sign", headers=lead,
                    json={"approver_role": "admin"})
    assert r.status_code == 400

    # detail MoM menampilkan semua field tanda tangan
    r = client.get(f"/api/engagements/{eng}/moms/{mid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["pm_approved_by_id"] is not None
    assert r.json()["client_approved_by_id"] is not None
    assert r.json()["signature_hash"] != ""
