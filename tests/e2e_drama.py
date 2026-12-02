"""会話ショートドラマのブラウザE2E（Pixel 8 相当 412x915, タッチ）。
使い方: python3 tests/e2e_drama.py [出力ディレクトリ]
"""
import json, os, sys, subprocess, time, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/e2e_drama"); OUT.mkdir(parents=True, exist_ok=True)
PORT = 8771
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
import atexit; atexit.register(srv.terminate)
time.sleep(0.8)
URL = os.environ.get("APP_URL") or f"http://localhost:{PORT}/index.html"
SINGLE = bool(os.environ.get("APP_URL"))
results = []
def check(name, cond, detail=""):
    results.append((name, bool(cond), detail)); print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))
def btn(page, text): return page.get_by_role("button", name=text, exact=True)
def run_state(page): return page.evaluate("window.__eitango.S.dramaRun")
def portrait_box(page):
    return page.evaluate("""() => { const p = document.querySelector('.portrait'); const r = p.getBoundingClientRect();
      return { x: Math.round(r.x), y: Math.round(r.y - document.querySelector('.stage').getBoundingClientRect().y), w: Math.round(r.width), h: Math.round(r.height), face: p.dataset.face, pos: getComputedStyle(p).backgroundPosition, loaded: true }; }""")

def choose(page, cid):
    page.locator(f'button.choice[data-choice="{cid}"]').click()
    page.wait_for_selector(".bubble.you")

