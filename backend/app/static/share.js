'use strict';
(function () {
  const box = document.getElementById('share-box');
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
  const renderMessage = (title, message, isError) => {
    box.replaceChildren(
      el('h1', {}, 'SCOPE', el('b', {}, 'LINE')),
      el('h2', {}, title),
      el('p', { class: isError ? 'err' : 'muted' }, message),
    );
  };
  if (!token) {
    renderMessage('Tautan tidak valid', 'Token unduhan tidak ditemukan pada tautan.', true);
    return;
  }
  const code = el('input', { type: 'password', id: 'share-code', autocomplete: 'off', required: true, maxlength: '128', placeholder: 'Kode akses dari Project Manager' });
  const format = el('select', { id: 'share-format' },
    el('option', { value: 'docx' }, 'DOCX'),
    el('option', { value: 'pdf' }, 'PDF'));
  const status = el('p', { class: 'muted', id: 'share-status' }, 'Masukkan kode akses untuk mengunduh laporan final.');
  const button = el('button', { type: 'submit', class: 'prim' }, 'Unduh laporan');
  const form = el('form', {
    onsubmit: async (ev) => {
      ev.preventDefault();
      button.disabled = true;
      status.className = 'muted';
      status.textContent = 'Memproses unduhan…';
      try {
        const res = await fetch(`/api/public/report-links/${encodeURIComponent(token)}/download?format=${encodeURIComponent(format.value)}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ access_code: code.value }),
        });
        if (!res.ok) {
          let msg = `Gagal mengunduh (${res.status})`;
          try { const j = await res.json(); if (typeof j.detail === 'string') msg = j.detail; } catch (_) { /* ignore */ }
          throw new Error(msg);
        }
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = el('a', { href: url, download: format.value === 'pdf' ? 'laporan-final.pdf' : 'laporan-final.docx' });
        document.body.append(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 10000);
        status.textContent = 'Unduhan berhasil.';
      } catch (err) {
        status.className = 'err';
        status.textContent = err.message;
      } finally {
        button.disabled = false;
      }
    },
  },
    el('div', { class: 'field' }, el('label', { class: 'label' }, 'Kode akses'), code),
    el('div', { class: 'field' }, el('label', { class: 'label' }, 'Format'), format),
    el('div', { class: 'actions' }, button));
  box.replaceChildren(
    el('h1', {}, 'SCOPE', el('b', {}, 'LINE')),
    el('p', { class: 'muted' }, 'Laporan final ini hanya dapat diunduh dengan kode akses yang diberikan Project Manager.'),
    form, status,
  );
})();
