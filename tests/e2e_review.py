# 2026-12-25 レビュー対応の確認：今日の記録・解き直し（段階を動かさない）・読み上げボタン・自己ベスト
import os, sys, subprocess, pathlib, atexit, time
from playwright.sync_api import sync_playwright
ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 8823
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
atexit.register(srv.terminate); time.sleep(0.8)
URL = os.environ.get("APP_URL") or f"http://127.0.0.1:{PORT}/index.html"
res = []
def check(n, c, d=""):
    res.append(bool(c)); print(("PASS " if c else "FAIL ") + n + (f" — {d}" if d else ""))
def btn(p, t): return p.get_by_role("button", name=t, exact=True)
CUR = "(()=>{const E=window.__eitango,s=E.S.session;return {pos:s.pos,p:E.index.puzzles.find(x=>x.id===s.ids[s.pos])}})()"
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    c = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, locale="ja-JP", timezone_id="Asia/Tokyo")
    p = c.new_page(); errs = []; p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(URL); p.wait_for_selector("text=シャッフルで遊ぶ（8問）")
    check("未プレイでは今日の記録を出さない", p.locator("[aria-label=今日の記録]").count() == 0)
    btn(p, "単語帳").click(); btn(p, "単語を追加").click(); btn(p, "リスト1（88行・メモ修正済み）").click()
    p.wait_for_selector("text=取り込みの確認"); p.locator("button", has_text="登録する").first.click(); p.wait_for_selector("text=取込報告")
    btn(p, "ホーム").click(); btn(p, "シャッフルで遊ぶ（8問）").click(); p.wait_for_selector(".ptype")
    n = p.evaluate("window.__eitango.S.session.ids.length")
    for i in range(n):
        q = p.evaluate(CUR)["p"]
        if i == 0 and q["type"] == "common":
            # 1問目が共通単語探しなら正解して得点を作る
            p.locator(".options button").filter(has_text=q["answers"][0]).first.click(); btn(p, "判定").click()
        else:
            btn(p, "スキップ").click(); btn(p, "表示する").click()
        p.wait_for_selector(".explain")
        if i == 0:
            check("解説の英文に読み上げボタン", p.locator(".explain button.speak").count() >= 1)
        p.locator(".actions button.primary").last.click()
    p.wait_for_selector("text=今回触れた意味")
    check("結果に正解数の要約", p.locator("text=問中").count() >= 1)
    retry_btn = p.locator("button", has_text="この問題を解き直す")
    check("再挑戦候補の解き直しボタン", retry_btn.count() == 1)
    before = p.evaluate("JSON.stringify(Object.fromEntries(Object.entries(window.__eitango.S.progress).map(([k,v])=>[k,[v.stage,v.due]])))")
    k = int(retry_btn.inner_text().split("（")[1].split("問")[0])
    retry_btn.click(); p.wait_for_selector(".ptype")
    check("解き直しは候補の問題数", p.evaluate("window.__eitango.S.session.ids.length") == k and p.evaluate("window.__eitango.S.session.practice") is True)
    for i in range(k):
        btn(p, "スキップ").click(); btn(p, "表示する").click(); p.wait_for_selector(".explain")
        p.locator(".actions button.primary").last.click()
    p.wait_for_selector("text=解き直しの結果")
    after = p.evaluate("JSON.stringify(Object.fromEntries(Object.entries(window.__eitango.S.progress).map(([k,v])=>[k,[v.stage,v.due]])))")
    check("解き直しで段階・期限が変わらない", before == after)
    eff = p.evaluate("[...new Set(Object.values(window.__eitango.S.session.results).flatMap(r=>r.changes.filter(c=>c.direct).map(c=>c.effect)))]")
    check("解き直しの直接記録は再挑戦扱い", all(e == "retry_in_round" for e in eff), str(eff))
    check("得点記録に解き直しの印", p.evaluate("window.__eitango.S.scoreLog.at(-1).practice") is True)
    btn(p, "ホームへ").click(); p.wait_for_selector("[aria-label=今日の記録]")
    today = p.locator("[aria-label=今日の記録]").inner_text()
    check("ホームに連続日数・今日の問題数", "1 日" in today and f"{n + k} / 8" in today, today.replace("\n", " ")[:80])
    btn(p, "単語の意味クイズ（4択・5問）").click()
    check("意味クイズに発音ボタン", p.locator("button.speak").count() == 1)
    check("JSエラーなし", not errs, "; ".join(errs)[:200])
    b.close()
print(f"{sum(res)}/{len(res)} passed")
