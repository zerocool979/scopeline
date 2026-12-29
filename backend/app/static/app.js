'use strict';
const SEV = {critical: 'Kritis', high: 'Tinggi', medium: 'Sedang', low: 'Rendah', none: 'Info'};
const FSTAT = {open: 'Terbuka', fixed: 'Diperbaiki', retest_passed: 'Lulus retest', false_positive: 'False positive', accepted_risk: 'Risiko diterima', duplicate: 'Duplikat'};
const ESTAT = {draft: 'Draf', active: 'Aktif', completed: 'Selesai'};
const TSTATUS = {backlog: 'Backlog', todo: 'Tertunda', in_progress: 'Dikerjakan', review: 'Review', done: 'Selesai', blocked: 'Diblokir', cancelled: 'Dibatalkan'};
const TICKET_TYPES = {task: 'Task', blocker: 'Blocker', change_request: 'Change Request', evidence_request: 'Evidence Request', infra: 'Infra', client_query: 'Client Query'};
const TICKET_PRIO = {low: 'Low', medium: 'Medium', high: 'High', urgent: 'Urgent'};
const ROLE = {admin: 'Admin', lead: 'Project Manager', tester: 'Engineer-Red Team', reviewer: 'Engineer-Head Offensive Security', writer: 'Engineer-Lead Technical Writer'};
const CVSS_METRICS = [
  ['AV', 'Attack Vector', {N: 'Network', A: 'Adjacent', L: 'Local', P: 'Physical'}],
  ['AC', 'Attack Complexity', {L: 'Low', H: 'High'}],
  ['AT', 'Attack Requirements', {N: 'None', P: 'Present'}],
  ['PR', 'Privileges Required', {N: 'None', L: 'Low', H: 'High'}],
  ['UI', 'User Interaction', {N: 'None', P: 'Passive', A: 'Active'}],
  ['VC', 'Vulnerable System Confidentiality', {H: 'High', L: 'Low', N: 'None'}],
  ['VI', 'Vulnerable System Integrity', {H: 'High', L: 'Low', N: 'None'}],
  ['VA', 'Vulnerable System Availability', {H: 'High', L: 'Low', N: 'None'}],
  ['SC', 'Subsequent System Confidentiality', {H: 'High', L: 'Low', N: 'None'}],
  ['SI', 'Subsequent System Integrity', {H: 'High', L: 'Low', N: 'None'}],
  ['SA', 'Subsequent System Availability', {H: 'High', L: 'Low', N: 'None'}],
];
const DEFAULT_VECTOR = 'CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:N/VI:N/VA:N/SC:N/SI:N/SA:N';
const CVSS_OPTIONAL = [
  ['E', 'Exploit Maturity', {X: 'Not Defined', A: 'Attacked', P: 'POC', U: 'Unreported'}],
  ['CR', 'Confidentiality Requirement', {X: 'Not Defined', H: 'High', M: 'Medium', L: 'Low'}],
  ['IR', 'Integrity Requirement', {X: 'Not Defined', H: 'High', M: 'Medium', L: 'Low'}],
  ['AR', 'Availability Requirement', {X: 'Not Defined', H: 'High', M: 'Medium', L: 'Low'}],
  ['MAV', 'Modified Attack Vector', {X: 'Not Defined', N: 'Network', A: 'Adjacent', L: 'Local', P: 'Physical'}],
  ['MAC', 'Modified Attack Complexity', {X: 'Not Defined', L: 'Low', H: 'High'}],
  ['MAT', 'Modified Attack Requirements', {X: 'Not Defined', N: 'None', P: 'Present'}],
  ['MPR', 'Modified Privileges Required', {X: 'Not Defined', N: 'None', L: 'Low', H: 'High'}],
  ['MUI', 'Modified User Interaction', {X: 'Not Defined', N: 'None', P: 'Passive', A: 'Active'}],
  ['MVC', 'Modified Vulnerable Confidentiality', {X: 'Not Defined', H: 'High', L: 'Low', N: 'None'}],
  ['MVI', 'Modified Vulnerable Integrity', {X: 'Not Defined', H: 'High', L: 'Low', N: 'None'}],
  ['MVA', 'Modified Vulnerable Availability', {X: 'Not Defined', H: 'High', L: 'Low', N: 'None'}],
  ['MSC', 'Modified Subsequent Confidentiality', {X: 'Not Defined', S: 'Safety', H: 'High', L: 'Low', N: 'None'}],
  ['MSI', 'Modified Subsequent Integrity', {X: 'Not Defined', S: 'Safety', H: 'High', L: 'Low', N: 'None'}],
  ['MSA', 'Modified Subsequent Availability', {X: 'Not Defined', S: 'Safety', H: 'High', L: 'Low', N: 'None'}],
];
const OSTAT = {pending: 'Menunggu', approved: 'Disetujui', rejected: 'Ditolak', expired: 'Kedaluwarsa'};
const DUP_ACTION = {duplicate: 'Duplikat', merge: 'Gabung (merge)', split: 'Pecah (split)'};
const REL_TYPES = {related: 'Terkait', duplicates: 'Duplikat', depends_on: 'Bergantung (depends_on)', part_of: 'Bagian dari', caused_by: 'Disebabkan oleh', blocks: 'Menghalangi', precedes: 'Mendahului'};
const state = {token: sessionStorage.getItem('scopeline_token'), user: null};
let lastReportLink = null;
const $app = document.getElementById('app');

// ---------- util (seluruh DOM dibangun dengan textContent: aman dari XSS) ----------
function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2).toLowerCase(), v);
    else if (k === 'value') el.value = v;
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  }
  return el;
}
function toast(msg, isErr) {
  const t = document.getElementById('toast');
  t.textContent = msg; t.className = 'show' + (isErr ? ' err' : '');
  clearTimeout(toast.t); toast.t = setTimeout(() => { t.className = ''; }, 4500);
}
async function api(path, {method = 'GET', body, form, raw} = {}) {
  const headers = {};
  if (state.token) headers.Authorization = 'Bearer ' + state.token;
  let data;
  if (form) data = form;
  else if (body !== undefined) { headers['Content-Type'] = 'application/json'; data = JSON.stringify(body); }
  const res = await fetch('/api' + path, {method, headers, body: data});
  if (res.status === 401 && state.token && path !== '/auth/login') { logout(); throw new Error('Sesi berakhir, silakan masuk kembali'); }
  if (!res.ok) {
    let msg = 'Terjadi kesalahan (' + res.status + ')';
    try {
      const j = await res.json();
      if (typeof j.detail === 'string') msg = j.detail;
      else if (Array.isArray(j.detail)) msg = j.detail.map(d => (d.loc ? d.loc.slice(1).join('.') + ': ' : '') + d.msg).join('; ');
    } catch (_) { /* abaikan */ }
    throw new Error(msg);
  }
  if (raw) return res;
  return res.status === 204 ? null : res.json();
}
async function download(path, filename) {
  const res = await api(path, {raw: true});
  const url = URL.createObjectURL(await res.blob());
  const a = h('a', {href: url, download: filename});
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}
const act = fn => async (ev) => {
  const b = ev && ev.currentTarget; if (b) b.disabled = true;
  try { await fn(ev); } catch (e) { toast(e.message, true); } finally { if (b) b.disabled = false; }
};
const sevBadge = s => h('span', {class: 'badge ' + s}, SEV[s] || s);
const fmtDate = d => d ? String(d).slice(0, 10) : '-';
const isStaff = () => state.user.role === 'lead';
const canManageMembers = () => ['lead', 'reviewer'].includes(state.user.role);
const canSeeAudit = () => ['admin', 'lead'].includes(state.user.role);
const canWrite = () => state.user.role === 'tester';
const field = (label, input) => h('div', {class: 'field'}, h('label', {class: 'label'}, label), input);
const opts = (map, sel) => Object.entries(map).map(([k, v]) => h('option', {value: k, selected: k === sel}, v));
function logout() { cleanupRealtime(); sessionStorage.removeItem('scopeline_token'); state.token = null; state.user = null; location.hash = ''; route(); }

// ---------- layout ----------
function ico(paths) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '16');
  svg.setAttribute('height', '16');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.8');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.setAttribute('aria-hidden', 'true');
  for (const d of paths) {
    const p = document.createElementNS(ns, 'path');
    p.setAttribute('d', d);
    svg.append(p);
  }
  return svg;
}
const ICONS = {
  dash: ['M3 3h7v9H3z', 'M14 3h7v5h-7z', 'M14 12h7v9h-7z', 'M3 16h7v5H3z'],
  eng: ['M3 7h18v13H3z', 'M8 7V4h8v3', 'M3 12h18'],
  tpl: ['M5 3h10l4 4v14H5z', 'M15 3v4h4', 'M9 12h6', 'M9 16h6'],
  audit: ['M6 3h12v18H6z', 'M9 8h6', 'M9 12h6', 'M9 16h4'],
  users: ['M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2', 'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8', 'M22 21v-2a4 4 0 0 0-3-3.87', 'M16 3.13a4 4 0 0 1 0 7.75'],
  acc: ['M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2', 'M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8'],
  ticket: ['M3 7h18v13H3z', 'M8 7V4h8v3', 'M3 12h18', 'M9 16h6'],
  bell: ['M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9', 'M10 21h4'],
  prog: ['M4 4h7v7H4z', 'M13 4h7v7h-7z', 'M4 13h7v7H4z', 'M13 13h7v7h-7z'],
};
function layout(active, ...content) {
  const link = (href, text, key, icon) => h('a', {href: '#/' + href, class: 'nav-item' + (active === key ? ' on' : '')},
    icon ? ico(ICONS[icon]) : null, h('span', {class: 'nav-label'}, text));
  const group = (title, ...items) => h('div', {class: 'nav-group'},
    h('div', {class: 'nav-group-title eyebrow'}, title),
    h('div', {class: 'nav-group-items'}, ...items));
  const initial = (state.user.full_name || '?').trim().split(/\s+/).map(w => w[0]).slice(0, 2).join('').toUpperCase();
  return [
    h('nav', {class: 'site-header'},
      h('div', {class: 'brand'},
        h('span', {class: 'brand-mark'}, ico(['M12 2 2 7l10 5 10-5-10-5z', 'M2 17l10 5 10-5', 'M2 12l10 5 10-5'])),
        h('span', {class: 'brand-text'}, h('span', {class: 'brand-name'}, 'SCOPE', h('b', {}, 'LINE')),
          h('span', {class: 'brand-caption'}, 'Offensive Security & Pelaporan'))),
      h('div', {class: 'workspace-card'},
        h('span', {class: 'workspace-icon'}, ico(['M12 2 2 7l10 5 10-5-10-5z', 'M2 17l10 5 10-5', 'M2 12l10 5 10-5'])),
        h('div', {}, h('div', {class: 'workspace-title'}, 'Ruang kerja pentest'),
          h('div', {class: 'workspace-sub'}, 'SCOPELINE · Manajemen engagement'))),
      h('div', {class: 'navigation'},
        group('Utama', link('', 'Dasbor', 'dash', 'dash'), link('engagements', 'Engagement', 'eng', 'eng'), link('programs', 'Program', 'prog', 'prog')),
        group('Tata kelola',
          ['lead', 'writer'].includes(state.user.role) && link('templates', 'Templat', 'tpl', 'tpl'),
          canSeeAudit() && link('audit', 'Log Audit', 'audit', 'audit'),
          state.user.role === 'admin' && link('users', 'Pengguna', 'users', 'users')),
        group('Akun', link('account', 'Akun', 'acc', 'acc'),
          link('availability', 'Ketersediaan', 'avail', 'acc'),
          link('tickets', 'Tiket', 'tkt', 'ticket'),
          link('assignments', 'Penugasan', 'asn', 'ticket'),
          link('notifications', 'Notifikasi', 'ntf', 'bell'),
          h('a', {href: '#', class: 'nav-item', onclick: e => { e.preventDefault(); logout(); }},
            ico(['M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4', 'M16 17l5-5-5-5', 'M21 12H9']),
            h('span', {class: 'nav-label'}, 'Keluar')))),
      h('div', {class: 'sidebar-footer'},
        h('span', {class: 'user-avatar'}, initial),
        h('div', {class: 'user-meta'},
          h('div', {class: 'user-name'}, state.user.full_name),
          h('div', {class: 'user-role'}, '@' + state.user.username + ' · ' + ROLE[state.user.role])),
        h('button', {type: 'button', class: 'theme-toggle', 'data-theme-toggle': true}))),
    h('div', {class: 'app-shell'},
      h('header', {class: 'topbar'},
        h('div', {class: 'topbar-crumb'},
          h('span', {}, 'SCOPELINE'), h('span', {class: 'sep'}, '/'),
          h('span', {class: 'crumb-active'}, ({dash: 'Dasbor', eng: 'Engagement', prog: 'Program', tpl: 'Templat', audit: 'Log Audit', users: 'Pengguna', acc: 'Akun', avail: 'Ketersediaan', tkt: 'Tiket', asn: 'Penugasan', ntf: 'Notifikasi'})[active] || 'Dasbor')),
        h('div', {class: 'topbar-actions'},
          h('button', {type: 'button', class: 'topbar-bell', 'data-notif-badge': '0', 'aria-label': 'Notifikasi', onclick: toggleNotifications},
            h('span', {class: 'notif-icon'}, '🔔'), h('span', {class: 'notif-badge', hidden: true}, '0')),
          h('span', {class: 'who'}, `${state.user.full_name} (${ROLE[state.user.role]})`),
          h('button', {type: 'button', class: 'theme-toggle topbar-theme', 'data-theme-toggle': true}))),
      h('main', {id: 'main', class: 'container', tabindex: '-1'}, ...content),
      h('footer', {class: 'site-footer'}, h('div', {class: 'container'},
        h('p', {class: 'muted'}, 'SCOPELINE · Manajemen engagement & pelaporan penetration testing'),
        h('button', {type: 'button', class: 'back-to-top', onclick: () => window.scrollTo({top: 0, behavior: 'smooth'})}, 'Kembali ke atas'))))];
}
function mount(nodes) { $app.replaceChildren(...[].concat(nodes)); }

// ---------- command palette (⌘K / Ctrl+K) ----------
let paletteEl = null;
function closePalette() { if (paletteEl) { paletteEl.remove(); paletteEl = null; } }
async function openPalette() {
  if (paletteEl) { closePalette(); return; }
  const input = h('input', {id: 'palette-input', placeholder: 'Ke halaman / cari temuan & tiket…', 'aria-label': 'Pencarian cepat'});
  const list = h('div', {class: 'palette-list', role: 'listbox'});
  const pages = [
    ['#/engagements', 'Engagement'], ['#/tickets', 'Tiket'], ['#/assignments', 'Penugasan'],
    ['#/notifications', 'Notifikasi'], ['#/availability', 'Ketersediaan'],
    ...((isStaff() || state.user.role === 'reviewer') ? [['#/programs', 'Program'], ['#/audit', 'Log Audit']] : []),
    ...((isStaff() || canManageReportTemplates()) ? [['#/templates', 'Templat']] : []),
    ...(state.user.role === 'admin' ? [['#/users', 'Pengguna']] : []),
  ];
  let findings = [];
  try {
    const engs = await api('/engagements');
    for (const e of engs.slice(0, 5)) {
      const rows = await api(`/engagements/${e.id}/findings?limit=100`).catch(() => []);
      findings = findings.concat(rows.map(f => ({hash: '#/findings/' + f.id, label: `${f.code} ${f.title}`, sub: e.name})));
    }
  } catch (_) {}
  const render = () => {
    const q = input.value.trim().toLowerCase();
    const pageHits = pages.filter(([hash, label]) => !q || label.toLowerCase().includes(q));
    const fHits = findings.filter(f => !q || f.label.toLowerCase().includes(q)).slice(0, 6);
    list.replaceChildren(
      ...pageHits.map(([hash, label]) => h('button', {class: 'palette-item', onclick: () => { closePalette(); location.hash = hash; }},
        h('span', {}, label), h('span', {class: 'muted'}, 'Halaman'))),
      ...fHits.map(f => h('button', {class: 'palette-item', onclick: () => { closePalette(); location.hash = f.hash; }},
        h('span', {}, f.label), h('span', {class: 'muted'}, f.sub))));
    if (!pageHits.length && !fHits.length) list.replaceChildren(h('p', {class: 'muted'}, 'Tidak ada hasil.'));
  };
  input.addEventListener('input', render);
  input.addEventListener('keydown', ev => { if (ev.key === 'Escape') closePalette(); });
  paletteEl = h('div', {class: 'palette-overlay', onclick: ev => { if (ev.target === paletteEl) closePalette(); }},
    h('div', {class: 'palette', role: 'dialog', 'aria-label': 'Command palette'}, input, list));
  document.body.append(paletteEl);
  input.focus();
  render();
}
document.addEventListener('keydown', ev => {
  if ((ev.metaKey || ev.ctrlKey) && ev.key.toLowerCase() === 'k') { ev.preventDefault(); openPalette(); }
});
function toggleNotifications() { location.hash = '#/notifications'; }
async function refreshNotificationBadge() {
  if (!state.token) return;
  try {
    const r = await api('/notifications/unread-count');
    document.querySelectorAll('[data-notif-badge]').forEach(btn => {
      const badge = btn.querySelector('.notif-badge');
      btn.dataset.notifBadge = String(r.count);
      btn.classList.toggle('has-badge', r.count > 0);
      if (badge) {
        badge.hidden = r.count === 0;
        badge.textContent = r.count > 99 ? '99+' : String(r.count);
      }
    });
  } catch (_) { /* badge tidak boleh mengganggu navigasi */ }
}

// ---------- realtime (SSE + polling fallback) ----------
const CHAT_TYPES = {general: 'Umum', findings: 'Temuan', coordination: 'Koordinasi'};
let chatStream = null, chatPoll = null, chatPresencePoll = null, chatRetryTimer = null;
let notifStream = null, notifRetryTimer = null;

function cleanupChatRealtime() {
  if (chatStream) { chatStream.close(); chatStream = null; }
  if (chatPoll) { clearInterval(chatPoll); chatPoll = null; }
  if (chatPresencePoll) { clearInterval(chatPresencePoll); chatPresencePoll = null; }
  if (chatRetryTimer) { clearTimeout(chatRetryTimer); chatRetryTimer = null; }
}
function cleanupRealtime() {
  cleanupChatRealtime();
  if (notifStream) { notifStream.close(); notifStream = null; }
  if (notifRetryTimer) { clearTimeout(notifRetryTimer); notifRetryTimer = null; }
}
function ensureNotificationStream() {
  if (!state.token || typeof EventSource === 'undefined' || notifStream) return;
  const connect = () => {
    if (!state.token) return;
    const es = new EventSource('/api/notifications/stream?token=' + encodeURIComponent(state.token));
    notifStream = es;
    es.addEventListener('message', () => { refreshNotificationBadge(); fetchNotifications(); });
    es.addEventListener('timeout', () => {
      es.close();
      if (notifStream === es) notifStream = null;
      if (state.token) notifRetryTimer = setTimeout(connect, 300);
    });
    es.onerror = () => {
      es.close();
      if (notifStream === es) notifStream = null;
      if (state.token) notifRetryTimer = setTimeout(connect, 2000);
    };
  };
  connect();
}

