// Page script. Data loading, search, entry grouping, speech and the offline copy live in ../../core,
// shared with https://skypedia.top/tu-dien.
import { createDictionary, fold } from '../../core/dictionary.js';
import { groupSenses, markHeadword, pronunciations } from '../../core/entry.js';
import { createOfflineStore } from '../../core/offline.js';
import * as speech from '../../core/speech.js';

const config = JSON.parse(document.getElementById('app-config').textContent);
const offline = createOfflineStore({ baseUrl: config.data });
const dict = createDictionary({ baseUrl: config.data, fetch: offline.fetch });
const $ = (id) => document.getElementById(id);

const form = $('search');
const input = $('q');
const clearBtn = $('clear');
const list = $('suggestions');
const statusEl = $('status');
const result = $('result');
const intro = $('intro');
const baseTitle = document.title;
const coarsePointer = matchMedia('(pointer: coarse)').matches;

// ---------------------------------------------------------------------------
// Small DOM helper: h('p', { class: 'x' }, 'text', child)
function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? '' : v);
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    el.append(c instanceof Node ? c : String(c));
  }
  return el;
}

const icon = (path) => {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('aria-hidden', 'true');
  svg.innerHTML = path;
  return svg;
};
const SPEAKER = '<path d="M4 9v6h4l5 4V5L8 9H4z" fill="currentColor"/><path d="M16 8.5a5 5 0 0 1 0 7M18.5 6a8.5 8.5 0 0 1 0 12" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>';

// ---------------------------------------------------------------------------
// Interface strings written by the script. The language is the one chosen on
// the page (data-lang on <html>), so the same keys serve both languages.
const STR = {
  vi: {
    placeholder: 'Tra cứu từ hoặc cụm từ tiếng Anh…',
    searching: 'Đang tra cứu…',
    loading: 'Đang tải từ điển…',
    related: (w) => `Cụm từ bắt đầu bằng “${w}”`,
    notFound: (q) => `Không có mục từ “${q}”`,
    notFoundDesc: 'Không tìm thấy từ này trong từ điển.',
    didYouMean: 'Có phải bạn muốn tìm:',
    checkSpelling: 'Hãy kiểm tra lại chính tả hoặc thử một từ ngắn hơn.',
    offlineTitle: 'Bạn đang ngoại tuyến',
    loadFailTitle: 'Không thể tải từ điển',
    offlineHint: 'Hãy kết nối internet, hoặc tải từ điển để dùng ngoại tuyến khi đang có mạng.',
    loadFailHint: 'Vui lòng kiểm tra kết nối và thử lại.',
    tryAgain: 'Thử lại',
    listen: 'Nghe',
    listenWord: (w) => `Nghe “${w}”`,
    listenAccent: (w, accent) => `Nghe “${w}” giọng ${accent}`,
    british: 'Anh (UK)',
    american: 'Mỹ (US)',
    switchTheme: (next) => (next === 'dark' ? 'Chuyển sang giao diện tối' : 'Chuyển sang giao diện sáng'),
    titleMeaning: 'nghĩa tiếng Việt',
    offlineReady: (size) => `Đã sẵn sàng dùng ngoại tuyến. Từ điển (${size}) đã được lưu trên thiết bị này, nên tra cứu vẫn hoạt động khi không có internet.`,
    offlinePrompt: (download, size) => `Tải toàn bộ từ điển một lần (khoảng ${download} tải về, ${size} trên thiết bị) để tra cứu khi không có internet. Chưa tải gì cho đến khi bạn chọn.`,
    downloading: (pct) => `Đang tải… ${pct}%`,
    downloadFailed: (msg) => `Tải thất bại (${msg}). Vui lòng thử lại.`,
  },
  en: {
    placeholder: 'Look up an English word or phrase…',
    searching: 'Searching…',
    loading: 'Loading dictionary…',
    related: (w) => `Expressions starting with “${w}”`,
    notFound: (q) => `No entry for “${q}”`,
    notFoundDesc: 'This word is not in the dictionary.',
    didYouMean: 'Did you mean:',
    checkSpelling: 'Check the spelling, or try a shorter word.',
    offlineTitle: 'You are offline',
    loadFailTitle: 'The dictionary could not be loaded',
    offlineHint: 'Reconnect to the internet, or download the dictionary for offline use while you are online.',
    loadFailHint: 'Please check your connection and try again.',
    tryAgain: 'Try again',
    listen: 'Listen',
    listenWord: (w) => `Listen to “${w}”`,
    listenAccent: (w, accent) => `Listen to “${w}” in ${accent} English`,
    british: 'British',
    american: 'American',
    switchTheme: (next) => `Switch to ${next} theme`,
    titleMeaning: 'Vietnamese meaning',
    offlineReady: (size) => `Offline ready. The dictionary (${size}) is stored on this device, so look-ups work without an internet connection.`,
    offlinePrompt: (download, size) => `Download the full dictionary once (about ${download} download, ${size} on your device) to look up words without an internet connection. Nothing is downloaded until you choose to.`,
    downloading: (pct) => `Downloading… ${pct}%`,
    downloadFailed: (msg) => `Download failed (${msg}). Please try again.`,
  },
};
const lang = () => (document.documentElement.dataset.lang === 'en' ? 'en' : 'vi');
const tr = (key, ...args) => {
  const v = STR[lang()][key];
  return typeof v === 'function' ? v(...args) : v;
};
let currentQuery = null; // query shown in the result pane; re-run when the language changes
let refreshOffline = null; // redraws the offline box text
let offlineBusy = false; // a download is running

