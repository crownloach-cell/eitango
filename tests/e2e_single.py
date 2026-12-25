"""単一HTML版の追加確認：戻るボタン、IndexedDB が使えない環境での localStorage 保存。
使い方: python3 tests/e2e_single.py [dist/eitango.html]
"""
import sys, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
HTML = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "dist" / "eitango.html"
URL = "file://" + str(HTML.resolve())
results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond))); print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))
def btn(page, t): return page.get_by_role("button", name=t, exact=True)

with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    # 1) 戻るボタン
    ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True)
    pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    ctx.set_offline(True)
    pg.goto(URL); pg.wait_for_selector("text=シャッフルで遊ぶ（8問）")
    btn(pg, "単語帳").click(); pg.wait_for_selector("text=単語を追加")
    pg.go_back(); pg.wait_for_timeout(300)
    check("戻る：単語帳→ホーム", pg.locator("text=シャッフルで遊ぶ（8問）").count() == 1)
    btn(pg, "データ").click(); pg.wait_for_selector("text=バックアップ")
    pg.go_back(); pg.wait_for_timeout(300)
    check("戻る：データ→ホーム", pg.locator("text=シャッフルで遊ぶ（8問）").count() == 1)
    pg.go_back(); pg.wait_for_timeout(300)
    check("戻る（ホーム）：終了の確認", pg.locator("text=アプリを終了しますか？").count() == 1)
    btn(pg, "キャンセル").click(); pg.wait_for_timeout(200)
    check("キャンセルでアプリに残る", pg.locator("text=シャッフルで遊ぶ（8問）").count() == 1)
    btn(pg, "会話ドラマを開く").click(); btn(pg, "はじめる").click(); btn(pg, "はじめる").click(); pg.wait_for_selector("button.choice")
    pg.go_back(); pg.wait_for_timeout(300)
    check("戻る：会話ドラマ→ホーム（続きから）", pg.locator("text=続きから（ターン 1/7）").count() == 1)
    check("通信なし・JSエラーなし", not errs, "; ".join(errs[:3]))
    ctx.close()

    # 2) IndexedDB が使えない環境 → localStorage に保存して再読み込み後も残る
    ctx = b.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True)
    ctx.add_init_script("Object.defineProperty(window, 'indexedDB', { value: undefined, configurable: true });")
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_selector("text=シャッフルで遊ぶ（8問）")
    check("IndexedDBなし：メモリ保存の警告が出ない", pg.locator("text=閉じると記録が消えます").count() == 0)
    btn(pg, "単語帳").click(); btn(pg, "単語を追加").click(); pg.wait_for_selector("text=リスト1（88行・メモ修正済み）")
    btn(pg, "リスト1（88行・メモ修正済み）").click(); pg.get_by_role("button", name="登録する（追加 88・更新 0）").click(); pg.wait_for_selector("text=取込報告")
    btn(pg, "ホーム").click(); btn(pg, "シャッフルで遊ぶ（8問）").click(); pg.wait_for_selector(".ptype")
    sid = pg.evaluate("window.__eitango.S.session.id")
    pg.reload(); pg.wait_for_selector("text=続きから")
    check("localStorage 保存：再読み込み後も88語と途中のラウンド", pg.evaluate("window.__eitango.S.words.length") == 88 and pg.evaluate("window.__eitango.S.session.id") == sid)
    btn(pg, "データ").click(); pg.wait_for_timeout(200)
    check("保存先の表示：localStorage", "localStorage" in pg.locator("#offline-status").inner_text())
    check("JSエラーなし", not errs, "; ".join(errs[:3]))
    b.close()
failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
