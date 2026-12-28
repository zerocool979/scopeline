from conftest import PW, login, mk_engagement

VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"


def _kickoff(client, eid, headers, item="Tanda tangan RoE", **kw):
    payload = {"item": item, "status": "todo"}
    payload.update(kw)
    return client.post(f"/api/engagements/{eid}/kickoff", headers=headers, json=payload)


def test_kickoff_crud(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # lead membuat item kickoff
    r = _kickoff(client, eng, lead, "RoE ditandai", owner_id=tokens["ids"]["lead"])
    assert r.status_code == 201, r.text
    kid = r.json()["id"]
    assert r.json()["item"] == "RoE ditandai"
    assert r.json()["status"] == "todo"

    # daftar item
    r = client.get(f"/api/engagements/{eng}/kickoff", headers=lead)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # lead mengupdate item
    r = client.patch(f"/api/engagements/{eng}/kickoff/{kid}", headers=lead,
                     json={"status": "done", "evidence_file": "roe.pdf"})
    assert r.status_code == 200
    assert r.json()["status"] == "done"
    assert r.json()["evidence_file"] == "roe.pdf"
    assert r.json()["version"] == 2

    # tester tidak boleh membuat item (bukan STAFF)
    r = _kickoff(client, eng, tester, "Tester coba buat")
    assert r.status_code == 403

    # lead menghapus item
    r = client.delete(f"/api/engagements/{eng}/kickoff/{kid}", headers=lead)
    assert r.status_code == 204
    r = client.get(f"/api/engagements/{eng}/kickoff", headers=lead)
    assert not any(k["id"] == kid for k in r.json())


def test_mom_crud(client, tokens, eng):
    lead = tokens["lead"]
    ids = tokens["ids"]

    # buat MoM draft
    r = client.post(f"/api/engagements/{eng}/moms", headers=lead, json={
        "title": "Rapat Kickoff",
        "meeting_date": "2026-01-15",
        "attendees": "lead, tester, reviewer",
        "agenda": "RoE dan jadwal",
        "decisions": "RoE disetujui",
        "action_items": "",
        "attachments": "",
    })
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    assert r.json()["status"] == "draft"
    assert r.json()["version"] == 1

    # daftar MoM
    r = client.get(f"/api/engagements/{eng}/moms", headers=lead)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # detail MoM
    r = client.get(f"/api/engagements/{eng}/moms/{mid}", headers=lead)
    assert r.status_code == 200
    assert r.json()["title"] == "Rapat Kickoff"

    # update MoM
    r = client.patch(f"/api/engagements/{eng}/moms/{mid}", headers=lead,
                     json={"status": "reviewed"})
    assert r.status_code == 200
    assert r.json()["status"] == "reviewed"
    assert r.json()["version"] == 2

    # publish MoM
    r = client.post(f"/api/engagements/{eng}/moms/{mid}/publish", headers=lead)
    assert r.status_code == 200
    assert r.json()["status"] == "published"
    assert r.json()["published_at"] is not None

    # tester tidak boleh publish (bukan STAFF)
    r = client.post(f"/api/engagements/{eng}/moms/{mid}/publish", headers=tokens["tester"])
    assert r.status_code == 403


def test_action_item_to_ticket(client, tokens, eng):
    lead = tokens["lead"]
    ids = tokens["ids"]

    # buat MoM dengan action item
    r = client.post(f"/api/engagements/{eng}/moms", headers=lead, json={
        "title": "Rapat Aksi", "meeting_date": "2026-01-16",
        "attendees": "", "agenda": "", "decisions": "", "action_items": "", "attachments": "",
    })
    mid = r.json()["id"]

    # buat action item
    r = client.post(f"/api/engagements/{eng}/action-items", headers=lead, json={
        "title": "Verifikasi temuan XSS",
        "description": "Cek refleksi input pada /search",
        "assignee_id": ids["tester"],
        "priority": "high",
        "status": "open",
    })
    assert r.status_code == 201, r.text
    aid = r.json()["id"]
    assert r.json()["ticket_id"] is None

    # konversi ke tiket
    r = client.post(f"/api/engagements/{eng}/action-items/{aid}/to-ticket", headers=lead)
    assert r.status_code == 200, r.text
    assert r.json()["ticket_id"] is not None

    # duplikat konversi ditolak
    r = client.post(f"/api/engagements/{eng}/action-items/{aid}/to-ticket", headers=lead)
    assert r.status_code == 409

    # daftar action items
    r = client.get(f"/api/engagements/{eng}/action-items", headers=lead)
    assert r.status_code == 200
    assert any(a["id"] == aid for a in r.json())


def test_decision_log(client, tokens, eng):
    lead = tokens["lead"]

    # buat keputusan
    r = client.post(f"/api/engagements/{eng}/decisions", headers=lead, json={
        "title": "Pilih cakupan uji",
        "decision": "Uji hanya staging, tidak produksi",
        "rationale": "Hindari gangguan pelanggan",
        "impact": "Cakupan terbatas ke staging",
    })
    assert r.status_code == 201, r.text
    did = r.json()["id"]
    assert r.json()["status"] == "proposed"

    # daftar keputusan
    r = client.get(f"/api/engagements/{eng}/decisions", headers=lead)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # ubah status menjadi accepted
    r = client.patch(f"/api/engagements/{eng}/decisions/{did}", headers=lead,
                     json={"status": "accepted"})
    assert r.status_code == 200
    assert r.json()["status"] == "accepted"

    # supersiade (ganti keputusan)
    r = client.post(f"/api/engagements/{eng}/decisions/{did}/supersede", headers=lead, json={
        "title": "Pilih cakupan uji revisi",
        "decision": "Uji staging + UAT, tidak produksi",
        "rationale": "UAT perlu divalidasi sebelum produksi",
        "impact": "Cakupan lebih luas dari semula",
    })
    assert r.status_code == 201, r.text
    assert r.json()["status"] == "accepted"

    # asli sekarang superseded
    r = client.get(f"/api/engagements/{eng}/decisions/{did}", headers=lead)
    assert r.status_code == 200
    assert r.json()["status"] == "superseded"


def test_review_round(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]
    VEC = "CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:N"

    # buat temuan dulu sebagai entity review (hanya tester yang boleh membuat temuan)
    r = client.post(f"/api/engagements/{eng}/findings", headers=tester, json={
        "title": "XSS Reflektif",
        "description": "Input tidak tersaring",
        "impact": "Akun bisa diambil alih",
        "recommendation": "Encoding output",
        "cvss_vector": VEC,
    })
    assert r.status_code == 201, r.text
    fid = r.json()["id"]

    # lead membuat review round
    r = client.post(f"/api/engagements/{eng}/review-rounds", headers=lead, json={
        "entity_type": "finding",
        "entity_id": fid,
        "round_no": 1,
        "decision": "changes_requested",
        "reason_category": "severity",
        "feedback": "Skor CVSS terlalu tinggi",
        "suggested_diff": "",
    })
    assert r.status_code == 201, r.text
    assert r.json()["round_no"] == 1
    assert r.json()["signed_hash"] != ""
    assert r.json()["signed_at"] is not None

    # review round ke-2
    r = client.post(f"/api/engagements/{eng}/review-rounds", headers=lead, json={
        "entity_type": "finding", "entity_id": fid, "round_no": 2,
        "decision": "approved", "reason_category": "",
        "feedback": "Direvisi sesuai saran", "suggested_diff": "",
    })
    assert r.status_code == 201
    assert r.json()["round_no"] == 2

    # daftar review rounds
    r = client.get(f"/api/engagements/{eng}/review-rounds", headers=lead,
                   params={"entity_type": "finding", "entity_id": fid})
    assert r.status_code == 200
    assert len(r.json()) == 2


def test_report_section(client, tokens, eng):
    lead = tokens["lead"]

    # buat bagian laporan
    r = client.post(f"/api/engagements/{eng}/report-sections", headers=lead, json={
        "section": "executive_summary",
        "body": "Ringkasan eksekutif awal",
        "status": "draft",
    })
    assert r.status_code == 201, r.text
    assert r.json()["section"] == "executive_summary"
    assert r.json()["version"] == 1

    # duplikat section ditolak
    r = client.post(f"/api/engagements/{eng}/report-sections", headers=lead, json={
        "section": "executive_summary", "body": "dup",
    })
    assert r.status_code == 409

    # daftar section
    r = client.get(f"/api/engagements/{eng}/report-sections", headers=lead)
    assert r.status_code == 200
    assert any(s["section"] == "executive_summary" for s in r.json())

    # update section
    r = client.patch(f"/api/engagements/{eng}/report-sections/executive_summary", headers=lead,
                     json={"body": "Ringkasan diperbarui", "status": "in_review"})
    assert r.status_code == 200
    assert r.json()["body"] == "Ringkasan diperbarui"
    assert r.json()["status"] == "in_review"
    assert r.json()["version"] == 2

    # approve section (lead/reviewer)
    r = client.post(f"/api/engagements/{eng}/report-sections/executive_summary/approve", headers=lead)
    assert r.status_code == 200
    assert r.json()["approved"] is True
    assert r.json()["status"] == "approved"

    # tester tidak boleh approve
    r = client.post(f"/api/engagements/{eng}/report-sections/executive_summary/approve", headers=tokens["tester"])
    assert r.status_code == 403


def test_chat(client, tokens, eng):
    lead = tokens["lead"]
    tester = tokens["tester"]

    # buat channel
    r = client.post(f"/api/engagements/{eng}/chat/channels", headers=lead, json={
        "name": "general", "type": "general",
    })
    assert r.status_code == 201, r.text
    cid = r.json()["id"]

    # daftar channel
    r = client.get(f"/api/engagements/{eng}/chat/channels", headers=lead)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # post pesan
    r = client.post(f"/api/engagements/{eng}/chat/channels/{cid}/messages", headers=lead,
                    json={"body": "Halo tim, RoE sudah disetujui"})
    assert r.status_code == 201, r.text
    mid = r.json()["id"]
    assert r.json()["body"] == "Halo tim, RoE sudah disetujui"

    # daftar pesan
    r = client.get(f"/api/engagements/{eng}/chat/channels/{cid}/messages", headers=lead)
    assert r.status_code == 200
    assert len(r.json()) >= 1

    # edit pesan (pengirim)
    r = client.patch(f"/api/engagements/{eng}/chat/messages/{mid}", headers=lead,
                     json={"body": "Halo tim, RoE sudah disetujui (direvisi)"})
    assert r.status_code == 200
    assert r.json()["body"] == "Halo tim, RoE sudah disetujui (direvisi)"
    assert r.json()["edited_at"] is not None

    # tester tidak boleh edit pesan lead
    r = client.patch(f"/api/engagements/{eng}/chat/messages/{mid}", headers=tester,
                     json={"body": "coba edit oleh tester"})
    assert r.status_code == 403

    # lead menghapus pesan
    r = client.delete(f"/api/engagements/{eng}/chat/messages/{mid}", headers=lead)
    assert r.status_code == 204
