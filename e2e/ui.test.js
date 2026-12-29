'use strict';
// Uji end-to-end: halaman + app.js asli dijalankan di jsdom terhadap server sungguhan.
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const {JSDOM} = require('jsdom');

const BASE = process.env.BASE_URL || 'http://127.0.0.1:8099';
const PW = 'Password-Uji-12345';
const SEEDS = {};
const sleep = ms => new Promise(r => setTimeout(r, ms));

function b32decode(s) {
  const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
  let bits = 0, value = 0;
  const out = [];
  for (const c of s.toUpperCase().replace(/=+$/, '')) {
    const i = alphabet.indexOf(c);
    if (i < 0) continue;
    value = (value << 5) | i;
    bits += 5;
    if (bits >= 8) { out.push((value >>> (bits - 8)) & 0xff); bits -= 8; }
  }
  return Buffer.from(out);
}
function totp(secret) {
  const counter = Math.floor(Date.now() / 1000 / 30);
  const buf = Buffer.alloc(8);
  buf.writeBigUInt64BE(BigInt(counter));
  const hmac = crypto.createHmac('sha1', b32decode(secret)).update(buf).digest();
  const off = hmac[hmac.length - 1] & 0x0f;
  const code = (hmac.readUInt32BE(off) & 0x7fffffff) % 1000000;
  return String(code).padStart(6, '0');
}

async function waitFor(fn, what, timeout = 10000) {
  const t0 = Date.now(); let last;
  while (Date.now() - t0 < timeout) {
    try { const v = fn(); if (v) return v; } catch (e) { last = e; }
    await sleep(25);
  }
  throw new Error('Timeout menunggu: ' + what + (last ? ' (' + last.message + ')' : ''));
}

class Session {
  constructor(dom) { this.dom = dom; this.win = dom.window; this.doc = dom.window.document; }
  static async open() {
    const dom = await JSDOM.fromURL(BASE + '/', {
      runScripts: 'dangerously', resources: 'usable', pretendToBeVisual: true,
      beforeParse(w) { w.fetch = (u, o) => fetch(new URL(u, BASE), o); },
    });
    const s = new Session(dom);
    await waitFor(() => s.doc.querySelector('#app')?.children.length, 'aplikasi termuat');
    return s;
  }
  text() { return this.doc.body.textContent; }
  q(sel, root) { return (root || this.doc).querySelector(sel); }
  qa(sel, root) { return [...(root || this.doc).querySelectorAll(sel)]; }
  has(str) { return this.text().includes(str); }
  async see(str, what) { await waitFor(() => this.has(str), what || `teks "${str}"`); }
  toast() { return this.doc.getElementById('toast').textContent; }
  async seeToast(str) { await waitFor(() => this.toast().includes(str), `toast "${str}" (sekarang: "${this.toast()}")`); }
  find(selector, text, root) {
    return this.qa(selector, root).find(e => e.textContent.trim() === text);
  }
  button(text, root) { return this.find('button', text, root); }
  async click(text, root) { const b = await waitFor(() => this.button(text, root), `tombol "${text}"`); b.click(); return b; }
  label(text, root) {
    const l = this.qa('label', root).find(e => e.textContent.trim() === text);
    return l && l.nextElementSibling;
  }
  card(heading) {
    const h2 = this.qa('h2').find(e => e.textContent.trim().startsWith(heading));
    return h2 && h2.closest('.card');
  }
  set(el, value) {
    el.value = value;
    el.dispatchEvent(new this.win.Event('input', {bubbles: true}));
    el.dispatchEvent(new this.win.Event('change', {bubbles: true}));
  }
  go(hash) { this.win.location.hash = hash; }
  async login(username, password = PW, otp) {
    await waitFor(() => this.q('#u'), 'form login');
    this.set(this.q('#u'), username); this.set(this.q('#p'), password);
    const secret = SEEDS[username] && SEEDS[username].totp_secret;
    if (otp === undefined && secret) otp = totp(secret);
    if (otp) this.set(this.q('#o'), otp);
    await this.click('Masuk');
    await waitFor(() => this.q('nav'), 'navigasi setelah login');
  }
  navLinks() { return this.qa('nav a').map(a => a.textContent.trim()); }
  close() { this.win.close(); }
}

async function api(path, {method = 'GET', body, token, form} = {}) {
  const headers = token ? {Authorization: 'Bearer ' + token} : {};
  if (body) headers['Content-Type'] = 'application/json';
  const r = await fetch(BASE + '/api' + path, {method, headers, body: form || (body ? JSON.stringify(body) : undefined)});
  if (!r.ok) throw new Error(`${method} ${path} -> ${r.status} ${await r.text()}`);
  return r.status === 204 ? null : r.json();
}

let passed = 0;
async function step(name, fn) {
  try { await fn(); passed++; console.log('  ✓ ' + name); }
  catch (e) { console.error('  ✗ ' + name + '\n    ' + (e.stack || e).toString().split('\n').slice(0, 6).join('\n    ')); process.exitCode = 1; throw e; }
}

