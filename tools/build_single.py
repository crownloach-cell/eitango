#!/usr/bin/env python3
"""単一HTML版のビルド：ソース（index.html・CSS・JSモジュール・data/・img/）を1つのHTMLにまとめる。

使い方: python3 tools/build_single.py [出力パス]（既定 dist/eitango.html）

- ESモジュールは小さなモジュールローダーで1つの通常スクリプトに結合（外部ファイル・data:/blob: スクリプトを使わない）
- data/ の JSON・TXT・CSV は文字列として埋め込み、fetch('data/...') をその場で返す
- 表情シートなどの画像は data: URI として埋め込む
- サービスワーカーとマニフェストは使わない（ファイル1つで通信なしに動くため）
"""
import base64, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "eitango.html"
ENTRY = "js/app.js"

IMPORT_RE = re.compile(r"^import\s+(.+?)\s+from\s+'([^']+)';[ \t]*$", re.M | re.S)
EXPORT_RE = re.compile(r"^export\s+(async\s+function|function|const|let|class)\s+([A-Za-z_$][\w$]*)", re.M)


def resolve(base, spec):
    return str((pathlib.PurePosixPath(base).parent / spec).as_posix()).replace("/./", "/")


def norm(path):
    parts = []
    for p in path.split("/"):
        if p == "..":
            parts.pop()
        elif p and p != ".":
            parts.append(p)
    return "/".join(parts)


def transform(path, src, embed_urls):
    imports, deps = [], []

    def imp(m):
        what, spec = m.group(1).strip(), m.group(2)
        dep = norm(resolve(path, spec))
        deps.append(dep)
        if what.startswith("* as "):
            return f"const {what[5:].strip()} = __req({json.dumps(dep)});"
        if what.startswith("{"):
            inner = what.strip("{} \n")
            items = [x.strip() for x in inner.split(",") if x.strip()]
            parts = [f"{a.split(' as ')[0].strip()}: {a.split(' as ')[1].strip()}" if " as " in a else a for a in items]
            return f"const {{ {', '.join(parts)} }} = __req({json.dumps(dep)});"
        raise SystemExit(f"{path}: 未対応の import 形式: {what}")

    body = IMPORT_RE.sub(imp, src)
    if re.search(r"^\s*(import|export)\s", body, re.M) and not EXPORT_RE.search(body):
        pass
    names = [m.group(2) for m in EXPORT_RE.finditer(body)]
    body = EXPORT_RE.sub(lambda m: f"{m.group(1)} {m.group(2)}", body)
    left = re.findall(r"^\s*(import|export)\b.*$", body, re.M)
    if left:
        raise SystemExit(f"{path}: 変換できない import/export が残っています: {left[:3]}")
    for url, data_uri in embed_urls.items():
        body = body.replace(f"'{url}'", f"'{data_uri}'")
    getters = ", ".join(f"get {n}() {{ return {n}; }}" for n in names)
    return deps, f"__def({json.dumps(path)}, function () {{\n'use strict';\n{body}\nreturn {{ {getters} }};\n}});\n"


def collect(entry, embed_urls):
    order, seen, mods = [], set(), {}

    def visit(p):
        if p in seen:
            return
        seen.add(p)
        src = (ROOT / p).read_text(encoding="utf-8")
        deps, code = transform(p, src, embed_urls)
        mods[p] = code
        for d in deps:
            visit(d)
        order.append(p)

    visit(entry)
    return [mods[p] for p in order], order


def data_uri(path):
    mime = {"webp": "image/webp", "png": "image/png", "jpg": "image/jpeg"}[path.suffix[1:]]
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def main():
    embed_urls = {"img/maya-sheet.webp": data_uri(ROOT / "img/maya-sheet.webp")}
    modules, order = collect(ENTRY, embed_urls)
    idx = json.loads((ROOT / "data/index.json").read_text(encoding="utf-8"))
    files = ["index.json"] + idx["packs"] + [l["file"] for l in idx["lists"]]
    embed = {f"data/{f}": (ROOT / "data" / f).read_text(encoding="utf-8") for f in files}
    css = (ROOT / "css/app.css").read_text(encoding="utf-8")
    icon = data_uri(ROOT / "icons/icon-192.png")

    loader = """
window.__EITANGO_SINGLE__ = true;
(function () {
  var E = window.__EITANGO_EMBED__;
  var orig = window.fetch ? window.fetch.bind(window) : null;
  window.fetch = function (u, o) {
    var k = String(u && u.url ? u.url : u).replace(/^\\.\\//, '').replace(/^.*?(data\\/)/, '$1').split('?')[0];
    if (Object.prototype.hasOwnProperty.call(E, k)) return Promise.resolve(new Response(E[k], { status: 200, headers: { 'Content-Type': k.slice(-5) === '.json' ? 'application/json' : 'text/plain' } }));
    return orig ? orig(u, o) : Promise.reject(new Error('offline'));
  };
})();
var __defs = {}, __cache = {};
function __def(p, f) { __defs[p] = f; }
function __req(p) { if (!(p in __cache)) { if (!__defs[p]) throw new Error('module not found: ' + p); __cache[p] = __defs[p](); } return __cache[p]; }
"""
    embed_js = "window.__EITANGO_EMBED__ = " + json.dumps(embed, ensure_ascii=False) + ";"
    bundle = "\n".join(modules) + f"\n__req({json.dumps(ENTRY)});\n"
    for name, text in [("embed", embed_js), ("bundle", bundle), ("loader", loader)]:
        if "</script" in text.lower():
            raise SystemExit(f"{name} に </script が含まれています")
    embed_js = embed_js.replace("</", "<\\/")

    html = (ROOT / "index.html").read_text(encoding="utf-8")
    html = html.replace('<link rel="manifest" href="manifest.webmanifest">\n', "")
    html = html.replace('<link rel="icon" href="icons/icon-192.png">', f'<link rel="icon" href="{icon}">')
    html = html.replace('<link rel="apple-touch-icon" href="icons/icon-192.png">\n', "")
    html = html.replace('<link rel="stylesheet" href="css/app.css">', f"<style>\n{css}\n</style>")
    html = html.replace('<script type="module" src="js/app.js"></script>',
                        f"<script>\n{embed_js}\n</script>\n<script>\n{loader}\n{bundle}\n</script>")
    assert "src=" not in re.sub(r'<link rel="icon"[^>]*>', "", html.split("<script>")[0]), "外部ファイル参照が残っています"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"{OUT}  {len(html.encode()) / 1024:.0f} KB  modules={len(order)}  data={len(embed)}")


if __name__ == "__main__":
    main()