// ---------------------------------------------------------------------------
// Status line and database loading

function setStatus(text, kind = '') {
  statusEl.textContent = text || '';
  statusEl.dataset.kind = kind;
}

let indexLoaded = false;
function ensureDictionary() {
  return dict.ready().then(() => {
    indexLoaded = true;
  });
}

// ---------------------------------------------------------------------------
// Autocomplete

let suggestions = [];
let active = -1;
let suggestSeq = 0;
let debounceTimer = 0;

function closeList() {
  list.hidden = true;
  list.replaceChildren();
  suggestions = [];
  active = -1;
  input.setAttribute('aria-expanded', 'false');
  input.removeAttribute('aria-activedescendant');
}

function renderList(items, typed) {
  suggestions = items;
  active = -1;
  input.removeAttribute('aria-activedescendant');
  if (!items.length) return closeList();
  const n = fold(typed).length;
  list.replaceChildren(
    ...items.map((word, i) =>
      h('li', {
        id: `sug-${i}`,
        role: 'option',
        'aria-selected': 'false',
        onmousedown: (e) => e.preventDefault(),
        onclick: () => search(word),
      }, h('strong', null, word.slice(0, n)), word.slice(n)),
    ),
  );
  list.hidden = false;
  input.setAttribute('aria-expanded', 'true');
}

function highlight(i) {
  const items = list.children;
  if (!items.length) return;
  active = (i + items.length) % items.length;
  [...items].forEach((li, j) => li.setAttribute('aria-selected', String(j === active)));
  input.setAttribute('aria-activedescendant', items[active].id);
  items[active].scrollIntoView({ block: 'nearest' });
}

async function updateSuggestions() {
  const typed = input.value;
  const seq = ++suggestSeq;
  if (!fold(typed)) return closeList();
  try {
    const items = await dict.suggest(typed, 8);
    if (seq === suggestSeq && input.value === typed) renderList(items, typed);
  } catch {
    if (seq === suggestSeq) closeList();
  }
}

input.addEventListener('input', () => {
  clearBtn.hidden = !input.value;
  clearTimeout(debounceTimer);
  debounceTimer = setTimeout(updateSuggestions, 80);
});