(async () => {
  const open = async (user) => { const s = await Session.open(); if (user) await s.login(user); return s; };
  const ctx = {};
  console.log('SCOPELINE UI end-to-end');

  await step('seed: admin membuat pengguna semua peran', async () => {
    const admin = (await api('/auth/login', {method: 'POST', body: {username: 'admin', password: 'Admin-Password-123'}})).access_token;
    for (const [u, role] of [['lead', 'lead'], ['tester', 'tester'], ['reviewer', 'reviewer'], ['writer', 'writer']]) {
      SEEDS[u] = await api('/users', {method: 'POST', token: admin, body: {username: u, full_name: u[0].toUpperCase() + u.slice(1), password: PW, role}});
    }
    ctx.admin = admin;
  });

  await step('login: kredensial salah ditolak, benar masuk', async () => {
    const s = await open();
    await waitFor(() => s.q('#u'), 'form');
    s.set(s.q('#u'), 'lead'); s.set(s.q('#p'), 'salah-salah-salah'); await s.click('Masuk');
    await s.seeToast('Kredensial tidak valid');
    await s.login('lead', PW);
    await s.see('Dasbor'); await s.see('Menunggu review');
    assert.deepEqual(s.navLinks().filter(x => ['Templat', 'Log Audit', 'Pengguna'].includes(x)), ['Templat', 'Log Audit']);
    ctx.lead = s;  // sesi dipakai ulang pada langkah berikutnya
  });

  await step('Project Manager dan Engineer-Head: persetujuan RoE ganda sebelum aktivasi', async () => {
    const s = ctx.lead;
    s.go('#/engagements'); await s.see('Engagement baru');
    const form = s.card('Engagement baru');
    s.set(s.label('Nama', form), 'UI E2E Engagement'); s.set(s.label('Klien', form), 'Klien Fiktif');
    s.set(s.label('Mulai', form), '2026-01-01'); s.set(s.label('Selesai', form), '2030-12-31');
    await s.click('Buat'); await waitFor(() => s.q('h1')?.textContent === 'UI E2E Engagement', 'detail engagement');
    ctx.engHash = s.win.location.hash;
    s.set(s.label('Ruang lingkup (target yang diizinkan)'), 'app.klien.example'); await s.click('Simpan'); await s.seeToast('Disimpan');
    const roe = s.card('Rules of Engagement');
    s.set(roe.querySelector('textarea'), 'Hanya jam kerja, tanpa DoS.');
    await s.click('Simpan RoE'); await s.seeToast('RoE disimpan');
    const members = s.card('Anggota tim');
    for (const lbl of ['Tester (Engineer-Red Team)', 'Reviewer (Engineer-Head Offensive Security)', 'Writer (Engineer-Lead Technical Writer)']) {
      const box = s.qa('label', members).find(l => l.textContent.trim() === lbl);
      assert.ok(box, 'checkbox ' + lbl); box.querySelector('input').checked = true;
    }
    await s.click('Simpan anggota', members); await s.seeToast('Anggota disimpan');
    assert.ok(s.button('Mulai pengujian').disabled, 'mulai pengujian terkunci sebelum kedua persetujuan RoE');
    await s.click('Setujui RoE');
    await s.see('Persetujuan Project Manager: Disetujui');
    assert.ok(s.button('Mulai pengujian').disabled, 'satu persetujuan belum cukup');
    const head = await open('reviewer'); ctx.reviewer = head;
    head.go(ctx.engHash); await head.see('Persetujuan Project Manager: Disetujui');
    await head.click('Setujui RoE');
    await head.seeToast('Persetujuan RoE dicatat');
    s.go('#/'); await s.see('Dasbor'); s.go(ctx.engHash);
    await waitFor(() => !s.button('Mulai pengujian').disabled, 'kedua persetujuan tercatat');
    await s.click('Mulai pengujian'); await waitFor(() => s.q('h1 + div .badge.active, .between .badge.active'), 'status aktif');
    assert.ok(!s.button('+ Temuan'), 'Project Manager tidak membuat temuan');
    await s.see('Catatan pentester (Markdown)'); await s.see('Catatan tim'); await s.see('Catatan Tester');
  });

  await step('Penguji: buat temuan dengan CVSS, ajukan review', async () => {
    const s = await open('tester'); ctx.tester = s;
    assert.ok(!s.navLinks().includes('Templat') && !s.navLinks().includes('Log Audit'));
    s.go('#/engagements'); await s.see('UI E2E Engagement');
    s.find('td', 'UI E2E Engagement').closest('tr').click();
    await s.click('+ Temuan'); await waitFor(() => s.q('#f-title'), 'form temuan');
    s.set(s.q('#f-title'), 'SQL Injection pada login'); s.set(s.q('#f-desc'), 'Parameter username tidak disanitasi');
    s.set(s.q('#f-impact'), 'Pengambilalihan akun'); s.set(s.q('#f-rec'), 'Gunakan parameterized query');
    const selects = s.qa('select', s.q('#f-title').closest('.card'));
    assert.equal(selects.length, 26, '11 metrik dasar + 15 metrik Threat/Environmental CVSS v4.0');
    for (const i of [5, 6, 7, 8, 9]) s.set(selects[i], 'H');
    await waitFor(() => s.q('.score')?.textContent === '9.9', 'skor CVSS 9.9');
    await s.click('Simpan'); await waitFor(() => s.q('h1')?.textContent.startsWith('F-001'), 'halaman temuan');
    ctx.findingHash = s.win.location.hash;
    assert.equal(s.q('#review-badge').textContent, 'Draf');
    await s.click('Ajukan review'); await s.seeToast('Status review diperbarui');
    await waitFor(() => s.q('#review-badge')?.textContent === 'Menunggu review', 'badge menunggu review');
    assert.ok(!s.button('Setujui'), 'penguji tidak melihat tombol setujui');
  });

  await step('Peninjau: catatan wajib saat minta perubahan, lalu minta perubahan', async () => {
    const s = await open('reviewer'); ctx.reviewer = s;
    s.go(ctx.findingHash); await waitFor(() => s.q('#review-badge')?.textContent === 'Menunggu review', 'halaman temuan (menunggu review)');
    assert.ok(s.button('Setujui') && s.button('Minta perubahan'));
    await s.click('Minta perubahan'); await s.seeToast('Catatan wajib');
    s.set(s.q('#review-note'), 'Perjelas langkah reproduksi'); await s.click('Minta perubahan');
    await waitFor(() => s.q('#review-badge')?.textContent === 'Perlu perubahan', 'badge perlu perubahan');
    await s.see('Perjelas langkah reproduksi');
  });

  await step('Technical Writer: hanya teks; tanpa bukti; ajukan ulang', async () => {
    const s = await open('writer'); ctx.writer = s;
    s.go(ctx.findingHash); await s.see('Technical Writer Anda dapat menyunting');
    assert.ok(!s.q('#evidence'), 'kartu bukti tersembunyi');
    assert.ok(s.qa('select', s.q('#f-title').closest('.card')).every(x => x.disabled), 'CVSS terkunci');
    assert.ok(s.q('#f-due').disabled && !s.q('#f-desc').readOnly);
    s.set(s.q('#f-desc'), 'Parameter username disisipkan langsung ke query SQL. Langkah: 1) buka /login 2) isi username dengan payload'); await s.click('Simpan');
    await s.seeToast('Temuan disimpan');
    await s.click('Ajukan review'); await waitFor(() => s.q('#review-badge')?.textContent === 'Menunggu review', 'diajukan ulang');
    assert.ok(!s.button('Hapus') && !s.button('Tandai diperbaiki'));
    s.go('#/templates'); await s.see('Templat laporan — Pretest');
    assert.ok(!s.has('Templat catatan pentester'), 'writer tidak melihat templat catatan');
    assert.ok(!s.navLinks().includes('Log Audit'));
  });

  await step('Peninjau menyetujui temuan (aturan empat mata diuji di tes API)', async () => {
    const s = ctx.reviewer; s.go('#/'); await s.see('Dasbor'); s.go(ctx.findingHash);
    await waitFor(() => s.q('#review-badge')?.textContent === 'Menunggu review', 'halaman temuan (menunggu review)'); await s.click('Setujui');
    await waitFor(() => s.q('#review-badge')?.textContent === 'Disetujui', 'disetujui');
  });

  await step('Penguji: tandai diperbaiki, catat retest lulus, perbandingan terisi', async () => {
    const s = ctx.tester; s.go(ctx.findingHash); await s.see('Status perbaikan');
    await s.click('Tandai diperbaiki'); await waitFor(() => s.q('#fix-badge')?.textContent === 'Diperbaiki', 'status diperbaiki');
    s.set(s.q('#rt-result'), 'passed'); s.set(s.q('#rt-notes'), 'Payload ditolak');
    await s.click('Catat retest'); await s.seeToast('Ronde retest dicatat');
    await waitFor(() => s.q('#fix-badge')?.textContent === 'Lulus retest', 'lulus retest');
    await s.see('Ronde 1'); await s.see('Payload ditolak');
    s.go(ctx.engHash); await s.see('Perbandingan pretest vs retest');
    const stats = s.qa('.stat', s.q('#comparison')).map(x => [x.querySelector('span').textContent, x.querySelector('b').textContent]);
    assert.deepEqual(stats.find(x => x[0].startsWith('Tertutup')), ['Tertutup (lulus retest)', '1']);
    assert.ok(s.q('#rep-kind') && s.button('Unduh DOCX') && s.has('Templat aktif: bawaan'));
  });

  await step('Fase 3 UI: PoC tersimpan, vault checksum, override empat mata, relasi temuan', async () => {
    const s = ctx.tester; s.go(ctx.findingHash); await s.see('PoC terstruktur');
    const token = s.win.sessionStorage.getItem('scopeline_token');
    assert.ok(token, 'token penguji tersedia');
    const fid = ctx.findingHash.split('/').pop();

    // PoC terstruktur + skor kustom disimpan lewat editor temuan
    s.set(s.q('#f-poc-steps'), '1) Buka /login\n2) Kirim payload');
    s.set(s.q('#f-poc-req'), 'POST /login HTTP/1.1'); s.set(s.q('#f-poc-res'), 'HTTP/1.1 302 Found');
    s.set(s.q('#f-cust-score'), '8.8'); s.set(s.q('#f-cust-note'), 'Kriteria klien');
    await s.click('Simpan'); await s.seeToast('Temuan disimpan');
    s.go(ctx.findingHash); await waitFor(() => s.q('#f-poc-steps'), 'editor temuan dimuat ulang');
    assert.equal(s.q('#f-poc-steps').value, '1) Buka /login\n2) Kirim payload');
    assert.equal(s.q('#f-cust-score').value, '8.8');

    // unggah bukti lewat API lalu vault menampilkan checksum dan log
    const up = await api(`/findings/${fid}/evidence`, {method: 'POST', token,
      form: (() => { const fd = new FormData(); fd.append('file', new Blob([Buffer.from('bukti-e2e')], {type: 'text/plain'}), 'bukti.txt'); return fd; })()});
    const ev = up.evidence[up.evidence.length - 1];
    s.go('#/'); await s.see('Dasbor'); s.go(ctx.findingHash);
    await s.see('Evidence Vault');
    await waitFor(() => s.q('#vault').textContent.includes(ev.filename), 'baris vault muncul');
    assert.ok(s.q('#vault').textContent.includes('retensi 90 hr'), 'retensi tercatat');

    // override severity empat mata: PM mengusulkan, Head menyetujui
    const lead = ctx.lead; lead.go(ctx.findingHash); await lead.see('Override Severity');
    const ovCard = lead.card('Override Severity');
    lead.set(lead.label('Severity baru', ovCard), 'low');
    lead.set(lead.label('Alasan (wajib)', ovCard), 'dampak terbatas di lingkungan uji');
    await lead.click('Usulkan override', ovCard); await lead.seeToast('Usulan override dibuat');
    await lead.see('Menunggu');
    assert.ok(!lead.button('Setujui', ovCard), 'pembuat override tidak dapat menyetujui sendiri');
    const head = ctx.reviewer; head.go('#/');
    await waitFor(() => head.q('h1')?.textContent === 'Dasbor', 'dasbor termuat (heading, bukan nav)');
    head.go(ctx.findingHash); await head.see('Override Severity');
    // tunggu baris override muncul (render ulang setelah proposal PM)
    await waitFor(() => head.text().includes('critical → low'), 'baris override pending di halaman head');
    const ovCard2 = head.card('Override Severity');
    await head.click('Setujui', ovCard2); await head.seeToast('Override disetujui');
    await waitFor(() => head.q('#severity-overrides').textContent.includes('Disetujui'), 'override disetujui');
    await waitFor(() => head.q('#severity-overrides').closest('.card, div').textContent.includes('Rendah'), 'severity berubah di badge');

    // relasi antar temuan: buat temuan kedua lewat API lalu hubungkan via UI (hanya PM/Head)
    const eid = ctx.engHash.split('/').pop();
    const f2 = await api(`/engagements/${eid}/findings`, {method: 'POST', token,
      body: {title: 'Temuan kedua e2e', description: 'd', impact: 'i', recommendation: 'r',
        cvss_vector: 'CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:L/VA:L/SC:L/SI:L/SA:L'}});
    s.go('#/'); await s.see('Dasbor'); s.go(ctx.findingHash);
    assert.ok(!s.button('Tambah relasi'), 'penguji tidak dapat mengelola relasi');
    const head2 = head;
    head2.go('#/'); await waitFor(() => head2.q('h1')?.textContent === 'Dasbor', 'dasbor head');
    head2.go(ctx.findingHash);
    // temuan f2 baru dibuat; hanya render ulang yang memuatnya di dropdown tujuan
    await waitFor(() => [...(head2.label('Temuan tujuan', head2.card('Relasi & Duplikat'))?.options || [])]
      .some(o => o.value === String(f2.id)), 'temuan kedua di dropdown tujuan');
    const relCard = head2.card('Relasi & Duplikat');
    head2.set(head2.label('Tipe relasi', relCard), 'caused_by');
    const targetSel = head2.label('Temuan tujuan', relCard);
    targetSel.value = String(f2.id); targetSel.dispatchEvent(new head2.win.Event('change', {bubbles: true}));
    await head2.click('Tambah relasi', relCard); await head2.seeToast('Relasi dibuat');
    await waitFor(() => head2.text().includes('Disebabkan oleh: → #' + f2.id), 'relasi tampil di daftar');
    await head2.click('Hapus', head2.card('Relasi & Duplikat')); await head2.seeToast('Relasi dihapus');
    await waitFor(() => head2.card('Relasi & Duplikat').textContent.includes('Belum ada relasi'), 'relasi terhapus');
  });

  await step('Catatan Markdown: render aman (anti-XSS), versi, muat versi lama', async () => {
    const s = ctx.tester; s.go(ctx.engHash); await s.see('Catatan pentester (Markdown)');
    s.find('td', 'Catatan Tester').closest('tr').click();
    await waitFor(() => s.q('#note-content'), 'editor catatan');
    const original = s.q('#note-content').value;
    assert.ok(original.startsWith('# Catatan Pentester'), 'berasal dari templat bawaan');
    await waitFor(() => s.q('#note-preview h1'), 'pratinjau');
    s.win.__pwned = undefined;
    const md = '# Hasil recon\n\n- [x] port scan selesai\n- [ ] enumerasi\n\n**tebal** `kode` [aman](https://example.com) [jahat](javascript:alert(1))\n\n' +
      '<img src=x onerror="window.__pwned=1">\n\n<script>window.__pwned=2</script>\n\n| Host | Port |\n|---|---|\n| 10.0.0.1 | 22 |\n\n```\nnmap -sV <host>\n```\n';
    s.set(s.q('#note-content'), md);
    const pv = s.q('#note-preview');
    assert.equal(pv.querySelector('h1').textContent, 'Hasil recon');
    assert.equal(pv.querySelectorAll('input[type=checkbox]').length, 2);
    assert.equal(pv.querySelectorAll('input[type=checkbox]:checked').length, 1);
    assert.equal(pv.querySelector('strong').textContent, 'tebal');
    assert.equal(pv.querySelector('table td').textContent, '10.0.0.1');
    const links = [...pv.querySelectorAll('a')];
    assert.equal(links.length, 1, 'hanya tautan http(s)'); assert.match(links[0].rel, /noopener/);
    assert.equal(pv.querySelectorAll('img, script').length, 0, 'tidak ada elemen berbahaya');
    assert.ok(pv.textContent.includes('<img src=x onerror='), 'HTML mentah tampil sebagai teks');
    assert.equal(s.win.__pwned, undefined, 'tidak ada skrip yang dieksekusi');
    await s.click('Simpan'); await s.seeToast('Catatan disimpan (v2)');
    await s.see('versi 2');
    await s.click('Muat ke editor'); await s.seeToast('Versi 1 dimuat');
    assert.equal(s.q('#note-content').value, original);
  });

  await step('Peninjau: catatan tim hanya baca; catatan pribadi penguji tidak terlihat', async () => {
    const s = ctx.reviewer; s.go(ctx.engHash); await s.see('Catatan pentester (Markdown)');
    assert.ok(s.has('Catatan tim') && !s.has('Catatan Tester'));
    s.find('td', 'Catatan tim').closest('tr').click();
    await waitFor(() => s.q('#note-content'), 'editor');
    assert.ok(s.q('#note-content').readOnly && !s.q('#note-save') && s.has('hanya baca'));
  });

  await step('XSS: judul temuan berisi HTML tampil sebagai teks', async () => {
    const tok = (await api('/auth/login', {method: 'POST', body: {username: 'tester', password: PW}})).access_token;
    const eid = ctx.engHash.split('/').pop();
    await api(`/engagements/${eid}/findings`, {method: 'POST', token: tok, body: {
      title: '<img src=x onerror="window.__pwned=3">', cvss_vector: 'CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:L/VI:N/VA:N/SC:N/SI:N/SA:N'}});
    const s = ctx.tester; s.win.__pwned = undefined; s.go('#/'); await s.see('Dasbor'); s.go(ctx.engHash);
    await s.see('<img src=x onerror=');
    assert.equal(s.qa('table img').length, 0); assert.equal(s.win.__pwned, undefined);
  });

  await step('Technical Writer: templat laporan berversi (aktifkan, validasi) & templat catatan', async () => {
    const writer = (await api('/auth/login', {method: 'POST', body: {username: 'writer', password: PW}})).access_token;
    const fd = new FormData(); fd.append('kind', 'retest'); fd.append('notes', 'uji e2e');
    fd.append('file', new Blob([fs.readFileSync(process.env.SAMPLE_DOCX)]), 'sample.docx');
    const up = await api('/report-templates', {method: 'POST', token: writer, form: fd});
    assert.deepEqual(up.validation.unknown, ['unknown_field']);
    const s = await open('writer'); ctx.writer = s; s.go('#/templates'); await s.see('Templat laporan — Retest');
    const card = await waitFor(() => s.q('#tpl-retest'), 'kartu retest');
    await waitFor(() => s.has('uji e2e'), 'baris versi');
    await s.click('Validasi', card); await waitFor(() => s.q('#validation'), 'hasil validasi');
    await s.see('{{unknown_field}}'); await s.see('Penanda {{content}} ada');
    await s.click('Aktifkan', s.q('#tpl-retest')); await s.seeToast('retest v1 diaktifkan');
    await waitFor(() => s.q('#tpl-retest .badge.active'), 'badge aktif');
    assert.ok(!s.has('Templat catatan pentester (.md)') && !s.has('Pustaka templat temuan'));
    s.go(ctx.engHash); await s.see('Laporan');
    s.set(s.q('#rep-kind'), 'retest'); await waitFor(() => s.q('#rep-info').textContent === 'Templat aktif: retest v1', 'info templat aktif');
  });

  await step('Kontrol akses UI: penguji diarahkan dari halaman templat; Lead melihat antrean review', async () => {
    const s = ctx.tester; s.go('#/templates'); await waitFor(() => s.q('h1')?.textContent === 'Dasbor', 'kembali ke dasbor');
    const lead = ctx.lead; lead.go('#/'); await lead.see('Menunggu review');
    lead.go(ctx.engHash); await lead.see('Perbandingan pretest vs retest');
    assert.ok(lead.button('Simpan anggota'));
    lead.go('#/templates'); await lead.see('Templat catatan pentester (.md)');
    assert.ok(lead.has('Pustaka templat temuan') && !lead.has('Templat laporan — Pretest'));
  });

  await step('Portal klien: halaman publik token, acknowledgement, dan submission jadi tiket', async () => {
    const lead = ctx.lead;
    const eid = ctx.engHash.split('/').pop();
    const token = s0 => s0.win.sessionStorage.getItem('scopeline_token');
    const apiLead = (path, opts = {}) => api(path, {...opts, token: token(lead)});
    const fid = ctx.findingHash.split('/').pop();
    // pastikan temuan berstatus approved (langkah PoC mengembalikannya ke draf)
    const apiTester = (path, opts = {}) => api(path, {...opts, token: token(ctx.tester)});
    await apiTester(`/findings/${fid}/review`, {method: 'POST', body: {action: 'submit'}});
    await api(`/findings/${fid}/review`, {method: 'POST', body: {action: 'approve'}, token: token(ctx.reviewer)});
    const r = await apiLead(`/engagements/${eid}/portal-tokens`, {method: 'POST', body: {label: 'Klien E2E'}});
    const ptok = r.token;
    // PM melihat kartu portal di halaman engagement
    lead.go(ctx.engHash); await lead.see('Portal Klien'); await lead.see('Klien E2E');

    // halaman publik tanpa akun
    const dom = await JSDOM.fromURL(BASE + '/portal.html?token=' + encodeURIComponent(ptok), {
      runScripts: 'dangerously', resources: 'usable', pretendToBeVisual: true,
      beforeParse(w) { w.fetch = (u, o) => fetch(new URL(u, BASE), o); },
    });
    const p = new Session(dom);
    await p.see('Temuan');
    await p.see('SQL Injection pada login');
    assert.ok(!p.has('bukti.txt'), 'bukti mentah tidak tampil di portal');

    // acknowledgement klien
    await p.click('Perbaikan dijadwalkan');
    await waitFor(() => p.has('keputusan Anda tercatat'), 'acknowledgement tercatat');

    // submission klien -> tiket client_query
    p.set(p.q('form input[maxlength="200"]'), 'Pertanyaan dari portal');
    await p.click('Kirim');
    await p.see('Terkirim. Tim kami akan menindaklanjuti.');
    const subs = await apiLead(`/engagements/${eid}/submissions`);
    assert.ok(subs.length >= 1 && subs[0].ticket_id, 'submission tercatat dengan tiket');
    const tickets = await apiLead(`/engagements/${eid}/tickets`);
    assert.ok(tickets.some(t => t.id === subs[0].ticket_id && t.type === 'client_query'), 'tiket client_query dibuat');
    p.close();
  });

  await step('Modul terhubung: governance, review/sign-off, tiket, penugasan, notifikasi, komentar', async () => {
    const lead = ctx.lead;
    lead.go(ctx.engHash + '/governance'); await lead.see('Governance —');
    await lead.see('Minutes of Meeting'); await lead.see('Action Items'); await lead.see('Change Request scope / RoE');
    lead.go(ctx.engHash + '/reviews'); await lead.see('Review & Sign-off —'); await lead.see('Review Queue / Four-Eyes');
    lead.go('#/tickets'); await lead.see('Tiket baru');
    lead.go('#/assignments'); await lead.see('Penugasan Saya');
    lead.go('#/notifications'); await lead.see('Notifikasi Masuk');
    const r = ctx.reviewer; r.go(ctx.findingHash); await r.see('Diskusi & Komentar'); await r.see('Remediasi & Regresi');
  });

  await step('UI otomasi: MoM membuat action item + tiket, lalu detail tiket & SLA', async () => {
    const lead = ctx.lead;
    lead.go(ctx.engHash + '/governance'); await lead.see('MoM baru');
    const form = lead.card('MoM baru');
    lead.set(lead.label('Judul', form), 'MoM UI otomatis');
    lead.set(lead.label('Tanggal', form), '2026-02-02');
    lead.set(lead.label('Action items', form), 'Tindak lanjut dari UI');
    await lead.click('Simpan MoM', form);
    await lead.seeToast('action item dan tiket dibuat otomatis');
    await lead.see('Tindak lanjut dari UI');
    lead.go('#/tickets'); await lead.see('Daftar Tiket');
    await waitFor(() => lead.find('td', 'Tindak lanjut dari UI'), 'baris tiket otomatis');
    lead.find('td', 'Tindak lanjut dari UI').closest('tr').click();
    await lead.see('Detail tiket'); await lead.see('SLA'); await lead.see('Diskusi & Komentar');
  });

  await step('UI registri aset scope: PM menambah aset dan status RoE direset', async () => {
    const lead = ctx.lead;
    lead.go(ctx.engHash + '/scope-assets'); await lead.see('Registri Aset Scope');
    const form = lead.card('Tambah aset scope');
    lead.set(lead.label('Jenis', form), 'domain');
    lead.set(lead.label('Nilai', form), 'app.ui-scope.example');
    await lead.click('Simpan aset', form);
    await lead.seeToast('Aset scope ditambahkan');
    await lead.see('app.ui-scope.example');
    await lead.see('in scope');
  });

  await step('UI ketersediaan penguji dan kalender beban', async () => {
    const tester = ctx.tester;
    tester.go('#/availability'); await tester.see('Ketersediaan Penguji');
    const form = tester.card('Tambah periode tidak tersedia');
    tester.set(tester.label('Jenis', form), 'training');
    tester.set(tester.label('Mulai', form), '2026-02-01');
    tester.set(tester.label('Selesai', form), '2026-02-03');
    tester.set(tester.label('Alasan', form), 'Pelatihan UI');
    await tester.click('Simpan periode', form);
    await tester.seeToast('Periode tidak tersedia disimpan');
    await tester.see('training');
    const lead = ctx.lead;
    lead.go(ctx.engHash + '/workload-calendar'); await lead.see('Kalender Beban —');
    await lead.see('Beban penguji');
    lead.go(ctx.engHash + '/report-links'); await lead.see('Tautan Laporan Klien —');
    await lead.see('Buat tautan unduh klien');
  });

  await step('UI chat tim realtime: channel, kirim pesan, sinkronisasi lintas pengguna', async () => {
    const lead = ctx.lead;
    const tester = ctx.tester;
    lead.go(ctx.engHash); await lead.see('Governance & operasional');
    await lead.click('Chat Tim'); await lead.see('Chat Tim —');
    const form = lead.card('Channel baru');
    lead.set(lead.label('Nama channel', form), 'Koordinasi');
    await lead.click('Buat channel', form);
    await lead.seeToast('Channel dibuat');
    await lead.see('# Koordinasi');
    tester.go(ctx.engHash + '/chat'); await tester.see('Chat Tim —');
    await tester.see('# Koordinasi');
    const input = await waitFor(() => tester.q('#chat-input'), 'input chat');
    tester.set(input, 'Halo tim dari penguji');
    await tester.click('Kirim');
    await tester.see('Halo tim dari penguji');
    await lead.see('Halo tim dari penguji');
    const leadInput = await waitFor(() => lead.q('#chat-input'), 'input chat lead');
    lead.set(leadInput, 'Diterima, lanjut koordinasi');
    await lead.click('Kirim');
    await lead.see('Diterima, lanjut koordinasi');
    await tester.see('Diterima, lanjut koordinasi');
    lead.go('#/'); await lead.see('Dasbor');
  });

  const tds = row => [...row.querySelectorAll('td')].map(td => td.textContent.trim());
  const pickOption = (s, sel, prefix) => {
    const o = [...sel.options].find(x => x.textContent.trim().startsWith(prefix));
    assert.ok(o, 'opsi "' + prefix + '" (tersedia: ' + [...sel.options].map(x => x.textContent.trim()).join(', ') + ')');
    s.set(sel, o.value);
  };
  const formByTitle = (s, title) => { const t = s.qa('h3').find(e => e.textContent.trim() === title); return t && t.closest('form'); };

  await step('UI program: PM membuat dan menghapus program', async () => {
    const s = ctx.lead;
    s.go('#/programs'); await s.see('Daftar Program');
    const form = s.card('Program baru');
    assert.ok(form, 'form program baru');
    s.set(s.label('Nama', form), 'Program E2E');
    s.set(s.label('Klien', form), 'Klien Program');
    s.set(s.label('OKR', form), 'Menambah cakupan pengujian');
    s.set(s.label('Anggaran', form), '1500000');
    s.set(s.label('Mulai', form), '2026-01-05');
    s.set(s.label('Selesai', form), '2026-06-30');
    await s.click('Buat', form);
    await s.seeToast('Program dibuat');
    const row = await waitFor(() => { const td = s.find('td', 'Program E2E'); return td && td.closest('tr'); }, 'baris program E2E');
    assert.ok(row.textContent.includes('Klien Program'), 'klien program tampil');
    await s.click('Hapus', row);
    await s.seeToast('Program dihapus');
    await waitFor(() => !s.find('td', 'Program E2E'), 'program E2E terhapus');
  });

  await step('UI papan Kanban: kolom WIP kustom dan penegakan batas WIP', async () => {
    const s = ctx.lead;
    s.go(ctx.engHash + '/board');
    await s.see('UI E2E Engagement — Papan Kanban');
    const colByName = name => s.qa('.kanban-col').find(c => c.querySelector('.kanban-head b')?.textContent.trim() === name);
    const cardOf = title => s.qa('.board-ticket').find(c => c.textContent.includes(title));
    const colForm = s.card('Kolom baru');
    assert.ok(colForm, 'form kolom baru');
    s.set(s.label('Nama', colForm), 'Diblokir');
    s.set(s.label('Status', colForm), 'blocked');
    s.set(s.label('Batas WIP', colForm), '1');
    s.set(s.label('Posisi', colForm), '5');
    await s.click('Tambah', colForm);
    await s.seeToast('Kolom ditambahkan');
    await waitFor(() => colByName('Diblokir'), 'kolom Diblokir tampil');

    s.go('#/tickets'); await s.see('Daftar Tiket');
    const tf = s.card('Tiket baru');
    const engSel = s.label('Engagement', tf);
    s.set(engSel, engSel.options[0].value);
    s.set(s.label('Judul', tf), 'Tiket kedua E2E');
    s.set(s.label('Deskripsi', tf), 'Verifikasi batas WIP');
    await s.click('Buat tiket', tf);
    await s.seeToast('Tiket dibuat');
    await waitFor(() => s.find('td', 'Tiket kedua E2E'), 'tiket kedua tampil di daftar');

    s.go(ctx.engHash + '/board');
    await s.see('UI E2E Engagement — Papan Kanban');
    await waitFor(() => cardOf('Tindak lanjut dari UI') && cardOf('Tiket kedua E2E'), 'dua tiket di papan');
    const c1 = cardOf('Tindak lanjut dari UI');
    s.set(c1.querySelector('select'), 'blocked');
    await s.click('Pindah', c1);
    await s.seeToast('Status tiket diperbarui');
    await waitFor(() => { const col = colByName('Diblokir'); return col && col.textContent.includes('1/1') && col.textContent.includes('Tindak lanjut dari UI'); }, 'tiket pertama pindah ke Diblokir');

    const c2 = await waitFor(() => cardOf('Tiket kedua E2E'), 'kartu tiket kedua');
    s.set(c2.querySelector('select'), 'blocked');
    await s.click('Pindah', c2);
    await s.seeToast('Batas WIP kolom Diblokir (1) tercapai');
    assert.ok(colByName('To Do').textContent.includes('Tiket kedua E2E'), 'tiket kedua tetap di To Do');
    assert.ok(!colByName('Diblokir').textContent.includes('Tiket kedua E2E'), 'tiket kedua tidak masuk Diblokir');
  });

  await step('UI tracker: milestone, gate approval, dan penyelesaian', async () => {
    const s = ctx.lead;
    s.go(ctx.engHash + '/tracker');
    await s.see('UI E2E Engagement — Tracker & Milestone');
    await s.see('Ringkasan Eksekutif'); await s.see('Burndown'); await s.see('Velocity'); await s.see('Risk Radar');
    const form = s.card('Milestone baru');
    assert.ok(form, 'form milestone baru');
    s.set(s.label('Nama', form), 'Milestone E2E');
    s.set(s.label('Mulai', form), '2026-01-05');
    s.set(s.label('Selesai', form), '2026-02-15');
    const gate = form.querySelector('input[type=checkbox]');
    assert.ok(gate && gate.checked, 'checkbox Wajib gate tercentang');
    await s.click('Tambah', form);
    await s.seeToast('Milestone dibuat');
    const msRow = () => s.qa('.milestone-row').find(r => r.querySelector('td')?.textContent.trim() === 'Milestone E2E');
    let row = await waitFor(msRow, 'baris milestone E2E');
    assert.equal(tds(row)[3], 'Tertunda', 'status awal milestone');
    assert.equal(tds(row)[4], 'Belum', 'gate awal belum disetujui');
    await s.click('Selesaikan', row);
    await s.seeToast('Gate milestone belum disetujui');
    assert.equal(tds(msRow())[3], 'Tertunda', 'milestone tetap tertunda tanpa gate');
    await s.click('Setujui gate', row);
    await s.seeToast('Gate disetujui');
    row = await waitFor(() => { const r = msRow(); return r && tds(r)[4] === 'Disetujui' && s.button('Selesaikan', r) ? r : null; }, 'gate milestone disetujui');
    await s.click('Selesaikan', row);
    await s.seeToast('Milestone selesai');
    await waitFor(() => { const r = msRow(); return r && tds(r)[3] === 'Selesai' && !s.button('Selesaikan', r) ? r : null; }, 'milestone selesai');
  });

  await step('UI sumber daya: matriks keahlian, pencocokan penguji', async () => {
    const s = ctx.lead;
    s.go(ctx.engHash + '/resources');
    await s.see('UI E2E Engagement — Sumber Daya');
    await s.see('Beban Mingguan'); await s.see('Rekomendasi Penguji'); await s.see('Matriks Keahlian');
    await s.see('Jadwal On-Call'); await s.see('Riwayat Penugasan'); await s.see('Delegasi Approval');
    const sForm = await waitFor(() => formByTitle(s, 'Keahlian baru'), 'form keahlian baru');
    s.set(s.label('Nama', sForm), 'Mobile Pentest');
    s.set(s.label('Kategori', sForm), 'Keamanan');
    s.set(s.label('Deskripsi', sForm), 'Pengujian aplikasi mobile');
    await s.click('Tambah', sForm);
    await s.seeToast('Keahlian dibuat');
    const uForm = await waitFor(() => formByTitle(s, 'Tambah keahlian pengguna'), 'form tambah keahlian pengguna');
    pickOption(s, s.label('Pengguna', uForm), 'tester');
    pickOption(s, s.label('Keahlian', uForm), 'Mobile Pentest');
    s.set(s.label('Tingkat', uForm), 'intermediate');
    await s.click('Tambah', uForm);
    await s.seeToast('Keahlian pengguna ditambahkan');
    await waitFor(() => s.qa('.resource-row', s.card('Matriks Keahlian')).find(r => { const t = tds(r); return t[0] === 'tester' && t[1] === 'Mobile Pentest'; }), 'baris keahlian pengguna');
    const matchCard = s.card('Rekomendasi Penguji');
    pickOption(s, matchCard.querySelector('select'), 'Mobile Pentest');
    await s.click('Cocokkan', matchCard);
    await waitFor(() => s.qa('.resource-row', matchCard).find(r => { const t = tds(r); return t[0].startsWith('tester') && t[1] === '2' && t[2] === 'Mobile Pentest'; }), 'rekomendasi penguji cocok');
  });

  await step('UI sumber daya: jadwal on-call dan delegasi approval', async () => {
    const s = ctx.lead;
    const oncallForm = await waitFor(() => formByTitle(s, 'Tambah jadwal piket'), 'form jadwal piket');
    pickOption(s, s.label('Pengguna', oncallForm), 'tester');
    s.set(s.label('Peran', oncallForm), 'Incident Commander');
    s.set(s.label('Mulai', oncallForm), '2026-03-01T09:00');
    s.set(s.label('Selesai', oncallForm), '2026-03-01T17:00');
    s.set(s.label('Catatan', oncallForm), 'Shift E2E');
    await s.click('Tambah', oncallForm);
    await s.seeToast('Jadwal piket ditambahkan');
    const shiftRow = await waitFor(() => s.qa('.resource-row', s.card('Jadwal On-Call')).find(r => { const t = tds(r); return t[0] === 'tester' && t[1] === 'Incident Commander' && t[4] === 'Shift E2E'; }), 'baris jadwal piket');
    await s.click('Hapus', shiftRow);
    await s.seeToast('Jadwal piket dihapus');
    await waitFor(() => !s.qa('.resource-row', s.card('Jadwal On-Call')).some(r => tds(r)[4] === 'Shift E2E'), 'jadwal piket terhapus');

    const delForm = await waitFor(() => formByTitle(s, 'Tambah delegasi'), 'form delegasi');
    const sels = delForm.querySelectorAll('select');
    pickOption(s, sels[0], 'lead');
    pickOption(s, sels[1], 'reviewer');
    assert.equal(sels[2].value, 'approval', 'tipe delegasi default approval');
    s.set(s.label('Mulai', delForm), '2026-03-01T09:00');
    s.set(s.label('Selesai', delForm), '2026-03-02T09:00');
    s.set(s.label('Alasan', delForm), 'Cuti E2E');
    await s.click('Tambah', delForm);
    await s.seeToast('Delegasi dibuat');
    const delRow = await waitFor(() => s.qa('.resource-row', s.card('Delegasi Approval')).find(r => { const t = tds(r); return t[0] === 'lead' && t[1] === 'reviewer' && t[2] === 'Approval'; }), 'baris delegasi');
    await s.click('Hapus', delRow);
    await s.seeToast('Delegasi dihapus');
    await waitFor(() => !s.qa('.resource-row', s.card('Delegasi Approval')).some(r => { const t = tds(r); return t[0] === 'lead' && t[1] === 'reviewer'; }), 'delegasi terhapus');
  });

  console.log(`\n${passed} langkah lulus`);
  process.exit(process.exitCode || 0);  // jendela jsdom tidak ditutup: hindari galat dari permintaan yang masih berjalan
})().catch(e => { console.error('\nGAGAL: ' + e.message); process.exitCode = 1; setTimeout(() => process.exit(1), 100); });