async function viewChat(eid) {
  cleanupChatRealtime();
  const [e, channels] = await Promise.all([api('/engagements/' + eid), api(`/engagements/${eid}/chat/channels`)]);
  const names = new Map((e.members || []).map(m => [m.id, m.full_name]));
  let active = null, generation = 0, typingSent = false, typingTimer = null;
  const seen = new Set();
  let messages = [];

  const channelList = h('div', {class: 'chat-channels', id: 'chat-channels'});
  const msgPanel = h('div', {class: 'chat-messages', id: 'chat-messages'});
  const typingEl = h('div', {class: 'muted', id: 'chat-typing'});
  const input = h('textarea', {class: 'reply-textarea', id: 'chat-input', maxlength: '10000', placeholder: 'Tulis pesan...'});

  const renderMessages = () => {
    msgPanel.replaceChildren(...(messages.length ? messages.slice().sort((a, b) => a.id - b.id).map(m => h('div', {class: 'chat-message'},
      h('div', {class: 'chat-message-meta'}, h('span', {}, names.get(m.author_id) || ('Pengguna #' + m.author_id)),
        h('span', {}, String(m.created_at).replace('T', ' ').slice(0, 16))),
      h('div', {class: 'chat-message-body'}, m.body))) : [h('p', {class: 'muted'}, 'Belum ada pesan di channel ini.')]));
  };
  const applyMessage = (m, markRead) => {
    if (!m || seen.has(m.id)) return;
    seen.add(m.id);
    messages.push(m);
    renderMessages();
    if (markRead && m.author_id !== state.user.id) {
      api(`/engagements/${eid}/chat/messages/${m.id}/read`, {method: 'POST'}).catch(() => {});
    }
  };
  const renderChannels = () => {
    channelList.replaceChildren(...(channels.length ? channels.map(c => h('button', {
      type: 'button', class: 'chat-channel' + (active && active.id === c.id ? ' on' : ''),
      onclick: () => selectChannel(c),
    }, `# ${c.name}`, h('div', {class: 'muted'}, (CHAT_TYPES[c.type] || c.type)))) : [h('p', {class: 'muted'}, 'Belum ada channel.')]));
  };
  const stopTyping = () => {
    clearTimeout(typingTimer); typingTimer = null;
    if (typingSent && active) {
      typingSent = false;
      api(`/engagements/${eid}/chat/channels/${active.id}/typing`, {method: 'POST', body: {typing: false}}).catch(() => {});
    }
  };
  const selectChannel = async (c) => {
    cleanupChatRealtime();
    stopTyping();
    const gen = ++generation;
    active = c; messages = []; seen.clear(); renderChannels(); renderMessages(); typingEl.textContent = '';
    let lastId = 0;
    try {
      const rows = await api(`/engagements/${eid}/chat/channels/${c.id}/messages?limit=200`);
      if (gen !== generation) return;
      rows.slice().reverse().forEach(m => applyMessage(m, true));
      lastId = messages.reduce((mx, m) => Math.max(mx, m.id), 0);
    } catch (err) { toast(err.message, true); return; }
    const cid = c.id;
    const poll = async () => {
      if (gen !== generation) return;
      try {
        const rows = await api(`/engagements/${eid}/chat/channels/${cid}/messages?limit=200`);
        if (gen !== generation) return;
        rows.slice().reverse().forEach(m => { lastId = Math.max(lastId, m.id); applyMessage(m, true); });
      } catch (_) { /* dicoba lagi pada interval berikutnya */ }
    };
    if (typeof EventSource !== 'undefined') {
      const connect = () => {
        if (gen !== generation) return;
        const es = new EventSource(`/api/engagements/${eid}/chat/channels/${cid}/stream?token=${encodeURIComponent(state.token)}&after_id=${lastId}`);
        chatStream = es;
        es.addEventListener('ready', ev => {
          try { const d = JSON.parse(ev.data); lastId = Math.max(lastId, d.after_id || 0); } catch (_) {}
        });
        es.addEventListener('message', ev => {
          try { const m = JSON.parse(ev.data); lastId = Math.max(lastId, m.id); applyMessage(m, true); } catch (_) {}
        });
        es.addEventListener('timeout', ev => {
          try { const d = JSON.parse(ev.data); lastId = Math.max(lastId, d.after_id || 0); } catch (_) {}
          es.close(); if (chatStream === es) chatStream = null;
          if (gen === generation) chatRetryTimer = setTimeout(connect, 250);
        });
        es.onerror = () => {
          es.close(); if (chatStream === es) chatStream = null;
          if (gen === generation) chatRetryTimer = setTimeout(connect, 2000);
        };
      };
      connect();
    } else {
      chatPoll = setInterval(poll, 1200);
    }
    chatPresencePoll = setInterval(async () => {
      if (gen !== generation) return;
      try {
        const p = await api(`/engagements/${eid}/chat/channels/${cid}/presence`);
        if (gen !== generation) return;
        const typing = (p.typing || []).filter(uid => uid !== state.user.id).map(uid => names.get(uid) || ('Pengguna #' + uid));
        typingEl.textContent = typing.length ? typing.join(', ') + ' sedang mengetik...' : '';
      } catch (_) { /* presence opsional */ }
    }, 1500);
  };

  const sendBtn = h('button', {type: 'submit'}, 'Kirim');
  input.addEventListener('input', () => {
    if (!active) return;
    if (!typingSent) {
      typingSent = true;
      api(`/engagements/${eid}/chat/channels/${active.id}/typing`, {method: 'POST', body: {typing: true}}).catch(() => {});
    }
    clearTimeout(typingTimer);
    typingTimer = setTimeout(stopTyping, 3000);
  });
  const sendForm = h('form', {onsubmit: act(async (ev) => {
    ev.preventDefault();
    if (!active) throw new Error('Pilih channel terlebih dahulu');
    const body = input.value.trim();
    if (!body) throw new Error('Pesan kosong');
    const m = await api(`/engagements/${eid}/chat/channels/${active.id}/messages`, {method: 'POST', body: {body}});
    input.value = '';
    stopTyping();
    applyMessage(m, false);
  })}, input, h('div', {class: 'actions'}, sendBtn));

  const createCard = isStaff() && h('form', {class: 'card', onsubmit: act(async (ev) => {
    ev.preventDefault();
    const nameInput = ev.currentTarget.querySelector('input[name=channel-name]');
    const typeInput = ev.currentTarget.querySelector('select[name=channel-type]');
    if (!nameInput.value.trim()) throw new Error('Nama channel wajib diisi');
    await api(`/engagements/${eid}/chat/channels`, {method: 'POST', body: {name: nameInput.value.trim(), type: typeInput.value}});
    toast('Channel dibuat');
    viewChat(eid).catch(x => toast(x.message, true));
  })}, h('h2', {}, 'Channel baru'),
  h('div', {class: 'row'}, field('Nama channel', h('input', {name: 'channel-name', maxlength: '100'})),
    field('Jenis', h('select', {name: 'channel-type'}, opts(CHAT_TYPES, 'general')))),
  h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Buat channel')));

  mount(layout('eng',
    h('div', {class: 'between'}, h('h1', {}, 'Chat Tim — ' + e.name),
      h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${eid}`; }}, '← Kembali ke engagement')),
    h('div', {class: 'card'}, h('h2', {}, 'Channel'),
      h('div', {class: 'chat-layout'}, channelList,
        h('div', {}, h('div', {class: 'between'}, h('span', {class: 'muted'}, 'Pesan realtime'), typingEl),
          msgPanel, sendForm))),
    createCard));
  renderChannels();
  renderMessages();
  if (channels.length) await selectChannel(channels[0]);
}

// ---------- login ----------
function renderLogin() {
  const u = h('input', {id: 'u', autocomplete: 'username', required: true});
  const p = h('input', {id: 'p', type: 'password', autocomplete: 'current-password', required: true});
  const o = h('input', {id: 'o', inputmode: 'numeric', autocomplete: 'one-time-code', maxlength: '8'});
  const form = h('form', {class: 'card', onsubmit: act(async (e) => {
    e.preventDefault();
    const r = await api('/auth/login', {method: 'POST', body: {username: u.value, password: p.value, otp: o.value || null}});
    state.token = r.access_token; state.user = r.user; sessionStorage.setItem('scopeline_token', r.access_token);
    location.hash = '#/'; route();
  })}, field('Nama pengguna', u), field('Kata sandi', p), field('Kode MFA (bila diaktifkan)', o),
  h('div', {class: 'actions'}, h('button', {class: 'prim', type: 'submit'}, 'Masuk')));
  mount(h('div', {class: 'login'}, h('h1', {}, 'SCOPE', h('b', {}, 'LINE')),
    h('p', {class: 'muted'}, 'Platform manajemen engagement & pelaporan penetration testing.'), form));
}

// ---------- dasbor ----------
function bars(data, labels, cls) {
  const max = Math.max(1, ...Object.values(data));
  return Object.entries(data).map(([k, v]) => {
    const fill = h('div', {class: 'fill ' + (cls ? k : '')}); fill.style.width = (v / max * 100) + '%';
    return h('div', {class: 'bar'}, h('span', {class: 'n'}, labels ? (labels[k] || k) : k), h('div', {class: 'track'}, fill), h('b', {}, v));
  });
}
async function viewDashboard() {
  const d = await api('/dashboard');
  const stat = (n, l) => h('div', {class: 'stat'}, h('b', {}, n), h('span', {class: 'muted'}, l));
  mount(layout('dash', h('h1', {}, 'Dasbor'),
    h('div', {class: 'stats'}, stat(d.engagements, 'Engagement'), stat(d.findings, 'Total temuan'),
      stat(d.open_critical_high, 'Kritis/Tinggi terbuka'), stat(d.overdue, 'Lewat tenggat perbaikan'), stat(d.pending_review, 'Menunggu review')),
    h('div', {class: 'row'},
      h('div', {class: 'card'}, h('h2', {}, 'Temuan per tingkat keparahan'), bars(d.by_severity, SEV, true)),
      h('div', {class: 'card'}, h('h2', {}, 'Status perbaikan'), bars(d.by_status, FSTAT)),
      h('div', {class: 'card'}, h('h2', {}, 'Status engagement'), bars(d.engagements_by_status, ESTAT))),
    h('div', {class: 'card'}, h('h2', {}, 'Tren temuan baru (6 bulan)'), bars(d.findings_per_month))));
}

// ---------- engagement ----------
async function viewEngagements() {
  const list = await api('/engagements');
  const name = h('input', {required: true, maxlength: '200'}), client = h('input', {required: true, maxlength: '200'});
  const s = h('input', {type: 'date', required: true}), e = h('input', {type: 'date', required: true});
  const form = isStaff() && h('form', {class: 'card', onsubmit: act(async (ev) => {
    ev.preventDefault();
    const r = await api('/engagements', {method: 'POST', body: {name: name.value, client: client.value, start_date: s.value, end_date: e.value}});
    location.hash = '#/engagements/' + r.id;
  })}, h('h2', {}, 'Engagement baru'), h('div', {class: 'row'}, field('Nama', name), field('Klien', client), field('Mulai', s), field('Selesai', e)),
  h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Buat')));
  mount(layout('eng', h('h1', {}, 'Engagement'), form,
    h('div', {class: 'card'}, list.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Nama', 'Klien', 'Periode', 'Status', 'RoE', 'Temuan'].map(t => h('th', {}, t)))),
      h('tbody', {}, list.map(x => h('tr', {class: 'link', onclick: () => { location.hash = '#/engagements/' + x.id; }},
        h('td', {}, x.name), h('td', {}, x.client), h('td', {}, fmtDate(x.start_date) + ' – ' + fmtDate(x.end_date)),
        h('td', {}, h('span', {class: 'badge ' + x.status}, ESTAT[x.status])),
        h('td', {}, h('span', {class: 'badge ' + (x.roe_approved ? 'ok' : 'warn')}, x.roe_approved ? 'Disetujui' : 'Belum')),
        h('td', {}, x.finding_count))))) : h('p', {class: 'muted'}, 'Belum ada engagement.'))));
}

async function viewEngagement(id) {
  const [e, findings, users, notes, noteTpls, activeTpl, cmp, delta] = await Promise.all([api('/engagements/' + id), api('/engagements/' + id + '/findings'),
    canManageMembers() ? api('/users') : Promise.resolve([]), canSeeNotes() ? api(`/engagements/${id}/notes`) : Promise.resolve([]),
    canSeeNotes() ? api('/note-templates') : Promise.resolve({templates: []}), api('/report-templates/active'),
    api(`/engagements/${id}/comparison?include_unapproved=true`),
    api(`/engagements/${id}/retest-delta`).catch(() => null)]);
  const reload = () => viewEngagement(id).catch(x => toast(x.message, true));
  const ta = (v, ro) => h('textarea', {value: v, readonly: ro, maxlength: '20000'});
  const name = h('input', {value: e.name}), client = h('input', {value: e.client});
  const s = h('input', {type: 'date', value: fmtDate(e.start_date)}), en = h('input', {type: 'date', value: fmtDate(e.end_date)});
  const scope = ta(e.scope, !isStaff()), roe = ta(e.roe_text, !isStaff());
  [name, client, s, en].forEach(i => { if (!isStaff()) i.setAttribute('readonly', ''); });
  const memberIds = new Set(e.members.map(m => m.id));
  const checks = users.filter(u => u.is_active && u.role !== 'admin').map(u => {
    const c = h('input', {type: 'checkbox', checked: memberIds.has(u.id)}); c.checked = memberIds.has(u.id); c.dataset.id = u.id;
    return h('label', {}, c, ` ${u.full_name} (${ROLE[u.role]})`);
  });
  const fileCsv = h('input', {type: 'file', accept: '.csv'});
  const statusBtns = isStaff() ? {draft: [], active: ['completed', 'draft'], completed: ['active']}[e.status].map(st =>
    h('button', {class: 'sec', onclick: act(async () => { await api(`/engagements/${id}/status`, {method: 'POST', body: {status: st}}); toast('Status diubah'); reload(); })},
      '→ ' + ESTAT[st])) : [];
  if (isStaff() && e.status === 'draft') statusBtns.push(h('button', {disabled: !e.roe_approved, title: e.roe_approved ? '' : 'RoE belum disetujui',
    onclick: act(async () => { await api(`/engagements/${id}/status`, {method: 'POST', body: {status: 'active'}}); reload(); })}, 'Mulai pengujian'));
  mount(layout('eng',
    h('div', {class: 'between'}, h('h1', {}, e.name), h('div', {}, h('span', {class: 'badge ' + e.status}, ESTAT[e.status]), ' ',
      !e.in_window && h('span', {class: 'badge warn'}, 'Di luar jendela waktu'))),
    h('div', {class: 'mission'}, h('span', {class: 'dot'}), `${e.client || '—'} · ${fmtDate(e.start_date)} – ${fmtDate(e.end_date)}`),
    h('div', {class: 'card'}, h('h2', {}, 'Informasi & ruang lingkup'),
      h('div', {class: 'row'}, field('Nama', name), field('Klien', client), field('Mulai', s), field('Selesai', en)),
      field('Ruang lingkup (target yang diizinkan)', scope),
      isStaff() && h('div', {class: 'actions'}, h('button', {onclick: act(async () => {
        await api('/engagements/' + id, {method: 'PATCH', body: {name: name.value, client: client.value, start_date: s.value, end_date: en.value, scope: scope.value}});
        toast('Disimpan'); reload();
      })}, 'Simpan'))),
    h('div', {class: 'card'}, h('div', {class: 'between'}, h('h2', {}, 'Rules of Engagement (RoE)'),
      h('span', {class: 'badge ' + (e.roe_approved ? 'ok' : 'warn')}, e.roe_approved ? `Disetujui oleh ${e.roe_approved_by}` : 'Belum disetujui')),
      roe, h('p', {class: 'muted'}, `Persetujuan Project Manager: ${e.roe_approvals?.project_manager?.approved ? 'Disetujui' : 'Menunggu'} · Engineer-Head Offensive Security: ${e.roe_approvals?.engineer_head_offensive_security?.approved ? 'Disetujui' : 'Menunggu'}`),
      ['lead', 'reviewer'].includes(state.user.role) && h('div', {class: 'actions'},
        isStaff() && h('button', {class: 'sec', onclick: act(async () => { await api('/engagements/' + id, {method: 'PATCH', body: {roe_text: roe.value}}); toast('RoE disimpan (persetujuan direset bila berubah)'); reload(); })}, 'Simpan RoE'),
        h('button', {disabled: state.user.role === 'lead' ? e.roe_approvals?.project_manager?.approved : e.roe_approvals?.engineer_head_offensive_security?.approved, onclick: act(async () => { await api(`/engagements/${id}/roe/approve`, {method: 'POST'}); toast('Persetujuan RoE dicatat'); reload(); })}, 'Setujui RoE'),
        isStaff() ? statusBtns : null),
      h('p', {class: 'muted'}, 'Engagement hanya dapat diaktifkan setelah Project Manager dan Engineer-Head Offensive Security menyetujui RoE. Perubahan scope/RoE membatalkan kedua persetujuan.')),
    canManageMembers() && h('div', {class: 'card'}, h('h2', {}, 'Anggota tim'), h('div', {class: 'row'}, checks),
      h('div', {class: 'actions'}, h('button', {class: 'sec', onclick: act(async (ev) => {
        const ids = [...ev.currentTarget.closest('.card').querySelectorAll('input[type=checkbox]')].filter(c => c.checked).map(c => +c.dataset.id);
        try {
          await api(`/engagements/${id}/members`, {method: 'PUT', body: {user_ids: ids}});
          toast('Anggota disimpan');
        } catch (err) {
          if (!String(err.message).includes('Bentrok jadwal')) throw err;
          const reason = prompt('Bentrok jadwal terdeteksi. Masukkan alasan override untuk memaksa:');
          if (!reason) throw err;
          await api(`/engagements/${id}/members`, {method: 'PUT', body: {user_ids: ids, force: true, override_reason: reason}});
          toast('Anggota disimpan dengan override bentrok');
        }
        reload();
      })}, 'Simpan anggota'))),
    h('div', {class: 'readiness'}, h('span', {}, `Kesiapan laporan: ${e.readiness_score}%`),
      h('div', {class: 'bar'}, (() => { const f = h('div', {class: 'fill'}); f.style.width = (e.readiness_score || 0) + '%'; return f; })()),
      h('span', {}, `${e.readiness_approved} / ${e.readiness_total} temuan disetujui`)),
    h('div', {class: 'card'}, h('h2', {}, 'Governance & operasional'),
      h('p', {class: 'muted'}, 'Kelola rapat, action item, change request, antrean review, dan sign-off.'),
      h('div', {class: 'actions'},
        h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${id}/governance`; }}, 'Rapat & Action Items'),
        h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${id}/reviews`; }}, 'Review & Sign-off'),
        h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${id}/scope-assets`; }}, 'Registri Aset Scope'),
        h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${id}/chat`; }}, 'Chat Tim'),
        h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${id}/tracker`; }}, 'Tracker & Milestone'),
        h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${id}/board`; }}, 'Papan Kanban'),
        h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${id}/resources`; }}, 'Sumber Daya'),
        canManageMembers() && h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${id}/workload-calendar`; }}, 'Kalender Beban'))),
    h('div', {class: 'card'}, h('div', {class: 'between'}, h('h2', {}, `Temuan (${findings.length})`),
      h('div', {class: 'actions'},
        canWrite() && h('button', {disabled: e.status !== 'active', onclick: () => { location.hash = `#/engagements/${id}/findings/new`; }}, '+ Temuan'),
        null)),
      findings.length ? h('table', {}, h('thead', {}, h('tr', {}, ['ID', 'Judul', 'CVSS (versi)', 'Keparahan', 'Review', 'Status', 'Tenggat'].map(t => h('th', {}, t)))),
        h('tbody', {}, findings.map(f => h('tr', {class: 'link', onclick: () => { location.hash = '#/findings/' + f.id; }},
          h('td', {}, f.code), h('td', {}, f.title), h('td', {}, f.cvss_score + ' (v' + f.cvss_version + ')'), h('td', {}, sevBadge(f.severity)),
          h('td', {}, h('span', {class: 'badge ' + f.review_status}, REVIEW[f.review_status])),
          h('td', {}, h('span', {class: 'badge ' + f.status}, FSTAT[f.status])), h('td', {}, fmtDate(f.due_date)))))) : h('p', {class: 'muted'}, 'Belum ada temuan.'),
      canWrite() && e.status === 'active' && h('div', {class: 'actions'}, h('label', {}, 'Impor CSV (title, description, impact, recommendation, cvss_vector):'), fileCsv,
        h('button', {class: 'sec', onclick: act(async () => {
          if (!fileCsv.files[0]) throw new Error('Pilih berkas CSV');
          const fd = new FormData(); fd.append('file', fileCsv.files[0]);
          const r = await api(`/engagements/${id}/findings/import`, {method: 'POST', form: fd});
          toast(`${r.created} temuan diimpor, ${r.errors.length} gagal`, r.errors.length > 0); reload();
        })}, 'Impor'))),
    reportCard(id, activeTpl), comparisonCard(cmp), deltaCard(delta), notesCard(id, notes, noteTpls),
    h('div', {id: 'portal-area'}), h('div', {id: 'analytics-area'})));
  if (isStaff() || state.user.role === 'reviewer') renderPortalCard(id);
  renderAnalyticsCard(id);
}

// ---------- analitik (Tahap 10) ----------
async function renderAnalyticsCard(eid) {
  const host = document.getElementById('analytics-area');
  if (!host) return;
  const [heat, pred, ssvc] = await Promise.all([
    api(`/analytics/risk-heatmap?eid=${eid}`).catch(() => null),
    api(`/analytics/predictive-risk?eid=${eid}`).catch(() => null),
    api(`/analytics/ssvc-decision-points?eid=${eid}`).catch(() => null),
  ]);
  if (!heat) { host.replaceChildren(); return; }
  const heatRows = heat.heatmap.filter(x => x.count > 0).map(x => h('tr', {},
    h('td', {}, h('span', {class: 'badge ' + x.severity}, SEV[x.severity] || x.severity)),
    h('td', {}, x.count), h('td', {class: 'muted'}, x.open + ' terbuka'),
    h('td', {}, h('span', {class: 'badge ' + x.risk_level}, x.risk_level))));
  const predRow = pred ? h('div', {class: 'stats'},
    h('div', {class: 'stat'}, h('b', {}, pred.open_findings), h('span', {class: 'muted'}, 'Terbuka')),
    h('div', {class: 'stat'}, h('b', {}, pred.projected_days_remaining ?? '-'), h('span', {class: 'muted'}, 'Hari estimasi selesai')),
    h('div', {class: 'stat'}, h('b', {}, Math.round(pred.sla_breach_risk * 100) + '%'), h('span', {class: 'muted'}, 'Risiko SLA breach')),
    h('div', {class: 'stat'}, h('b', {}, pred.risk_score), h('span', {class: 'muted'}, 'Skor risiko'))) : null;
  const ssvcRows = (ssvc?.decision_points || []).map(d => h('tr', {},
    h('td', {}, d.code), h('td', {}, d.title),
    h('td', {}, h('span', {class: 'badge ' + (d.decision === 'act' ? 'critical' : d.decision === 'attend' ? 'medium' : 'none')}, d.decision))));
  host.replaceChildren(h('div', {class: 'card', id: 'analytics'}, h('h2', {}, 'Analitik Risiko'),
    h('h3', {}, 'Risk heatmap'), heatRows.length
      ? h('table', {}, h('thead', {}, h('tr', {}, ['Severity', 'Jumlah', 'Terbuka', 'Level risiko'].map(x => h('th', {}, x)))), h('tbody', {}, heatRows))
      : h('p', {class: 'muted'}, 'Belum ada temuan.'),
    predRow && h('div', {}, h('h3', {}, 'Prediksi & risiko'), predRow,
      pred.at_risk && h('p', {class: 'err'}, 'Proyeksi selesai melewati tanggal berakhir engagement.')),
    ssvcRows.length ? h('div', {}, h('h3', {}, 'SSVC — prioritas keputusan'),
      h('table', {}, h('thead', {}, h('tr', {}, ['ID', 'Judul', 'Keputusan'].map(x => h('th', {}, x)))), h('tbody', {}, ssvcRows))) : null));
}

