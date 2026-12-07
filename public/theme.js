'use strict';
(() => {
  const KEY_THEME = 'speech.theme';
  const KEY_PALETTE = 'speech.palette';
  const themes = new Set(['system', 'light', 'dark']);
  const palettes = new Set(['violet', 'blue', 'teal', 'green', 'rose']);
  const media = window.matchMedia('(prefers-color-scheme: dark)');
  const root = document.documentElement;
  const get = (key, fallback) => {
    try { return localStorage.getItem(key) || fallback; } catch { return fallback; }
  };
  const put = (key, value) => {
    try { localStorage.setItem(key, value); } catch { /* Private browsing. */ }
  };
  let theme = get(KEY_THEME, 'system');
  let palette = get(KEY_PALETTE, 'violet');
  if (!themes.has(theme)) theme = 'system';
  if (!palettes.has(palette)) palette = 'violet';
  function apply() {
    const dark = theme === 'system' ? media.matches : theme === 'dark';
    root.dataset.theme = dark ? 'dark' : 'light';
    root.dataset.palette = palette;
    const mainColor = getComputedStyle(root).getPropertyValue('--primary').trim();
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta && mainColor) meta.setAttribute('content', mainColor);
  }
  apply();
  const init = () => {
    const themeInput = document.querySelector('input[name="theme"][value="' + theme + '"]');
    const paletteInput = document.querySelector('input[name="palette"][value="' + palette + '"]');
    if (themeInput) themeInput.checked = true;
    if (paletteInput) paletteInput.checked = true;
    document.querySelectorAll('input[name="theme"]').forEach(input => {
      input.addEventListener('change', () => {
        if (!input.checked || !themes.has(input.value)) return;
        theme = input.value;
        put(KEY_THEME, theme);
        apply();
      });
    });
    document.querySelectorAll('input[name="palette"]').forEach(input => {
      input.addEventListener('change', () => {
        if (!input.checked || !palettes.has(input.value)) return;
        palette = input.value;
        put(KEY_PALETTE, palette);
        apply();
      });
    });
    document.addEventListener('click', event => {
      const appearance = document.getElementById('appearance');
      if (appearance?.open && !appearance.contains(event.target)) appearance.open = false;
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape') {
        const appearance = document.getElementById('appearance');
        if (appearance) appearance.open = false;
      }
    });
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, {once:true});
  else init();
  if (media.addEventListener) media.addEventListener('change', () => { if (theme === 'system') apply(); });
  else if (media.addListener) media.addListener(() => { if (theme === 'system') apply(); });
})();
