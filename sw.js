// オフライン用サービスワーカー：アプリ本体と同梱データをキャッシュ（cache-first）
const VERSION = 'v1.5.0-gemini-1-meaning-quiz-1';
const CACHE = 'eitango-' + VERSION;
const ASSETS = [
  './', './index.html', './manifest.webmanifest', './css/app.css',
  './js/app.js', './js/ui/dom.js', './js/ui/puzzles.js', './js/ui/drama.js', './js/drama/engine.js', './js/drama/script-rain.js', './img/maya-sheet.webp',
  './js/core/gemini.js', './js/core/rng.js', './js/core/judge.js', './js/core/packs.js', './js/core/progress.js',
  './js/core/select.js', './js/core/meaning-quiz.js', './js/core/importer.js', './js/core/backup.js', './js/core/storage.js',
  './data/index.json', './data/pack-list1-2-v1.json', './data/pack-batch2-v1.json', './data/pack-batch3-v1.json', './data/pack-batch4-v1.json', './data/pack-drama-rain-prep-v1.json', './data/drama-rain-words.csv', './data/user-list-1.txt', './data/user-list-2.txt', './data/memo-fixes-2026-11-19.csv', './data/user-list-3-toeic700.csv',
  './icons/icon-192.png', './icons/icon-512.png',
];
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k.startsWith('eitango-') && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});
self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;
  e.respondWith(
    caches.match(e.request, { ignoreSearch: true }).then((hit) => hit || fetch(e.request).then((res) => {
      if (res.ok && new URL(e.request.url).origin === location.origin) {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(e.request, copy));
      }
      return res;
    }))
  );
});
self.addEventListener('message', (e) => {
  if (e.data === 'status') {
    caches.open(CACHE).then(async (c) => {
      const keys = await c.keys();
      e.source.postMessage({ type: 'sw-status', version: VERSION, cached: keys.length, expected: ASSETS.length });
    });
  }
});