// ---------- portal klien (PM) ----------
async function renderPortalCard(eid) {
  const host = document.getElementById('portal-area');
  if (!host) return;
  const reload = () => renderPortalCard(eid).catch(x => toast(x.message, true));
  const [toks, pubs, subs, eng] = await Promise.all([
    api(`/engagements/${eid}/portal-tokens`).catch(() => []),
    api(`/engagements/${eid}/reports/published`).catch(() => []),
    api(`/engagements/${eid}/submissions`).catch(() => []),
    api(`/engagements/${eid}`),
  ]);
  const tokRows = toks.map(t => h('tr', {},
    h('td', {}, t.label || '-'), h('td', {}, t.kind === 'guest_reviewer' ? 'Reviewer tamu' : 'Viewer'),
    h('td', {class: 'muted'}, t.expires_at ? String(t.expires_at).slice(0, 10) : 'tanpa batas'),
    h('td', {}, h('span', {class: 'badge ' + (t.revoked_at ? 'none' : 'ok')}, t.revoked_at ? 'Dicabut' : 'Aktif')),
    h('td', {}, !t.revoked_at && h('button', {class: 'warn', onclick: act(async () => {
      await api(`/engagements/${eid}/portal-tokens/${t.id}`, {method: 'DELETE'}); toast('Token dicabut'); reload();
    })}, 'Cabut'))));
  const label = h('input', {maxlength: '120', placeholder: 'mis. Klien ACME'});
  const kind = h('select', {}, h('option', {value: 'viewer'}, 'Viewer (semua temuan approved)'),
    h('option', {value: 'guest_reviewer'}, 'Reviewer tamu (temuan terpilih)'));
  const days = h('input', {type: 'number', min: '1', max: '365', placeholder: 'hari (opsional)'});
  const pubRows = pubs.map(p => h('tr', {}, h('td', {}, p.kind),
    h('td', {class: 'muted mono'}, p.checksum_sha256.slice(0, 16) + '…'),
    h('td', {class: 'muted'}, String(p.published_at).replace('T', ' ').slice(0, 16))));
  const subRows = subs.map(s => h('tr', {},
    h('td', {}, s.title), h('td', {class: 'muted'}, s.kind),
    h('td', {}, h('span', {class: 'badge ' + (s.status === 'resolved' ? 'ok' : 'in_review')}, s.status)),
    h('td', {}, s.ticket_id ? h('button', {class: 'sec', onclick: () => { location.hash = '#/tickets/' + s.ticket_id; }}, 'Tiket #' + s.ticket_id) : h('span', {class: 'muted'}, '-')),
    h('td', {}, s.status !== 'resolved' && h('button', {class: 'sec', onclick: act(async () => {
      await api(`/engagements/${eid}/submissions/${s.id}`, {method: 'PATCH', body: {status: 'resolved'}});
      toast('Kiriman selesai'); reload();
    })}, 'Selesaikan'))));
  host.replaceChildren(h('div', {class: 'card', id: 'portal'}, h('h2', {}, 'Portal Klien'),
    h('p', {class: 'muted'}, 'Buat token akses baca-saja untuk klien (tanpa akun): temuan approved, progres retest, MoM terpublikasi, dan laporan final. Halaman klien: ',
      h('a', {href: '/portal.html', target: '_blank', rel: 'noopener'}, '/portal.html?token=…')),
    tokRows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Label', 'Jenis', 'Kedaluwarsa', 'Status', ''].map(x => h('th', {}, x)))), h('tbody', {}, tokRows))
      : h('p', {class: 'muted'}, 'Belum ada token portal.'),
    h('form', {onsubmit: act(async ev => {
      ev.preventDefault();
      const r = await api(`/engagements/${eid}/portal-tokens`, {method: 'POST', body: {
        label: label.value, kind: kind.value, expires_in_days: days.value ? +days.value : null}});
      prompt('Tautan portal klien (simpan sekarang, hanya ditampilkan sekali):',
        location.origin + '/portal.html?token=' + encodeURIComponent(r.token));
      reload();
    })}, h('div', {class: 'row'}, field('Label', label), field('Jenis akses', kind), field('Masa berlaku', days)),
      h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Buat token portal'))),
    h('h3', {}, 'Laporan final terpublikasi'),
    pubRows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Jenis', 'Checksum', 'Waktu'].map(x => h('th', {}, x)))), h('tbody', {}, pubRows))
      : h('p', {class: 'muted'}, 'Belum ada laporan terpublikasi. Setujui laporan (ganda), lalu publikasikan.'),
    (pubs.length === 0) && ['pretest', 'retest'].map(kind2 => h('button', {class: 'sec', onclick: act(async () => {
      await api(`/engagements/${eid}/reports/${kind2}/publish`, {method: 'POST'});
      toast('Laporan ' + kind2 + ' dipublikasikan'); reload();
    })}, 'Publikasikan ' + kind2)),
    h('h3', {}, 'Kiriman klien'),
    subRows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Judul', 'Jenis', 'Status', 'Tiket', ''].map(x => h('th', {}, x)))), h('tbody', {}, subRows))
      : h('p', {class: 'muted'}, 'Belum ada kiriman klien.')));
}

// ---------- governance: kickoff, MoM, action item, change request ----------
async function viewGovernance(eid) {
  const canStaff = state.user.role === 'lead';
  const canApprove = ['lead', 'reviewer'].includes(state.user.role);
  const [e, moms, actions, kickoff, crs] = await Promise.all([
    api('/engagements/' + eid),
    api(`/engagements/${eid}/moms`),
    api(`/engagements/${eid}/action-items`),
    api(`/engagements/${eid}/kickoff`),
    api(`/engagements/${eid}/change-requests`),
  ]);
  const reload = () => viewGovernance(eid).catch(x => toast(x.message, true));
  const back = h('button', {class: 'sec', onclick: () => { location.hash = '#/engagements/' + eid; }}, '← Kembali ke engagement');

  const kItem = h('input', {maxlength: '300'}), kDue = h('input', {type: 'date'});
  const kickoffCard = h('div', {class: 'card'}, h('h2', {}, 'Kickoff checklist'),
    kickoff.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Item', 'Tenggat', 'Status', ''].map(x => h('th', {}, x)))),
      h('tbody', {}, kickoff.map(k => h('tr', {}, h('td', {}, k.item), h('td', {class: 'muted'}, fmtDate(k.due_date)),
        h('td', {}, h('span', {class: 'badge ' + (k.status === 'done' ? 'ok' : 'pending')}, k.status)),
        h('td', {}, canStaff && h('button', {class: 'sec', onclick: act(async () => {
          await api(`/engagements/${eid}/kickoff/${k.id}`, {method: 'PATCH', body: {status: k.status === 'done' ? 'todo' : 'done'}});
          reload();
        })}, k.status === 'done' ? 'Buka' : 'Selesaikan')))))) : h('p', {class: 'muted'}, 'Belum ada item kickoff.'),
    canStaff && h('div', {class: 'row'}, field('Item', kItem), field('Tenggat', kDue)),
    canStaff && h('div', {class: 'actions'}, h('button', {class: 'sec', onclick: act(async () => {
      await api(`/engagements/${eid}/kickoff`, {method: 'POST', body: {item: kItem.value, due_date: kDue.value || null, status: 'todo'}});
      toast('Item kickoff dibuat'); reload();
    })}, 'Tambah item kickoff')));

  const mTitle = h('input', {maxlength: '200', required: true}), mDate = h('input', {type: 'date', required: true});
  const mAtt = h('textarea', {maxlength: '10000'}), mDec = h('textarea', {maxlength: '10000'});
  const mAct = h('textarea', {maxlength: '10000', placeholder: 'JSON array: [{"title":"...","assignee_id":3,"priority":"high"}] atau satu item per baris'});
  const momForm = canStaff && h('form', {class: 'card', onsubmit: act(async (ev) => {
    ev.preventDefault();
    await api(`/engagements/${eid}/moms`, {method: 'POST', body: {
      title: mTitle.value, meeting_date: mDate.value, attendees: mAtt.value, agenda: '',
      decisions: mDec.value, action_items: mAct.value, attachments: '',
    }});
    toast('MoM disimpan; action item dan tiket dibuat otomatis'); reload();
  })}, h('h2', {}, 'MoM baru'), h('div', {class: 'row'}, field('Judul', mTitle), field('Tanggal', mDate)),
    field('Peserta', mAtt), field('Keputusan', mDec), field('Action items', mAct),
    h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Simpan MoM')));

  const momCard = h('div', {class: 'card'}, h('h2', {}, 'Minutes of Meeting'),
    moms.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Judul', 'Tanggal', 'Status', 'Versi', ''].map(x => h('th', {}, x)))),
      h('tbody', {}, moms.map(m => h('tr', {}, h('td', {}, m.title), h('td', {class: 'muted'}, fmtDate(m.date)),
        h('td', {}, h('span', {class: 'badge ' + m.status}, m.status)), h('td', {}, 'v' + m.version),
        h('td', {}, canStaff && m.status !== 'published' && h('button', {class: 'sec', onclick: act(async () => {
          await api(`/engagements/${eid}/moms/${m.id}/publish`, {method: 'POST'}); toast('MoM dipublikasikan'); reload();
        })}, 'Publikasikan')))))) : h('p', {class: 'muted'}, 'Belum ada MoM.'));

  const actionCard = h('div', {class: 'card'}, h('h2', {}, 'Action Items'),
    actions.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Action item', 'MoM', 'Tiket', 'Assignee', 'Tenggat', 'Prioritas', 'Status', ''].map(x => h('th', {}, x)))),
      h('tbody', {}, actions.map(a => h('tr', {}, h('td', {}, a.title), h('td', {class: 'muted'}, a.mom_id ? '#' + a.mom_id : '-'),
        h('td', {}, a.ticket_id ? h('button', {class: 'sec', onclick: () => { location.hash = '#/tickets/' + a.ticket_id; }}, 'Buka tiket') : '-'),
        h('td', {class: 'muted'}, a.assignee_id || '-'), h('td', {class: 'muted'}, fmtDate(a.due)), h('td', {}, a.priority),
        h('td', {}, h('span', {class: 'badge ' + a.status}, a.status)),
        h('td', {}, canStaff && !a.ticket_id && h('button', {class: 'sec', onclick: act(async () => {
          await api(`/engagements/${eid}/action-items/${a.id}/to-ticket`, {method: 'POST'}); toast('Tiket dibuat'); reload();
        })}, 'Buat tiket')))))) : h('p', {class: 'muted'}, 'Belum ada action item.'));

  const crTitle = h('input', {maxlength: '200', required: true}), crScope = h('textarea', {maxlength: '20000'});
  const crRoe = h('textarea', {maxlength: '20000'}), crReason = h('textarea', {maxlength: '10000'});
  const crForm = canStaff && h('form', {class: 'card', onsubmit: act(async (ev) => {
    ev.preventDefault();
    await api(`/engagements/${eid}/change-requests`, {method: 'POST', body: {
      title: crTitle.value, scope_before: e.scope || '', scope_after: crScope.value,
      roe_before: e.roe_text || '', roe_after: crRoe.value, reason: crReason.value,
    }});
    toast('Change request dibuat'); reload();
  })}, h('h2', {}, 'Change Request baru'), field('Judul', crTitle), field('Scope baru', crScope), field('RoE baru', crRoe), field('Alasan', crReason),
    h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Ajukan perubahan')));

  const crRows = crs.map(c => {
    const actions = canApprove && c.status === 'proposed'
      ? h('div', {class: 'actions'},
        h('button', {class: 'sec', onclick: act(async () => {
          await api(`/engagements/${eid}/change-requests/${c.id}/action`, {method: 'POST', body: {action: 'approve'}});
          toast('Persetujuan dicatat'); reload();
        })}, 'Setujui'),
        h('button', {class: 'warn', onclick: act(async () => {
          const reason = prompt('Alasan penolakan:');
          if (!reason) throw new Error('Alasan penolakan wajib diisi');
          await api(`/engagements/${eid}/change-requests/${c.id}/action`, {method: 'POST', body: {action: 'reject', rejection_reason: reason}});
          toast('Change request ditolak'); reload();
        })}, 'Tolak'))
      : null;
    return h('tr', {}, h('td', {}, c.title), h('td', {}, h('span', {class: 'badge ' + c.status}, c.status)),
      h('td', {class: 'muted'}, c.scope_after || '-'), h('td', {}, actions));
  });
  const crCard = h('div', {class: 'card'}, h('h2', {}, 'Change Request scope / RoE'),
    crs.length ? h('table', {},
      h('thead', {}, h('tr', {}, ['Judul', 'Status', 'Scope baru', ''].map(x => h('th', {}, x)))),
      h('tbody', {}, crRows)) : h('p', {class: 'muted'}, 'Belum ada change request.'));

  mount(layout('eng', h('div', {class: 'between'}, h('h1', {}, `Governance — ${e.name}`), back),
    h('p', {class: 'muted'}, 'Alur otomatis: action item dari MoM langsung menjadi tiket. Change request memerlukan approval lead dan reviewer yang berbeda.'),
    kickoffCard, momForm, momCard, actionCard, crForm, crCard));
}

// ---------- ketersediaan & kalender beban ----------
async function viewAvailability() {
  const rows = await api('/availability');
  const reload = () => viewAvailability().catch(x => toast(x.message, true));
  const periodType = h('select', {}, opts({leave: 'Cuti', training: 'Pelatihan', other_assignment: 'Tugas lain', other: 'Lainnya'}, 'other'));
  const start = h('input', {type: 'date', required: true}), end = h('input', {type: 'date', required: true});
  const reason = h('input', {maxlength: '2000', placeholder: 'Alasan periode tidak tersedia'});
  const form = h('form', {class: 'card', onsubmit: act(async (ev) => {
    ev.preventDefault();
    await api('/availability', {method: 'POST', body: {
      period_type: periodType.value, start_date: start.value, end_date: end.value, reason: reason.value,
    }});
    toast('Periode tidak tersedia disimpan'); reload();
  })}, h('h2', {}, 'Tambah periode tidak tersedia'),
    h('div', {class: 'row'}, field('Jenis', periodType), field('Mulai', start), field('Selesai', end), field('Alasan', reason)),
    h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Simpan periode')));
  const del = a => act(async () => {
    if (!confirm('Hapus periode tidak tersedia ini?')) return;
    await api('/availability/' + a.id, {method: 'DELETE'});
    toast('Periode dihapus'); reload();
  });
  const rowsHtml = rows.map(a => h('tr', {}, h('td', {}, a.period_type), h('td', {}, fmtDate(a.start_date)),
    h('td', {}, fmtDate(a.end_date)), h('td', {class: 'muted'}, a.reason || '-'),
    h('td', {}, h('button', {class: 'warn', onclick: del(a)}, 'Hapus'))));
  mount(layout('avail', h('h1', {}, 'Ketersediaan Penguji'),
    h('p', {class: 'muted'}, 'Catat cuti, pelatihan, atau tugas lain. PM akan melihat periode ini sebagai konflik saat menambahkan anggota engagement.'),
    form,
    h('div', {class: 'card'}, h('h2', {}, 'Periode tidak tersedia saya'),
      rows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Jenis', 'Mulai', 'Selesai', 'Alasan', ''].map(x => h('th', {}, x)))),
        h('tbody', {}, rowsHtml)) : h('p', {class: 'muted'}, 'Belum ada periode tidak tersedia.'))));
}

async function viewWorkloadCalendar(eid) {
  const [e, data] = await Promise.all([api('/engagements/' + eid), api(`/engagements/${eid}/workload-calendar`)]);
  const reload = () => viewWorkloadCalendar(eid).catch(x => toast(x.message, true));
  const userRows = data.users.map(u => h('tr', {},
    h('td', {}, `${u.full_name} (@${u.username})`), h('td', {}, u.role), h('td', {}, u.is_member ? 'Ya' : '-'),
    h('td', {class: 'muted'}, u.unavailability.length
      ? u.unavailability.map(x => `${x.period_type}: ${x.start_date} s.d. ${x.end_date}`).join('; ') : '-'),
    h('td', {class: 'muted'}, u.engagements.length
      ? u.engagements.map(x => `${x.name} (${x.start_date} s.d. ${x.end_date})`).join('; ') : '-'),
    h('td', {}, u.conflicts.length ? h('span', {class: 'badge warn'}, `${u.conflicts.length} bentrok`) : h('span', {class: 'badge ok'}, 'aman'))));
  mount(layout('eng',
    h('div', {class: 'between'}, h('h1', {}, `Kalender Beban — ${e.name}`),
      h('div', {class: 'actions'}, h('button', {class: 'sec', onclick: reload}, 'Muat ulang'),
        h('button', {class: 'sec', onclick: () => { location.hash = '#/engagements/' + eid; }}, '← Kembali'))),
    h('p', {class: 'muted'}, `Periode engagement: ${data.start_date} s.d. ${data.end_date}. Konflik dihitung dari periode tidak tersedia, engagement lain, dan assignment lain.`),
    h('div', {class: 'card'}, h('h2', {}, 'Beban penguji'),
      data.users.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Penguji', 'Role', 'Member', 'Tidak tersedia', 'Engagement lain', 'Potensi bentrok'].map(x => h('th', {}, x)))),
        h('tbody', {}, userRows)) : h('p', {class: 'muted'}, 'Belum ada pengguna aktif.'))));
}

// ---------- tautan laporan final klien ----------
async function viewReportLinks(eid) {
  const [e, links] = await Promise.all([api('/engagements/' + eid), api(`/engagements/${eid}/report-links`)]);
  const canCreate = state.user.role === 'lead';
  const reload = () => viewReportLinks(eid).catch(x => toast(x.message, true));
  const back = h('button', {class: 'sec', onclick: () => { location.hash = '#/engagements/' + eid; }}, '← Kembali ke engagement');
  const kind = h('select', {}, h('option', {value: 'pretest'}, 'Pretest'), h('option', {value: 'retest'}, 'Retest'));
  const hours = h('input', {type: 'number', min: '1', max: '8760', value: '24', required: true});
  const max = h('input', {type: 'number', min: '1', max: '1000', value: '1', required: true});
  const code = h('input', {maxlength: '128', minlength: '6', placeholder: 'Kosongkan untuk dibuat otomatis'});
  const form = canCreate && h('form', {class: 'card', onsubmit: act(async (ev) => {
    ev.preventDefault();
    lastReportLink = await api(`/engagements/${eid}/report-links`, {method: 'POST', body: {
      report_kind: kind.value, expires_in_hours: +hours.value, max_downloads: +max.value,
      access_code: code.value || null,
    }});
    toast('Tautan laporan dibuat'); reload();
  })}, h('h2', {}, 'Buat tautan unduh klien'),
    h('p', {class: 'muted'}, 'Hanya dapat dibuat setelah laporan final disetujui Project Manager dan Engineer-Head Offensive Security. Kode akses ditampilkan sekali di sini.'),
    h('div', {class: 'row'}, field('Jenis laporan', kind), field('Berlaku (jam)', hours), field('Maks. unduhan', max), field('Kode akses (opsional)', code)),
    h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Buat tautan')));

  const statusOf = l => {
    if (l.revoked_at) return ['dicabut', 'none'];
    if (new Date(l.expires_at) <= new Date()) return ['kedaluwarsa', 'warn'];
    if (l.download_count >= l.max_downloads) return ['kuota habis', 'warn'];
    return ['aktif', 'ok'];
  };
  const rows = links.map(l => {
    const [statusLabel, badge] = statusOf(l);
    return h('tr', {}, h('td', {}, l.report_kind), h('td', {}, h('span', {class: 'badge ' + badge}, statusLabel)),
      h('td', {class: 'muted'}, String(l.expires_at).replace('T', ' ').slice(0, 16)),
      h('td', {}, `${l.download_count}/${l.max_downloads}`),
      h('td', {class: 'muted'}, l.last_downloaded_at ? String(l.last_downloaded_at).replace('T', ' ').slice(0, 16) : '-'),
      h('td', {}, canCreate && !l.revoked_at && h('button', {class: 'warn', onclick: act(async () => {
        if (!confirm('Cabut tautan unduhan ini?')) return;
        await api(`/engagements/${eid}/report-links/${l.id}`, {method: 'DELETE'});
        toast('Tautan laporan dicabut'); reload();
      })}, 'Cabut')));
  });
  const createdCard = lastReportLink && lastReportLink.engagement_id === eid ? h('div', {class: 'card'},
    h('h2', {}, 'Tautan baru — bagikan URL dan kode secara terpisah'),
    h('p', {}, h('b', {}, 'URL: '), h('code', {}, (lastReportLink.share_url.startsWith('http') ? '' : location.origin) + lastReportLink.share_url)),
    h('p', {}, h('b', {}, 'Kode akses: '), h('code', {}, lastReportLink.access_code)),
    h('p', {class: 'muted'}, 'Kode akses tidak disimpan dalam bentuk plaintext dan tidak akan ditampilkan lagi.')) : null;
  mount(layout('eng',
    h('div', {class: 'between'}, h('h1', {}, `Tautan Laporan Klien — ${e.name}`), back),
    h('p', {class: 'muted'}, 'Klien tidak memerlukan akun. Setiap pembuatan, unduhan, dan pencabutan tautan tercatat di audit log.'),
    createdCard, form,
    h('div', {class: 'card'}, h('h2', {}, 'Daftar tautan'),
      links.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Jenis', 'Status', 'Kedaluwarsa', 'Unduhan', 'Terakhir diunduh', ''].map(x => h('th', {}, x)))),
        h('tbody', {}, rows)) : h('p', {class: 'muted'}, 'Belum ada tautan laporan.'))));
}

// ---------- registri aset scope ----------
async function viewScopeAssets(eid) {
  const [e, rows] = await Promise.all([api('/engagements/' + eid), api(`/engagements/${eid}/scope-assets`)]);
  const canStaff = state.user.role === 'lead';
  const reload = () => viewScopeAssets(eid).catch(x => toast(x.message, true));
  const back = h('button', {class: 'sec', onclick: () => { location.hash = '#/engagements/' + eid; }}, '← Kembali ke engagement');
  const typeSel = h('select', {}, h('option', {value: 'domain'}, 'Domain'), h('option', {value: 'url'}, 'URL'),
    h('option', {value: 'ip'}, 'IP'), h('option', {value: 'cidr'}, 'CIDR'));
  const value = h('input', {maxlength: '512', required: true, placeholder: 'contoh: app.klien.example / 10.0.0.0/24'});
  const inScope = h('input', {type: 'checkbox'}); inScope.checked = true;
  const notes = h('input', {maxlength: '2000', placeholder: 'Catatan opsional'});
  const form = canStaff && h('form', {class: 'card', onsubmit: act(async (ev) => {
    ev.preventDefault();
    await api(`/engagements/${eid}/scope-assets`, {method: 'POST', body: {
      asset_type: typeSel.value, value: value.value, in_scope: inScope.checked, notes: notes.value,
    }});
    toast('Aset scope ditambahkan; RoE approval direset bila sebelumnya disetujui'); reload();
  })},
  h('h2', {}, 'Tambah aset scope'),
  h('div', {class: 'row'}, field('Jenis', typeSel), field('Nilai', value), field('Catatan', notes)),
  h('label', {}, inScope, ' In scope'),
  h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Simpan aset')));

  const rowAction = a => canStaff && h('div', {class: 'actions'},
    h('button', {class: 'sec', onclick: act(async () => {
      await api(`/engagements/${eid}/scope-assets/${a.id}`, {method: 'PATCH', body: {in_scope: !a.in_scope}});
      toast('Status scope aset diperbarui'); reload();
    })}, a.in_scope ? 'Tandai out of scope' : 'Tandai in scope'),
    h('button', {class: 'warn', onclick: act(async () => {
      if (!confirm('Hapus aset scope ini? Perubahan daftar aset membatalkan approval RoE.')) return;
      await api(`/engagements/${eid}/scope-assets/${a.id}`, {method: 'DELETE'});
      toast('Aset scope dihapus'); reload();
    })}, 'Hapus'));

  mount(layout('eng',
    h('div', {class: 'between'}, h('h1', {}, `Registri Aset Scope — ${e.name}`), back),
    h('p', {class: 'muted'}, 'Hanya Project Manager yang dapat mengubah daftar aset. Setiap perubahan membatalkan approval RoE dan mengembalikan engagement aktif ke draft.'),
    h('div', {class: 'card'}, h('h2', {}, 'Daftar aset scope'),
      rows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Jenis', 'Nilai', 'Scope', 'Catatan', ''].map(x => h('th', {}, x)))),
        h('tbody', {}, rows.map(a => h('tr', {}, h('td', {}, a.asset_type), h('td', {}, a.value),
          h('td', {}, h('span', {class: 'badge ' + (a.in_scope ? 'ok' : 'warn')}, a.in_scope ? 'in scope' : 'out of scope')),
          h('td', {class: 'muted'}, a.notes || '-'), h('td', {}, rowAction(a)))))) : h('p', {class: 'muted'}, 'Belum ada aset scope.')),
    form));
}

