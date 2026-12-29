'use strict';
// Portal klien SCOPELINE: akses baca-saja tanpa akun via token portal.
(function () {
  const box = document.getElementById('portal-box');
  const token = new URLSearchParams(window.location.search).get('token');
  const el = (tag, props, ...kids) => {
    const node = document.createElement(tag);
    Object.entries(props || {}).forEach(([k, v]) => {
      if (v === null || v === undefined || v === false) return;
      if (k === 'class') node.className = v;
      else if (k === 'text') node.textContent = v;
      else if (k.startsWith('on')) node.addEventListener(k.slice(2).toLowerCase(), v);
      else node.setAttribute(k, v === true ? '' : v);
    });
    kids.flat().forEach(kid => { if (kid !== null && kid !== undefined) node.append(kid.nodeType ? kid : document.createTextNode(String(kid))); });
    return node;
  };
  const SEV = {critical: 'Kritis', high: 'Tinggi', medium: 'Sedang', low: 'Rendah', none: 'Info'};
  const RESULT = {passed: 'Lulus', failed: 'Gagal', partial: 'Sebagian'};
  const FSTAT = {open: 'Terbuka', fixed: 'Diperbaiki', retest_passed: 'Lulus retest', false_positive: 'False positive', accepted_risk: 'Risiko diterima', duplicate: 'Duplikat'};
  const ACK = {fix_planned: 'Perbaikan dijadwalkan', accept_risk: 'Risiko diterima'};

  const renderMessage = (title, message, isError) => {
    box.replaceChildren(
      el('h1', {}, 'SCOPE', el('b', {}, 'LINE')),
      el('h2', {}, title),
      el('p', {class: isError ? 'err' : 'muted'}, message),
    );
  };

  async function api(path, opts) {
    const res = await fetch('/api' + path, Object.assign({headers: {'Content-Type': 'application/json'}}, opts,
      opts && opts.body ? {body: JSON.stringify(opts.body)} : {}));
    if (!res.ok) {
      let msg = 'Terjadi kesalahan (' + res.status + ')';
      try { const j = await res.json(); if (j.detail) msg = typeof j.detail === 'string' ? j.detail : msg; } catch (_) {}
      throw new Error(msg);
    }
    return res.status === 204 ? null : res.json();
  }

  function findingCard(f) {
    const ackList = (f.acknowledgments || []).map(a => el('p', {class: 'muted'},
      `${ACK[a.decision] || a.decision}${a.client_name ? ' — ' + a.client_name : ''}` +
      (a.valid_until ? ` (berlaku sampai ${a.valid_until})` : '') +
      (a.note ? `: ${a.note}` : '')));
    const note = el('input', {maxlength: '120', placeholder: 'Nama Anda / perusahaan (opsional)'});
    const ackNote = el('input', {maxlength: '200', placeholder: 'Catatan (opsional)'});
    const validUntil = el('input', {type: 'date'});
    const status = el('p', {class: 'muted'});
    const submit = decision => async () => {
      const body = {decision, note: ackNote.value, client_name: note.value};
      if (decision === 'accept_risk') body.valid_until = validUntil.value || null;
      try {
        await api(`/client-portal/${encodeURIComponent(token)}/findings/${f.id}/acknowledge`, {method: 'POST', body});
        status.textContent = 'Terima kasih, keputusan Anda tercatat.';
        setTimeout(() => window.location.reload(), 1200);
      } catch (e) { status.textContent = e.message; status.className = 'err'; }
    };
    return el('div', {class: 'card'},
      el('div', {class: 'between'}, el('b', {}, `${f.code} — ${f.title}`), el('span', {class: 'badge ' + f.severity}, SEV[f.severity] || f.severity)),
      el('p', {}, f.description || '-'),
      el('p', {}, el('b', {}, 'Dampak: '), f.impact || '-'),
      el('p', {}, el('b', {}, 'Rekomendasi: '), f.recommendation || '-'),
      el('p', {class: 'muted'}, 'Status perbaikan: ' + (FSTAT[f.status] || f.status) +
        (f.due_date ? ` · tenggat ${f.due_date}` : '')),
      (f.retests || []).length ? el('p', {class: 'muted'}, 'Ronde retest: ' +
        f.retests.map(r => `R${r.round_no} ${RESULT[r.result] || r.result}`).join(' · ')) : null,
      ackList.length ? ackList : null,
      el('div', {class: 'row'}, el('div', {}, el('label', {}, 'Nama'), note),
        el('div', {}, el('label', {}, 'Catatan'), ackNote),
        el('div', {}, el('label', {}, 'Berlaku sampai (accept risk)'), validUntil)),
      el('div', {class: 'actions'},
        el('button', {type: 'button', onclick: submit('fix_planned')}, 'Perbaikan dijadwalkan'),
        el('button', {type: 'button', class: 'warn', onclick: submit('accept_risk')}, 'Terima risiko')),
      status);
  }

  if (!token) {
    renderMessage('Tautan tidak valid', 'Token portal tidak ditemukan pada tautan.', true);
    return;
  }
  api(`/client-portal/${encodeURIComponent(token)}/overview`).then(data => {
    const eng = data.engagement || {};
    const kids = [
      el('h1', {}, (eng.brand_name || 'SCOPE') , eng.brand_name ? el('b', {}, ' portal klien') : el('b', {}, 'LINE')),
      el('p', {class: 'muted'}, `${eng.client || '-'} · ${eng.name || '-'} · status ${eng.status}`),
      el('div', {class: 'stats'},
        el('div', {class: 'stat'}, el('b', {}, (data.summary || {}).findings_total ?? 0), el('span', {class: 'muted'}, 'Temuan disetujui')),
        el('div', {class: 'stat'}, el('b', {}, (data.summary || {}).retest_passed ?? 0), el('span', {class: 'muted'}, 'Lulus retest')),
        el('div', {class: 'stat'}, el('b', {}, (data.summary || {}).retest_pending ?? 0), el('span', {class: 'muted'}, 'Menunggu retest'))),
    ];
    if (data.token_kind === 'guest_reviewer') kids.push(el('p', {class: 'muted'}, 'Anda diunduh sebagai reviewer tamu: hanya temuan yang ditugaskan yang ditampilkan.'));
    kids.push(el('h2', {}, 'Temuan'));
    (data.findings || []).length
      ? kids.push(...data.findings.map(findingCard))
      : kids.push(el('p', {class: 'muted'}, 'Belum ada temuan yang disetujui.'));
    if ((data.published_reports || []).length) {
      kids.push(el('h2', {}, 'Laporan final'));
      kids.push(...data.published_reports.map(p => el('p', {class: 'muted'},
        `Laporan ${p.kind} — checksum ${(p.checksum_sha256 || '').slice(0, 16)}… (${String(p.published_at).slice(0, 10)}). ` +
        'Unduh melalui tautan laporan final dari Project Manager.')));
    }
    if ((data.moms || []).length) {
      kids.push(el('h2', {}, 'MoM terpublikasi'));
      kids.push(...data.moms.map(m => el('p', {class: 'muted'}, `${m.title} (${m.date})`)));
    }
    if (data.token_kind !== 'guest_reviewer') {
      const title = el('input', {maxlength: '200', placeholder: 'Judul pertanyaan atau permintaan'});
      const body = el('textarea', {maxlength: '20000', placeholder: 'Detail…'});
      const kind = el('select', {},
        el('option', {value: 'question'}, 'Pertanyaan'),
        el('option', {value: 'clarification'}, 'Klarifikasi'),
        el('option', {value: 'retest_request'}, 'Permintaan retest'));
      const st = el('p', {class: 'muted'});
      kids.push(el('h2', {}, 'Kirim pertanyaan / permintaan'),
        el('form', {
          onsubmit: async ev => {
            ev.preventDefault();
            try {
              await api(`/client-portal/${encodeURIComponent(token)}/submissions`,
                {method: 'POST', body: {title: title.value, body: body.value, kind: kind.value}});
              st.textContent = 'Terkirim. Tim kami akan menindaklanjuti.';
              title.value = ''; body.value = '';
            } catch (e) { st.textContent = e.message; st.className = 'err'; }
          }},
          el('div', {class: 'row'}, el('div', {}, el('label', {}, 'Jenis'), kind), el('div', {}, el('label', {}, 'Judul'), title)),
          el('label', {}, 'Detail'), body,
          el('div', {class: 'actions'}, el('button', {type: 'submit', class: 'prim'}, 'Kirim')), st));
    }
    box.replaceChildren(...kids);
  }).catch(e => renderMessage('Portal tidak dapat diakses', e.message, true));
})();