input.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') {
    e.preventDefault();
    if (list.hidden) updateSuggestions();
    else highlight(active + 1);
  } else if (e.key === 'ArrowUp') {
    if (list.hidden) return;
    e.preventDefault();
    highlight(active - 1);
  } else if (e.key === 'Escape') {
    if (!list.hidden) {
      e.preventDefault();
      closeList();
    }
  } else if (e.key === 'Enter' && active >= 0 && suggestions[active]) {
    e.preventDefault();
    search(suggestions[active]);
  }
});

input.addEventListener('blur', () => setTimeout(closeList, 100));
for (const ev of ['focus', 'pointerenter', 'touchstart']) {
  input.addEventListener(ev, () => ensureDictionary().catch(() => {}), { once: true, passive: true });
}

form.addEventListener('submit', (e) => {
  e.preventDefault();
  if (fold(input.value)) search(input.value);
});

clearBtn.addEventListener('click', () => {
  input.value = '';
  clearBtn.hidden = true;
  closeList();
  input.focus();
});

// ---------------------------------------------------------------------------
// Entry rendering

/** Example sentence with occurrences of the headword emphasised. */
function exampleNode(text, word) {
  return h('p', { class: 'ex', lang: 'en' }, markHeadword(text, word).map((part) => (part.hit ? h('b', null, part.text) : part.text)));
}

function speakButtons(word) {
  const wrap = h('div', { class: 'speak', 'data-word': word });
  fillSpeakButtons(wrap);
  return wrap;
}

function fillSpeakButtons(wrap) {
  const word = wrap.dataset.word;
  wrap.replaceChildren(
    ...speech.accents().map((a) =>
      h('button', {
        type: 'button',
        class: 'speak-btn',
        'aria-label': a.id === 'EN' ? tr('listenWord', word) : tr('listenAccent', word, tr(a.id === 'UK' ? 'british' : 'american')),
        onclick: () => speech.speak(word, a.voice),
      }, icon(SPEAKER), a.id === 'EN' ? tr('listen') : a.id),
    ),
  );
}
speech.onVoicesChanged(() => result.querySelectorAll('.speak').forEach(fillSpeakButtons));

function wordLink(word) {
  const href = `?${new URLSearchParams({ q: word })}`;
  return h('a', {
    href,
    onclick: (e) => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
      e.preventDefault();
      search(word);
      window.scrollTo({ top: 0 });
    },
  }, word);
}

function renderEntry(entry) {
  const prons = pronunciations(entry).map((p) =>
    h('span', { class: 'pron' },
      p.label ? h('span', { class: 'region', title: p.region }, p.label) : null,
      h('span', { class: 'ipa' }, p.ipa)),
  );

  return h('article', { class: 'entry' },
    h('header', { class: 'entry-head' },
      h('h2', { class: 'hw', lang: 'en' }, entry.word),
      prons.length ? h('div', { class: 'prons' }, prons) : null,
      speakButtons(entry.word),
    ),
    groupSenses(entry).map((g) =>
      h('section', { class: 'pos-group' },
        h('h3', { class: 'pos' }, g.en, g.vi ? h('span', { lang: 'vi' }, g.vi) : null),
        h('ol', { class: 'senses' },
          g.senses.map((s) =>
            h('li', null,
              h('p', { class: 'def', lang: 'vi' }, s.d, s.sp ? h('span', { class: 'subpos' }, ` (${s.sp})`) : null),
              s.e ? exampleNode(s.e, entry.word) : null,
            ),
          ),
        ),
      ),
    ),
  );
}

// ---------------------------------------------------------------------------
// Search and navigation

let searchSeq = 0;

function showIntro(show) {
  intro.hidden = !show;
  document.body.classList.toggle('has-result', !show);
}