// ---------- review queue & sign-off ----------
async function viewReviews(eid) {
  const canReview = ['lead', 'reviewer'].includes(state.user.role);
  const [e, queues, rounds] = await Promise.all([
    api('/engagements/' + eid),
    api(`/engagements/${eid}/review-queues`),
    api(`/engagements/${eid}/review-rounds`),
  ]);
  const reload = () => viewReviews(eid).catch(x => toast(x.message, true));
  const back = h('button', {class: 'sec', onclick: () => { location.hash = '#/engagements/' + eid; }}, '← Kembali ke engagement');

  const queueCard = h('div', {class: 'card'}, h('h2', {}, 'Review Queue / Four-Eyes'),
    queues.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Entitas', 'Reviewer', 'Status', 'Prioritas', 'Ronde', 'Umur (hari)'].map(x => h('th', {}, x)))),
      h('tbody', {}, queues.map(q => h('tr', {}, h('td', {}, `${q.entity_type} #${q.entity_id}`), h('td', {class: 'muted'}, q.reviewer_id || '-'),
        h('td', {}, h('span', {class: 'badge ' + q.status}, q.status)), h('td', {}, q.priority), h('td', {}, q.review_round), h('td', {}, q.age_days))))) : h('p', {class: 'muted'}, 'Antrean review kosong.'));

  const roundCard = h('div', {class: 'card'}, h('h2', {}, 'Review Round & Sign-off'),
    rounds.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Entitas', 'Ronde', 'Keputusan', 'Feedback', 'Reviewer', 'Signed', ''].map(x => h('th', {}, x)))),
      h('tbody', {}, rounds.map(r => h('tr', {}, h('td', {}, `${r.entity_type} #${r.entity_id}`), h('td', {}, '#' + r.round_no),
        h('td', {}, h('span', {class: 'badge ' + r.decision}, r.decision)), h('td', {class: 'muted'}, r.feedback || '-'),
        h('td', {class: 'muted'}, r.reviewer_id || '-'), h('td', {class: 'muted'}, r.signed_at ? String(r.signed_at).replace('T', ' ').slice(0, 16) : '-'),
        h('td', {}, canReview && h('button', {class: 'sec', onclick: act(async () => {
          await api(`/engagements/${eid}/review-rounds/${r.id}/sign-off`, {method: 'POST'});
          toast('Sign-off review diperbarui'); reload();
        })}, 'Sign-off')))))) : h('p', {class: 'muted'}, 'Belum ada review round.'));

  const entityType = h('select', {}, opts({finding: 'Finding', ticket: 'Ticket', report_section: 'Report section'}, 'finding'));
  const entityId = h('input', {type: 'number', min: '1', required: true});
  const decision = h('select', {}, opts({changes_requested: 'Perlu perubahan', approved: 'Disetujui', blocked: 'Diblokir'}, 'approved'));
  const feedback = h('textarea', {maxlength: '10000'});
  const form = canReview && h('form', {class: 'card', onsubmit: act(async (ev) => {
    ev.preventDefault();
    await api(`/engagements/${eid}/review-rounds`, {method: 'POST', body: {
      entity_type: entityType.value, entity_id: +entityId.value, round_no: 1,
      decision: decision.value, reason_category: '', feedback: feedback.value, suggested_diff: '',
    }});
    toast('Review round dibuat'); reload();
  })}, h('h2', {}, 'Review round baru'), h('div', {class: 'row'}, field('Jenis entitas', entityType), field('ID entitas', entityId), field('Keputusan', decision)),
    field('Feedback', feedback), h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Buat review round')));

  mount(layout('eng', h('div', {class: 'between'}, h('h1', {}, `Review & Sign-off — ${e.name}`), back),
    h('p', {class: 'muted'}, 'Sign-off memverifikasi hash konten saat ini; jika konten berubah setelah review round dibuat, buat round baru.'),
    queueCard, form, roundCard));
}

