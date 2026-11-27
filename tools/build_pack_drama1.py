#!/usr/bin/env python3
"""ドラマ予習パック「雨がやむまで」（8語・8問：各形式2問）。
ドラマ本文とは別の例文で作る（ドラマを初見の例文で確認できるようにするため）。
用法IDはドラマ脚本の語彙評価と共通（subtle.unnoticed / honest.frank / take it personally.offended）。
作成・確認は開発担当AI（Claude）。人による監修・辞書照合は未実施。"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from packlib import S, C, common, swap, dialogue, L, route, cond, senses, contexts, puzzles

S("subtle.unnoticed", "subtle", "さりげない・かすかな（注意して初めて気づく）", "形", "", ["obvious", "slight"])
S("honest.frank", "honest", "（意見を）率直に言う・本心の", "形", "be honest with ～ / to be honest")
S("honest.truthful", "honest", "正直な・うそをつかない", "形")
S("take it personally.offended", "take it personally", "（自分への当てつけと受け取って）気にする・傷つく", "句")
S("screening.showing", "screening", "（映画の）上映", "名")
S("screening.check", "screening", "（安全・健康の）検査・審査", "名")
S("sting.insect", "sting", "（虫などが）刺す", "動")
S("sting.burn", "sting", "（目・傷が）ひりひりする・しみる", "動")
S("sting.hurt", "sting", "（言葉・出来事が）心にこたえる", "動")
S("catch one's breath.rest", "catch one's breath", "一息つく・呼吸を整える", "句")
S("ease up.weaken", "ease up", "（雨・痛みなどが）弱まる・和らぐ", "句")
S("grip.hold", "grip", "しっかり握る・握り", "動/名")
S("grip.understand", "grip", "把握・理解（get a grip on / come to grips with）", "名")
S("grip.attention", "grip", "（話が）心をつかむ・引きつける", "動")
for sid, w, g in [
    ("showing.s", "showing", "上映"), ("check.c", "check", "検査"), ("test.t", "test", "試験"),
    ("bite.b", "bite", "かむ"), ("burn.b", "burn", "焼ける"), ("itch.i", "itch", "かゆい"),
    ("obvious.o", "obvious", "明らかな"), ("slight.s", "slight", "わずかな"),
    ("speed up.s", "speed up", "急ぐ"), ("give up.g", "give up", "あきらめる"),
    ("take.carry", "take", "持っていく"), ("catch.train", "catch", "間に合う"),
]:
    S(sid, w, g, helper=True)

common("cd-screening-1", "screening", [
    ("The film's first ___ will be held in Kyoto.", "screening.showing", "その映画の最初の上映は京都で行われる。", "上映"),
    ("All visitors must pass a security ___ at the entrance.", "screening.check", "来場者は全員、入口で保安検査を受けなければならない。", "検査"),
    ("Regular health ___ can find problems early.", "screening.check", "定期的な健康診断で問題を早く見つけられる。", "検診"),
], ["screening", "showing", "check", "test"], ["screening"], {
    "showing": "1文目には入るが、security showing は意味が通らない。",
    "check": "2・3文目には入るが、The film's first check は映画の上映にならない。",
    "test": "1文目に入らず、security test も入口の検査としては不自然。",
}, ["2・3文目は人を調べる場面です。"],
   "screening は映画なら「上映（会）」、安全・健康・応募者なら「（ふるい分けの）検査・審査」。screen applicants（応募者を選考する）もリスト3にあります。")

common("cd-sting-1", "sting", [
    ("Be careful. That insect can ___.", "sting.insect", "気をつけて。その虫は刺すよ。", "刺す"),
    ("Cutting onions makes my eyes ___.", "sting.burn", "玉ねぎを切ると目がしみる。", "しみる"),
    ("Her harsh words still ___ when I think about them.", "sting.hurt", "彼女のきつい言葉は、思い出すと今も胸にこたえる。", "心にこたえる"),
], ["sting", "bite", "burn", "itch"], ["sting"], {
    "bite": "1文目には入るが、my eyes bite は不可。",
    "burn": "2文目には入るが、That insect can burn は意味が違う。",
    "itch": "2文目には入り得るが、虫が itch することはない。",
}, ["3文目は気持ちの痛みです。"],
   "sting は虫が「刺す」、目や傷が「ひりひり・しみる」、言葉や出来事が「（ちくりと）心にこたえる」。")

swap("sd-subtle-1", ["subtle"], [
    ("The difference between the two logos is ___; most people won't notice it.", ["subtle", "slight"], "subtle.unnoticed", "2つのロゴの違いはかすかで、ほとんどの人は気づかない。", "注意して初めて気づく違いは subtle。"),
    ("It was ___ that she was upset; she was crying.", ["obvious"], "obvious.o", "彼女が動揺しているのは明らかだった。泣いていたから。", "誰にでもわかるのは obvious（subtle の反対）。"),
    ("I have a ___ cold, but I can still work.", ["slight"], "slight.s", "軽いかぜだけど、まだ働ける。", "症状が軽いのは slight。subtle cold とは言わない。"),
], "subtle は「さりげない・かすかで、注意して初めて気づく」。反対は obvious（明らかな）。slight は量・程度が「わずかな」。", ["3文目のかぜに合う語から決めます。"])

swap("sd-easeup-1", ["ease up"], [
    ("The rain should ___ by the evening.", ["ease up"], "ease up.weaken", "雨は夕方までには弱まるはずだ。", "雨が弱まるのは ease up。"),
    ("We need to ___; we're already late.", ["speed up"], "speed up.s", "急がないと。もう遅れている。", "急ぐのは speed up。"),
    ("Don't ___; you're almost at the finish line.", ["give up"], "give up.g", "あきらめないで。ゴールはもうすぐだ。", "あきらめるのは give up。"),
], "ease up は雨・痛み・圧力が「弱まる・和らぐ」。speed up（速める）、give up（あきらめる）と up の句動詞を見分けます。", ["1文目は天気の話です。"], direct=["ease up.weaken"])

dialogue("dd-personally-1", ["take it personally"], "取引先から提案を断られた同僚を励ます。", [
    L("A", "The client rejected our proposal. They said it was too expensive."), L("B", blank=0), L("A", blank=1),
    L("B", "Good idea. I'll help you with the numbers.")],
    [{"id": "a", "text": "Don't take it personally. They reject most new suppliers at first.", "senseId": "take it personally.offended", "ja": "気にしないで。あそこは新しい取引先を最初はたいてい断るんだ。"},
     {"id": "b", "text": "You're right. I'll lower the price and try again.", "ja": "そうだね。値段を下げてもう一度挑戦するよ。"},
     {"id": "c", "text": "Please take it with you when you leave.", "senseId": "take.carry", "ja": "帰るときに持っていってください。"}],
    [["a"], ["b"]], "a", "断られて落ち込む A への励ましで、A が「そうだね。もう一度挑戦する」と立ち直る流れ。",
    "take it personally は「（自分への否定と受け取って）気にする・傷つく」。Don't take it personally.＝「あなたのせいじゃないから気にしないで」。take it with you（持っていく）とは別の表現です。", ["A は落ち込んでいます。"], difficulty=2)

dialogue("dd-breath-1", ["catch one's breath"], "会議に遅れて走ってきた同僚と。", [
    L("A", "Sorry I'm late! I ran all the way from the station."), L("B", blank=0), L("A", blank=1),
    L("B", "Let's go over the agenda.")],
    [{"id": "a", "text": "No problem. Sit down and catch your breath first.", "senseId": "catch one's breath.rest", "ja": "大丈夫。まず座って一息ついて。"},
     {"id": "b", "text": "Thanks. OK, I'm ready. Where should we start?", "ja": "ありがとう。よし、準備できた。どこから始める？"},
     {"id": "c", "text": "Did you catch the train on time?", "senseId": "catch.train", "ja": "電車には間に合った？"}],
    [["a"], ["b"]], "a", "走ってきた A を気づかい、A が「ありがとう。準備できた」と続ける。",
    "catch one's breath は「（走った後などに）呼吸を整える・一息つく」。catch the train（電車に間に合う）とは別の catch です。", ["A は息を切らしています。"])

LA = """
S a b c
d e f G
g h i j
"""
LD = """
k l m
S n G
o p q
"""
route("rd-grip-1", "grip", LA, {
    "a": ("Grip the handle firmly when the bus moves.", "grip", "grip.hold", "バスが動くときは手すりをしっかり握って。"),
    "b": ("It took me a week to get a grip on the new software.", "grip", "grip.understand", "新しいソフトを把握するのに1週間かかった。"),
    "c": ("The story gripped me from the first page.", "grip", "grip.attention", "その物語は最初のページから私の心をつかんだ。"),
    "d": ("She is still trying to come to grips with the new rules.", "grip", "grip.understand", "彼女はまだ新しい規則を理解しようとしている。"),
    "e": ("He lost his grip on the rope.", "grip", "grip.hold", "彼はロープから手が滑った。"),
    "f": ("Keep a firm grip on your bag in crowded places.", "grip", "grip.hold", "混雑した場所ではバッグをしっかり持っていて。"),
    "g": ("The thriller grips you until the very end.", "grip", "grip.attention", "そのスリラーは最後まで目が離せない。"),
    "h": ("Hold the racket with a loose grip.", "grip", "grip.hold", "ラケットは軽く握って持ちなさい。"),
    "i": ("Managers need a good grip on the budget.", "grip", "grip.understand", "管理職は予算をよく把握している必要がある。"),
    "j": ("Her speech gripped the whole audience.", "grip", "grip.attention", "彼女のスピーチは聴衆全員を引きつけた。"),
}, [cond("grip.hold", "grip", "grip が「しっかり握る・握り」", "grip = hold tightly"),
    cond("grip.understand", "grip", "grip が「把握・理解」", "get a grip on = understand and control"),
    cond("grip.attention", "grip", "grip が「心をつかむ」", "grip = hold someone's attention")],
    "grip は手で「しっかり握る」、get a grip on / come to grips with で「（状況を）把握する」、話や演説が主語なら「心をつかむ」。", ["主語が人の手か、物語かを見ます。"])

route("rd-honest-1", "honest", LD, {
    "k": ("To be honest, I didn't enjoy the meeting.", "honest", "honest.frank", "正直に言うと、その会議は楽しくなかった。"),
    "l": ("He is an honest man who always pays his debts.", "honest", "honest.truthful", "彼は借金を必ず返す正直な人だ。"),
    "m": ("Please give me your honest opinion of my essay.", "honest", "honest.frank", "私の作文について率直な意見を聞かせてください。"),
    "n": ("An honest shop owner returned the lost wallet.", "honest", "honest.truthful", "正直な店主が落とし物の財布を返してくれた。"),
    "o": ("The witness gave an honest account to the police.", "honest", "honest.truthful", "目撃者は警察にうそのない説明をした。"),
    "p": ("Let me be honest: this plan won't work.", "honest", "honest.frank", "率直に言わせて。この計画はうまくいかない。"),
    "q": ("Children should learn to be honest.", "honest", "honest.truthful", "子どもは正直であることを学ぶべきだ。"),
}, [cond("honest.frank", "honest", "honest が「率直に（本心を）言う」", "honest = frank about your opinion"),
    cond("honest.truthful", "honest", "honest が「正直な・うそをつかない（人柄）」", "honest = truthful by character"),
    cond("honest.frank", "honest", "honest が「率直に（本心を）言う」（2回目）", "honest = frank about your opinion (again)")],
    "honest は人柄としての「正直な・うそをつかない」と、意見を「率直に言う」（to be honest / honest opinion / be honest with ～）。後者は、相手に気をつかわず本心を伝えることです。", ["意見を言う場面か、人柄の説明かを見ます。"])

pack = {
    "schemaVersion": 1, "packId": "drama-rain-prep-v1", "packVersion": 1,
    "title": "ドラマ予習：雨がやむまで（8語）", "createdAt": "2026-11-20",
    "note": "会話ショートドラマ「雨がやむまで」の予習用。ドラマ本文とは別の例文。開発担当AI（Claude）が作成・確認。人による監修・辞書照合は未実施。",
    "drama": "rain-until-it-stops",
    "words": [{"text": w} for w in sorted({w for p in puzzles for w in p["targetWords"]})],
    "senses": senses, "contexts": contexts, "puzzles": puzzles,
}
out = pathlib.Path(sys.argv[1])
out.write_text(json.dumps(pack, ensure_ascii=False, indent=1))
from collections import Counter
print(out, len(puzzles), Counter(p["type"] for p in puzzles), [w["text"] for w in pack["words"]])
