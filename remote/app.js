/* Media Remote - logika */
(function () {
  'use strict';

  const state = {
    status: null,
    draggingSeek: false,
    draggingVolume: false,
    pollTimer: null,
  };

  const $ = (sel) => document.querySelector(sel);
  const pad = (n) => String(n).padStart(2, '0');

  function fmtTime(sec) {
    sec = Math.max(0, Math.floor(Number(sec) || 0));
    const h = Math.floor(sec / 3600);
    const m = Math.floor((sec % 3600) / 60);
    const s = sec % 60;
    return h > 0 ? h + ':' + pad(m) + ':' + pad(s) : m + ':' + pad(s);
  }

  function fmtBytes(n) {
    n = Number(n) || 0;
    if (n < 1024 * 1024) return (n / 1024).toFixed(0) + ' KB';
    if (n < 1024 * 1024 * 1024) return (n / 1024 / 1024).toFixed(1) + ' MB';
    return (n / 1024 / 1024 / 1024).toFixed(2) + ' GB';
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

  async function apiGet(url) {
    const res = await fetch(url, { cache: 'no-store' });
    if (!res.ok) throw new Error('HTTP ' + res.status);
    return res.json();
  }

  async function apiPost(url, body) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body || {}),
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || !data.ok) toast(data.message || 'Perintah gagal', true);
    return data;
  }

  function send(cmd, value) {
    return apiPost('/api/command', { cmd, value });
  }

  // ---------------- status ----------------
  function renderStatus(s) {
    state.status = s;
    $('#mpvLed').classList.toggle('on', !!s.mpv);
    $('#connText').textContent = s.mpv ? 'mpv aktif' : 'mpv tidak berjalan';

    $('#npTitle').textContent = s.title || (s.mpv ? '(tidak ada media)' : 'mpv tidak berjalan');
    $('#npPath').textContent = s.path || '';

    const seek = $('#seekBar');
    const dur = Number(s.duration) || 0;
    seek.disabled = !s.mpv || dur <= 0;
    seek.max = dur > 0 ? dur : 100;
    if (!state.draggingSeek) seek.value = Number(s.position) || 0;

    $('#timeNow').textContent = fmtTime(s.position);
    $('#timeTotal').textContent = fmtTime(dur);

    const playBtn = $('#playBtn');
    playBtn.textContent = s.paused ? '▶' : '❚❚';

    const vol = $('#volumeBar');
    if (!state.draggingVolume) {
      vol.value = Math.round(Number(s.volume) || 0);
      $('#volumeValue').textContent = Math.round(Number(s.volume) || 0);
    }
  }

  async function poll() {
    try {
      const s = await apiGet('/api/status');
      renderStatus(s);
    } catch (err) {
      $('#connText').textContent = 'server tidak merespons';
      $('#mpvLed').classList.remove('on');
    }
  }

  // ---------------- kontrol ----------------
  $('#playBtn').addEventListener('click', () => send('play_pause'));
  $('#stopBtn').addEventListener('click', () => send('stop'));
  $('#nextBtn').addEventListener('click', () => send('next'));
  $('#prevBtn').addEventListener('click', () => send('prev'));
  $('#back10Btn').addEventListener('click', () => {
    const pos = Math.max(0, (Number(state.status && state.status.position) || 0) - 10);
    send('seek', pos);
  });
  $('#fwd10Btn').addEventListener('click', () => {
    const pos = (Number(state.status && state.status.position) || 0) + 10;
    send('seek', pos);
  });

  const seekBar = $('#seekBar');
  seekBar.addEventListener('input', () => {
    state.draggingSeek = true;
    $('#timeNow').textContent = fmtTime(seekBar.value);
  });
  seekBar.addEventListener('change', async () => {
    await send('seek', Number(seekBar.value));
    state.draggingSeek = false;
  });

  const volumeBar = $('#volumeBar');
  volumeBar.addEventListener('input', () => {
    state.draggingVolume = true;
    $('#volumeValue').textContent = volumeBar.value;
  });
  volumeBar.addEventListener('change', async () => {
    await send('volume', Number(volumeBar.value));
    state.draggingVolume = false;
  });

  // ---------------- file browser ----------------
  async function loadFiles() {
    const browser = $('#fileBrowser');
    try {
      const data = await apiGet('/api/files');
      const files = data.files || [];
      if (!files.length) {
        browser.innerHTML = '<p class="empty">Tidak ada file media di ' + (data.dir || '-') + '</p>';
        return;
      }
      browser.innerHTML = '';
      files.forEach((f) => {
        const ext = (f.path.split('.').pop() || '?').slice(0, 4);
        const btn = document.createElement('button');
        btn.className = 'file-row';
        btn.innerHTML = `<span class="ext">${ext}</span><span class="fname">${f.path}</span><span class="fsize">${fmtBytes(f.size)}</span>`;
        btn.addEventListener('click', async () => {
          const r = await apiPost('/api/open', { file: f.path });
          if (r.ok) {
            toast('Diputar: ' + f.path.split('/').pop());
            setTimeout(poll, 600);
          }
        });
        browser.appendChild(btn);
      });
    } catch (err) {
      browser.innerHTML = '<p class="empty">Gagal memuat daftar file.</p>';
    }
  }

  $('#refreshFilesBtn').addEventListener('click', loadFiles);

  // ---------------- init ----------------
  poll();
  state.pollTimer = setInterval(poll, 2000);
  loadFiles();
})();