// ---------- temuan ----------
function cvssEditor(initial, onChange) {
  const m = {}, baseKeys = new Set(CVSS_METRICS.map(([k]) => k));
  (initial || DEFAULT_VECTOR).split('/').slice(1).forEach(p => { const [k, v] = p.split(':'); m[k] = v; });
  let extras = Object.entries(m).filter(([k]) => !baseKeys.has(k));
  const out = h('span', {class: 'score'}, '–'), sev = h('span', {}), nom = h('span', {class: 'muted'}, 'CVSS-B'), vec = h('code', {});
  const selects = {};
  const vector = () => 'CVSS:4.0/' + CVSS_METRICS.map(([k]) => `${k}:${selects[k].value}`).join('/') +
    CVSS_OPTIONAL.map(([k]) => selects[k] && selects[k].value !== 'X' ? `/${k}:${selects[k].value}` : '').join('');
  let seq = 0;
  const recalc = async () => {
    const v = vector(), mine = ++seq; vec.textContent = v;
    try {
      const r = await api('/cvss/calc', {method: 'POST', body: {vector: v}});
      if (mine !== seq) return;
      out.textContent = r.score; sev.replaceChildren(sevBadge(r.severity)); nom.textContent = r.nomenclature;
    } catch (_) { if (mine === seq) out.textContent = '?'; }
    onChange && onChange(v);
  };
  const grid = CVSS_METRICS.map(([k, label, o]) => {
    selects[k] = h('select', {onchange: recalc}, opts(o, m[k] || Object.keys(o)[0]));
    return field(label, selects[k]);
  });
  const optGrid = CVSS_OPTIONAL.map(([k, label, o]) => {
    selects[k] = h('select', {onchange: recalc}, opts(o, m[k] || 'X'));
    return field(label, selects[k]);
  });
  const optRoot = h('details', {}, h('summary', {}, 'Metrik Threat & Environmental (opsional)'), h('div', {class: 'row'}, optGrid));
  const root = h('div', {}, h('div', {class: 'row'}, grid), optRoot,
    h('div', {class: 'between'}, h('div', {}, out, ' ', sev, ' ', nom), vec));
  const setVector = value => {
    const parsed = {};
    (value || DEFAULT_VECTOR).split('/').slice(1).forEach(p => { const [k, v] = p.split(':'); parsed[k] = v; });
    extras = Object.entries(parsed).filter(([k]) => !baseKeys.has(k));
    CVSS_METRICS.forEach(([k]) => { if (parsed[k]) selects[k].value = parsed[k]; });
    recalc();
  };
  recalc();
  return {root, vector, setVector};
}
async function viewFinding(fid, eid) {
  const [f, tpls] = await Promise.all([fid ? api('/findings/' + fid) : Promise.resolve(null), api('/finding-templates')]);
  const engId = f ? f.engagement_id : eid;
  const e = await api('/engagements/' + engId);
  const scopeAssets = !f ? await api(`/engagements/${engId}/scope-assets`).catch(() => []) : [];
  const inScopeAssets = scopeAssets.filter(a => a.in_scope);
  const assetSel = h('select', {id: 'f-asset'},
    h('option', {value: ''}, inScopeAssets.length ? '— pilih aset target —' : '— belum ada aset in-scope —'),
    inScopeAssets.map(a => h('option', {value: a.id}, `${a.asset_type}: ${a.value}`)));
  const role = state.user.role;
  const fullEdit = canWrite() && e.status === 'active';
  const reportable = e.roe_approved && ['active', 'completed'].includes(e.status);
  const textEdit = role === 'writer' ? reportable : fullEdit;
  const reload = () => viewFinding(fid).catch(x => toast(x.message, true));
  const back = () => { location.hash = '#/engagements/' + engId; };
  const title = h('input', {id: 'f-title', value: f ? f.title : '', maxlength: '200', readonly: !textEdit});
  const desc = h('textarea', {id: 'f-desc', value: f ? f.description : '', readonly: !textEdit});
  const imp = h('textarea', {id: 'f-impact', value: f ? f.impact : '', readonly: !textEdit});
  const rec = h('textarea', {id: 'f-rec', value: f ? f.recommendation : '', readonly: !textEdit});
  const due = h('input', {type: 'date', id: 'f-due', value: f && f.due_date ? f.due_date : '', disabled: !fullEdit});
  // PoC terstruktur & skor kustom (hanya penguji/PM, bukan writer)
  const pocEdit = fullEdit && role !== 'writer';
  const pocSteps = h('textarea', {id: 'f-poc-steps', placeholder: 'Langkah reproduksi bernomor', readonly: !pocEdit});
  const pocReq = h('textarea', {id: 'f-poc-req', placeholder: 'Permintaan HTTP (request)', readonly: !pocEdit});
  const pocRes = h('textarea', {id: 'f-poc-res', placeholder: 'Respons HTTP (response)', readonly: !pocEdit});
  const pocShot = h('input', {id: 'f-poc-shot', placeholder: 'Path/URL tangkapan layar', readonly: !pocEdit});
  const pocVid = h('input', {id: 'f-poc-vid', placeholder: 'Path/URL video', readonly: !pocEdit});
  if (f) { pocSteps.value = f.poc_steps || ''; pocReq.value = f.poc_request || ''; pocRes.value = f.poc_response || '';
    pocShot.value = f.poc_screenshot || ''; pocVid.value = f.poc_video || ''; }
  const custScore = h('input', {type: 'number', step: '0.1', min: '0', max: '10', id: 'f-cust-score', disabled: !pocEdit});
  const custNote = h('input', {id: 'f-cust-note', maxlength: '500', placeholder: 'Alasan skor kustom (mis. kriteria klien)', disabled: !pocEdit});
  if (f) { custScore.value = f.cvss_custom_score ?? ''; custNote.value = f.cvss_custom_note || ''; }
  const legacyCvss = !!f && f.cvss_version !== '4.0';
  let reassessLegacy = !legacyCvss;
  const cv = cvssEditor(f && !legacyCvss ? f.cvss_vector : null);
  const preview = h('div', {id: 'report-preview', class: 'report-preview'});
  const refreshPreview = () => {
    const vector = !legacyCvss || reassessLegacy ? cv.vector() : (f ? f.cvss_vector : DEFAULT_VECTOR);
    const scoreEl = cv.root.querySelector('.score');
    const score = scoreEl ? scoreEl.textContent : (f ? `${f.cvss_score} (${SEV[f.severity] || f.severity})` : '-');
    preview.replaceChildren(
      h('div', {class: 'preview-head'}, h('div', {}, h('p', {class: 'eyebrow'}, 'Pratinjau Laporan (DOCX-like)'),
        h('h2', {class: 'preview-title'}, title.value || 'Judul temuan')),
        h('span', {class: 'badge ' + (f ? f.review_status : 'draft')}, f ? (REVIEW[f.review_status] || f.review_status) : 'Draf')),
      h('p', {class: 'muted preview-meta'}, `${e.client || '-'} · ${e.name || '-'} · ${f ? f.code : 'Kode baru'}`),
      h('div', {class: 'preview-sheet'},
        h('div', {class: 'preview-block'}, h('b', {}, 'Deskripsi'), h('p', {}, desc.value || '-')),
        h('div', {class: 'preview-block'}, h('b', {}, 'Dampak'), h('p', {}, imp.value || '-')),
        h('div', {class: 'preview-block'}, h('b', {}, 'Rekomendasi'), h('p', {}, rec.value || '-')),
        h('div', {class: 'preview-block'}, h('b', {}, 'CVSS / Status'), h('p', {}, score), h('code', {class: 'preview-code'}, vector))));
  };
  const legacyBlock = legacyCvss ? h('div', {class: 'card'},
    h('b', {}, 'Penilaian historis CVSS v3.1 — tidak diubah otomatis'),
    h('p', {}, 'Skor: ' + f.cvss_score + ' (' + (SEV[f.severity] || f.severity) + ')'),
    h('code', {}, f.cvss_vector),
    fullEdit && h('button', {class: 'sec', onclick: () => {
      reassessLegacy = true; cv.root.hidden = false; refreshPreview();
      toast('Isi metrik CVSS v4.0, lalu simpan untuk menambahkan penilaian baru. Skor historis v3.1 akan tetap tersimpan.');
    }}, 'Nilai ulang dengan CVSS v4.0')) : null;
  if (legacyCvss) cv.root.hidden = true;
  if (!fullEdit) cv.root.querySelectorAll('select').forEach(s => { s.disabled = true; });
  const tplSel = h('select', {onchange: () => {
    const t = tpls.find(x => String(x.id) === tplSel.value); if (!t) return;
    title.value = t.title; desc.value = t.description; imp.value = t.impact; rec.value = t.recommendation;
    if (t.cvss_version === '4.0') cv.setVector(t.cvss_vector);
    else toast('Template ini memakai CVSS v3.1; vector lama tidak diterapkan ke kalkulator v4.0. Lakukan penilaian ulang.');
    refreshPreview();
  }}, h('option', {value: ''}, '— pilih templat —'), tpls.map(t => h('option', {value: t.id}, t.title + (t.cvss_version === '4.0' ? '' : ' (CVSS v3.1)'))));
  [title, desc, imp, rec, due].forEach(el => el.addEventListener('input', refreshPreview));
  cv.root.addEventListener('change', refreshPreview);
  refreshPreview();
  const body = () => {
    const b = {title: title.value, description: desc.value, impact: imp.value, recommendation: rec.value};
    if (fullEdit) {
      if (!legacyCvss || reassessLegacy) b.cvss_vector = cv.vector();
      b.due_date = due.value || null;
    }
    if (pocEdit) {
      b.poc_steps = pocSteps.value; b.poc_request = pocReq.value; b.poc_response = pocRes.value;
      b.poc_screenshot = pocShot.value; b.poc_video = pocVid.value;
      b.cvss_custom_score = custScore.value === '' ? null : +custScore.value;
      b.cvss_custom_note = custNote.value;
    }
    if (!f && fullEdit && scopeAssets.length) {
      if (!assetSel.value) {
        throw new Error(inScopeAssets.length ? 'Pilih aset target in-scope' : 'Belum ada aset in-scope; tambahkan aset scope terlebih dahulu');
      }
      b.target_asset_id = +assetSel.value;
    }
    return b;
  };
  const parts = [h('div', {class: 'between'}, h('h1', {}, f ? `${f.code} — ${f.title}` : 'Temuan baru'), h('button', {class: 'sec', onclick: back}, '← Kembali')),
    !f && fullEdit && h('div', {class: 'card'}, field('Pustaka templat temuan umum', tplSel)),
    !f && h('div', {class: 'card'}, field('Target aset in-scope', assetSel),
      h('p', {class: 'muted'}, scopeAssets.length ? 'Target aset wajib dipilih dan harus in-scope.' : 'Belum ada registri aset scope; fitur validasi target diaktifkan setelah PM menambahkan aset.')),
    h('div', {class: 'workspace'}, h('div', {class: 'workspace-main card'},
      role === 'writer' && h('p', {class: 'muted'}, 'Sebagai Technical Writer Anda dapat menyunting teks temuan (judul, deskripsi, dampak, rekomendasi). CVSS, tenggat, status, PoC, dan bukti dikelola penguji.'),
      field('Judul', title), field('Deskripsi', desc), field('Dampak', imp), field('Rekomendasi', rec),
      field('Tenggat perbaikan', due),
      h('h2', {}, 'PoC terstruktur'),
      field('Langkah reproduksi', pocSteps), h('div', {class: 'row'}, field('Request', pocReq), field('Response', pocRes)),
      h('div', {class: 'row'}, field('Screenshot', pocShot), field('Video', pocVid)),
      h('h2', {}, 'Skor kustom klien'),
      h('div', {class: 'row'}, field('Skor kustom (0–10)', custScore), field('Catatan skor kustom', custNote)),
      f && h('p', {class: 'muted'}, 'Target aset: ', f.target_asset ? `${f.target_asset.asset_type}: ${f.target_asset.value}` : '-'),
      f && f.cvss_legacy_vector && h('p', {class: 'muted'}, 'Riwayat ' + f.cvss_legacy_version + ': ' + f.cvss_legacy_score + ' (' + (SEV[f.cvss_legacy_severity] || f.cvss_legacy_severity) + ') — ' + f.cvss_legacy_vector),
      legacyBlock, h('h2', {}, 'Penilaian CVSS v4.0'), cv.root,
      textEdit && h('div', {class: 'actions'}, h('button', {id: 'f-save', onclick: act(async () => {
        if (f) { await api('/findings/' + fid, {method: 'PATCH', body: body()}); toast('Temuan disimpan'); reload(); }
        else { const r = await api(`/engagements/${eid}/findings`, {method: 'POST', body: body()}); toast('Temuan dibuat'); location.hash = '#/findings/' + r.id; }
      })}, 'Simpan'), f && isStaff() && fullEdit && h('button', {class: 'warn', onclick: act(async () => {
        if (!confirm('Hapus temuan ini beserta buktinya?')) return;
        await api('/findings/' + fid, {method: 'DELETE'}); back();
      })}, 'Hapus'))),
      h('aside', {class: 'workspace-side'}, h('div', {class: 'card sticky'}, h('div', {class: 'eyebrow'}, 'Workspace temuan'), h('p', {class: 'muted'}, 'Editor kiri, pratinjau kanan. Perubahan teks/CVSS langsung terlihat sebelum simpan.'), preview)))];
  if (f) {
    // --- review ---
    const isAuthor = ['admin', 'lead', 'tester', 'writer'].includes(role), isReviewer = ['admin', 'lead', 'reviewer'].includes(role);
    const canSubmit = reportable && isAuthor && ['draft', 'changes_requested'].includes(f.review_status);
    const canReview = reportable && isReviewer && f.review_status === 'in_review';
    const rnote = h('textarea', {id: 'review-note', placeholder: canReview ? 'Catatan review (wajib saat meminta perubahan)' : 'Catatan untuk peninjau (opsional)', maxlength: '5000'});
    const review = action => act(async () => {
      await api(`/findings/${fid}/review`, {method: 'POST', body: {action, note: rnote.value}}); toast('Status review diperbarui'); reload();
    });
    parts.push(h('div', {class: 'card', id: 'review'}, h('div', {class: 'between'}, h('h2', {}, 'Review'),
      h('span', {class: 'badge ' + f.review_status, id: 'review-badge'}, REVIEW[f.review_status])),
    f.review_note && h('p', {}, h('b', {}, 'Catatan terakhir: '), f.review_note),
    (canSubmit || canReview) && rnote,
    h('div', {class: 'actions'}, canSubmit && h('button', {onclick: review('submit')}, 'Ajukan review'),
      canReview && f.created_by_id !== state.user.id && h('button', {onclick: review('approve')}, 'Setujui'),
      canReview && h('button', {class: 'warn', onclick: review('request_changes')}, 'Minta perubahan')),
    canReview && f.created_by_id === state.user.id && h('p', {class: 'muted'}, 'Anda pembuat temuan ini; persetujuan harus dari orang lain (empat mata).'),
    h('p', {class: 'muted'}, 'Mengubah isi temuan yang sudah diajukan/disetujui mengembalikannya ke Draf. Laporan final hanya memuat temuan Disetujui.')));

    // --- perbaikan ---
    const notes = h('textarea', {placeholder: 'Catatan perbaikan', maxlength: '5000'}); notes.value = f.retest_notes || '';
    const setStatus = (st, extra = {}) => act(async () => {
      await api(`/findings/${fid}/status`, {method: 'POST', body: {status: st, notes: notes.value, ...extra}});
      toast('Status diperbarui'); reload();
    });
    const reasonStatus = st => act(async () => {
      const reason = prompt(st === 'accepted_risk'
        ? 'Alasan penerimaan risiko (wajib):' : 'Alasan false positive (wajib):');
      if (!reason || !reason.trim()) { toast('Alasan wajib diisi', true); return; }
      const extra = {reason: reason.trim()};
      if (st === 'accepted_risk') {
        const until = prompt('Berlaku sampai (YYYY-MM-DD, wajib):');
        if (!until || !until.trim()) { toast('Tanggal berakhir wajib diisi', true); return; }
        extra.risk_accepted_until = until.trim();
      }
      await setStatus(st, extra);
    });
    parts.push(h('div', {class: 'card'}, h('div', {class: 'between'}, h('h2', {}, 'Status perbaikan'), h('span', {class: 'badge ' + f.status, id: 'fix-badge'}, FSTAT[f.status] || f.status)),
      f.status_reason && h('p', {}, h('b', {}, 'Alasan: '), f.status_reason),
      f.risk_accepted_until && h('p', {class: 'muted'}, 'Risiko diterima sampai: ' + f.risk_accepted_until),
      fullEdit && notes, fullEdit && h('div', {class: 'actions'}, h('button', {class: 'sec', onclick: setStatus('open')}, 'Buka kembali'),
        h('button', {onclick: setStatus('fixed')}, 'Tandai diperbaiki'),
        h('button', {class: 'sec', onclick: reasonStatus('false_positive')}, 'False positive'),
        h('button', {class: 'sec', onclick: reasonStatus('accepted_risk')}, 'Risiko diterima')),
      h('p', {class: 'muted'}, '“Lulus retest” hanya dihasilkan oleh ronde retest di bawah.')));

    // --- ronde retest ---
    const roundBlock = r => {
      const file = h('input', {type: 'file', accept: '.png,.jpg,.jpeg,.gif,.pdf,.txt,.log'});
      const done = (r.checklist || []).filter(c => c.done).length;
      return h('div', {class: 'round'}, h('div', {class: 'between'}, h('b', {}, `Ronde ${r.round_no} — ${fmtDate(r.tested_at)}`),
        h('span', {class: 'badge ' + r.result}, RESULT[r.result])),
      h('p', {class: 'muted'}, `Penguji: ${r.tester || '-'}` + (r.planned_at ? ` · Rencana: ${fmtDate(r.planned_at)}` : '')),
      (r.checklist || []).length ? h('p', {class: 'muted'}, `Checklist: ${done}/${r.checklist.length} selesai — ` + r.checklist.map(c => (c.done ? '☑ ' : '☐ ') + c.item).join(' · ')) : null,
      r.notes && h('pre', {}, r.notes),
      r.evidence.map(ev => h('div', {class: 'actions'}, h('span', {}, ev.filename), h('button', {class: 'sec', onclick: act(() => download(`/evidence/${ev.id}/download`, ev.filename))}, 'Unduh'))),
      fullEdit && h('div', {class: 'actions'}, file, h('button', {class: 'sec', onclick: act(async () => {
        if (!file.files[0]) throw new Error('Pilih berkas terlebih dahulu');
        const fd = new FormData(); fd.append('file', file.files[0]);
        await api(`/retests/${r.id}/evidence`, {method: 'POST', form: fd}); toast('Bukti retest diunggah'); reload();
      })}, 'Unggah bukti retest')));
    };
    const rres = h('select', {id: 'rt-result'}, opts(RESULT, 'passed')), rdate = h('input', {type: 'date', id: 'rt-date'}), rtn = h('textarea', {id: 'rt-notes', maxlength: '5000'});
    const rplanned = h('input', {type: 'date', id: 'rt-planned'}), rchecklist = h('textarea', {id: 'rt-checklist', placeholder: 'Satu butir checklist per baris (opsional)', maxlength: '20000'});
    parts.push(h('div', {class: 'card', id: 'retests'}, h('h2', {}, `Ronde retest (${f.retests.length})`),
      f.retests.length ? f.retests.map(roundBlock) : h('p', {class: 'muted'}, 'Belum ada retest.'),
      fullEdit && h('div', {}, h('h2', {}, 'Catat ronde baru'), h('div', {class: 'row'}, field('Hasil', rres), field('Tanggal (default hari ini)', rdate), field('Rencana (planned)', rplanned)), field('Checklist ronde', rchecklist), field('Catatan', rtn),
        h('div', {class: 'actions'}, h('button', {id: 'rt-save', onclick: act(async () => {
          const checklist = rchecklist.value.split('\n').map(x => x.trim()).filter(Boolean).slice(0, 50).map(item => ({item: item.slice(0, 500), done: false}));
          await api(`/findings/${fid}/retests`, {method: 'POST', body: {result: rres.value, tested_at: rdate.value || null, planned_at: rplanned.value || null, checklist, notes: rtn.value}});
          toast('Ronde retest dicatat'); reload();
        })}, 'Catat retest')))));

    // --- remediasi & regresi otomatis ---
    const [allRem, regs] = await Promise.all([
      api(`/engagements/${engId}/remediation-tickets`),
      api(`/engagements/${engId}/regression-checks?finding_id=${fid}`),
    ]);
    const rems = allRem.filter(x => x.finding_id === fid);
    const canEditOps = ['lead', 'tester', 'reviewer'].includes(role);
    const remRows = rems.map(rt => {
      const st = h('select', {}, opts({open: 'Open', in_progress: 'In progress', fixed: 'Fixed', verified: 'Verified', rejected: 'Rejected'}, rt.status));
      return h('tr', {}, h('td', {}, rt.title),
        h('td', {}, rt.ticket_id ? h('button', {class: 'sec', onclick: () => { location.hash = '#/tickets/' + rt.ticket_id; }}, 'Tiket #' + rt.ticket_id) : h('span', {class: 'muted'}, '-')),
        h('td', {}, st), h('td', {class: 'muted'}, fmtDate(rt.due_date)),
        h('td', {}, canEditOps && h('button', {class: 'sec', onclick: act(async () => {
          await api(`/engagements/${engId}/remediation-tickets/${rt.id}`, {method: 'PATCH', body: {status: st.value}});
          toast('Status remediasi diperbarui'); reload();
        })}, 'Simpan')));
    });
    const regRows = regs.map(rc => {
      const st = h('select', {}, opts({pending: 'Pending', passed: 'Lulus', failed: 'Gagal', regression_detected: 'Regresi'}, rc.status));
      return h('tr', {}, h('td', {}, 'Ronde ' + rc.round_no), h('td', {}, st), h('td', {class: 'muted'}, rc.notes || '-'),
        h('td', {}, canEditOps && h('button', {class: 'sec', onclick: act(async () => {
          await api(`/engagements/${engId}/regression-checks/${rc.id}`, {method: 'PATCH', body: {status: st.value}});
          toast('Regression check diperbarui'); reload();
        })}, 'Simpan')));
    });
    parts.push(h('div', {class: 'card'}, h('h2', {}, 'Remediasi & Regresi'),
      h('p', {class: 'muted'}, 'Remediation ticket dibuat otomatis saat temuan disetujui; regression check dibuat otomatis saat retest passed.'),
      rems.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Remediation ticket', 'Tiket', 'Status', 'Tenggat', ''].map(x => h('th', {}, x)))), h('tbody', {}, remRows))
        : h('p', {class: 'muted'}, 'Belum ada remediation ticket.'),
      h('h3', {}, 'Regression checks'), regs.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Ronde', 'Status', 'Catatan', ''].map(x => h('th', {}, x)))), h('tbody', {}, regRows))
        : h('p', {class: 'muted'}, 'Belum ada regression check.')));

    // --- bukti (tidak untuk Admin dan Technical Writer) ---
    if (!["writer", "admin"].includes(role)) {
      const file = h('input', {type: 'file', accept: '.png,.jpg,.jpeg,.gif,.pdf,.txt,.log'});
      parts.push(h('div', {class: 'card', id: 'evidence'}, h('h2', {}, 'Bukti'),
        f.evidence.length ? h('table', {}, f.evidence.map(ev => h('tr', {}, h('td', {}, ev.filename), h('td', {class: 'muted'}, Math.ceil(ev.size / 1024) + ' KB'),
          h('td', {}, h('button', {class: 'sec', onclick: act(() => download(`/evidence/${ev.id}/download`, ev.filename))}, 'Unduh'), ' ',
            fullEdit && h('button', {class: 'warn', onclick: act(async () => { await api('/evidence/' + ev.id, {method: 'DELETE'}); reload(); })}, 'Hapus'))))) : h('p', {class: 'muted'}, 'Belum ada bukti.'),
        fullEdit && h('div', {class: 'actions'}, file, h('button', {onclick: act(async () => {
          if (!file.files[0]) throw new Error('Pilih berkas terlebih dahulu');
          const fd = new FormData(); fd.append('file', file.files[0]);
          await api(`/findings/${fid}/evidence`, {method: 'POST', form: fd}); toast('Bukti diunggah'); reload();
        })}, 'Unggah')), h('p', {class: 'muted'}, 'Format: png, jpg, gif, pdf, txt, log. Maks. 5 MB. Gunakan data fiktif.')));

      // --- evidence vault: checksum, scan, retensi, log ---
      const vaults = await api(`/engagements/${engId}/evidence-vaults`).catch(() => []);
      const evIds = new Set(f.evidence.map(ev => ev.id));
      const myVaults = vaults.filter(v => evIds.has(v.evidence_id));
      const vaultRows = myVaults.map(v => {
        const logsBtn = h('button', {class: 'sec'}, 'Log');
        logsBtn.onclick = act(async () => {
          const logs = await api(`/engagements/${engId}/evidence-vaults/${v.id}/logs`);
          logsBtn.replaceWith(h('div', {class: 'muted mono'}, logs.map(l => `${String(l.created_at).replace('T', ' ').slice(0, 16)} ${l.action} ${l.detail}`).join('\n') || 'kosong'));
        });
        return h('tr', {}, h('td', {}, `${v.filename} v${v.version}`),
          h('td', {class: 'muted mono'}, (v.checksum_sha256 || '-').slice(0, 12) + '…'),
          h('td', {}, h('span', {class: 'badge ' + (v.virus_scan_result === 'clean' ? 'ok' : 'high')}, v.virus_scan_result || '-')),
          h('td', {class: 'muted'}, `retensi ${v.retention_days} hr`),
          h('td', {}, h('div', {class: 'actions'},
            h('button', {class: 'sec', onclick: act(async () => { await api(`/engagements/${engId}/evidence-vaults/${v.id}/scan`, {method: 'POST'}); toast('Vault dipindai'); reload(); })}, 'Pindai'),
            logsBtn)));
      });
      parts.push(h('div', {class: 'card', id: 'vault'}, h('h2', {}, 'Evidence Vault'),
        h('p', {class: 'muted'}, 'Setiap bukti otomatis tercatat di vault: checksum SHA-256, hasil pemindaian, versi, retensi, dan log aktivitas.'),
        myVaults.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Bukti', 'Checksum', 'Scan', 'Retensi', ''].map(x => h('th', {}, x)))), h('tbody', {}, vaultRows))
          : h('p', {class: 'muted'}, 'Belum ada bukti di vault.')));
    }

    // --- override severity (empat mata) ---
    if (['lead', 'reviewer'].includes(role)) {
      const overrides = await api(`/engagements/${engId}/severity-overrides?finding_id=${fid}`).catch(() => []);
      const newSev = h('select', {}, opts(SEV, 'low')), newReason = h('input', {maxlength: '10000'});
      const newExp = h('input', {type: 'date'});
      const ovRows = overrides.map(s => h('tr', {}, h('td', {}, `${s.original_severity} → ${s.overridden_severity}`),
        h('td', {class: 'muted'}, s.reason),
        h('td', {}, h('span', {class: 'badge ' + s.status}, OSTAT[s.status] || s.status)),
        h('td', {class: 'muted'}, s.expiry_at ? String(s.expiry_at).slice(0, 10) : '-'),
        h('td', {}, s.status === 'pending' && s.override_by_id !== state.user.id ? h('div', {class: 'actions'},
          h('button', {onclick: act(async () => {
            await api(`/engagements/${engId}/severity-overrides/${s.id}/review`, {method: 'POST', body: {action: 'approve', note: ''}});
            toast('Override disetujui'); reload();
          })}, 'Setujui'),
          h('button', {class: 'warn', onclick: act(async () => {
            await api(`/engagements/${engId}/severity-overrides/${s.id}/review`, {method: 'POST', body: {action: 'reject', note: ''}});
            toast('Override ditolak'); reload();
          })}, 'Tolak')) : h('span', {class: 'muted'}, '-'))));
      parts.push(h('div', {class: 'card', id: 'severity-overrides'}, h('div', {class: 'between'}, h('h2', {}, 'Override Severity'), h('span', {class: 'badge ' + f.severity}, SEV[f.severity] || f.severity)),
        h('p', {class: 'muted'}, 'Persetujuan empat mata: pembuat override tidak dapat menyetujui usulannya sendiri.'),
        overrides.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Perubahan', 'Alasan', 'Status', 'Kedaluwarsa', ''].map(x => h('th', {}, x)))), h('tbody', {}, ovRows)) : h('p', {class: 'muted'}, 'Belum ada override.'),
        h('form', {onsubmit: act(async ev => {
          ev.preventDefault();
          await api(`/engagements/${engId}/severity-overrides`, {method: 'POST', body: {
            finding_id: fid, overridden_severity: newSev.value, reason: newReason.value,
            expiry_at: newExp.value ? newExp.value + 'T23:59:59' : null}});
          toast('Usulan override dibuat'); reload();
        })}, h('div', {class: 'row'}, field('Severity baru', newSev), field('Alasan (wajib)', newReason), field('Kedaluwarsa (opsional)', newExp)),
          h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Usulkan override')))));
    }

    // --- relasi antar temuan & duplikat/merge/split ---
    const spTitle = h('input', {maxlength: '200'}), spDesc = h('textarea', {maxlength: '20000'});
    {
      const [relRows, allFindings] = await Promise.all([
        api(`/engagements/${engId}/finding-relations`).catch(() => []),
        api(`/engagements/${engId}/findings?limit=1000`).catch(() => []),
      ]);
      const mine = relRows.filter(r => r.source_finding_id === fid || r.target_finding_id === fid);
      const others = allFindings.filter(x => x.id !== fid);
      const canManageRel = canManageMembers();
      const relType = h('select', {}, Object.entries(REL_TYPES).map(([k, v]) => h('option', {value: k}, v)));
      const relTarget = h('select', {}, h('option', {value: ''}, '— pilih temuan —'), others.map(x => h('option', {value: x.id}, x.code + ' ' + x.title)));
      const relDesc = h('input', {maxlength: '10000'});
      const relDelete = rid => act(async () => {
        await api(`/engagements/${engId}/finding-relations/${rid}`, {method: 'DELETE'}); toast('Relasi dihapus'); reload();
      });
      const relList = mine.map(r => h('tr', {},
        h('td', {}, (REL_TYPES[r.relation_type] || r.relation_type) + ': ' +
          (r.source_finding_id === fid ? '→ #' + r.target_finding_id : '← #' + r.source_finding_id)),
        h('td', {class: 'muted'}, r.description || '-'),
        h('td', {}, canManageRel && h('button', {class: 'warn', onclick: relDelete(r.id)}, 'Hapus'))));
      const mergeTarget = h('select', {}, h('option', {value: ''}, '— gabung ke temuan —'), others.map(x => h('option', {value: x.id}, x.code + ' ' + x.title)));
      parts.push(h('div', {class: 'card', id: 'relations'}, h('h2', {}, 'Relasi & Duplikat'),
        mine.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Relasi', 'Keterangan', ''].map(x => h('th', {}, x)))), h('tbody', {}, relList)) : h('p', {class: 'muted'}, 'Belum ada relasi.'),
        canManageRel && h('form', {onsubmit: act(async ev => {
          ev.preventDefault();
          if (!relTarget.value) throw new Error('Pilih temuan tujuan relasi');
          await api(`/engagements/${engId}/finding-relations`, {method: 'POST', body: {
            source_finding_id: fid, target_finding_id: +relTarget.value, relation_type: relType.value, description: relDesc.value}});
          toast('Relasi dibuat'); reload();
        })}, h('div', {class: 'row'}, field('Tipe relasi', relType), field('Temuan tujuan', relTarget), field('Keterangan', relDesc)),
          h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Tambah relasi'))),
        canManageRel && h('div', {}, h('h3', {}, 'Duplikat / Merge / Split'),
        f.status === 'duplicate' && h('p', {class: 'muted'}, 'Status saat ini: ' + (FSTAT[f.status] || f.status) + ' — ' + (f.status_reason || '')),
        h('form', {onsubmit: act(async ev => {
          ev.preventDefault();
          if (!mergeTarget.value) throw new Error('Pilih temuan utama untuk merge');
          if (!confirm('Gabungkan temuan ini ke temuan pilihan? Bukti akan dipindah dan status menjadi Duplikat.')) return;
          await api(`/engagements/${engId}/finding-duplicates/merge`, {method: 'POST', body: {
            primary_finding_id: +mergeTarget.value, duplicate_finding_id: fid, reason: 'merge dari UI'}});
          toast('Temuan digabung'); reload();
        })}, h('div', {class: 'row'}, field('Gabung ke temuan utama', mergeTarget)),
          h('div', {class: 'actions'}, h('button', {class: 'warn', type: 'submit'}, 'Merge ke temuan utama'))),
        h('form', {onsubmit: act(async ev => {
          ev.preventDefault();
          const sp = spTitle.value.trim();
          if (!sp) throw new Error('Judul temuan hasil split wajib diisi');
          await api(`/engagements/${engId}/finding-duplicates/split`, {method: 'POST', body: {
            finding_id: fid, title: sp, description: spDesc.value, impact: imp.value, recommendation: rec.value, reason: 'split dari UI'}});
          toast('Temuan dipecah; buka daftar temuan'); location.hash = '#/engagements/' + engId;
        })}, h('div', {class: 'row'}, field('Judul hasil split', spTitle), field('Deskripsi baru', spDesc)),
          h('div', {class: 'actions'}, h('button', {class: 'sec', type: 'submit'}, 'Split temuan ini')))),
        h('p', {class: 'muted'}, canManageRel ? 'Merge memindahkan bukti ke temuan utama; split membuat temuan baru dari temuan ini. Pengelolaan relasi/duplikat oleh PM atau Head Offensive.' : 'Pengelolaan relasi dan duplikat dilakukan oleh PM atau Head Offensive.')));
    }
    const hist = await api(`/findings/${fid}/history`);
    parts.push(h('div', {class: 'card'}, h('h2', {}, 'Riwayat'), hist.length ? h('table', {}, hist.map(r => h('tr', {},
      h('td', {class: 'muted'}, String(r.created_at).replace('T', ' ').slice(0, 16)), h('td', {}, r.username), h('td', {}, r.action), h('td', {}, r.detail)))) : h('p', {class: 'muted'}, '-')));
    parts.push(h('div', {id: 'comment-area'}, h('p', {class: 'muted'}, 'Memuat komentar...')));
  }
  mount(layout('eng', ...parts));
  if (f) renderFindingComments(fid, engId);
}

// ---------- kolaborasi ----------
function commentNode(c, depth, onRefresh, eid, entityType, entityId) {
  const isLead = state.user.role === 'lead', isRev = state.user.role === 'reviewer';
  const owner = c.author_id === state.user.id;
  const indent = depth * 22;
  const row = h('div', {class: 'comment-row' + (c.pinned ? ' pinned' : '') + ' reply-depth-' + Math.min(depth, 5)},
    h('div', {class: 'comment-head'},
      h('span', {class: 'comment-author'}, c.author),
      h('span', {class: 'comment-meta muted'}, String(c.created_at).replace('T', ' ').slice(0, 16) + (c.edited ? ' · disunting' : '') + (c.resolved ? ' · selesai' : ''))),
    h('div', {class: 'comment-body'}, renderMarkdown(c.body)),
    h('div', {class: 'comment-actions'},
      h('button', {class: 'sec', onclick: () => {
        const box = row.querySelector('.reply-box');
        box.classList.toggle('hidden');
      }}, 'Balas'),
      owner && h('button', {class: 'sec', onclick: act(async () => {
        const b = prompt('Sunting komentar', c.body); if (b === null) return;
        await api('/comments/' + c.id, {method: 'PATCH', body: {body: b}}); toast('Komentar disunting'); onRefresh();
      })}, 'Sunting'),
      owner && h('button', {class: 'warn', onclick: act(async () => {
        if (!confirm('Hapus komentar ini?')) return;
        await api('/comments/' + c.id, {method: 'DELETE'}); toast('Komentar dihapus'); onRefresh();
      })}, 'Hapus'),
      (isLead || isRev) && h('button', {class: 'sec', onclick: act(async () => {
        await api('/comments/' + c.id + '/resolve', {method: 'POST'}); toast(c.resolved ? 'Dibuka kembali' : 'Ditandai selesai'); onRefresh();
      })}, c.resolved ? 'Buka' : 'Selesaikan'),
      (isLead || isRev) && h('button', {class: 'sec', onclick: act(async () => {
        await api('/comments/' + c.id + '/pin', {method: 'POST'}); toast(c.pinned ? 'Lepas sematan' : 'Disematkan'); onRefresh();
      })}, c.pinned ? 'Lepas sematan' : 'Sematkan')),
    h('div', {class: 'reply-box hidden'},
      h('textarea', {class: 'reply-textarea', placeholder: 'Balas komentar...', maxlength: '20000'}),
      h('div', {class: 'comment-actions'},
        h('button', {class: 'sec', onclick: act(async () => {
          const ta = row.querySelector('.reply-textarea');
          if (!ta.value.trim()) return;
          await api('/engagements/' + eid + '/comments', {method: 'POST', body: {entity_type: entityType, entity_id: entityId, body: ta.value.trim(), parent_id: c.id}});
          ta.value = ''; onRefresh();
        })}, 'Kirim balas'),
        h('button', {class: 'sec', onclick: () => row.querySelector('.reply-box').classList.add('hidden')}, 'Batal'))));
  return row;
}

async function renderFindingComments(fid, engId, entityType = 'finding', mountId = 'comment-area') {
  const area = document.getElementById(mountId);
  if (!area) return;
  const refresh = () => renderFindingComments(fid, engId, entityType, mountId);
  try {
    const rows = await api(`/engagements/${engId}/comments?entity_type=${encodeURIComponent(entityType)}&entity_id=${fid}`);
    const byId = {}, roots = [];
    for (const c of rows) { byId[c.id] = { ...c, children: [] }; }
    for (const c of rows) {
      if (c.parent_id && byId[c.parent_id]) byId[c.parent_id].children.push(byId[c.id]);
      else roots.push(byId[c.id]);
    }
    roots.sort((a, b) => new Date(a.created_at) - new Date(b.created_at));
    for (const c of roots) c.children.sort((a, b) => new Date(a.created_at) - new Date(b.created_at));
    const input = h('textarea', {class: 'comment-input', placeholder: 'Tulis komentar... (@nama untuk menyebut orang)', maxlength: '20000'});
    const postBtn = h('button', {class: 'prim', onclick: act(async () => {
      if (!input.value.trim()) return;
      await api('/engagements/' + engId + '/comments', {method: 'POST', body: {entity_type: entityType, entity_id: fid, body: input.value.trim()}});
      input.value = ''; refresh();
    })}, 'Kirim');
    area.replaceChildren(h('div', {class: 'comment-card'}, h('h2', {}, 'Diskusi & Komentar'),
      h('div', {class: 'comment-input-row'}, input, postBtn),
      h('div', {class: 'comment-list'}, roots.length ? roots.map(c => commentNode(c, 0, refresh, engId, entityType, fid))
        : h('p', {class: 'muted'}, 'Belum ada komentar.'))));
  } catch (_) { area.replaceChildren(h('p', {class: 'muted'}, 'Gagal memuat komentar.')); }
}

// ---------- templat ----------
let lastValidation = null;
function validationBox(v) {
  if (!v) return null;
  return h('div', {class: 'card', id: 'validation'}, h('h2', {}, 'Hasil validasi templat'),
    h('p', {}, 'Placeholder dikenali: ', v.placeholders.filter(p => !v.unknown.includes(p)).map(p => `{{${p}}}`).join(', ') || '(tidak ada)'),
    v.unknown.length ? h('p', {class: 'err'}, 'Tidak dikenal (dibiarkan apa adanya): ' + v.unknown.map(p => `{{${p}}}`).join(', ')) : h('p', {class: 'muted'}, 'Tidak ada placeholder yang tidak dikenal.'),
    h('p', {class: 'muted'}, v.has_content_marker ? 'Penanda {{content}} ada: isi laporan disisipkan di posisinya.' : 'Tanpa {{content}}: isi laporan ditambahkan di akhir dokumen.'));
}

async function viewTemplates() {
  const staff = isStaff(), writer = state.user.role === 'writer';
  const [reportTpls, ntpls, tpls] = await Promise.all([writer ? api('/report-templates') : Promise.resolve([]),
    staff ? api('/note-templates') : Promise.resolve({templates: []}), staff ? api('/finding-templates') : Promise.resolve([])]);
  const reload = () => viewTemplates().catch(x => toast(x.message, true));
  const KIND = {pretest: 'Pretest (laporan awal)', retest: 'Retest (verifikasi)'};

  // --- templat laporan berversi ---
  const kindCard = kind => {
    const list = reportTpls.filter(t => t.kind === kind);
    return h('div', {class: 'card', id: 'tpl-' + kind}, h('h2', {}, 'Templat laporan — ' + KIND[kind]),
      list.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Versi', 'Status', 'Berkas', 'Catatan', 'Pengunggah', ''].map(t => h('th', {}, t)))),
        h('tbody', {}, list.map(t => h('tr', {}, h('td', {}, 'v' + t.version), h('td', {}, h('span', {class: 'badge ' + (t.status === 'archived' ? 'none' : t.status)}, TSTAT[t.status])),
          h('td', {}, t.filename), h('td', {class: 'muted'}, t.notes || '-'), h('td', {class: 'muted'}, t.created_by || '-'),
          h('td', {}, h('div', {class: 'actions'},
            h('button', {class: 'sec', onclick: act(() => download(`/report-templates/${t.id}/download`, `${kind}-v${t.version}.docx`))}, 'Unduh'),
            h('button', {class: 'sec', onclick: act(async () => { lastValidation = await api(`/report-templates/${t.id}/validate`); reload(); })}, 'Validasi'),
            t.status !== 'active' && h('button', {onclick: act(async () => { await api(`/report-templates/${t.id}/activate`, {method: 'POST'}); toast(`${kind} v${t.version} diaktifkan`); reload(); })},
              t.status === 'archived' ? 'Rollback ke versi ini' : 'Aktifkan'),
            t.status === 'draft' && h('button', {class: 'warn', onclick: act(async () => { await api('/report-templates/' + t.id, {method: 'DELETE'}); reload(); })}, 'Hapus'))))))) : h('p', {class: 'muted'}, 'Belum ada templat kustom; laporan memakai templat bawaan.'));
  };
  const upKind = h('select', {id: 'up-kind'}, opts(KIND, 'pretest')), upNotes = h('input', {id: 'up-notes', maxlength: '500', placeholder: 'Catatan versi (mis. perubahan logo)'});
  const upFile = h('input', {type: 'file', id: 'up-file', accept: '.docx'});
  const uploadCard = h('div', {class: 'card'}, h('h2', {}, 'Unggah versi baru templat laporan'),
    h('div', {class: 'row'}, field('Jenis', upKind), field('Catatan versi', upNotes), field('Berkas .docx', upFile)),
    h('div', {class: 'actions'}, h('button', {id: 'up-btn', onclick: act(async () => {
      if (!upFile.files[0]) throw new Error('Pilih berkas .docx');
      const fd = new FormData(); fd.append('kind', upKind.value); fd.append('notes', upNotes.value); fd.append('file', upFile.files[0]);
      const r = await api('/report-templates', {method: 'POST', form: fd});
      lastValidation = r.validation; toast(`Versi ${r.version} dibuat sebagai draf. Periksa validasi, lalu aktifkan.`); reload();
    })}, 'Unggah sebagai draf')),
    h('p', {class: 'muted'}, 'Placeholder: {{client}}, {{engagement}}, {{period}}, {{date}}, {{report_type}}, {{template_version}}, {{status}} (juga di header/footer/tabel). '
      + 'Letakkan {{content}} sendirian pada satu paragraf untuk menentukan posisi isi laporan. Versi lama tetap tersimpan dan dapat di-rollback.'));
  const parts = [h('h1', {}, 'Templat')];
  if (writer) parts.push(kindCard('pretest'), kindCard('retest'), uploadCard, validationBox(lastValidation));
  lastValidation = null;

  if (staff) {
    // --- templat catatan (.md) ---
    const nFile = h('input', {type: 'file', id: 'nt-file', accept: '.md,.markdown'}), nName = h('input', {id: 'nt-name', maxlength: '120', placeholder: 'Nama (default: nama berkas)'});
    const nDef = h('input', {type: 'checkbox', id: 'nt-default'});
    const editor = h('div', {id: 'nt-editor'});
    const openEditor = async t => {
      const full = await api('/note-templates/' + t.id);
      const name = h('input', {value: full.name, maxlength: '120'}), ta = h('textarea', {class: 'mono', value: full.content, maxlength: '200000'});
      editor.replaceChildren(h('div', {class: 'card'}, h('h2', {}, 'Edit templat catatan'), field('Nama', name), field('Isi (Markdown)', ta),
        h('div', {class: 'actions'}, h('button', {onclick: act(async () => { await api('/note-templates/' + t.id, {method: 'PUT', body: {name: name.value, content: ta.value}}); toast('Templat disimpan'); reload(); })}, 'Simpan'),
          h('button', {class: 'sec', onclick: () => editor.replaceChildren()}, 'Tutup'))));
    };
    parts.push(h('div', {class: 'card', id: 'note-templates'}, h('h2', {}, 'Templat catatan pentester (.md)'),
      h('p', {class: 'muted'}, 'Templat default disalin ke catatan tim saat engagement dibuat dan ke catatan pribadi saat penguji ditugaskan.'),
      ntpls.templates.length ? h('table', {}, h('tbody', {}, ntpls.templates.map(t => h('tr', {}, h('td', {}, t.name, ' ', t.is_default && h('span', {class: 'badge ok'}, 'Default')),
        h('td', {class: 'muted'}, Math.ceil(t.size / 1024) + ' KB'), h('td', {}, h('div', {class: 'actions'},
          h('button', {class: 'sec', onclick: act(() => openEditor(t))}, 'Edit'),
          !t.is_default && h('button', {class: 'sec', onclick: act(async () => { await api(`/note-templates/${t.id}/default`, {method: 'POST'}); reload(); })}, 'Jadikan default'),
          h('button', {class: 'warn', onclick: act(async () => { await api('/note-templates/' + t.id, {method: 'DELETE'}); reload(); })}, 'Hapus'))))))) : h('p', {class: 'muted'}, 'Belum ada templat kustom; memakai templat bawaan.'),
      h('div', {class: 'row'}, field('Berkas .md', nFile), field('Nama', nName), h('div', {}, h('label', {}, nDef, ' Jadikan default'))),
      h('div', {class: 'actions'}, h('button', {id: 'nt-up', onclick: act(async () => {
        if (!nFile.files[0]) throw new Error('Pilih berkas .md');
        const fd = new FormData(); fd.append('file', nFile.files[0]); fd.append('name', nName.value); fd.append('make_default', nDef.checked ? 'true' : 'false');
        await api('/note-templates/upload', {method: 'POST', form: fd}); toast('Templat catatan diunggah'); reload();
      })}, 'Unggah templat'), h('button', {class: 'sec', onclick: act(async () => {
        const b = await api('/note-templates/builtin'); const a = h('a', {href: URL.createObjectURL(new Blob([b.content], {type: 'text/markdown'})), download: 'templat-catatan-bawaan.md'});
        document.body.append(a); a.click(); a.remove();
      })}, 'Unduh templat bawaan sebagai contoh'))), editor);

    // --- templat temuan ---
    const t = h('input', {maxlength: '200'}), d = h('textarea', {}), i = h('textarea', {}), r = h('textarea', {});
    const std = h('select', {id: 'ft-standard'}, opts({owasp: 'OWASP Top 10', asvs: 'OWASP ASVS', cwe: 'CWE', mitre: 'MITRE ATT&CK', nist: 'NIST CSF', '': '— tanpa pemetaan —'}, 'owasp'));
    const stdRef = h('input', {id: 'ft-standard-ref', maxlength: '120', placeholder: 'mis. A03:2021 / CWE-89 / T1190'});
    const stdCat = h('input', {id: 'ft-category', maxlength: '64', placeholder: 'mis. injection, authn, cloud'});
    const cv = cvssEditor(null);
    const tplRows = tpls.map(x => h('tr', {}, h('td', {}, x.title), h('td', {}, 'v' + x.version),
      h('td', {class: 'muted'}, x.standard ? `${x.standard}: ${x.standard_ref || '-'} (${x.category || '-'})` : '-'),
      h('td', {class: 'muted'}, x.cvss_vector),
      h('td', {}, h('div', {class: 'actions'},
        h('button', {class: 'sec', onclick: act(async () => {
          await api(`/finding-templates/${x.id}/new-version`, {method: 'POST'}); toast('Versi baru dibuat'); reload();
        })}, 'Versi baru'),
        h('button', {class: 'sec', onclick: act(async () => {
          const rows = await api(`/finding-templates/${x.id}/versions`);
          alert(rows.map(v => `v${v.version}${v.is_latest ? ' (terbaru)' : ''}`).join('\n'));
        })}, 'Riwayat'),
        h('button', {class: 'warn', onclick: act(async () => { await api('/finding-templates/' + x.id, {method: 'DELETE'}); reload(); })}, 'Hapus')))));
    parts.push(h('div', {class: 'card'}, h('h2', {}, 'Pustaka templat temuan (berversi)'),
      h('p', {class: 'muted'}, 'Hanya versi terbaru yang dipakai; riwayat versi tersimpan dan dapat dibuat ulang.'),
      tpls.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Judul', 'Versi', 'Pemetaan standar', 'CVSS', ''].map(x => h('th', {}, x)))), h('tbody', {}, tplRows)) : h('p', {class: 'muted'}, 'Belum ada templat.')),
    h('div', {class: 'card'}, h('h2', {}, 'Templat temuan baru'), field('Judul', t), field('Deskripsi', d), field('Dampak', i), field('Rekomendasi', r),
      h('div', {class: 'row'}, field('Pemetaan standar', std), field('Referensi', stdRef), field('Kategori', stdCat)),
      cv.root,
      h('div', {class: 'actions'}, h('button', {onclick: act(async () => {
        await api('/finding-templates', {method: 'POST', body: {title: t.value, description: d.value, impact: i.value, recommendation: r.value, cvss_vector: cv.vector(), standard: std.value, standard_ref: stdRef.value, category: stdCat.value}});
        toast('Templat ditambahkan'); reload();
      })}, 'Tambah'))));
  }
  mount(layout('tpl', ...parts));
}

// ---------- kartu engagement (laporan, perbandingan, catatan) ----------
const REVIEW = {draft: 'Draf', in_review: 'Menunggu review', approved: 'Disetujui', changes_requested: 'Perlu perubahan'};
const RESULT = {passed: 'Lulus', failed: 'Gagal', partial: 'Sebagian'};
const TSTAT = {draft: 'Draf', active: 'Aktif', archived: 'Arsip'};
const canSeeNotes = () => ['lead', 'tester', 'reviewer'].includes(state.user.role);
const canCreateNote = () => ['lead', 'tester'].includes(state.user.role);
const canManageReportTemplates = () => state.user.role === 'writer';

function reportCard(id, activeTpl) {
  const kind = h('select', {id: 'rep-kind'}, h('option', {value: 'pretest'}, 'Pretest (laporan awal)'), h('option', {value: 'retest'}, 'Retest (verifikasi)'));
  const draft = h('input', {type: 'checkbox', id: 'rep-draft'});
  const info = h('p', {class: 'muted', id: 'rep-info'});
  const approvals = h('p', {class: 'muted'});
  const actions = h('div', {class: 'actions'});
  const refresh = async () => {
    const t = activeTpl[kind.value];
    info.textContent = t ? `Templat aktif: ${kind.value} v${t.version}` : 'Templat aktif: bawaan (belum ada templat kustom)';
    const a = await api(`/engagements/${id}/reports/${kind.value}/approvals`);
    approvals.textContent = `Persetujuan Project Manager: ${a.project_manager.approved ? 'Disetujui' : 'Menunggu'} · Engineer-Head Offensive Security: ${a.engineer_head_offensive_security.approved ? 'Disetujui' : 'Menunggu'}`;
  };
  kind.addEventListener('change', () => refresh().catch(x => toast(x.message, true)));
  const dl = fmt => act(() => download(`/engagements/${id}/report?format=${fmt}&kind=${kind.value}&include_unapproved=${draft.checked}`,
    `laporan-${kind.value}${draft.checked ? '-draf' : ''}.${fmt}`));
  if (['lead', 'reviewer'].includes(state.user.role)) {
    actions.append(h('button', {class: 'sec', onclick: act(async () => {
      await api(`/engagements/${id}/reports/${kind.value}/approve`, {method: 'POST'});
      await refresh(); toast('Persetujuan laporan dicatat');
    })}, 'Setujui laporan'));
  }
  actions.append(h('button', {onclick: dl('docx')}, 'Unduh DOCX'), h('button', {class: 'sec', onclick: dl('pdf')}, 'Unduh PDF'));
  if (['lead', 'reviewer'].includes(state.user.role)) {
    actions.append(h('button', {class: 'sec', onclick: () => { location.hash = `#/engagements/${id}/report-links`; }}, 'Tautan klien'));
  }
  refresh().catch(x => { approvals.textContent = x.message; });
  return h('div', {class: 'card'}, h('h2', {}, 'Laporan'),
    h('div', {class: 'row'}, field('Jenis laporan', kind), h('div', {}, h('label', {}, draft, ' Sertakan temuan belum disetujui (ditandai DRAF)'))),
    info, approvals, actions,
    h('p', {class: 'muted'}, 'Laporan final hanya dapat diunduh setelah disetujui Project Manager dan Engineer-Head Offensive Security. Persetujuan mengikuti versi data dan template saat disetujui.'));
}

function comparisonCard(cmp) {
  const total = Object.values(cmp.counts).reduce((a, b) => a + b, 0);
  const rows = Object.entries(cmp.buckets).flatMap(([k, items]) => items.map(f =>
    h('tr', {class: 'link', onclick: () => { location.hash = '#/findings/' + f.id; }}, h('td', {}, cmp.labels[k]), h('td', {}, f.code),
      h('td', {}, f.title), h('td', {}, sevBadge(f.severity)), h('td', {}, f.rounds))));
  return h('div', {class: 'card', id: 'comparison'}, h('h2', {}, 'Perbandingan pretest vs retest'),
    h('div', {class: 'stats'}, Object.entries(cmp.counts).map(([k, n]) => h('div', {class: 'stat'}, h('b', {}, n), h('span', {class: 'muted'}, cmp.labels[k])))),
    total ? h('table', {}, h('thead', {}, h('tr', {}, ['Kategori', 'ID', 'Judul', 'Keparahan', 'Ronde'].map(t => h('th', {}, t)))), h('tbody', {}, rows))
      : h('p', {class: 'muted'}, 'Belum ada temuan.'));
}

function deltaCard(delta) {
  if (!delta) return null;
  const trendRows = (delta.trend || []).map(t => h('tr', {},
    h('td', {}, 'Ronde ' + t.round_no),
    h('td', {}, h('span', {class: 'badge ok'}, t.passed), ' ', h('span', {class: 'badge high'}, t.failed), ' ',
      h('span', {class: 'badge medium'}, t.partial), ' ', h('span', {class: 'badge critical'}, t.regression)),
    h('td', {class: 'muted'}, t.total)));
  const sla = delta.sla || {};
  return h('div', {class: 'card', id: 'retest-delta'}, h('h2', {}, 'Delta Report: tren ronde & SLA penutupan'),
    h('div', {class: 'stats'},
      h('div', {class: 'stat'}, h('b', {}, sla.closed_count ?? 0), h('span', {class: 'muted'}, 'Tertutup (lulus retest)')),
      h('div', {class: 'stat'}, h('b', {}, sla.avg_days_to_close ?? '-'), h('span', {class: 'muted'}, 'Rata-rata hari tutup')),
      h('div', {class: 'stat'}, h('b', {}, sla.median_days_to_close ?? '-'), h('span', {class: 'muted'}, 'Median hari tutup')),
      h('div', {class: 'stat'}, h('b', {}, sla.open_count ?? 0), h('span', {class: 'muted'}, 'Masih terbuka')),
      h('div', {class: 'stat'}, h('b', {}, sla.overdue_count ?? 0), h('span', {class: 'muted'}, 'Lewat tenggat'))),
    (delta.trend || []).length ? h('table', {}, h('thead', {}, h('tr', {}, ['Ronde', 'Verdict (passed/failed/partial/regression)', 'Total'].map(x => h('th', {}, x)))),
      h('tbody', {}, trendRows)) : h('p', {class: 'muted'}, 'Belum ada ronde retest tercatat.'),
    (sla.overdue || []).length ? h('div', {}, h('h3', {}, 'Lewat tenggat'),
      h('table', {}, h('tbody', {}, sla.overdue.map(o => h('tr', {class: 'link', onclick: () => { location.hash = '#/findings/' + o.finding_id; }},
        h('td', {}, o.code), h('td', {}, o.title), h('td', {class: 'muted'}, 'tenggat ' + o.due_date)))))) : null);
}

function notesCard(id, notes, noteTpls) {
  if (!canSeeNotes()) return null;
  const title = h('input', {maxlength: '200', placeholder: 'Judul catatan pribadi'});
  const tpl = h('select', {}, h('option', {value: ''}, '— templat default —'), noteTpls.templates.map(t => h('option', {value: t.id}, t.name)));
  return h('div', {class: 'card', id: 'notes'}, h('h2', {}, 'Catatan pentester (Markdown)'),
    notes.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Judul', 'Jenis', 'Versi', 'Diubah'].map(t => h('th', {}, t)))),
      h('tbody', {}, notes.map(n => h('tr', {class: 'link', onclick: () => { location.hash = '#/notes/' + n.id; }}, h('td', {}, n.title),
        h('td', {}, n.scope === 'team' ? 'Tim' : 'Pribadi' + (n.owner ? ` (${n.owner})` : '')), h('td', {}, 'v' + n.version),
        h('td', {class: 'muted'}, String(n.updated_at).replace('T', ' ').slice(0, 16)))))) : h('p', {class: 'muted'}, 'Belum ada catatan.'),
    canCreateNote() && h('div', {class: 'row'}, field('Catatan pribadi baru', title), field('Templat', tpl),
      h('div', {}, h('label', {}, '\u00a0'), h('button', {onclick: act(async () => {
        const r = await api(`/engagements/${id}/notes`, {method: 'POST', body: {title: title.value || 'Catatan baru', template_id: tpl.value ? +tpl.value : null}});
        location.hash = '#/notes/' + r.id;
      })}, '+ Catatan pribadi'))));
}

// ---------- Markdown aman (DOM dibangun node demi node; tanpa innerHTML, HTML mentah ditampilkan sebagai teks) ----------
function mdInline(text) {
  const frag = document.createDocumentFragment();
  const re = /(`[^`]+`)|(\*\*[^*]+\*\*)|(\*[^*\s][^*]*\*)|(\[([^\]]+)\]\((https?:\/\/[^\s)]+)\))/g;
  let last = 0, m;
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) frag.append(text.slice(last, m.index));
    if (m[1]) frag.append(h('code', {}, m[1].slice(1, -1)));
    else if (m[2]) frag.append(h('strong', {}, m[2].slice(2, -2)));
    else if (m[3]) frag.append(h('em', {}, m[3].slice(1, -1)));
    else frag.append(h('a', {href: m[6], target: '_blank', rel: 'noopener noreferrer'}, m[5]));
    last = m.index + m[0].length;
  }
  if (last < text.length) frag.append(text.slice(last));
  return frag;
}
function renderMarkdown(src) {
  const root = h('div', {class: 'md'});
  const lines = String(src).replace(/\r\n/g, '\n').split('\n');
  const listRe = /^\s*(?:[-*]|\d+\.)\s+/, rowRe = /^\s*\|.*\|\s*$/, sepRe = /^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*$/;
  const starts = l => /^(#{1,6}\s|```|>|\s*(?:[-*]|\d+\.)\s+)/.test(l) || rowRe.test(l) || /^(-{3,}|\*{3,})\s*$/.test(l);
  const cells = l => l.trim().replace(/^\||\|$/g, '').split('|').map(c => c.trim());
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    let m;
    if (/^\s*$/.test(line)) { i++; continue; }
    if (/^```/.test(line)) {
      const buf = []; i++;
      while (i < lines.length && !/^```/.test(lines[i])) buf.push(lines[i++]);
      i++; root.append(h('pre', {class: 'code'}, h('code', {}, buf.join('\n')))); continue;
    }
    if ((m = /^(#{1,6})\s+(.*)$/.exec(line))) { root.append(h('h' + m[1].length, {class: 'mdh'}, mdInline(m[2]))); i++; continue; }
    if (/^(-{3,}|\*{3,})\s*$/.test(line)) { root.append(h('hr')); i++; continue; }
    if (/^>/.test(line)) {
      const buf = [];
      while (i < lines.length && /^>/.test(lines[i])) buf.push(lines[i++].replace(/^>\s?/, ''));
      root.append(h('blockquote', {}, mdInline(buf.join(' ')))); continue;
    }
    if (rowRe.test(line) && i + 1 < lines.length && sepRe.test(lines[i + 1])) {
      const head = cells(line); i += 2; const rows = [];
      while (i < lines.length && rowRe.test(lines[i])) rows.push(cells(lines[i++]));
      root.append(h('table', {}, h('thead', {}, h('tr', {}, head.map(c => h('th', {}, mdInline(c))))),
        h('tbody', {}, rows.map(r => h('tr', {}, r.map(c => h('td', {}, mdInline(c))))))));
      continue;
    }
    if (listRe.test(line)) {
      const ordered = /^\s*\d+\./.test(line), items = [];
      while (i < lines.length && listRe.test(lines[i])) {
        let text = lines[i++].replace(listRe, ''), box = null;
        const c = /^\[( |x|X)\]\s+(.*)$/.exec(text);
        if (c) { box = h('input', {type: 'checkbox', disabled: true, checked: c[1] !== ' '}); text = c[2]; }
        items.push(h('li', {}, box, box ? ' ' : null, mdInline(text)));
      }
      root.append(h(ordered ? 'ol' : 'ul', {}, items)); continue;
    }
    const buf = [];
    while (i < lines.length && !/^\s*$/.test(lines[i]) && (buf.length === 0 || !starts(lines[i]))) buf.push(lines[i++]);
    root.append(h('p', {}, mdInline(buf.join(' '))));
  }
  return root;
}

// ---------- catatan ----------
async function viewNote(id) {
  const [n, versions] = await Promise.all([api('/notes/' + id), api(`/notes/${id}/versions`)]);
  const title = h('input', {id: 'note-title', value: n.title, maxlength: '200', readonly: !n.writable});
  const ta = h('textarea', {id: 'note-content', class: 'mono', value: n.content, readonly: !n.writable, maxlength: '200000', spellcheck: 'false'});
  const preview = h('div', {id: 'note-preview'});
  const refresh = () => preview.replaceChildren(renderMarkdown(ta.value));
  ta.addEventListener('input', refresh); refresh();
  const canDelete = n.scope === 'personal' && (n.owner_id === state.user.id || isStaff());
  mount(layout('eng',
    h('div', {class: 'between'}, h('h1', {}, n.title), h('button', {class: 'sec', onclick: () => { location.hash = '#/engagements/' + n.engagement_id; }}, '← Kembali')),
    h('p', {class: 'muted'}, `${n.scope === 'team' ? 'Catatan tim' : 'Catatan pribadi' + (n.owner ? ' — ' + n.owner : '')} • versi ${n.version}` + (n.writable ? '' : ' • hanya baca')),
    h('div', {class: 'row'},
      h('div', {class: 'card'}, field('Judul', title), field('Isi (Markdown)', ta),
        h('div', {class: 'actions'}, n.writable && h('button', {id: 'note-save', onclick: act(async () => {
          const r = await api('/notes/' + id, {method: 'PUT', body: {content: ta.value, title: title.value, base_version: n.version}});
          toast(`Catatan disimpan (v${r.version})`); viewNote(id).catch(x => toast(x.message, true));
        })}, 'Simpan'), h('button', {class: 'sec', onclick: act(() => download(`/notes/${id}/export`, 'catatan.md'))}, 'Ekspor .md'),
        canDelete && h('button', {class: 'warn', onclick: act(async () => {
          if (!confirm('Hapus catatan pribadi ini?')) return;
          await api('/notes/' + id, {method: 'DELETE'}); location.hash = '#/engagements/' + n.engagement_id;
        })}, 'Hapus'))),
      h('div', {class: 'card'}, h('h2', {}, 'Pratinjau'), preview)),
    h('div', {class: 'card'}, h('h2', {}, 'Riwayat versi'), h('table', {}, h('tbody', {}, versions.map(v => h('tr', {},
      h('td', {}, 'v' + v.version), h('td', {}, v.edited_by || '-'), h('td', {class: 'muted'}, String(v.created_at).replace('T', ' ').slice(0, 16)),
      h('td', {class: 'muted'}, Math.ceil(v.size / 1024 * 10) / 10 + ' KB'),
      h('td', {}, n.writable && v.version !== n.version && h('button', {class: 'sec', onclick: act(async () => {
        const old = await api(`/notes/${id}/versions/${v.version}`); ta.value = old.content; refresh();
        toast(`Versi ${v.version} dimuat di editor. Simpan untuk menjadikannya versi terbaru.`);
      })}, 'Muat ke editor')))))))));
}

// ---------- log audit ----------
async function viewAudit() {
  const rows = await api('/audit?limit=300');
  const auditCard = h('div', {class: 'card'}, h('table', {},
    h('thead', {}, h('tr', {}, ['Waktu (UTC)', 'Pengguna', 'Aksi', 'Objek', 'Detail'].map(x => h('th', {}, x)))),
    h('tbody', {}, rows.map(r => h('tr', {},
      h('td', {class: 'muted'}, String(r.created_at).replace('T', ' ').slice(0, 19)),
      h('td', {}, r.username), h('td', {}, r.action),
      h('td', {}, r.entity ? `${r.entity}#${r.entity_id ?? ''}` : ''), h('td', {}, r.detail))))));
  mount(layout('audit', h('h1', {}, 'Log Audit'), auditCard, h('div', {id: 'integration-area'})));
  renderIntegrationCards();
}

// ---------- integrasi: webhook outbound & token API (Tahap 10) ----------
async function renderIntegrationCards() {
  const host = document.getElementById('integration-area');
  if (!host) return;
  const reload = () => renderIntegrationCards().catch(x => toast(x.message, true));
  const [webhooks, apiTokens] = await Promise.all([
    api('/automation/webhooks').catch(() => []),
    api('/auth/api-tokens').catch(() => []),
  ]);
  const whRows = webhooks.map(w => h('tr', {},
    h('td', {class: 'mono'}, w.url.length > 40 ? w.url.slice(0, 40) + '…' : w.url),
    h('td', {class: 'muted'}, (w.events || []).join(', ') || 'semua event'),
    h('td', {}, h('span', {class: 'badge ' + (w.active ? 'ok' : 'none')}, w.active ? 'Aktif' : 'Nonaktif')),
    h('td', {}, h('div', {class: 'actions'},
      h('button', {class: 'sec', onclick: act(async () => {
        const ds = await api(`/automation/webhooks/${w.id}/deliveries`);
        alert(ds.map(d => `${d.event} ${d.status} percobaan:${d.attempts} http:${d.response_code ?? '-'} ${d.last_error}`).join('\n') || 'Belum ada pengiriman');
      })}, 'Log'),
      h('button', {class: 'sec', onclick: act(async () => {
        await api('/automation/emit', {method: 'POST', body: {event: 'finding.created', payload: {}}});
        toast('Event uji dikirim');
      })}, 'Kirim uji'),
      h('button', {class: 'warn', onclick: act(async () => {
        await api('/automation/webhooks/' + w.id, {method: 'PATCH', body: {active: !w.active}}); toast('Status diubah'); reload();
      })}, w.active ? 'Nonaktifkan' : 'Aktifkan'),
      h('button', {class: 'warn', onclick: act(async () => {
        if (!confirm('Hapus webhook ini?')) return;
        await api('/automation/webhooks/' + w.id, {method: 'DELETE'}); toast('Webhook dihapus'); reload();
      })}, 'Hapus')))));
  const whUrl = h('input', {placeholder: 'https://…', maxlength: '2000'});
  const whSecret = h('input', {type: 'password', placeholder: 'Shared secret HMAC (opsional)'});
  const whEvents = h('input', {placeholder: 'finding.created,report.published (kosong = semua)'});
  const tokRows = apiTokens.map(t => h('tr', {},
    h('td', {}, t.name), h('td', {class: 'muted'}, t.scopes || '-'),
    h('td', {class: 'muted'}, t.last_used_at ? String(t.last_used_at).slice(0, 16) : 'belum dipakai'),
    h('td', {}, h('span', {class: 'badge ' + (t.revoked_at ? 'none' : 'ok')}, t.revoked_at ? 'Dicabut' : 'Aktif')),
    h('td', {}, !t.revoked_at && h('button', {class: 'warn', onclick: act(async () => {
      await api('/auth/api-tokens/' + t.id, {method: 'DELETE'}); toast('Token dicabut'); reload();
    })}, 'Cabut'))));
  const tokName = h('input', {maxlength: '120', placeholder: 'mis. CI pipeline'});
  const tokUser = h('input', {placeholder: 'username pemilik (service account)'});
  host.replaceChildren(
    h('div', {class: 'card', id: 'webhooks'}, h('h2', {}, 'Webhook Outbound'),
      h('p', {class: 'muted'}, 'Event dikirim dengan header HMAC-SHA256 (X-SCOPELINE-Signature), percobaan ulang otomatis, dan log pengiriman.'),
      whRows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['URL', 'Event', 'Status', ''].map(x => h('th', {}, x)))), h('tbody', {}, whRows))
        : h('p', {class: 'muted'}, 'Belum ada webhook terdaftar.'),
      h('form', {onsubmit: act(async ev => {
        ev.preventDefault();
        await api('/automation/webhooks', {method: 'POST', body: {
          url: whUrl.value, secret: whSecret.value,
          events: whEvents.value.split(',').map(x => x.trim()).filter(Boolean)}});
        toast('Webhook terdaftar'); reload();
      })}, h('div', {class: 'row'}, field('URL', whUrl), field('Secret', whSecret), field('Event (dipisah koma)', whEvents)),
        h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Daftarkan webhook')))),
    h('div', {class: 'card', id: 'api-tokens'}, h('h2', {}, 'Token API (Service Account)'),
      h('p', {class: 'muted'}, 'Token sk_… dipakai otomasi eksternal dengan identitas pengguna terkait. Plaintext hanya tampil sekali saat dibuat.'),
      tokRows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Nama', 'Scope', 'Terakhir dipakai', 'Status', ''].map(x => h('th', {}, x)))), h('tbody', {}, tokRows))
        : h('p', {class: 'muted'}, 'Belum ada token API.'),
      h('form', {onsubmit: act(async ev => {
        ev.preventDefault();
        const r = await api('/auth/api-tokens', {method: 'POST', body: {name: tokName.value, username: tokUser.value, scopes: 'read'}});
        prompt('Token API (simpan sekarang, hanya ditampilkan sekali):', r.token);
        reload();
      })}, h('div', {class: 'row'}, field('Nama token', tokName), field('Username pemilik', tokUser)),
        h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Buat token API')))));
}

// ---------- pengguna ----------
async function viewUsers() {
  const users = await api('/users');
  const un = h('input', {maxlength: '64'}), fn = h('input', {maxlength: '120'}), pw = h('input', {type: 'password', autocomplete: 'new-password'});
  const role = h('select', {}, opts(ROLE, 'tester'));
  const upd = (u, body, msg) => act(async () => { await api('/users/' + u.id, {method: 'PATCH', body}); toast(msg); viewUsers(); });
  mount(layout('users', h('h1', {}, 'Manajemen Pengguna'),
    h('div', {class: 'card'}, h('table', {}, h('thead', {}, h('tr', {}, ['Pengguna', 'Nama', 'Peran', 'MFA', 'Status', ''].map(x => h('th', {}, x)))),
      h('tbody', {}, users.map(u => {
        const rs = h('select', {}, opts(ROLE, u.role));
        rs.onchange = act(async () => { await api('/users/' + u.id, {method: 'PATCH', body: {role: rs.value}}); toast('Peran diubah'); viewUsers(); });
        return h('tr', {}, h('td', {}, u.username), h('td', {}, u.full_name), h('td', {}, u.id === state.user.id ? ROLE[u.role] : rs),
          h('td', {}, u.totp_enabled ? 'Aktif' : '-'), h('td', {}, h('span', {class: 'badge ' + (u.is_active ? 'ok' : 'none')}, u.is_active ? 'Aktif' : 'Nonaktif')),
          h('td', {}, u.id !== state.user.id && [h('button', {class: 'sec', onclick: upd(u, {is_active: !u.is_active}, 'Status diubah')}, u.is_active ? 'Nonaktifkan' : 'Aktifkan'), ' ',
            h('button', {class: 'sec', onclick: act(async () => { const p = prompt('Kata sandi baru (min. 10 karakter):'); if (!p) return; await api('/users/' + u.id, {method: 'PATCH', body: {password: p}}); toast('Kata sandi direset'); })}, 'Reset sandi')]));
      })))),
    h('div', {class: 'card'}, h('h2', {}, 'Pengguna baru'), h('div', {class: 'row'}, field('Nama pengguna', un), field('Nama lengkap', fn), field('Kata sandi (min. 10)', pw), field('Peran', role)),
      h('div', {class: 'actions'}, h('button', {onclick: act(async () => {
        await api('/users', {method: 'POST', body: {username: un.value, full_name: fn.value, password: pw.value, role: role.value}}); toast('Pengguna dibuat'); viewUsers();
      })}, 'Buat')))));
}

// ---------- akun ----------
async function viewAccount() {
  const cur = h('input', {type: 'password', autocomplete: 'current-password'}), nw = h('input', {type: 'password', autocomplete: 'new-password'});
  const mfaBox = h('div', {});
  const renderMfa = () => {
    mfaBox.replaceChildren();
    if (state.user.totp_enabled) {
      const p = h('input', {type: 'password', placeholder: 'Kata sandi'});
      mfaBox.append(h('p', {}, 'MFA aktif.'), p, h('div', {class: 'actions'}, h('button', {class: 'warn', onclick: act(async () => {
        await api('/auth/mfa/disable', {method: 'POST', body: {password: p.value}}); state.user = await api('/auth/me'); renderMfa(); toast('MFA dinonaktifkan');
      })}, 'Nonaktifkan MFA')));
    } else {
      mfaBox.append(h('button', {onclick: act(async () => {
        const r = await api('/auth/mfa/setup', {method: 'POST'}); const code = h('input', {placeholder: 'Kode 6 digit', inputmode: 'numeric', maxlength: '8'});
        mfaBox.replaceChildren(h('p', {}, 'Tambahkan ke aplikasi autentikator (TOTP) dengan kunci berikut, lalu masukkan kodenya:'), h('pre', {}, r.secret), h('p', {class: 'muted'}, r.uri), code,
          h('div', {class: 'actions'}, h('button', {onclick: act(async () => { await api('/auth/mfa/enable', {method: 'POST', body: {code: code.value}}); state.user = await api('/auth/me'); renderMfa(); toast('MFA aktif'); })}, 'Aktifkan')));
      })}, 'Siapkan MFA (TOTP)'));
    }
  };
  renderMfa();
  mount(layout('acc', h('h1', {}, 'Akun'), h('div', {class: 'card'}, h('h2', {}, 'Ganti kata sandi'), field('Kata sandi saat ini', cur), field('Kata sandi baru (min. 10)', nw),
    h('div', {class: 'actions'}, h('button', {onclick: act(async () => { await api('/auth/change-password', {method: 'POST', body: {current_password: cur.value, new_password: nw.value}}); toast('Kata sandi diubah'); logout(); })}, 'Simpan'))),
  h('div', {class: 'card'}, h('h2', {}, 'Autentikasi multi-faktor'), mfaBox)));
}


// ---------- tiket ----------

async function fetchNotifications() {
  const panel = document.getElementById('notif-panel');
  if (!panel) return;
  const rows = await api('/notifications?limit=100');
  if (!rows.length) {
    panel.replaceChildren(h('p', {class: 'muted'}, 'Belum ada notifikasi.'));
    return;
  }
  const open = async n => {
    try {
      if (!n.read) await api(`/notifications/${n.id}/read`, {method: 'POST'});
      if (n.link) location.hash = n.link.startsWith('#') ? n.link : '#/' + n.link;
      else await viewNotifications();
    } catch (e) { toast(e.message, true); }
  };
  panel.replaceChildren(...rows.map(n => h('div', {
    class: 'notification-item' + (n.read ? ' read' : ''),
    role: 'button',
    tabindex: '0',
    onclick: () => open(n),
    onkeydown: e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(n); } },
  }, h('div', {class: 'notification-meta'}, h('span', {}, n.kind), h('span', {}, String(n.created_at).replace('T', ' ').slice(0, 16))),
    h('div', {class: 'notification-body'}, n.title),
    n.body && h('div', {class: 'notification-detail'}, n.body))));
}

async function viewNotifications() {
  mount(layout('ntf', h('h1', {}, 'Notifikasi'),
    h('div', {class: 'card'}, h('h2', {}, 'Notifikasi Masuk'),
      h('div', {class: 'actions'}, h('button', {class: 'sec', onclick: act(async () => {
        await api('/notifications/read-all', {method: 'POST'});
        await fetchNotifications();
        await refreshNotificationBadge();
        toast('Semua notifikasi ditandai dibaca');
      })}, 'Tandai semua dibaca')),
      h('div', {id: 'notif-panel', class: 'notification-list'}, h('p', {class: 'muted'}, 'Memuat...')))));
  await fetchNotifications();
  await refreshNotificationBadge();
}

// ---------- tiket ----------
async function viewAssignments() {
  const reload = () => viewAssignments().catch(x => toast(x.message, true));
  const rows = await api('/assignments?mine_only=true');
  mount(layout('asn', h('h1', {}, 'Penugasan Saya'),
    h('div', {class: 'card'}, h('h2', {}, 'Tugas yang Ditugaskan'),
      rows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Objek', 'ID', 'Status', 'Kapasitas', 'Tenggat', 'Aksi'].map(x => h('th', {}, x)))),
        h('tbody', {}, rows.map(a => h('tr', {class: 'assignment-row', onclick: () => { location.hash = '#/engagements/' + a.engagement_id; }},
          h('td', {}, a.assignable_type + '#' + a.assignable_id), h('td', {}, h('span', {class: 'badge ' + a.status}, a.status)), h('td', {}, a.capacity_pct + '%'), h('td', {class: 'muted'}, a.due_date || '-'),
          h('td', {}, h('div', {class: 'actions'},
            a.status === 'assigned' && h('button', {class: 'sec', onclick: act(async () => { await api(`/assignments/${a.id}`, {method: 'PATCH', body: {status: 'accepted'}}); toast('Diterima'); reload(); })}, 'Terima'),
            a.status === 'assigned' && h('button', {class: 'sec', onclick: act(async () => { await api(`/assignments/${a.id}`, {method: 'DELETE'}); toast('Ditolak'); reload(); })}, 'Tolak'),
            a.status === 'in_progress' && h('button', {class: 'sec', onclick: act(async () => { await api(`/assignments/${a.id}`, {method: 'PATCH', body: {status: 'submitted'}}); toast('Diserahkan untuk review'); reload(); })}, 'Serahkan'),
            a.status === 'submitted' && h('button', {class: 'sec', onclick: act(async () => { await api(`/assignments/${a.id}`, {method: 'PATCH', body: {status: 'completed'}}); toast('Selesai'); reload(); })}, 'Selesaikan'))))))) : h('p', {class: 'muted'}, 'Tidak ada tugas.'))));
}

async function viewTickets(tid) {
  if (tid) return viewTicket(tid);
  const canCreate = ['lead', 'tester', 'reviewer'].includes(state.user.role);
  const [rows, engs] = await Promise.all([api('/tickets'), canCreate ? api('/engagements') : Promise.resolve([])]);
  const reload = () => viewTickets().catch(x => toast(x.message, true));
  const stat = (n, l) => h('div', {class: 'stat'}, h('b', {}, n), h('span', {class: 'muted'}, l));
  let createForm = null;
  if (canCreate) {
    const title = h('input', {required: true, maxlength: '200'}), desc = h('textarea', {maxlength: '20000'});
    const type = h('select', {}, opts(TICKET_TYPES, 'task')), prio = h('select', {}, opts(TICKET_PRIO, 'medium'));
    const eng = h('select', {}, engs.map(e => h('option', {value: e.id}, `${e.name} — ${e.client}`)));
    createForm = h('form', {class: 'card', onsubmit: act(async (ev) => {
      ev.preventDefault();
      if (!eng.value) throw new Error('Belum ada engagement yang dapat diakses');
      await api(`/engagements/${eng.value}/tickets`, {method: 'POST', body: {
        title: title.value, description: desc.value, type: type.value, priority: prio.value,
      }});
      toast('Tiket dibuat'); reload();
    })}, h('h2', {}, 'Tiket baru'), h('div', {class: 'row'}, field('Engagement', eng), field('Judul', title), field('Tipe', type), field('Prioritas', prio)),
      field('Deskripsi', desc), h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Buat tiket')));
  }
  mount(layout('tkt', h('h1', {}, 'Tiket'), createForm,
    h('div', {class: 'stats'}, stat(rows.length, 'Tiket'), stat(rows.filter(t => t.status === 'todo').length, 'Tertunda'),
      stat(rows.filter(t => t.status === 'in_progress').length, 'Sedang Dikerjakan'), stat(rows.filter(t => t.status === 'done').length, 'Selesai')),
    h('div', {class: 'card'}, h('h2', {}, 'Daftar Tiket'),
      rows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Kode', 'Judul', 'Tipe', 'Prioritas', 'Status', 'Assignee', 'Tenggat'].map(x => h('th', {}, x)))),
        h('tbody', {}, rows.map(t => h('tr', {class: 'ticket-row', onclick: () => { location.hash = '#/tickets/' + t.id; }},
          h('td', {}, t.code), h('td', {}, t.title), h('td', {}, TICKET_TYPES[t.type] || t.type), h('td', {}, TICKET_PRIO[t.priority] || t.priority),
          h('td', {}, h('span', {class: 'badge ' + t.status}, TSTATUS[t.status] || t.status)), h('td', {}, t.assignee || '-'),
          h('td', {class: 'muted'}, t.due_date || '-'))))) : h('p', {class: 'muted'}, 'Belum ada tiket.'))));
}

async function viewTicket(tid) {
  const t = await api('/tickets/' + tid);
  const eid = t.engagement_id;
  let sla = null;
  try { sla = await api(`/engagements/${eid}/sla-policies/tickets/${tid}`); } catch (_) { sla = null; }
  const lead = state.user.role === 'lead';
  const reload = () => viewTicket(tid).catch(x => toast(x.message, true));
  const statusSel = h('select', {}, opts(TSTATUS, t.status));
  const statusCard = h('div', {class: 'card'}, h('h2', {}, 'Status tiket'),
    h('div', {class: 'row'}, field('Status', statusSel)),
    h('div', {class: 'actions'}, h('button', {onclick: act(async () => {
      await api(`/tickets/${tid}/status`, {method: 'POST', body: {status: statusSel.value}});
      toast('Status tiket diperbarui'); reload();
    })}, 'Simpan status'),
      t.finding_id && h('button', {class: 'sec', onclick: () => { location.hash = '#/findings/' + t.finding_id; }}, 'Buka temuan terkait')));
  const slaCard = h('div', {class: 'card'}, h('h2', {}, 'SLA'),
    sla ? h('div', {}, h('p', {}, h('b', {}, 'Respons: '), fmtDate(sla.response_due_at), ' · ', sla.response_breached ? 'BREACH' : 'aman'),
      h('p', {}, h('b', {}, 'Selesai: '), fmtDate(sla.resolve_due_at), ' · ', sla.resolve_breached ? 'BREACH' : 'aman'),
      h('p', {class: 'muted'}, `Escalation count: ${sla.escalation_count || 0} · Terakhir: ${sla.escalated_at ? String(sla.escalated_at).replace('T', ' ').slice(0, 16) : '-'}`))
      : h('p', {class: 'muted'}, 'SLA belum diinisialisasi.'),
    lead && h('div', {class: 'actions'},
      !sla && h('button', {class: 'sec', onclick: act(async () => {
        await api(`/engagements/${eid}/sla-policies/tickets/${tid}/sla`, {method: 'POST'});
        toast('SLA diinisialisasi'); reload();
      })}, 'Inisialisasi SLA'),
      h('button', {class: 'sec', onclick: act(async () => {
        const r = await api(`/engagements/${eid}/sla-policies/sweep`, {method: 'POST'});
        toast(`Sweep SLA: ${r.response_breached} respons, ${r.resolve_breached} selesai, ${r.escalated} eskalasi`); reload();
      })}, 'Periksa breach sekarang')));
  mount(layout('tkt',
    h('div', {class: 'between'}, h('h1', {}, `${t.code} — ${t.title}`), h('button', {class: 'sec', onclick: () => { location.hash = '#/tickets'; }}, '← Kembali')),
    h('div', {class: 'card'}, h('h2', {}, 'Detail tiket'), h('p', {}, h('b', {}, 'Tipe: '), TICKET_TYPES[t.type] || t.type, ' · ', h('b', {}, 'Prioritas: '), TICKET_PRIO[t.priority] || t.priority,
      ' · ', h('b', {}, 'Assignee: '), t.assignee || '-'), t.description && h('pre', {}, t.description),
      h('p', {class: 'muted'}, `Engagement #${eid}${t.linked_mom_id ? ' · MoM #' + t.linked_mom_id : ''}${t.finding_id ? ' · Finding #' + t.finding_id : ''}`)),
    statusCard, slaCard,
    h('div', {id: 'ticket-comment-area'}, h('p', {class: 'muted'}, 'Memuat komentar...'))));
  renderFindingComments(tid, eid, 'ticket', 'ticket-comment-area');
}

// ---------- program, tracker, board, resources ----------
const RAGCLS = {green: 'low', amber: 'medium', red: 'critical'};
const PROGSTAT = {planning: 'Perencanaan', active: 'Aktif', on_hold: 'Ditunda', completed: 'Selesai'};
const DELTYPE = {approval: 'Approval', review: 'Review', all: 'Semua', operational: 'Operasional'};
const PROF = {beginner: 'Pemula', intermediate: 'Menengah', expert: 'Ahli'};
const pbar = (v, max = 100) => h('progress', {max: String(Math.max(1, max || 100)), value: String(Math.max(0, v || 0))});

async function viewPrograms() {
  const rows = await api('/programs');
  const reload = () => viewPrograms().catch(x => toast(x.message, true));
  const staff = isStaff();
  let form = null;
  if (staff) {
    const name = h('input', {required: true, maxlength: '200'}), client = h('input', {required: true, maxlength: '200'});
    const okr = h('input', {maxlength: '10000'}), budget = h('input', {type: 'number', min: '0', value: '0'});
    const start = h('input', {type: 'date', required: true}), end = h('input', {type: 'date', required: true});
    const status = h('select', {}, opts(PROGSTAT, 'planning'));
    form = h('form', {class: 'card', onsubmit: act(async (ev) => {
      ev.preventDefault();
      await api('/programs', {method: 'POST', body: {name: name.value, client: client.value, okr: okr.value, budget: +budget.value || 0, start_date: start.value, end_date: end.value, status: status.value}});
      toast('Program dibuat'); reload();
    })}, h('h2', {}, 'Program baru'), h('div', {class: 'row'}, field('Nama', name), field('Klien', client), field('OKR', okr), field('Anggaran', budget), field('Mulai', start), field('Selesai', end), field('Status', status)),
    h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Buat')));
  }
  mount(layout('prog', h('h1', {}, 'Program'), form,
    h('div', {class: 'card'}, h('h2', {}, 'Daftar Program'), rows.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Nama', 'Klien', 'OKR', 'Anggaran', 'Periode', 'Status', 'Aksi'].map(x => h('th', {}, x)))),
      h('tbody', {}, rows.map(p => h('tr', {class: 'program-row'}, h('td', {}, p.name), h('td', {}, p.client), h('td', {}, p.okr || '-'), h('td', {}, String(p.budget)),
        h('td', {}, fmtDate(p.start_date) + ' – ' + fmtDate(p.end_date)), h('td', {}, h('span', {class: 'badge'}, PROGSTAT[p.status] || p.status)),
        h('td', {}, staff ? h('div', {class: 'actions'}, h('button', {class: 'warn', onclick: act(async () => { await api(`/programs/${p.id}`, {method: 'DELETE'}); toast('Program dihapus'); reload(); })}, 'Hapus')) : '-'))))) : h('p', {class: 'muted'}, 'Belum ada program.'))));
}

async function viewTracker(eid) {
  const [e, ms, bd, vel, radar, sum] = await Promise.all([
    api('/engagements/' + eid), api(`/engagements/${eid}/milestones`), api(`/engagements/${eid}/burndown`),
    api(`/engagements/${eid}/velocity`), api(`/engagements/${eid}/rag/risk-radar`), api(`/engagements/${eid}/rag/executive-summary`),
  ]);
  const reload = () => viewTracker(eid).catch(x => toast(x.message, true));
  const staff = isStaff(), canGate = canManageMembers();
  const MS = {pending: 'Tertunda', in_progress: 'Dikerjakan', completed: 'Selesai', at_risk: 'Berisiko'};
  let form = null;
  if (staff) {
    const name = h('input', {required: true, maxlength: '200'}), phase = h('input', {required: true, maxlength: '32', value: 'Planning'});
    const start = h('input', {type: 'date', required: true}), end = h('input', {type: 'date', required: true});
    const gate = h('input', {type: 'checkbox', checked: true}), desc = h('input', {maxlength: '10000'});
    form = h('form', {class: 'card', onsubmit: act(async (ev) => {
      ev.preventDefault();
      await api(`/engagements/${eid}/milestones`, {method: 'POST', body: {name: name.value, phase: phase.value, start_date: start.value, end_date: end.value, gate_required: gate.checked, description: desc.value}});
      toast('Milestone dibuat'); reload();
    })}, h('h2', {}, 'Milestone baru'), h('div', {class: 'row'}, field('Nama', name), field('Fase', phase), field('Mulai', start), field('Selesai', end), field('Deskripsi', desc)),
    h('label', {}, gate, ' Wajib gate'), h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Tambah')));
  }
  const msActions = m => {
    const btns = [];
    if (staff && m.status !== 'completed') btns.push(h('button', {class: 'sec', onclick: act(async () => { await api(`/engagements/${eid}/milestones/${m.id}`, {method: 'PATCH', body: {status: 'completed'}}); toast('Milestone selesai'); reload(); })}, 'Selesaikan'));
    if (canGate && m.gate_required && !m.gate_approved) btns.push(h('button', {class: 'prim', onclick: act(async () => { await api(`/engagements/${eid}/milestones/${m.id}/gate`, {method: 'POST', body: {approved: true}}); toast('Gate disetujui'); reload(); })}, 'Setujui gate'));
    if (canGate && m.gate_required && m.gate_approved) btns.push(h('button', {class: 'warn', onclick: act(async () => { await api(`/engagements/${eid}/milestones/${m.id}/gate`, {method: 'POST', body: {approved: false}}); toast('Gate dicabut'); reload(); })}, 'Cabut gate'));
    if (staff) btns.push(h('button', {class: 'warn', onclick: act(async () => { await api(`/engagements/${eid}/milestones/${m.id}`, {method: 'DELETE'}); toast('Milestone dihapus'); reload(); })}, 'Hapus'));
    return btns.length ? h('div', {class: 'actions'}, btns) : '-';
  };
  const msCard = h('div', {class: 'card'}, h('h2', {}, 'Milestone'), ms.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Nama', 'Fase', 'Periode', 'Status', 'Gate', 'Aksi'].map(x => h('th', {}, x)))),
    h('tbody', {}, ms.map(m => h('tr', {class: 'milestone-row'}, h('td', {}, m.name), h('td', {}, m.phase), h('td', {}, fmtDate(m.start_date) + ' – ' + fmtDate(m.end_date)),
      h('td', {}, h('span', {class: 'badge ' + (m.status === 'completed' ? 'ok' : m.status === 'at_risk' ? 'warn' : 'none')}, MS[m.status] || m.status)),
      h('td', {}, m.gate_required ? h('span', {class: 'badge ' + (m.gate_approved ? 'ok' : 'warn')}, m.gate_approved ? 'Disetujui' : 'Belum') : '-'),
      h('td', {}, msActions(m)))))) : h('p', {class: 'muted'}, 'Belum ada milestone.'));
  const bdCard = h('div', {class: 'card'}, h('h2', {}, 'Burndown'), h('p', {class: 'muted'}, `Total tiket: ${bd.total_tickets} · ${bd.days} hari`),
    bd.points.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Tanggal', 'Sisa', 'Selesai', 'Ideal'].map(x => h('th', {}, x)))),
      h('tbody', {}, bd.points.map(p => h('tr', {}, h('td', {}, fmtDate(p.date)), h('td', {}, String(p.remaining)), h('td', {}, String(p.completed)), h('td', {}, String(p.ideal)))))) : h('p', {class: 'muted'}, 'Belum ada data burndown.'));
  const velCard = h('div', {class: 'card'}, h('h2', {}, 'Velocity'), h('p', {}, `Total selesai: ${vel.total_completed} · Rata-rata/minggu: ${vel.average_per_week}`),
    vel.items.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Minggu', 'Selesai'].map(x => h('th', {}, x)))), h('tbody', {}, vel.items.map(w => h('tr', {}, h('td', {}, fmtDate(w.week_start) + ' – ' + fmtDate(w.week_end)), h('td', {}, String(w.completed)))))) : h('p', {class: 'muted'}, 'Belum ada data velocity.'));
  const radarCard = h('div', {class: 'card'}, h('h2', {}, 'Risk Radar'), h('p', {}, h('b', {}, 'Skor keseluruhan: ' + radar.overall_score + ' '), h('span', {class: 'badge ' + (RAGCLS[radar.level] || 'none')}, radar.level)),
    radar.dimensions.map(d => h('div', {class: 'radar-row'}, h('div', {class: 'between'}, h('b', {}, d.name), h('span', {class: 'badge ' + (RAGCLS[d.level] || 'none')}, d.level)), pbar(d.score, 100), h('p', {class: 'muted'}, `${d.score} — ${d.detail}`))));
  const stat = (n, l) => h('div', {class: 'stat'}, h('b', {}, String(n)), h('span', {class: 'muted'}, ' ' + l));
  const mine = (sum.engagements || []).find(g => g.engagement_id === eid);
  const execCard = h('div', {class: 'card'}, h('h2', {}, 'Ringkasan Eksekutif'),
    h('div', {class: 'row'}, stat(sum.active_engagements, 'engagement aktif'), stat(sum.total_findings, 'temuan'), stat(sum.open_findings, 'temuan terbuka'), stat(sum.critical_findings, 'temuan kritis'), stat(sum.retest_passed_count, 'retest lulus'), stat(sum.overdue_tickets, 'tiket terlambat'), stat(sum.pending_approvals, 'approval tertunda')),
    mine && h('p', {}, 'RAG: ', h('span', {class: 'badge ' + (RAGCLS[mine.rag] || 'none')}, mine.rag), ` · Readiness ${mine.readiness_score}`),
    mine && (mine.reasons || []).length ? h('ul', {}, mine.reasons.map(r => h('li', {}, r))) : h('p', {class: 'muted'}, 'Tidak ada alasan RAG.'));
  mount(layout('eng', h('h1', {}, `${e.name} — Tracker & Milestone`), h('div', {class: 'actions'}, h('button', {class: 'sec', onclick: () => { location.hash = '#/engagements/' + eid; }}, '← Kembali')),
    form, execCard, msCard, bdCard, velCard, radarCard));
}

async function viewBoard(eid) {
  const [e, cols, tickets] = await Promise.all([api('/engagements/' + eid), api(`/engagements/${eid}/board-columns`), api(`/engagements/${eid}/tickets?limit=500`)]);
  const reload = () => viewBoard(eid).catch(x => toast(x.message, true));
  const staff = isStaff();
  const cardFor = t => {
    const to = h('select', {}, opts(TSTATUS, t.status));
    return h('div', {class: 'board-ticket'}, h('div', {class: 'between'}, h('b', {}, t.code || ('#' + t.id)), sevBadge(t.priority)),
      h('div', {}, t.title), h('div', {class: 'actions'}, to, h('button', {class: 'sec', onclick: act(async () => {
        await api(`/tickets/${t.id}/status`, {method: 'POST', body: {status: to.value}}); toast('Status tiket diperbarui'); reload();
      })}, 'Pindah')));
  };
  const board = h('div', {class: 'kanban'}, cols.map(c => {
    const items = tickets.filter(t => t.status === c.status);
    return h('div', {class: 'kanban-col'}, h('div', {class: 'kanban-head'}, h('b', {}, c.name), h('span', {class: 'badge ' + (c.wip_limit && items.length >= c.wip_limit ? 'warn' : 'none')}, items.length + (c.wip_limit ? '/' + c.wip_limit : ''))),
      items.length ? items.map(cardFor) : h('p', {class: 'muted'}, 'Tidak ada tiket'));
  }));
  let colForm = null;
  if (staff) {
    const name = h('input', {required: true, maxlength: '64'}), status = h('select', {}, opts(TSTATUS, 'todo'));
    const wip = h('input', {type: 'number', min: '0', value: '0'}), pos = h('input', {type: 'number', min: '0', value: String(cols.length)});
    colForm = h('form', {class: 'card', onsubmit: act(async (ev) => {
      ev.preventDefault();
      await api(`/engagements/${eid}/board-columns`, {method: 'POST', body: {name: name.value, status: status.value, wip_limit: +wip.value || 0, position: +pos.value || 0}});
      toast('Kolom ditambahkan'); reload();
    })}, h('h2', {}, 'Kolom baru'), h('div', {class: 'row'}, field('Nama', name), field('Status', status), field('Batas WIP', wip), field('Posisi', pos)), h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Tambah')));
  }
  mount(layout('eng', h('h1', {}, `${e.name} — Papan Kanban`), h('div', {class: 'actions'}, h('button', {class: 'sec', onclick: () => { location.hash = '#/engagements/' + eid; }}, '← Kembali')), board, colForm));
}

async function viewResources(eid) {
  const staff = isStaff(), canManage = canManageMembers();
  const [e, weekly, skills, userSkills, match, shifts, history, delegations, rawUsers] = await Promise.all([
    api('/engagements/' + eid), api(`/engagements/${eid}/workload/weekly?weeks=4`), api('/skills'), api('/skills/users'),
    api(`/skills/match?engagement_id=${eid}`), api(`/engagements/${eid}/oncall`), api(`/engagements/${eid}/assignments/history`),
    api(`/engagements/${eid}/approval-delegations`), canManage ? api('/users') : Promise.resolve([]),
  ]);
  const reload = () => viewResources(eid).catch(x => toast(x.message, true));
  const users = Array.isArray(rawUsers) ? rawUsers : (rawUsers.users || []);
  const actives = users.filter(u => u.is_active !== false);
  const UNAME = id => { const u = users.find(x => x.id === id); return u ? u.username : '#' + id; };
  const userSel = () => h('select', {}, actives.map(u => h('option', {value: String(u.id)}, `${u.username} (${ROLE[u.role] || u.role})`)));
  const weekCols = weekly.entries.length ? weekly.entries[0].weeks.map(w => 'Minggu ' + fmtDate(w.week_start)) : [];
  const weeklyCard = h('div', {class: 'card'}, h('h2', {}, 'Beban Mingguan'),
    weekly.entries.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Pengguna', 'Beban Maks', 'Tidak Tersedia', ...weekCols].map(x => h('th', {}, x)))),
      h('tbody', {}, weekly.entries.map(u => h('tr', {class: 'resource-row'}, h('td', {}, `${u.user_name} (${ROLE[u.user_role] || u.user_role})`),
        h('td', {}, pbar(u.max_allocated_pct), ' ' + u.max_allocated_pct + '%'), h('td', {}, String(u.unavailability_days)),
        u.weeks.map(w => h('td', {}, pbar(w.allocated_pct), ' ', w.over_allocated ? h('span', {class: 'badge critical'}, w.allocated_pct + '%') : w.allocated_pct + '%')))))) : h('p', {class: 'muted'}, 'Belum ada data beban.'));
  const matchBody = h('div', {});
  const renderMatch = entries => matchBody.replaceChildren(entries.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Penguji', 'Skor', 'Keahlian Cocok', 'Beban', 'Status'].map(x => h('th', {}, x)))),
    h('tbody', {}, entries.map(m => h('tr', {class: 'resource-row'}, h('td', {}, `${m.user_name} (${ROLE[m.user_role] || m.user_role})`), h('td', {}, String(m.score)), h('td', {}, (m.matched_skills || []).join(', ') || '-'),
      h('td', {}, m.current_load_pct + '%'), h('td', {}, h('span', {class: 'badge ' + (m.available ? 'ok' : 'warn')}, m.available ? 'Tersedia' : 'Penuh')))))) : h('p', {class: 'muted'}, 'Tidak ada kandidat.'));
  renderMatch(match.entries || []);
  const matchSel = h('select', {}, h('option', {value: ''}, 'Semua keahlian'), ...skills.map(s => h('option', {value: String(s.id)}, s.name)));
  const matchForm = skills.length ? h('form', {class: 'actions', onsubmit: act(async (ev) => {
    ev.preventDefault();
    const q = matchSel.value ? '&skill_ids=' + encodeURIComponent(matchSel.value) : '';
    const r = await api(`/skills/match?engagement_id=${eid}${q}`);
    renderMatch(r.entries || []);
  })}, matchSel, h('button', {type: 'submit', class: 'sec'}, 'Cocokkan')) : null;
  const matchCard = h('div', {class: 'card'}, h('h2', {}, 'Rekomendasi Penguji'), matchForm, matchBody);
  let createSkillForm = null, addSkillForm = null;
  if (staff) {
    const sname = h('input', {required: true, maxlength: '100'}), scat = h('input', {maxlength: '50'}), sdesc = h('input', {maxlength: '10000'});
    createSkillForm = h('form', {class: 'card', onsubmit: act(async (ev) => {
      ev.preventDefault();
      await api('/skills', {method: 'POST', body: {name: sname.value, category: scat.value, description: sdesc.value}});
      toast('Keahlian dibuat'); reload();
    })}, h('h3', {}, 'Keahlian baru'), h('div', {class: 'row'}, field('Nama', sname), field('Kategori', scat), field('Deskripsi', sdesc)), h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Tambah')));
    if (skills.length && actives.length) {
      const u = userSel(), sk = h('select', {}, skills.map(s => h('option', {value: String(s.id)}, s.name)));
      const prof = h('select', {}, opts(PROF, 'intermediate'));
      addSkillForm = h('form', {class: 'card', onsubmit: act(async (ev) => {
        ev.preventDefault();
        await api('/skills/users', {method: 'POST', body: {user_id: +u.value, skill_id: +sk.value, proficiency: prof.value}});
        toast('Keahlian pengguna ditambahkan'); reload();
      })}, h('h3', {}, 'Tambah keahlian pengguna'), h('div', {class: 'row'}, field('Pengguna', u), field('Keahlian', sk), field('Tingkat', prof)), h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Tambah')));
    }
  }
  const skillCard = h('div', {class: 'card'}, h('h2', {}, 'Matriks Keahlian'),
    userSkills.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Pengguna', 'Keahlian', 'Tingkat', 'Aksi'].map(x => h('th', {}, x)))),
      h('tbody', {}, userSkills.map(us => h('tr', {class: 'resource-row'}, h('td', {}, UNAME(us.user_id)), h('td', {}, us.skill ? us.skill.name : '#' + us.skill_id), h('td', {}, PROF[us.proficiency] || us.proficiency),
        h('td', {}, staff ? h('div', {class: 'actions'}, h('button', {class: 'warn', onclick: act(async () => { await api('/skills/users/' + us.id, {method: 'DELETE'}); toast('Keahlian pengguna dihapus'); reload(); })}, 'Hapus')) : '-'))))) : h('p', {class: 'muted'}, 'Belum ada keahlian pengguna.'),
    h('p', {class: 'muted'}, 'Daftar keahlian: ' + (skills.map(s => s.name).join(', ') || '-')), createSkillForm, addSkillForm);
  let oncallForm = null;
  if (canManage && actives.length) {
    const u = userSel(), role = h('input', {maxlength: '64', placeholder: 'mis. Incident Commander'});
    const start = h('input', {type: 'datetime-local', required: true}), end = h('input', {type: 'datetime-local'});
    const note = h('input', {maxlength: '10000'});
    oncallForm = h('form', {class: 'card', onsubmit: act(async (ev) => {
      ev.preventDefault();
      const body = {user_id: +u.value, role_label: role.value, start_at: start.value, note: note.value};
      if (end.value) body.end_at = end.value;
      await api(`/engagements/${eid}/oncall`, {method: 'POST', body});
      toast('Jadwal piket ditambahkan'); reload();
    })}, h('h3', {}, 'Tambah jadwal piket'), h('div', {class: 'row'}, field('Pengguna', u), field('Peran', role), field('Mulai', start), field('Selesai', end), field('Catatan', note)), h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Tambah')));
  }
  const oncallCard = h('div', {class: 'card'}, h('h2', {}, 'Jadwal On-Call'),
    shifts.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Pengguna', 'Peran', 'Mulai', 'Selesai', 'Catatan', 'Aksi'].map(x => h('th', {}, x)))),
      h('tbody', {}, shifts.map(s => h('tr', {class: 'resource-row'}, h('td', {}, s.user_name || UNAME(s.user_id)), h('td', {}, s.role_label || '-'), h('td', {}, String(s.start_at).slice(0, 16).replace('T', ' ')), h('td', {}, s.end_at ? String(s.end_at).slice(0, 16).replace('T', ' ') : '-'), h('td', {}, s.note || '-'),
        h('td', {}, canManage ? h('div', {class: 'actions'}, h('button', {class: 'warn', onclick: act(async () => { await api(`/engagements/${eid}/oncall/${s.id}`, {method: 'DELETE'}); toast('Jadwal piket dihapus'); reload(); })}, 'Hapus')) : '-'))))) : h('p', {class: 'muted'}, 'Belum ada jadwal piket.'),
    oncallForm);
  const historyCard = h('div', {class: 'card'}, h('h2', {}, 'Riwayat Penugasan'),
    history.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Waktu', 'Aksi', 'Objek', 'Dari', 'Ke', 'Oleh', 'Catatan'].map(x => h('th', {}, x)))),
      h('tbody', {}, history.map(hh => h('tr', {class: 'resource-row'}, h('td', {}, String(hh.created_at).slice(0, 16).replace('T', ' ')), h('td', {}, hh.action), h('td', {}, `${hh.assignable_type}#${hh.assignable_id}`),
        h('td', {}, hh.from_assignee || (hh.from_assignee_id ? '#' + hh.from_assignee_id : '-')), h('td', {}, hh.to_assignee || (hh.to_assignee_id ? '#' + hh.to_assignee_id : '-')), h('td', {}, hh.actor || (hh.actor_id ? '#' + hh.actor_id : '-')), h('td', {}, hh.handover_note || '-'))))) : h('p', {class: 'muted'}, 'Belum ada riwayat penugasan.'));
  let delForm = null;
  if (canManage && actives.length) {
    const from = userSel(), to = userSel();
    if (to.options.length > 1) to.selectedIndex = 1;
    const type = h('select', {}, opts(DELTYPE, 'approval'));
    const start = h('input', {type: 'datetime-local', required: true}), end = h('input', {type: 'datetime-local'});
    const reason = h('input', {maxlength: '10000'});
    delForm = h('form', {class: 'card', onsubmit: act(async (ev) => {
      ev.preventDefault();
      const body = {delegator_id: +from.value, delegatee_id: +to.value, delegation_type: type.value, start_at: start.value, reason: reason.value};
      if (end.value) body.end_at = end.value;
      await api(`/engagements/${eid}/approval-delegations`, {method: 'POST', body});
      toast('Delegasi dibuat'); reload();
    })}, h('h3', {}, 'Tambah delegasi'), h('div', {class: 'row'}, field('Delegator', from), field('Penerima', to), field('Tipe', type), field('Mulai', start), field('Selesai', end), field('Alasan', reason)), h('div', {class: 'actions'}, h('button', {type: 'submit'}, 'Tambah')));
  }
  const delCard = h('div', {class: 'card'}, h('h2', {}, 'Delegasi Approval'),
    delegations.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Delegator', 'Penerima', 'Tipe', 'Mulai', 'Selesai', 'Aktif', 'Aksi'].map(x => h('th', {}, x)))),
      h('tbody', {}, delegations.map(d => h('tr', {class: 'resource-row'}, h('td', {}, UNAME(d.delegator_id)), h('td', {}, UNAME(d.delegatee_id)), h('td', {}, DELTYPE[d.delegation_type] || d.delegation_type),
        h('td', {}, d.start_at ? String(d.start_at).slice(0, 16).replace('T', ' ') : '-'), h('td', {}, d.end_at ? String(d.end_at).slice(0, 16).replace('T', ' ') : '-'),
        h('td', {}, h('span', {class: 'badge ' + (d.is_active ? 'ok' : 'none')}, d.is_active ? 'Aktif' : 'Nonaktif')),
        h('td', {}, canManage ? h('div', {class: 'actions'}, h('button', {class: 'warn', onclick: act(async () => { await api(`/engagements/${eid}/approval-delegations/${d.id}`, {method: 'DELETE'}); toast('Delegasi dihapus'); reload(); })}, 'Hapus')) : '-'))))) : h('p', {class: 'muted'}, 'Belum ada delegasi.'),
    delForm);
  mount(layout('eng', h('h1', {}, `${e.name} — Sumber Daya`), h('div', {class: 'actions'}, h('button', {class: 'sec', onclick: () => { location.hash = '#/engagements/' + eid; }}, '← Kembali')),
    weeklyCard, matchCard, skillCard, oncallCard, historyCard, delCard));
}

