'use strict';
const KEY = 'scopeline-theme';
const root = document.documentElement;
const meta = document.querySelector('meta[name="theme-color"]');

function applyTheme(theme) {
  const dark = theme === 'dark';
  root.dataset.theme = dark ? 'dark' : 'light';
  if (meta) meta.setAttribute('content', dark ? '#090a0c' : '#f5f7fb');
  syncToggle();
}

function svgIcon(paths) {
  const ns = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(ns, 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '18');
  svg.setAttribute('height', '18');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.8');
  svg.setAttribute('stroke-linecap', 'round');
  svg.setAttribute('stroke-linejoin', 'round');
  svg.setAttribute('aria-hidden', 'true');
  for (const d of paths) {
    const path = document.createElementNS(ns, 'path');
    path.setAttribute('d', d);
    svg.append(path);
  }
  return svg;
}

const sunIcon = () => svgIcon([
  'M12 4v2', 'M12 18v2', 'M4 12h2', 'M18 12h2',
  'M5.6 5.6l1.4 1.4', 'M17 17l1.4 1.4', 'M18.4 5.6L17 7', 'M7 17l-1.4 1.4',
  'M15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0Z',
]);

const moonIcon = () => svgIcon(['M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5Z']);

function syncToggle() {
  const buttons = document.querySelectorAll('[data-theme-toggle]');
  const dark = root.dataset.theme === 'dark';
  const label = dark ? 'Aktifkan tema terang' : 'Aktifkan tema gelap';
  for (const btn of buttons) {
    btn.setAttribute('aria-label', label);
    btn.setAttribute('title', label);
    if (btn.dataset.iconTheme !== root.dataset.theme) {
      btn.dataset.iconTheme = root.dataset.theme;
      btn.replaceChildren(...[dark ? sunIcon() : moonIcon()]);
    }
  }
}

applyTheme(localStorage.getItem(KEY) || 'dark');

document.addEventListener('click', (ev) => {
  const btn = ev.target.closest && ev.target.closest('[data-theme-toggle]');
  if (!btn) return;
  applyTheme(root.dataset.theme === 'dark' ? 'light' : 'dark');
  localStorage.setItem(KEY, root.dataset.theme);
});

new MutationObserver(syncToggle).observe(document.documentElement, {childList: true, subtree: true});
