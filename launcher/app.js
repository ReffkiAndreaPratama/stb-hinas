/* ROM Launcher - logika */
(function () {
  'use strict';

  const state = { roms: [], filter: 'semua', status: { running: false, rom: '' } };

  const $ = (sel) => document.querySelector(sel);
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"']/g, (c) => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]));

  function fmtBytes(n) {
    n = Number(n) || 0;
    if (n < 1024 * 1024) return (n / 1024).toFixed(0) + ' KB';
    return (n / 1024 / 1024).toFixed(1) + ' MB';
  }

  let toastTimer = null;
  function toast(message, isError) {
    const el = $('#toast');
    el.textContent = message;
    el.classList.toggle('error', !!isError);
    el.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => el.classList.remove('show'), 2400);
  }

  async function api(url, method, body) {
    const res = await fetch(url, {
      method: method || 'GET',
      headers: body ? { 'Content-Type': 'application/json' } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      cache: 'no-store',
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.ok === false) throw new Error(data.message || 'HTTP ' + res.status);
    return data;
  }

  function renderStatus() {
    const running = state.status.running;
    $('#led').className = 'led' + (running ? ' on' : '');
    $('#statusText').textContent = running ? 'berjalan' : 'idle';
    $('#nowRom').textContent = running ? state.status.rom : '-';
    $('#stopBtn').disabled = !running;
  }

  function renderFilters() {
    const platforms = ['semua', ...new Set(state.roms.map((r) => r.platform))].sort((a, b) =>
      a === 'semua' ? -1 : b === 'semua' ? 1 : a.localeCompare(b));
    $('#filters').innerHTML = '';
    platforms.forEach((p) => {
      const btn = document.createElement('button');
      btn.className = 'chip' + (p === state.filter ? ' active' : '');
      btn.textContent = p;
      btn.addEventListener('click', () => {
        state.filter = p;
        renderFilters();
        renderList();
      });
      $('#filters').appendChild(btn);
    });
  }

  function renderList() {
    const list = $('#romList');
    const roms = state.roms.filter((r) => state.filter === 'semua' || r.platform === state.filter);
    $('#listLabel').textContent = 'ROM (' + roms.length + ')';
    if (!roms.length) {
      list.innerHTML = '<p class="empty">Tidak ada ROM. Salin file game ke folder ROM di STB.</p>';
      return;
    }
    list.innerHTML = '';
    roms.forEach((rom) => {
      const row = document.createElement('button');
      row.className = 'rom-row';
      row.innerHTML = `<img class="cover" alt="" src="/api/cover?rom=${encodeURIComponent(rom.rom)}">
        <span class="plat">${esc(rom.platform)}</span>
        <span class="name">${esc(rom.rom)}</span>
        <span class="size">${fmtBytes(rom.size)}</span>
        <span class="play">▶</span>`;
      const cover = row.querySelector('.cover');
      cover.addEventListener('error', () => { cover.style.display = 'none'; });
      row.addEventListener('click', async () => {
        try {
          await api('/api/play', 'POST', { rom: rom.rom });
          toast('Menjalankan ' + rom.rom.split('/').pop());
          load();
        } catch (err) {
          toast(err.message, true);
        }
      });
      list.appendChild(row);
    });
  }

  async function load() {
    try {
      const data = await api('/api/roms');
      state.roms = data.roms || [];
      state.status = data.status || { running: false, rom: '' };
      renderStatus();
      renderFilters();
      renderList();
    } catch (err) {
      toast('Gagal memuat daftar ROM', true);
    }
  }

  $('#refreshBtn').addEventListener('click', load);
  $('#stopBtn').addEventListener('click', async () => {
    try {
      await api('/api/stop', 'POST', {});
      toast('RetroArch dihentikan');
      load();
    } catch (err) {
      toast(err.message, true);
    }
  });

  load();
  setInterval(load, 5000);
})();
