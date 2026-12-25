"""ブラウザ E2E（Pixel 8 相当 412x915, タッチ）。
使い方: python3 tests/e2e.py [出力ディレクトリ]
アプリを http://localhost:8765 で配信して実行する。
"""
import json, os, sys, subprocess, time, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/e2e")
OUT.mkdir(parents=True, exist_ok=True)
PORT = 8765
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--bind", "127.0.0.1"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
import atexit; atexit.register(srv.terminate)
time.sleep(0.8)
URL = os.environ.get("APP_URL") or f"http://localhost:{PORT}/index.html"
SINGLE = bool(os.environ.get("APP_URL"))
results = []

def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))
    print(("PASS " if cond else "FAIL ") + name + (f" — {detail}" if detail else ""))

def shot(page, name):
    page.screenshot(path=str(OUT / f"{name}.png"), full_page=True)

def no_hscroll(page):
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")

def btn(page, text):
    return page.get_by_role("button", name=text, exact=True)

def cur(page):
    return page.evaluate("""() => { const E = window.__eitango; const s = E.S.session; const id = s.ids[s.pos];
      return { pos: s.pos, n: s.ids.length, p: E.index.puzzles.find(x => x.id === id), st: s.states[id] || null, score: s.score }; }""")

def solve(page, p, mode="correct"):
    """UI 操作だけで解く。mode: correct / wrong_first / hint / skip"""
    t = p["type"]
    if mode == "hint":
        btn(page, "ヒント").click()
    if mode == "skip":
        btn(page, "スキップ").click(); btn(page, "表示する").click(); return
    if t == "common":
        if mode == "wrong_first":
            wrong = [o for o in p["options"] if o not in p["answers"]][0]
            page.locator(".options button", has_text=wrong).first.click(); btn(page, "判定").click()
            assert page.locator(".feedback.ng").count() == 1
        page.locator(".options button").filter(has_text=p["answers"][0]).first.click()
    elif t == "swap":
        if mode == "wrong_first":
            btn(page, "判定").click()
        import itertools
        ids = [t["id"] for t in p["tiles"]]
        target = next(list(q) for q in itertools.permutations(ids) if all(q[i] in sl["accept"] for i, sl in enumerate(p["slots"])))
        for i in range(len(target)):
            pl = cur(page)["st"]["placement"]
            if pl[i] == target[i]:
                continue
            j = pl.index(target[i])
            page.locator(f'[data-slot="{i}"]').click(); page.locator(f'[data-slot="{j}"]').click()
    elif t == "dialogue":
        cards = {c["id"]: c["text"] for c in p["cards"]}
        if mode == "wrong_first":
            # 対象語の別用法カード（使わないカード）を1つ目に置いて判定
            unused = [c for c in p["cards"] if not any(c["id"] in b["accept"] for b in p["blanks"])][0]
            order = [unused["id"]] + [b["accept"][0] for b in p["blanks"][1:]]
            for bi, cid in enumerate(order):
                page.locator(".tray button", has_text=cards[cid]).first.click()
                page.locator(".line button.say").nth(bi).click()
            btn(page, "判定").click()
            assert page.locator(".feedback.ng").count() == 1
            btn(page, "戻す").click()
        for bi, b in enumerate(p["blanks"]):
            page.locator(".tray button", has_text=cards[b["accept"][0]]).first.click()
            page.locator(".line button.say").nth(bi).click()
    elif t == "route":
        sol = route_solution(p)
        cells = page.locator(".board > *")
        cols = p["board"]["cols"]
        if mode == "wrong_first":
            # 隣接は守るが条件を満たさないルートを置いて判定 → 戻す
            wrong = [q for q in route_solution(p, any_sense=True) if q not in route_solution(p, all_=True)][0]
            for r, c in wrong:
                cells.nth(r * cols + c).click()
            btn(page, "判定").click()
            assert page.locator(".feedback.ng").count() == 1
            for _ in wrong:
                btn(page, "戻す").click()
        for r, c in sol:
            cells.nth(r * cols + c).click()
    btn(page, "判定").click()