def next_(page, label="次へ"):
    btn(page, label).click()

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2.625, is_mobile=True, has_touch=True, locale="ja-JP", timezone_id="Asia/Tokyo")
    page = ctx.new_page(); errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(URL); page.wait_for_selector("text=会話ショートドラマ")
    page.screenshot(path=str(OUT / "00_home.png"), full_page=True)
    check("ホームに会話ショートドラマ", page.locator("text=会話ドラマを開く").count() == 1)
    btn(page, "会話ドラマを開く").click(); page.wait_for_selector("text=はじめる")
    btn(page, "はじめる").click(); page.wait_for_selector("text=はじめる")
    page.screenshot(path=str(OUT / "01_intro.png"), full_page=True)
    btn(page, "はじめる").click(); page.wait_for_selector("button.choice")
    order1 = [page.locator("button.choice").nth(i).get_attribute("data-choice") for i in range(4)]
    box0 = portrait_box(page)
    check("立ち絵：初期は左上（通常）", box0["face"] == "neutral" and box0["pos"] == "0% 0%", str(box0))
    img_ok = page.evaluate("""() => new Promise(r => { const p = document.querySelector('.portrait'); const m = getComputedStyle(p).backgroundImage.match(/^url\\("?(.*?)"?\\)$/); if (!m) return r(-1); const i = new Image(); i.onload = () => r(i.naturalWidth); i.onerror = () => r(0); i.src = m[1]; })""")
    check("表情シート画像を読み込める（立ち絵に使われている画像）", img_ok == 1536, str(img_ok))
    if SINGLE:
        check("単一HTML：表情シートはHTMLに埋め込み", page.evaluate("getComputedStyle(document.querySelector('.portrait')).backgroundImage.startsWith('url(\"data:image/webp')"))
    check("英文が折り返され横スクロールなし", page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"))
    page.screenshot(path=str(OUT / "02_turn1.png"), full_page=True)

    # ターン1：A（安堵の表情）→ 表情が変わっても位置・サイズ固定
    choose(page, "A")
    box1 = portrait_box(page)
    check("反応で表情が切り替わる（1A→安堵＝右下）", box1["face"] == "relieved" and box1["pos"] == "100% 100%", str(box1))
    check("切り替えても立ち絵の位置とサイズは同じ", (box0["x"], box0["y"], box0["w"], box0["h"]) == (box1["x"], box1["y"], box1["w"], box1["h"]), f"{box0} {box1}")
    page.screenshot(path=str(OUT / "03_reaction1.png"), full_page=True)
    # 回答確定後に再読み込み → 同じ反応画面、二重加点なし
    page.reload(); page.wait_for_selector("text=続きから"); page.get_by_role("button", name="続きから（ターン 1/7）").click(); page.wait_for_selector(".bubble.you")
    rs = run_state(page)
    check("回答確定後の再開：同じ反応画面・回答1件", rs["screen"] == "reaction" and list(rs["answers"].keys()) == ["t1"] and rs["answers"]["t1"]["choiceId"] == "A")
    next_(page)
    # ターン2：訳を見てから B
    page.wait_for_selector("button.choice")
    btn(page, "意味を見る").click(); page.wait_for_selector("text=訳を表示中（補助あり）")
    check("意味を見る：訳を表示し補助ありに", run_state(page)["assisted"].get("t2") is True and page.locator(".bubble .ja").count() >= 1)
    page.screenshot(path=str(OUT / "04_turn2_meaning.png"), full_page=True)
    choose(page, "B")
    check("2B→喜び（右上）", portrait_box(page)["face"] == "happy")
    next_(page)
    # ターン3：B → 言い直し R1
    page.wait_for_selector("button.choice"); choose(page, "B"); next_(page)
    page.wait_for_selector("text=会話を立て直す返事を選べます（1回だけ）。")
    page.screenshot(path=str(OUT / "05_repair.png"), full_page=True)
    page.locator('button.choice[data-repair="R1"]').click(); page.wait_for_selector(".bubble.you >> nth=1")
    next_(page)
    # 4A 5C
    for cid in ["A", "C"]:
        page.wait_for_selector("button.choice"); choose(page, cid); next_(page)
    # ターン6：メッセージ画面
    page.wait_for_selector("text=あなたは正面入口の外。雨が弱まってきた。")
    check("ターン6はメッセージ表示（立ち絵は同じ位置で薄く）", page.locator(".chat").count() >= 1 and page.locator(".portrait.dim").count() == 1)
    box6 = portrait_box(page)
    check("メッセージ画面でも立ち絵の位置とサイズは同じ", (box0["x"], box0["w"], box0["h"]) == (box6["x"], box6["w"], box6["h"]), str(box6))
    page.screenshot(path=str(OUT / "06_message.png"), full_page=True)
    choose(page, "A"); next_(page)
    page.wait_for_selector("text=ポスターの横の通用口で、二人は再会する。", timeout=5000)
    check("6A→通用口で再会", True)
    choose(page, "B"); next_(page, "結末へ")
    page.wait_for_selector("text=振り返りへ")
    page.screenshot(path=str(OUT / "07_ending.png"), full_page=True)
    rs = run_state(page)
    check("結末は次の約束（R=12）", page.locator("text=次の約束").count() >= 1)
    btn(page, "振り返りへ").click(); page.wait_for_selector("text=英語の得点")
    page.screenshot(path=str(OUT / "08_review.png"), full_page=True)
    rv = page.locator("main").inner_text()
    check("振り返り：補助なし6/7・分母12", "補助なし 6/7問" in rv and "/ 12" in rv, rv[:400])
    check("振り返り：会話を立て直せた", "会話を立て直せた" in rv)
    check("振り返り：subtle 補助あり表示", "subtle：理解を示した" in rv and "（補助あり）" in rv)
    check("未登録の語は追加ボタンを案内（自動追加しない）", "未登録（「ドラマの単語を単語帳に追加」で登録できます）" in rv and page.evaluate("window.__eitango.S.words.length") == 0)
    hist = page.evaluate("window.__eitango.S.dramaHistory")
    check("語彙記録3件・ターン2は補助あり", len(hist["entries"]) == 3 and [e for e in hist["entries"] if e["turnId"] == "t2"][0]["assisted"] is True)
    # 再読み込みしても完走回数は1のまま
    page.reload(); page.wait_for_selector("text=会話ドラマを開く")
    check("完走回数1（再読み込みで重複しない）", page.evaluate("window.__eitango.S.dramaHistory.completed['rain-until-it-stops']") == 1)

    # 再演：初見実績は増えない、表示順が変わる
    btn(page, "会話ドラマを開く").click(); page.wait_for_selector("text=もう一度遊ぶ（再演）")
    btn(page, "もう一度遊ぶ（再演）").click(); page.wait_for_selector("text=はじめる")
    btn(page, "はじめる").click(); page.wait_for_selector("button.choice")
    check("再演表示", page.locator(".badge", has_text="再演").count() >= 1)
    for i, cid in enumerate(["A", "B", "C", "A", "C", "A", "C"]):
        page.wait_for_selector("button.choice"); choose(page, cid); next_(page, "結末へ" if i == 6 else "次へ")
    page.wait_for_selector("text=振り返りへ")
    check("最後を7Cにすると温かな別れ", page.locator("text=温かな別れ").count() >= 1)
    btn(page, "振り返りへ").click(); page.wait_for_selector("text=英語の得点")
    h2 = page.evaluate("window.__eitango.S.dramaHistory")
    first = [e for e in h2["entries"] if e["firstSeen"]]
    check("再演では初見記録が増えない（初見3件のまま）", len(first) == 3 and len(h2["entries"]) == 6, str(len(first)))
    check("再演の振り返り：E14/14", "14 / 14" in page.locator("main").inner_text())

    # バックアップに会話記録が含まれる
    bk = page.evaluate("""() => { return JSON.stringify(window.__eitango.S.dramaHistory); }""")
    btn(page, "ホームへ").click(); btn(page, "データ").click()
    with page.expect_download() as dl:
        btn(page, "バックアップを書き出す").click()
    p = OUT / "backup.json"; dl.value.save_as(str(p))
    data = json.loads(p.read_text())["data"]
    check("バックアップに会話ドラマの履歴を含む", json.dumps(data["dramaHistory"], sort_keys=True) == json.dumps(json.loads(bk), sort_keys=True))

    # オフライン：開始から振り返りまで
    page.goto(URL); page.wait_for_timeout(1500); page.reload(); page.wait_for_timeout(800)
    ctx.set_offline(True)
    page.reload(); page.wait_for_selector("text=会話ドラマを開く", timeout=8000)
    btn(page, "会話ドラマを開く").click(); btn(page, "もう一度遊ぶ（再演）").click(); btn(page, "はじめる").click()
    img_off = page.evaluate("""() => new Promise(r => { const p = document.querySelector('.portrait'); const m = getComputedStyle(p).backgroundImage.match(/^url\\("?(.*?)"?\\)$/); if (!m) return r(-1); const i = new Image(); i.onload = () => r(i.naturalWidth); i.onerror = () => r(0); i.src = m[1]; })""")
    check("オフラインで表情シートを表示", img_off == 1536)
    for i, cid in enumerate(["C", "C", "B", "C", "A", "D", "A"]):
        page.wait_for_selector("button.choice"); choose(page, cid)
        if i == 2:
            next_(page); page.wait_for_selector("text=会話を立て直す返事を選べます（1回だけ）。")
            page.locator('button.choice[data-repair="R2"]').click(); page.wait_for_timeout(200)
        next_(page, "結末へ" if i == 6 else "次へ")
    page.wait_for_selector("text=振り返りへ")
    check("オフライン：R−5で静かな別れ", page.locator("text=静かな別れ").count() >= 1)
    btn(page, "振り返りへ").click(); page.wait_for_selector("text=英語の得点")
    check("オフラインで振り返りまで到達", True)
    ctx.set_offline(False)
    # ドラマの単語を単語帳に追加 → 予習パズル
    page.goto(URL); page.wait_for_selector("text=会話ドラマを開く")
    btn(page, "会話ドラマを開く").click(); page.wait_for_selector("text=ドラマの予習")
    check("予習パズルは単語追加前は無効", page.get_by_role("button", name="予習パズル（8問）").is_disabled())
    page.get_by_role("button", name="ドラマの単語を単語帳に追加（未登録 8 語）").click(); page.wait_for_selector("text=取り込みの確認")
    page.get_by_role("button", name="登録する（追加 8・更新 0）").click(); page.wait_for_selector("text=取込報告")
    rep = page.locator(".notice").first.inner_text()
    check("ドラマの8語を登録・出題可能8", page.evaluate("window.__eitango.S.words.length") == 8 and "出題可能 8" in rep, rep)
    btn(page, "ホーム").click(); page.wait_for_selector("text=会話ドラマを開く")
    check("ホームに「おすすめ」表示", page.locator(".badge", has_text="おすすめ").count() == 1)
    btn(page, "会話ドラマを開く").click(); page.wait_for_selector("text=8語とも単語帳にあります。")
    btn(page, "予習パズル（8問）").click(); page.wait_for_selector(".ptype")
    sess = page.evaluate("window.__eitango.S.session")
    types = page.evaluate("window.__eitango.S.session.ids.map(id => window.__eitango.index.puzzles.find(p=>p.id===id).type)")
    check("予習ラウンド：8問・ドラマ予習パックのみ・各形式2", len(sess["ids"]) == 8 and sess["packId"] == "drama-rain-prep-v1" and all(types.count(t) == 2 for t in set(types)), str(types))
    page.screenshot(path=str(OUT / "09_prep.png"), full_page=True)

    check("JSエラーなし", not errors, "\n".join(errors[:5]))
    browser.close()
srv.terminate()
failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
sys.exit(1 if failed else 0)
