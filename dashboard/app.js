/* Dapur Dashboard - jam & cuaca */
(function () {
  'use strict';

  const DAYS = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'];
  const MONTHS = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];
  const STORE_KEY = 'dashCity';
  const DEFAULT_CITY = { name: 'Jakarta', admin1: 'DKI Jakarta', country: 'Indonesia', latitude: -6.2088, longitude: 106.8456 };

  const $ = (sel) => document.querySelector(sel);
  const pad = (n) => String(n).padStart(2, '0');

  // ---------- cuaca: kode WMO -> ikon & deskripsi ----------
  const WEATHER = {
    0: ['Cerah', '☀️'],
    1: ['Cerah berawan', '🌤️'],
    2: ['Berawan sebagian', '⛅'],
    3: ['Mendung', '☁️'],
    45: ['Kabut', '🌫️'], 48: ['Kabut beku', '🌫️'],
    51: ['Gerimis ringan', '🌦️'], 53: ['Gerimis', '🌦️'], 55: ['Gerimis lebat', '🌧️'],
    56: ['Gerimis beku', '🌧️'], 57: ['Gerimis beku lebat', '🌧️'],
    61: ['Hujan ringan', '🌦️'], 63: ['Hujan', '🌧️'], 65: ['Hujan lebat', '🌧️'],
    66: ['Hujan beku', '🌧️'], 67: ['Hujan beku lebat', '🌧️'],
    71: ['Salju ringan', '🌨️'], 73: ['Salju', '🌨️'], 75: ['Salju lebat', '❄️'], 77: ['Butiran salju', '🌨️'],
    80: ['Hujan lokal', '🌦️'], 81: ['Hujan lokal lebat', '🌧️'], 82: ['Hujan lokal sangat lebat', '⛈️'],
    85: ['Hujan salju', '🌨️'], 86: ['Hujan salju lebat', '❄️'],
    95: ['Badai petir', '⛈️'], 96: ['Badai petir + hujan es', '⛈️'], 99: ['Badai petir hebat', '⛈️'],
  };
  function weatherInfo(code) {
    return WEATHER[code] || ['Cuaca tak dikenal', '🌡️'];
  }

  // ---------- lokasi ----------
  function loadCity() {
    try {
      const raw = localStorage.getItem(STORE_KEY);
      if (raw) return JSON.parse(raw);
    } catch (err) { /* diabaikan */ }
    return DEFAULT_CITY;
  }
  function saveCity(city) {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(city)); } catch (err) { /* diabaikan */ }
  }

  let city = loadCity();

  // ---------- jam ----------
  function daypart(hour) {
    if (hour < 4) return 'MALAM';
    if (hour < 10) return 'PAGI';
    if (hour < 15) return 'SIANG';
    if (hour < 18) return 'SORE';
    return 'MALAM';
  }

  function tickClock() {
    const now = new Date();
    $('#h').textContent = pad(now.getHours());
    $('#m').textContent = pad(now.getMinutes());
    $('#daypart').textContent = daypart(now.getHours());
    $('#date').textContent = DAYS[now.getDay()] + ', ' + now.getDate() + ' ' + MONTHS[now.getMonth()] + ' ' + now.getFullYear();
  }

  // ---------- cuaca ----------
  function setStatus(text, isError) {
    const el = $('#statusText');
    el.textContent = text;
    el.className = isError ? 'err' : '';
  }

  function fmtUpdated(d) {
    return 'diperbarui ' + pad(d.getHours()) + ':' + pad(d.getMinutes());
  }

  async function loadWeather() {
    setStatus('memuat cuaca…');
    const params = new URLSearchParams({
      latitude: city.latitude,
      longitude: city.longitude,
      current: 'temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m',
      hourly: 'temperature_2m,weather_code',
      daily: 'temperature_2m_max,temperature_2m_min,weather_code',
      timezone: 'auto',
      forecast_days: '3',
    });

    try {
      const res = await fetch('https://api.open-meteo.com/v1/forecast?' + params.toString(), { cache: 'no-store' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      renderWeather(data);
      const now = new Date();
      $('#updatedAt').textContent = fmtUpdated(now);
      setStatus('terhubung');
    } catch (err) {
      setStatus('cuaca gagal dimuat - periksa internet (jam tetap jalan)', true);
    }
  }

  function renderWeather(data) {
    const cur = data.current || {};
    const [desc, icon] = weatherInfo(cur.weather_code);
    $('#wIcon').textContent = icon;
    $('#wTemp').textContent = Math.round(cur.temperature_2m);
    $('#wDesc').textContent = desc;
    $('#wMeta').innerHTML =
      `<span>terasa ${Math.round(cur.apparent_temperature)}°</span>` +
      `<span>lembap ${cur.relative_humidity_2m}%</span>` +
      `<span>angin ${Math.round(cur.wind_speed_10m)} km/j</span>`;
    $('#cityLabel').textContent = [city.name, city.admin1].filter(Boolean).join(', ');

    // strip per jam: 8 jam ke depan
    const hourly = data.hourly || {};
    const hoursEl = $('#hours');
    hoursEl.innerHTML = '';
    if (hourly.time) {
      const now = new Date();
      const nowKey = pad(now.getHours()) + ':00';
      let startIdx = hourly.time.findIndex((t) => t.slice(11, 16) >= nowKey && t.slice(0, 10) === toLocalDate(now));
      if (startIdx < 0) startIdx = 0;
      for (let i = startIdx; i < Math.min(startIdx + 8, hourly.time.length); i++) {
        const h = Number(hourly.time[i].slice(11, 13));
        const [, hIcon] = weatherInfo(hourly.weather_code[i]);
        const isNow = i === startIdx;
        hoursEl.insertAdjacentHTML('beforeend', `
          <div class="hour-cell${isNow ? ' now' : ''}">
            <div class="h-time">${isNow ? 'SEKARANG' : pad(h) + ':00'}</div>
            <div class="h-icon">${hIcon}</div>
            <div class="h-temp">${Math.round(hourly.temperature_2m[i])}°</div>
          </div>`);
      }
    }

    // strip 3 hari
    const daily = data.daily || {};
    const daysEl = $('#days');
    daysEl.innerHTML = '';
    if (daily.time) {
      for (let i = 0; i < daily.time.length; i++) {
        const d = new Date(daily.time[i] + 'T12:00:00');
        const [, dIcon] = weatherInfo(daily.weather_code[i]);
        const dayName = i === 0 ? 'Hari ini' : (i === 1 ? 'Besok' : DAYS[d.getDay()]);
        daysEl.insertAdjacentHTML('beforeend', `
          <div class="day-cell">
            <span class="d-icon">${dIcon}</span>
            <span class="d-info">
              <span class="d-name">${dayName}</span><br>
              <span class="d-range"><b>${Math.round(daily.temperature_2m_max[i])}°</b> / ${Math.round(daily.temperature_2m_min[i])}°</span>
            </span>
          </div>`);
      }
    }
  }

  function toLocalDate(d) {
    return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
  }

  // ---------- dialog ganti kota ----------
  const dialog = $('#cityDialog');
  $('#wCity').addEventListener('click', () => {
    $('#cityInput').value = '';
    $('#cityResults').innerHTML = '';
    dialog.showModal();
  });

  async function searchCity() {
    const query = $('#cityInput').value.trim();
    const results = $('#cityResults');
    if (!query) return;
    results.innerHTML = '<p style="color:var(--muted)">Mencari…</p>';
    try {
      const url = 'https://geocoding-api.open-meteo.com/v1/search?name=' + encodeURIComponent(query) + '&count=6&language=id&format=json';
      const res = await fetch(url);
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      const list = data.results || [];
      if (!list.length) {
        results.innerHTML = '<p style="color:var(--muted)">Kota tidak ditemukan.</p>';
        return;
      }
      results.innerHTML = '';
      list.forEach((item) => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'city-result';
        btn.innerHTML = `${item.name}<small>${[item.admin1, item.country].filter(Boolean).join(' · ')}</small>`;
        btn.addEventListener('click', () => {
          city = { name: item.name, admin1: item.admin1 || '', country: item.country || '', latitude: item.latitude, longitude: item.longitude };
          saveCity(city);
          dialog.close();
          loadWeather();
        });
        results.appendChild(btn);
      });
    } catch (err) {
      results.innerHTML = '<p style="color:var(--muted)">Gagal mencari kota (periksa internet).</p>';
    }
  }

  $('#citySearchBtn').addEventListener('click', searchCity);
  $('#cityInput').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') { e.preventDefault(); searchCity(); }
  });

  // ---------- idle: sembunyikan kursor (kiosk) ----------
  let idleTimer = null;
  function onActivity() {
    document.body.style.cursor = 'default';
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => { document.body.style.cursor = 'none'; }, 4000);
  }
  ['mousemove', 'touchstart', 'keydown', 'click'].forEach((ev) => document.addEventListener(ev, onActivity, { passive: true }));

  // ---------- init ----------
  tickClock();
  setInterval(tickClock, 1000);
  loadWeather();
  setInterval(loadWeather, 10 * 60 * 1000);
  onActivity();
})();