def route_solution(p, any_sense=False, all_=False):
    b = p["board"]; n = len(p["conditions"])
    cellmap = {(c["r"], c["c"]): next(x for x in p["cards"] if x["id"] == c["cardId"]) for c in b["cells"]}
    goal = tuple(b["goal"]); out = []
    def dfs(pos, path):
        if len(path) == n:
            if abs(pos[0] - goal[0]) + abs(pos[1] - goal[1]) == 1: out.append(list(path))
            return
        for dr, dc in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            q = (pos[0] + dr, pos[1] + dc)
            if q in cellmap and q not in path and q != goal and (any_sense or cellmap[q]["senseId"] == p["conditions"][len(path)]["senseId"]):
                dfs(q, path + [q])
    dfs(tuple(b["start"]), [])
    return out if (any_sense or all_) else out[0]

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = browser.new_context(viewport={"width": 412, "height": 915}, device_scale_factor=2.625, is_mobile=True, has_touch=True, locale="ja-JP", timezone_id="Asia/Tokyo", accept_downloads=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    page.goto(URL); page.wait_for_selector("text=シャッフルで遊ぶ（8問）")
    check("初期表示：単語なしの案内", page.locator("text=まだ単語が登録されていません").count() == 1)
    shot(page, "01_home_empty")

    # --- 取込（同梱リスト1 → リスト2）---
    btn(page, "単語帳").click(); btn(page, "単語を追加").click()
    page.wait_for_selector("text=リスト1（88行・メモ修正済み）"); btn(page, "リスト1（88行・メモ修正済み）").click()
    page.wait_for_selector("text=取り込みの確認")
    check("リスト1プレビュー：新規88", page.locator(".stat", has_text="新規追加").inner_text().endswith("88"))
    check("修正済みリストに IIt's なし", page.locator("text=先頭の文字が重なっている").count() == 0)
    shot(page, "02_import_preview_list1")
    page.get_by_role("button", name="登録する（追加 88・更新 0）").click()
    page.wait_for_selector("text=取込報告")
    check("取込報告：出題可能の内訳表示", page.locator("text=追加した語のうち").count() == 1, page.locator(".notice").first.inner_text()[:120])
    btn(page, "リスト2（例文つき・メモ修正済み）").click(); page.wait_for_selector("text=メモ行の対応付け")
    shot(page, "03_import_preview_list2")
    check("リスト2：対応付け候補5件", page.locator("label.chk").count() == 5)
    page.get_by_role("button", name="登録する（追加 107・更新 1）").click()
    page.wait_for_selector("text=取込報告")
    n = page.evaluate("window.__eitango.S.words.length")
    check("登録語数195", n == 195, str(n))
    # 再取込（同じリスト1）で履歴を消さない：後で確認するため先に1ラウンド遊ぶ

    # --- 単語帳 ---
    btn(page, "戻る").click()
    page.fill("input[type=search]", "yield"); page.wait_for_timeout(400)
    page.locator("ul.plain button").first.click()
    page.wait_for_selector("text=用法別の状態")
    check("単語詳細：用法3つ", page.locator("table.mini tr").count() == 4)
    shot(page, "04_word_detail")
    btn(page, "ホーム").click()
    home = page.locator("main").inner_text()
    check("ホーム：出題可能語数51", "出題可能語数\n51" in home, home[:300])
    check("ホーム：問題作成待ち144", "問題作成待ち\n144" in home)
    shot(page, "05_home_ready")
    # リスト3（CSV）追加
    btn(page, "単語帳").click(); btn(page, "単語を追加").click(); page.wait_for_selector("text=リスト3（TOEIC700 語彙100）")
    btn(page, "リスト3（TOEIC700 語彙100）").click(); page.wait_for_selector("text=取り込みの確認")
    page.get_by_role("button", name="登録する（追加 91・更新 9）").click(); page.wait_for_selector("text=取込報告")
    check("リスト3追加後286語", page.evaluate("window.__eitango.S.words.length") == 286)
    btn(page, "ホーム").click()
    home = page.locator("main").inner_text()
    check("ホーム：出題可能80・作成待ち206", "出題可能語数\n80" in home and "問題作成待ち\n206" in home, home[:300])

    # --- 8問ラウンド ---
    btn(page, "シャッフルで遊ぶ（8問）").click(); page.wait_for_selector(".ptype")
    c = cur(page)
    types = page.evaluate("window.__eitango.S.session.ids.map(id => window.__eitango.index.puzzles.find(p=>p.id===id).type)")
    check("8問・各形式2・連続なし", len(types) == 8 and all(types.count(t) == 2 for t in set(types)) and all(types[i] != types[i - 1] for i in range(1, 8)), str(types))
    modes = ["correct", "hint", "wrong_first", "skip", "correct", "wrong_first", "hint", "correct"]
    seen_types = set()
    for i in range(8):
        c = cur(page); p = c["p"]
        if p["type"] not in seen_types:
            shot(page, f"10_{p['type']}_board"); seen_types.add(p["type"])
            check(f"{p['type']}：横スクロールなし", no_hscroll(page))
        if i == 2:
            # 中断→再読み込み→再開で同じ盤面
            before = cur(page)
            btn(page, "ラウンドを中断してホームへ").click(); page.wait_for_selector("text=続きから")
            page.reload(); page.wait_for_selector("text=続きから"); btn(page, "続きから").click(); page.wait_for_selector(".ptype")
            after = cur(page)
            check("中断再開：同じ問題・同じ盤面", before["pos"] == after["pos"] and before["st"] == after["st"], p["id"])
        solve(page, p, modes[i])
        page.wait_for_selector(".explain")
        st = cur(page)["st"]
        expect = {"correct": "clean", "hint": "hint", "wrong_first": "wrong", "skip": "skip"}[modes[i]]
        check(f"{i+1}問目 {p['type']} {modes[i]} → {expect}", st["outcome"] == expect, f"{p['id']} got {st['outcome']}")
        if i < 4:
            shot(page, f"11_{i+1}_{p['type']}_explain")
        if modes[i] == "wrong_first":
            reasons = page.locator(".explain .row.small button")
            check("誤答理由は指定の4つ", reasons.all_text_contents() == [
                "単語を覚えていない", "知らない意味があった", "意味の覚え間違い", "単語の見間違い",
            ])
            btn(page, "単語の見間違い").click()
        last = i == 7
        btn(page, "結果を見る" if last else "次の問題へ").click()
        if not last:
            page.wait_for_selector(f".progress:text-is('{i+2} / 8')")
    page.wait_for_selector("text=今回触れた意味")
    shot(page, "20_results")
    score = page.evaluate("window.__eitango.S.session.score")
    check("結果画面：得点>0", score > 0, str(score))
    att = page.evaluate("window.__eitango.S.attempts.length")
    check("意味ルートの盤面カードはすべて対象語", page.evaluate("window.__eitango.index.puzzles.filter(p=>p.type==='route').every(p=>p.cards.every(k=>k.word===p.targetWords[0]))"))
    check("試行記録8件", att == 8, str(att))
    prog = page.evaluate("window.__eitango.S.progress")
    stages = {k: v["stage"] for k, v in prog.items()}
    check("習得記録が単語×用法で作られる", len(prog) > 0 and all("|" in k for k in prog), str(len(prog)))
    check("自己申告（単語の見間違い）を試行に保存", page.evaluate("window.__eitango.S.attempts.filter(a=>a.selfReport==='単語の見間違い').length") >= 1)

    # --- 再取込で履歴維持 ---
    btn(page, "単語帳").click(); btn(page, "単語を追加").click(); page.wait_for_selector("text=リスト1（88行・メモ修正済み）"); btn(page, "リスト1（88行・メモ修正済み）").click()
    page.wait_for_selector("text=取り込みの確認")
    upd = page.locator(".stat", has_text="更新（既存語）").inner_text()
    # リスト1の complimentary は既存（リスト2のメモが追記済）なので変更なし扱い
    check("再取込プレビュー：新規0", page.locator(".stat", has_text="新規追加").inner_text().endswith("0"), upd)
    btn(page, "やめる").click()
    btn(page, "メモ修正のみ（取込済みの方向け・55語）").click(); page.wait_for_selector("text=取り込みの確認")
    check("修正CSV：修正済みの端末では変更なし", page.locator(".stat", has_text="変更なし").inner_text().endswith("55"), page.locator(".stats").inner_text().replace("\n"," "))
    btn(page, "やめる").click()
    prog2 = page.evaluate("window.__eitango.S.progress")
    check("再取込操作後も学習記録は同一", prog2 == prog)

    # --- 4問ラウンドを開始→途中で再読み込み ---
    btn(page, "ホーム").click(); btn(page, "短く遊ぶ（4問）").click(); page.wait_for_selector(".ptype")
    t4 = page.evaluate("window.__eitango.S.session.ids.length")
    check("4問ラウンド", t4 == 4)
    btn(page, "ラウンドを中断してホームへ").click()

    # --- バックアップ書出し → 全削除 → 復元 ---
    btn(page, "データ").click()
    with page.expect_download() as dl:
        btn(page, "バックアップを書き出す").click()
    path = OUT / "backup.json"; dl.value.save_as(str(path))
    bk = json.loads(path.read_text())
    check("バックアップに schemaVersion と全レコード", bk["schemaVersion"] == 1 and len(bk["data"]["words"]) == 286 and bk["data"]["session"] is not None and "bundledPacks" in bk)
    snapshot = page.evaluate("JSON.stringify({w: window.__eitango.S.words, p: window.__eitango.S.progress, a: window.__eitango.S.attempts.length, s: window.__eitango.S.session})")
    # 不正ファイル
    bad = OUT / "bad.json"; bad.write_text('{"app":"eitango-shuffle","schemaVersion":1,"data":{"words":"x"}}')
    page.locator('input[aria-label="バックアップファイル"]').set_input_files(str(bad))
    page.wait_for_selector("text=復元できません"); btn(page, "OK").click()
    check("不正ファイルの復元で現状維持", page.evaluate("window.__eitango.S.words.length") == 286)
    notjson = OUT / "notjson.json"; notjson.write_text("{broken")
    page.locator('input[aria-label="バックアップファイル"]').set_input_files(str(notjson))
    page.wait_for_selector("text=このアプリのバックアップとして読めませんでした"); btn(page, "OK").click()
    # 全削除
    btn(page, "すべて削除").click(); page.fill('input[aria-label="確認入力"]', "削除"); btn(page, "削除する").click()
    page.wait_for_selector("text=まだ単語が登録されていません")
    page.reload(); page.wait_for_selector("text=まだ単語が登録されていません")
    check("全削除後：0語", page.evaluate("window.__eitango.S.words.length") == 0)
    btn(page, "データ").click()
    page.locator('input[aria-label="バックアップファイル"]').set_input_files(str(path))
    page.wait_for_selector("text=現在のデータをこの内容で置き換えますか"); btn(page, "復元する").click()
    page.wait_for_selector("text=続きから")
    page.reload(); page.wait_for_selector("text=続きから")
    snap2 = page.evaluate("JSON.stringify({w: window.__eitango.S.words, p: window.__eitango.S.progress, a: window.__eitango.S.attempts.length, s: window.__eitango.S.session})")
    check("復元後（再読み込み後）データ一致", snapshot == snap2)

    # --- テキスト表示 → 貼り付け復元（同梱パックは含めない・途中切れは拒否） ---
    btn(page, "データ").click()
    npacks = page.evaluate("window.__eitango.S.packs.length")
    btn(page, "テキストで表示").click(); page.wait_for_selector("text=バックアップJSON")
    txt = page.locator(".modal textarea").input_value()
    tb = json.loads(txt)
    check("テキスト書出：同梱パックを含まず小さい", tb["data"]["packs"] == [] and len(tb.get("bundledPacks", [])) == npacks and len(txt) < 200000 and len(tb["data"]["words"]) == 286)
    btn(page, "コピー").click(); page.wait_for_timeout(200)
    check("コピー後もモーダルが開いたまま", page.locator("text=バックアップJSON").count() == 1)
    btn(page, "閉じる").click()
    btn(page, "テキストを貼り付けて復元").click(); page.fill('textarea[aria-label="バックアップテキスト"]', txt[:5000]); btn(page, "確認へ進む").click()
    page.wait_for_selector("text=テキストが途中で切れています"); btn(page, "OK").click()
    check("途中切れテキストで現状維持", page.evaluate("window.__eitango.S.words.length") == 286)
    btn(page, "すべて削除").click(); page.fill('input[aria-label="確認入力"]', "削除"); btn(page, "削除する").click()
    page.wait_for_selector("text=まだ単語が登録されていません")
    btn(page, "データ").click()
    btn(page, "テキストを貼り付けて復元").click(); page.fill('textarea[aria-label="バックアップテキスト"]', txt); btn(page, "確認へ進む").click()
    page.wait_for_selector("text=現在のデータをこの内容で置き換えますか"); btn(page, "復元する").click()
    page.wait_for_selector("text=続きから")
    page.reload(); page.wait_for_selector("text=続きから")
    snap3 = page.evaluate("JSON.stringify({w: window.__eitango.S.words, p: window.__eitango.S.progress, a: window.__eitango.S.attempts.length, s: window.__eitango.S.session})")
    check("貼り付け復元後：データ一致・パックも揃う", snapshot == snap3 and page.evaluate("window.__eitango.S.packs.length") == npacks)

    # --- 問題パック取込（不正パックは拒否） ---
    btn(page, "データ").click()
    badpack = OUT / "badpack.json"; badpack.write_text(json.dumps({"schemaVersion": 1, "packId": "x", "senses": [], "contexts": [], "puzzles": [{"id": "q", "type": "route", "version": 1, "status": "approved", "targetWords": ["yield"], "explanation": "x", "review": {"reviewer": "x"}, "board": {"rows": 2, "cols": 2, "start": [0, 0], "goal": [1, 1], "cells": []}, "cards": [], "conditions": [{"senseId": "a"}, {"senseId": "b"}]}]}))
    page.get_by_text("以前の問題ファイルを取り込む", exact=True).click()
    page.locator('input[aria-label="問題パックファイル"]').set_input_files(str(badpack))
    page.wait_for_selector("text=取り込めません")
    check("不正な問題パックを拒否", page.locator("text=解が存在しません").count() >= 1)
    btn(page, "閉じる").click()
    shot(page, "30_data")

    # --- 文字拡大（特大）で横スクロールなし・全形式操作可能 ---
    btn(page, "特大").click()
    btn(page, "ホーム").click(); btn(page, "続きから").click(); page.wait_for_selector(".ptype")
    check("特大文字：横スクロールなし", no_hscroll(page))
    shot(page, "40_large_text")
    for i in range(4):
        c = cur(page)
        if c["st"] and c["st"].get("done"):
            pass
        else:
            solve(page, c["p"], "correct"); page.wait_for_selector(".explain")
        check(f"特大文字で {c['p']['type']} を解ける", cur(page)["st"]["outcome"] in ("clean",), c["p"]["id"])
        btn(page, "結果を見る" if i == 3 else "次の問題へ").click()
        if i < 3: page.wait_for_selector(f".progress:text-is('{i+2} / 4')")
    page.wait_for_selector("text=今回触れた意味")

    # --- オフライン ---
    page.goto(URL); page.wait_for_timeout(1500)
    if SINGLE:
        check("単一HTML：外部ファイルを読み込まない", page.evaluate("performance.getEntriesByType('resource').filter(e => !e.name.startsWith('data:')).length") == 0,
              str(page.evaluate("performance.getEntriesByType('resource').map(e => e.name.slice(0, 60))")))
    else:
        sw = page.evaluate("navigator.serviceWorker.getRegistration().then(r => !!(r && r.active))")
        check("サービスワーカー有効", sw)
    page.reload(); page.wait_for_timeout(800)
    ctx.set_offline(True)
    page.reload(); page.wait_for_selector("text=シャッフルで遊ぶ（8問）", timeout=8000)
    btn(page, "シャッフルで遊ぶ（8問）").click(); page.wait_for_selector(".ptype")
    check("オフラインで8問ラウンド開始", page.evaluate("window.__eitango.S.session.ids.length") == 8)
    c = cur(page); solve(page, c["p"], "correct"); page.wait_for_selector(".explain")
    check("オフラインで解答・保存", cur(page)["st"]["done"])
    btn(page, "ラウンドを中断してホームへ").click(); btn(page, "データ").click(); page.wait_for_timeout(500)
    off = page.locator("#offline-status").inner_text()
    check("オフライン状態の説明", "オフライン" in off, off)
    ctx.set_offline(False)

    # --- 元リストを取り込み済みの端末に「メモ修正のみ」を適用 ---
    ctx2 = browser.new_context(viewport={"width": 412, "height": 915}, is_mobile=True, has_touch=True, locale="ja-JP", timezone_id="Asia/Tokyo")
    pg = ctx2.new_page(); pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(URL); pg.wait_for_selector("text=シャッフルで遊ぶ（8問）")
    for f, label in [("user-list-1.original.txt", "登録する（追加 88・更新 0）"), ("user-list-2.original.txt", "登録する（追加 107・更新 1）")]:
        btn(pg, "単語帳").click(); btn(pg, "単語を追加").click(); pg.wait_for_selector("text=ファイル（TXT / CSV, UTF-8）")
        pg.locator('input[aria-label="ファイルを選択"]').set_input_files(str(ROOT / "data" / f))
        pg.wait_for_selector("text=取り込みの確認"); pg.get_by_role("button", name=label).click(); pg.wait_for_selector("text=取込報告")
    old_id = pg.evaluate("window.__eitango.S.words.find(w => w.text === \"IIt's not as though\").id")
    btn(pg, "メモ修正のみ（取込済みの方向け・55語）").click(); pg.wait_for_selector("text=取り込みの確認")
    check("修正CSV：部分置換の説明", pg.locator("text=旧メモの部分だけを置き換え").count() == 1)
    pg.get_by_role("button", name="登録する（追加 0・更新 53・表記修正 1）").click(); pg.wait_for_selector("text=取込報告")
    res = pg.evaluate("""() => { const W = window.__eitango.S.words; const f = t => W.find(w => w.text === t);
      return { n: W.length, its: f("It's not as though")?.id, old: !!f("IIt's not as though"), afford: f('afford').note, consist: f('consist').note }; }""")
    check("修正CSV適用：195語・改名でID維持・メモ修正", res["n"] == 195 and res["its"] == old_id and not res["old"] and res["afford"].startswith("（〜する）余裕") and res["consist"].startswith("consist of"), str(res))
    ctx2.close()

    check("JSエラーなし", not errors, "\n".join(errors[:5]))
    browser.close()

srv.terminate()
failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
(OUT / "e2e_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
sys.exit(1 if failed else 0)