async function search(text, { push = true } = {}) {
  const query = text.trim().replace(/\s+/g, ' ');
  currentQuery = query;
  const seq = ++searchSeq;
  clearTimeout(debounceTimer);
  suggestSeq++;
  closeList();
  input.value = query;
  clearBtn.hidden = !query;
  if (coarsePointer) input.blur();

  if (push) {
    const url = `?${new URLSearchParams({ q: query })}`;
    if (new URLSearchParams(location.search).get('q') !== query) history.pushState({ q: query }, '', url);
  }
  document.title = `${query} – ${tr('titleMeaning')} | ${baseTitle.split(' | ')[0]}`;
  showIntro(false);
  result.setAttribute('aria-busy', 'true');
  setStatus(tr(indexLoaded ? 'searching' : 'loading'), 'busy');

  try {
    await ensureDictionary();
    const entries = await dict.lookup(query);
    if (seq !== searchSeq) return;
    if (entries.length) {
      const nodes = entries.map(renderEntry);
      result.replaceChildren(...nodes);
      setStatus('');
      const more = await dict.related(entries[0].word);
      if (seq !== searchSeq) return;
      if (more.length) {
        result.append(
          h('section', { class: 'related' },
            h('h3', null, tr('related', entries[0].word)),
            h('ul', null, more.map((w) => h('li', null, wordLink(w))))),
        );
      }
    } else {
      const alts = await dict.alternatives(query);
      if (seq !== searchSeq) return;
      result.replaceChildren(
        h('div', { class: 'notfound' },
          h('h2', null, tr('notFound', query)),
          h('p', null, tr('notFoundDesc')),
          alts.length
            ? [h('p', null, tr('didYouMean')), h('ul', { class: 'alts' }, alts.map((w) => h('li', null, wordLink(w))))]
            : h('p', null, tr('checkSpelling')),
        ),
      );
      setStatus('');
    }
  } catch (err) {
    if (seq !== searchSeq) return;
    console.error(err);
    const offlineNow = !navigator.onLine;
    result.replaceChildren(
      h('div', { class: 'notfound' },
        h('h2', null, offlineNow ? tr('offlineTitle') : tr('loadFailTitle')),
        h('p', null, offlineNow ? tr('offlineHint') : tr('loadFailHint')),
        h('button', { type: 'button', class: 'btn', onclick: () => search(query, { push: false }) }, tr('tryAgain')),
      ),
    );
    setStatus('');
  } finally {
    if (seq === searchSeq) result.removeAttribute('aria-busy');
  }
}

function showHome() {
  searchSeq++;
  currentQuery = null;
  input.value = '';
  clearBtn.hidden = true;
  result.replaceChildren();
  document.title = baseTitle;
  setStatus('');
  showIntro(true);
}

function route() {
  const q = new URLSearchParams(location.search).get('q');
  if (q && q.trim()) search(q, { push: false });
  else showHome();
}

window.addEventListener('popstate', route);

// Example links in the static page content
document.addEventListener('click', (e) => {
  const a = e.target.closest('a[data-q]');
  if (!a || e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0) return;
  e.preventDefault();
  search(a.dataset.q);
  window.scrollTo({ top: 0 });
});

// ---------------------------------------------------------------------------
// Theme

const themeBtn = $('theme');
function currentTheme() {
  return document.documentElement.dataset.theme
    || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
}
function syncThemeButton() {
  const next = currentTheme() === 'dark' ? 'light' : 'dark';
  themeBtn.setAttribute('aria-label', tr('switchTheme', next));
  themeBtn.title = tr('switchTheme', next);
}
themeBtn.addEventListener('click', () => {
  const next = currentTheme() === 'dark' ? 'light' : 'dark';
  document.documentElement.dataset.theme = next;
  try { localStorage.setItem('theme', next); } catch { /* storage unavailable */ }
  syncThemeButton();
});
matchMedia('(prefers-color-scheme: dark)').addEventListener('change', syncThemeButton);
syncThemeButton();

