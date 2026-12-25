"""GitHub Pages 公開版の確認：インストール条件（manifest・アイコン・SW）、オフライン起動、更新バー。
使い方: python3 tests/e2e_pages.py [dist/pages]
公開ディレクトリを一時フォルダにコピーして localhost で配信し、途中で中身を書き換えて「新しい版」を作る。
"""
import json, os, shutil, subprocess, sys, tempfile, time, pathlib, hashlib, re
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "pages"
tmp = pathlib.Path(tempfile.mkdtemp()) / "eitango"
shutil.copytree(SRC, tmp)
PORT = 8790
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=tmp.parent, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
import atexit; atexit.register(srv.terminate)
time.sleep(0.8)
URL = f"http://localhost:{PORT}/eitango/"
results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))
def btn(p, t): return p.get_by_role("button", name=t, exact=True)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, locale="ja-JP")
    pg = ctx.new_page(); errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector("text=シャッフルで遊ぶ（8問）")
    man = pg.evaluate("fetch('manifest.webmanifest').then(r => r.json())")
    check("manifest：standalone・アイコン3種（maskable含む）", man["display"] == "standalone" and len(man["icons"]) == 3 and any(i["purpose"] == "maskable" for i in man["icons"]))
    ok = pg.evaluate("navigator.serviceWorker.ready.then(r => !!r.active)")
    check("サービスワーカーが有効になる（初回はすぐ）", ok)
    pg.reload(); pg.wait_for_selector("text=シャッフルで遊ぶ（8問）")
    check("ページがSWの管理下", pg.evaluate("!!navigator.serviceWorker.controller"))
    check("初回は更新バーなし", pg.locator("#upd").count() == 0)
    # 単語を登録して記録を作る
    btn(pg, "単語帳").click(); btn(pg, "単語を追加").click(); btn(pg, "リスト1（88行・メモ修正済み）").click()
    pg.get_by_role("button", name="登録する（追加 88・更新 0）").click(); pg.wait_for_selector("text=取込報告")
    btn(pg, "ホーム").click()
    # オフライン起動
    ctx.set_offline(True)
    pg.reload(); pg.wait_for_selector("text=シャッフルで遊ぶ（8問）", timeout=8000)
    check("オフラインで起動・記録が残る", pg.evaluate("window.__eitango.S.words.length") == 88)
    btn(pg, "シャッフルで遊ぶ（8問）").click(); pg.wait_for_selector(".ptype")
    check("オフラインでラウンド開始", pg.evaluate("window.__eitango.S.session.ids.length") > 0)
    pg.get_by_role("button", name="ラウンドを中断してホームへ").click()
    btn(pg, "会話ドラマを開く").click(); btn(pg, "はじめる").click(); pg.wait_for_selector(".portrait")
    w = pg.evaluate("""() => new Promise(r => { const m = getComputedStyle(document.querySelector('.portrait')).backgroundImage.match(/^url\\("?(.*?)"?\\)$/); const i = new Image(); i.onload = () => r(i.naturalWidth); i.onerror = () => r(0); i.src = m[1]; })""")
    check("オフラインで会話ドラマの立ち絵", w == 1536)
    ctx.set_offline(False)
    pg.goto(URL); pg.wait_for_selector("text=シャッフルで遊ぶ（8問）")

    # 新しい版を公開（index.html と sw.js のハッシュを変える）
    idx = tmp / "index.html"
    idx.write_text(idx.read_text().replace("</body>", "<!-- v2 -->\n</body>"))
    sw = (tmp / "sw.js").read_text()
    newhash = hashlib.sha256(idx.read_bytes()).hexdigest()[:12]
    (tmp / "sw.js").write_text(re.sub(r"eitango-[0-9a-f]{12}", "eitango-" + newhash, sw, count=1))
    if os.environ.get("REOPEN"):
        # アプリを開き直したとき（ページ移動）に新しい版を見つける
        pg.goto(URL); pg.wait_for_selector("text=シャッフルで遊ぶ（8問）")
    # 開いたままのアプリが新しい版を見つける（visibilitychange・1時間ごとの確認と同じ reg.update()）
    st = pg.evaluate("""async () => { const r = await navigator.serviceWorker.getRegistration(); try { await r.update(); } catch (e) { return 'update error ' + e; }
      await new Promise(res => setTimeout(res, 1500));
      const k = await caches.keys(); const t = await (await fetch('sw.js', { cache: 'no-store' })).text();
      return JSON.stringify({ keys: k, swNow: (t.match(/eitango-[0-9a-f]{12}/) || [])[0], installing: r.installing && r.installing.state, waiting: r.waiting && r.waiting.state, active: r.active && r.active.state, bar: !!document.getElementById('upd') }); }""")
    try:
        pg.wait_for_selector("#upd", timeout=10000)
        check("新しい版を検知して更新バーを表示", "新しいバージョンがあります" in pg.locator("#upd").inner_text())
    except Exception as e:
        check("新しい版を検知して更新バーを表示", False, str(e)[:100])
    pg.screenshot(path="/tmp/pages_update_bar.png")
    old_cache = pg.evaluate("caches.keys()")
    with pg.expect_navigation(timeout=15000):
        btn(pg, "更新").click()
    pg.wait_for_selector("text=シャッフルで遊ぶ（8問）"); pg.wait_for_timeout(1000)
    keys = pg.evaluate("caches.keys()")
    check("［更新］で新しい版に切り替わり、古いキャッシュを削除", keys == ["eitango-" + newhash] and "<!-- v2 -->" in pg.content(), f"{old_cache} -> {keys}")
    check("更新後も記録が残る", pg.evaluate("window.__eitango.S.words.length") == 88)
    check("更新後はバーなし", pg.locator("#upd").count() == 0)
    check("JSエラーなし", not errs, "; ".join(errs[:3]))
    b.close()
srv.terminate()
failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