// ---------- penugasan ----------
async function route() {
  if (!state.token) return renderLogin();
  cleanupChatRealtime();
  try {
    if (!state.user) state.user = await api('/auth/me');
    refreshNotificationBadge();
    ensureNotificationStream();
    const hash = location.hash.replace(/^#\/?/, '');
    if (hash === 'main') return;
    const p = hash.split('/').filter(Boolean);
    if (!p.length) return await viewDashboard();
    if (p[0] === 'engagements' && !p[1]) return await viewEngagements();
    if (p[0] === 'engagements' && p[2] === 'findings' && p[3] === 'new') return await viewFinding(null, +p[1]);
    if (p[0] === 'engagements' && p[2] === 'governance') return await viewGovernance(+p[1]);
    if (p[0] === 'engagements' && p[2] === 'reviews') return await viewReviews(+p[1]);
    if (p[0] === 'engagements' && p[2] === 'scope-assets') return await viewScopeAssets(+p[1]);
    if (p[0] === 'engagements' && p[2] === 'chat') return await viewChat(+p[1]);
    if (p[0] === 'engagements' && p[2] === 'report-links' && canManageMembers()) return await viewReportLinks(+p[1]);
    if (p[0] === 'engagements' && p[2] === 'workload-calendar' && canManageMembers()) return await viewWorkloadCalendar(+p[1]);
    if (p[0] === 'engagements' && p[2] === 'tracker') return await viewTracker(+p[1]);
    if (p[0] === 'engagements' && p[2] === 'board') return await viewBoard(+p[1]);
    if (p[0] === 'engagements' && p[2] === 'resources') return await viewResources(+p[1]);
    if (p[0] === 'programs') return await viewPrograms();
    if (p[0] === 'availability') return await viewAvailability();
    if (p[0] === 'engagements') return await viewEngagement(+p[1]);
    if (p[0] === 'findings') return await viewFinding(+p[1]);
    if (p[0] === 'templates' && (isStaff() || canManageReportTemplates())) return await viewTemplates();
    if (p[0] === 'notes' && canSeeNotes()) return await viewNote(+p[1]);
    if (p[0] === 'audit' && canSeeAudit()) return await viewAudit();
    if (p[0] === 'users' && state.user.role === 'admin') return await viewUsers();
    if (p[0] === 'account') return await viewAccount();
    if (p[0] === 'tickets') return await viewTickets(p[1] ? +p[1] : null);
    if (p[0] === 'assignments') return await viewAssignments();
    if (p[0] === 'notifications') return await viewNotifications();
    location.hash = '#/';
  } catch (err) {
    if (state.token) { toast(err.message, true); if (!state.user) logout(); }
  }
}
window.addEventListener('hashchange', route);
route();