// ---------------------------------------------------------------------------
// Language of the home page (Vietnamese by default). CSS shows only the copy
// marked data-lang="vi" or data-lang="en"; the initial value is set in <head>.

function setLang(next) {
  document.documentElement.dataset.lang = next;
  input.placeholder = tr('placeholder');
  for (const el of document.querySelectorAll('[data-vi-label]')) {
    el.setAttribute('aria-label', next === 'en' ? el.dataset.enLabel : el.dataset.viLabel);
  }
  for (const el of document.querySelectorAll('[data-vi-title]')) {
    el.title = next === 'en' ? el.dataset.enTitle : el.dataset.viTitle;
  }
  for (const b of document.querySelectorAll('[data-set-lang]')) {
    b.setAttribute('aria-pressed', String(b.dataset.setLang === next));
  }
  try { localStorage.setItem('lang', next); } catch { /* storage unavailable */ }
  syncThemeButton();
  if (refreshOffline && !offlineBusy) refreshOffline();
  // Re-render the open result so its messages follow the new language too.
  const typed = input.value.trim();
  if (currentQuery && (!typed || typed === currentQuery)) search(currentQuery, { push: false });
}
for (const b of document.querySelectorAll('[data-set-lang]')) {
  b.addEventListener('click', () => setLang(b.dataset.setLang));
}
setLang(document.documentElement.dataset.lang === 'en' ? 'en' : 'vi');

// ---------------------------------------------------------------------------
// Offline download

const mb = (bytes) => `${(bytes / 1048576).toFixed(1)} MB`;
const LEGACY_CACHE = 'evd-db'; // the offline copy of the former SQLite version

async function initOffline() {
  const box = $('offline');
  if (!offline.supported) return;
  const text = $('offline-text');
  const btn = $('offline-btn');
  const removeBtn = $('offline-remove');
  const progress = $('offline-progress');
  box.hidden = false;
  await navigator.serviceWorker.register(config.sw).catch((err) => console.warn('Service worker registration failed:', err));

  const refresh = async () => {
    const copy = await offline.downloaded().catch(() => null);
    const done = Boolean(copy) && copy.version === config.dataVersion;
    btn.hidden = done;
    removeBtn.hidden = !copy;
    progress.hidden = true;
    btn.disabled = false;
    text.textContent = done
      ? tr('offlineReady', mb(config.dataBytes))
      : tr('offlinePrompt', mb(config.dataGzipBytes), mb(config.dataBytes));
    box.dataset.ready = String(done);
  };
  refreshOffline = refresh;

  const download = async () => {
    btn.disabled = true;
    progress.hidden = false;
    progress.value = 0;
    offlineBusy = true;
    try {
      await offline.download({
        shell: config.shell,
        shellCache: `evd-shell-${config.version}`,
        onProgress: (done, total) => {
          progress.value = Math.round((done / total) * 100);
          text.textContent = tr('downloading', progress.value);
        },
      });
      await caches.delete(LEGACY_CACHE);
    } catch (err) {
      console.error(err);
      offlineBusy = false;
      await refresh();
      text.textContent = tr('downloadFailed', err.message);
      return;
    }
    offlineBusy = false;
    await refresh();
  };
  btn.addEventListener('click', download);

  removeBtn.addEventListener('click', async () => {
    await offline.remove();
    await caches.delete(LEGACY_CACHE);
    await refresh();
  });

  await refresh();
  // Someone who had downloaded the former format asked for offline use: fetch the new copy once.
  if ((await caches.has(LEGACY_CACHE)) && navigator.onLine && !navigator.connection?.saveData) await download();
}

function connectivity() {
  document.body.classList.toggle('is-offline', !navigator.onLine);
  $('net').hidden = navigator.onLine;
}
window.addEventListener('online', connectivity);
window.addEventListener('offline', connectivity);

// ---------------------------------------------------------------------------
// Start

connectivity();
route();
if (!location.search && !coarsePointer) input.focus({ preventScroll: true });
initOffline();
