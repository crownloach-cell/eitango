// 英単語シャッフルパズルのオフライン用キャッシュ（tools/build_pages.py が生成。版＝公開ファイルのハッシュ）
const CACHE='eitango-2b320e45aa37',ASSETS=["./", "index.html", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "manifest.webmanifest"];
// ブラウザのHTTPキャッシュを通さずに取得し、新しい版に古いページが混ざらないようにする
// 初回インストールはすぐ有効。更新は画面の［更新］（ページからのメッセージ 'skip'）まで待つ
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS.map(u=>new Request(u,{cache:'reload'})))).then(()=>{if(!self.registration.active)return self.skipWaiting()}))});
self.addEventListener('message',e=>{if(e.data==='skip')self.skipWaiting()});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('eitango-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
// キャッシュ優先：通信を待たずに起動。ページ移動はキャッシュの index.html で応答
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;
 e.respondWith(caches.match(e.request,{ignoreSearch:true}).then(r=>r||(e.request.mode==='navigate'?caches.match('index.html'):fetch(e.request))))});
