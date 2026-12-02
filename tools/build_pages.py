#!/usr/bin/env python3
"""GitHub Pages 公開用（インストール可能なオフラインアプリ）のビルド。ソリティア集の web/tools/pwa.py と同じ構成。

使い方: python3 tools/build_pages.py [出力ディレクトリ]（既定 dist/pages）
出力: index.html（単一HTML版＋manifest へのリンク）, manifest.webmanifest, sw.js, icon-192.png, icon-512.png,
      icon-maskable-512.png, .nojekyll, README.md
- sw.js のキャッシュ名は公開ファイルのハッシュ。中身が変わると新しい版として検知され、アプリに更新バーが出る。
- 初回インストールはすぐ有効。更新は利用者が［更新］を押すまで待つ（遊んでいる途中で切り替わらない）。
"""
import hashlib, json, pathlib, subprocess, sys
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "pages"
NAME, SHORT = "英単語シャッフルパズル", "単語パズル"
BG, THEME = "#f6f7f9", "#1f3a5f"


def icon(size, maskable=False):
    """3×3 のタイル（意味ルートの盤面）を描いたアイコン。maskable は安全領域（中央80%）に収める。"""
    im = Image.new("RGB", (size, size), THEME)
    d = ImageDraw.Draw(im)
    pad = size * (0.2 if maskable else 0.12)
    cell = (size - 2 * pad) / 3
    gap = cell * 0.14
    path = {(1, 0), (1, 1), (2, 1)}
    for r in range(3):
        for c in range(3):
            x, y = pad + c * cell + gap / 2, pad + r * cell + gap / 2
            d.rounded_rectangle([x, y, x + cell - gap, y + cell - gap], radius=cell * 0.18,
                                fill="#f2b544" if (r, c) in path else "#e8eef6")
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    single = OUT / "_single.html"
    subprocess.run([sys.executable, str(ROOT / "tools/build_single.py"), str(single)], check=True)
    html = single.read_text(encoding="utf-8")
    single.unlink()
    head = ('<link rel="manifest" href="manifest.webmanifest">\n'
            '<link rel="apple-touch-icon" href="icon-192.png">\n')
    assert '<meta name="theme-color"' in html
    html = html.replace('<meta name="theme-color" content="#1f3a5f">', '<meta name="theme-color" content="#1f3a5f">\n' + head, 1)
    (OUT / "index.html").write_text(html, encoding="utf-8")
    icon(192).save(OUT / "icon-192.png")
    icon(512).save(OUT / "icon-512.png")
    icon(512, maskable=True).save(OUT / "icon-maskable-512.png")
    manifest = {
        "name": NAME, "short_name": SHORT, "lang": "ja", "start_url": "./", "scope": "./", "id": "./",
        "display": "standalone", "orientation": "portrait", "background_color": BG, "theme_color": THEME,
        "icons": [
            {"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
            {"src": "icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
    }
    (OUT / "manifest.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    assets = ["index.html", "icon-192.png", "icon-512.png", "icon-maskable-512.png", "manifest.webmanifest"]
    h = hashlib.sha256()
    for a in assets:
        h.update((OUT / a).read_bytes())
    ver = h.hexdigest()[:12]
    sw = f"""// 英単語シャッフルパズルのオフライン用キャッシュ（tools/build_pages.py が生成。版＝公開ファイルのハッシュ）
const CACHE='eitango-{ver}',ASSETS={json.dumps(["./"] + assets)};
// ブラウザのHTTPキャッシュを通さずに取得し、新しい版に古いページが混ざらないようにする
// 初回インストールはすぐ有効。更新は画面の［更新］（ページからのメッセージ 'skip'）まで待つ
self.addEventListener('install',e=>{{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS.map(u=>new Request(u,{{cache:'reload'}})))).then(()=>{{if(!self.registration.active)return self.skipWaiting()}}))}});
self.addEventListener('message',e=>{{if(e.data==='skip')self.skipWaiting()}});
self.addEventListener('activate',e=>{{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('eitango-')&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))}});
// キャッシュ優先：通信を待たずに起動。ページ移動はキャッシュの index.html で応答
self.addEventListener('fetch',e=>{{if(e.request.method!=='GET')return;
 e.respondWith(caches.match(e.request,{{ignoreSearch:true}}).then(r=>r||(e.request.mode==='navigate'?caches.match('index.html'):fetch(e.request))))}});
"""
    (OUT / "sw.js").write_text(sw, encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    (OUT / "README.md").write_text(f"""# {NAME}

覚えたい英単語を、4形式のパズルと会話ショートドラマで学ぶアプリです。オフラインで遊べます。

- 遊ぶ: https://crownloach-cell.github.io/eitango/
- Chrome で開いて「アプリをインストール」（または「ホーム画面に追加」）すると、以後は通信なしで起動できます。
- 新しい版を公開すると、アプリの画面下に「新しいバージョンがあります」が出ます。［更新］で切り替わります。

このブランチ（gh-pages）は公開用のビルド結果です。ソースは main ブランチにあり、更新はここに上書きされます。
""", encoding="utf-8")
    print(f"{OUT}  version eitango-{ver}  index.html {len(html.encode()) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
