#!/usr/bin/env python3
"""先行問題パック（リスト1・2の20語）を生成する。

問題は開発担当（Claude, AI）が作成した教材文。各問題は下記チェックリストで
AIが確認したもので、人による監修・辞書照合は行っていない（review.humanReviewed=false）。
確認しきれない問題は status="draft" にして出題対象から外す。
"""
import json, sys, pathlib

TODAY = "2026-11-19"
REVIEW = {
    "reviewer": "開発担当AI（Claude）",
    "method": "AIによる確認: 英文の自然さ / 語義と用法IDの一致 / 空欄の語形 / 誤答が少なくとも1文で成立しないこと / 許容別解 / 場面の曖昧さ",
    "humanReviewed": False,
    "sources": [],
    "date": TODAY,
}

senses = []
contexts = []
puzzles = []

def S(sid, word, gloss, pos="", nuance="", confusables=None, helper=False):
    senses.append({"id": sid, "word": word, "pos": pos, "gloss": gloss, "nuance": nuance,
                   "confusables": confusables or [], "helper": helper})

def C(cid, sid, en, ja, scene=""):
    contexts.append({"id": cid, "senseId": sid, "en": en, "ja": ja, "scene": scene, "difficulty": 2})
    return cid

# ---------------- 用法 ----------------
S("outstanding.excellent", "outstanding", "際立って優れた", "形")
S("outstanding.unpaid", "outstanding", "未払いの", "形", "請求書・残高など", ["overdue"])
S("outstanding.unresolved", "outstanding", "未解決の・残っている", "形", "問題・課題など")
S("yield.produce", "yield", "（作物・利益・結果を）生む・産出する", "動")
S("yield.give_way", "yield", "（車・人に）道を譲る", "動", "交通標識 YIELD")
S("yield.give_in", "yield", "（圧力・要求に）屈する・応じる", "動", "yield to ～")
S("assume.suppose", "assume", "（確かめずに）～だと思い込む・想定する", "動")
S("assume.take_on", "assume", "（役職・責任を）引き受ける・就く", "動")
S("admission.entry", "admission", "入場・入学（の許可）", "名")
S("admission.confession", "admission", "（過ち・事実を）認めること", "名", "an admission of ～")
S("admission.hospital", "admission", "入院", "名", "hospital admission")
S("lean.rest", "lean", "体を傾ける・寄りかかる", "動")
S("lean.toward", "lean", "（意見・気持ちが）～に傾く", "動", "lean toward ～")
S("lean.thin", "lean", "（脂肪が少なく）引き締まった・やせた", "形")
S("lean.efficient", "lean", "（組織・運営が）無駄のない・少人数の", "形")
S("stall.booth", "stall", "露店・屋台", "名")
S("stall.stop", "stall", "（交渉・エンジンなどが）止まる・行き詰まる", "動")
S("stall.delay", "stall", "（返事を）引き延ばす・時間稼ぎをする", "動", "stall for time")
S("outlet.socket", "outlet", "コンセント（差し込み口）", "名", "米語。英語では socket")
S("outlet.store", "outlet", "販売店・直販店", "名", "retail outlet")
S("outlet.release", "outlet", "（感情・エネルギーの）はけ口", "名", "an outlet for ～")
S("firm.company", "firm", "会社・事務所", "名", "law firm など")
S("firm.definite", "firm", "断固とした・確固たる", "形")
S("firm.solid", "firm", "固い・しっかりした", "形")
S("decline.decrease", "decline", "減少（する）・低下（する）", "名/動")
S("decline.refuse", "decline", "（申し出・招待を丁寧に）断る", "動")
S("decline.worsen", "decline", "（健康・質が）衰える", "動")
S("net.mesh", "net", "網・ネット", "名")
S("net.after", "net", "正味の・差し引き後の", "形", "net profit / net weight")
S("net.earn", "net", "（純益として）得る", "動", "The sale netted ～")
S("consist.of", "consist", "consist of ～：～から成る", "動", "ofが必要。進行形にしない", ["comprise"])
S("comprise.consist", "comprise", "～から成る（of を付けない）", "動", "", ["consist"])
S("outcome.result", "outcome", "（最終的な）結果・成り行き", "名", "良し悪しに中立", ["consequence", "result"])
S("consequence.result", "consequence", "（行為の）結果・影響", "名", "好ましくない結果に使うことが多い", ["outcome", "result"])
S("comply.obey", "comply", "comply with ～：（規則・要求に）従う", "動", "with が必要", ["obey", "follow"])
S("fare.price", "fare", "（乗り物の）運賃", "名", "", ["fee", "fine"])
S("fare.do", "fare", "（物事を）やっていく・うまくいく", "動", "How did you fare?")
S("modest.small", "modest", "ささやかな・控えめな（量・規模）", "形")
S("modest.humble", "modest", "謙虚な", "形")
S("complimentary.free", "complimentary", "無料の・サービスの", "形", "", ["complementary"])
S("complimentary.praise", "complimentary", "称賛の・ほめる", "形")
S("content.satisfied", "content", "満足して（いる）", "形", "be content with ～")
S("content.inside", "content", "中身・内容（contents）", "名")
S("witness.see", "witness", "目撃する", "動")
S("witness.person", "witness", "証人・目撃者", "名")
S("witness.era", "witness", "（時代・場所が出来事を）経験する・見る", "動", "主語が時代や場所")
# 補助語（ユーザーの単語リストに自動追加しない）
for sid, w, g in [
    ("include.part", "include", "（一部として）含む"), ("result.result", "result", "結果"),
    ("obey.obey", "obey", "（人・命令に）従う"), ("follow.instructions", "follow", "（指示に）従う"),
    ("overdue.late", "overdue", "期限を過ぎた"), ("excellent.great", "excellent", "優れた"),
    ("fee.fee", "fee", "（サービス・入場の）料金"), ("fine.penalty", "fine", "罰金"),
    ("humble.humble", "humble", "謙虚な"), ("slight.small", "slight", "わずかな"),
    ("complementary.match", "complementary", "補い合う"), ("compliment.praise", "compliment", "ほめ言葉"),
    ("satisfied.satisfied", "satisfied", "満足した"), ("produce.make", "produce", "生産する"),
    ("giveway.giveway", "give way", "道を譲る"), ("overdue.rent", "overdue", "期限を過ぎた"),
    ("stand.booth", "stand", "売店"), ("halt.stop", "halt", "停止"),
    ("open.open", "open", "開店する"), ("exit.exit", "exit", "出口"),
    ("entrance.entrance", "entrance", "入場"), ("admit.confess", "admit", "認める"),
    ("hospitalize.h", "hospitalize", "入院させる"), ("slim.slim", "slim", "ほっそりした"),
    ("decrease.d", "decrease", "減る"), ("refuse.r", "refuse", "拒む"),
    ("profit.p", "profit", "利益"), ("see.see", "see", "見る"), ("none.none", "-", "対象語なし"),
]:
    S(sid, w, g, helper=True)

# ---------------- 共通単語探し ----------------
V2 = {"c-assume-1", "r-net-1", "d-decline-1"}  # 2026-11-19 メモ修正に合わせて解説・ヒントを更新
# 2026-11-19 意味ルートのカードを全て対象語に（別の語のカードは意味を考えずに除外できるため）
ROUTES_V = {"r-yield-1", "r-outstanding-1", "r-lean-1", "r-stall-1", "r-outlet-1", "r-admission-1", "r-decline-1", "r-net-1"}
def ver(pid): return (3 if pid in V2 else 2) if pid in ROUTES_V else (2 if pid in V2 else 1)
def common(pid, word, items, options, answers, notes, hints, explanation, status="approved", difficulty=1):
    sents = []
    cids = []
    for i, (text, sid, ja, meaning) in enumerate(items):
        cid = C(f"{pid}.c{i}", sid, text.replace("___", word), ja)
        cids.append(cid)
        sents.append({"text": text, "senseId": sid, "contextId": cid, "ja": ja, "meaning": meaning})
    puzzles.append({
        "id": pid, "type": "common", "version": ver(pid), "status": status, "review": REVIEW if status == "approved" else {**REVIEW, "notes": "確認未了"},
        "targetWords": [word], "senseIds": sorted({s[1] for s in items}), "directSenseIds": [],
        "contextIds": cids, "difficulty": difficulty, "sentences": sents, "options": options,
        "answers": answers, "distractorNotes": notes, "hints": hints, "explanation": explanation,
    })

common("c-outstanding-1", "outstanding", [
    ("She received an award for her ___ work on the project.", "outstanding.excellent", "彼女はプロジェクトでの際立った働きで賞を受けた。", "際立って優れた"),
    ("Please pay the ___ balance by the end of the month.", "outstanding.unpaid", "未払い残高を月末までにお支払いください。", "未払いの"),
    ("We still have two ___ issues to discuss before we sign.", "outstanding.unresolved", "署名の前に話し合うべき未解決の問題がまだ2つある。", "未解決の"),
], ["outstanding", "excellent", "remaining", "overdue"], ["outstanding"], {
    "excellent": "1文目には入るが、2文目 excellent balance（優れた残高）は意味が通らない。",
    "remaining": "2・3文目には入るが、1文目 her remaining work では賞の理由にならない。",
    "overdue": "2文目には入るが、1文目「期限切れの仕事で受賞」は不自然。",
}, ["2文目は請求書の話です。", "「目立つ・優れた」以外に、お金と課題について『まだ片づいていない』という意味があります。"],
   "outstanding は「突き出て目立つ」→「優れた」のほか、「未処理のまま残っている」→「未払いの・未解決の」の意味でも使います。TOEICでは outstanding balance / invoice が頻出です。")

common("c-yield-1", "yield", [
    ("This field can ___ about two tons of rice a year.", "yield.produce", "この畑は年に約2トンの米を産出できる。", "産出する"),
    ("Drivers must ___ to pedestrians at this crossing.", "yield.give_way", "この横断歩道では運転者は歩行者に道を譲らなければならない。", "道を譲る"),
    ("The government refused to ___ to pressure from the protesters.", "yield.give_in", "政府は抗議者の圧力に屈することを拒んだ。", "屈する"),
], ["yield", "produce", "give", "stop"], ["yield"], {
    "produce": "1文目には入るが、produce to pedestrians とは言わない。",
    "give": "give to pedestrians では「道を譲る」にならない（give way が必要）。",
    "stop": "stop to pedestrians は不自然で、1文目にも入らない。",
}, ["2・3文目はどちらも yield to ～ の形です。", "交通標識の YIELD は「譲れ」の意味です。"],
   "yield は「（産物・成果を）出す」と「（相手に）譲る・屈する」の両方を持ちます。to ～ が続くと「譲る／屈する」側の意味になりやすいです。")

common("c-assume-1", "assume", [
    ("Don't ___ that everyone already knows the new rules.", "assume.suppose", "全員がすでに新しい規則を知っていると思い込まないで。", "思い込む"),
    ("Ms. Kato will ___ the role of manager next month.", "assume.take_on", "加藤さんは来月マネージャーの役職に就く。", "（役職に）就く"),
    ("Who will ___ responsibility for the delay?", "assume.take_on", "遅延の責任は誰が負うのか。", "（責任を）引き受ける"),
], ["assume", "take", "think", "expect"], ["assume"], {
    "take": "2・3文目には入るが、Don't take that ～ とは言わない。",
    "think": "1文目には入るが、think the role / think responsibility は不可。",
    "expect": "1文目には入るが、expect the role of manager は意味が通らない。",
}, ["2・3文目は『役職』『責任』が目的語です。", "「思い込む・想定する」の意味は1文目だけです。"],
   "assume は「（根拠なく）そうだと思う」と「（役職・責任を）引き受ける」の2つが重要です。後ろが that 節か、role / responsibility などの名詞かで見分けます。")

common("c-admission-1", "admission", [
    ("___ to the museum is free on Sundays.", "admission.entry", "日曜日は博物館への入場が無料だ。", "入場"),
    ("Her ___ that she had made a mistake surprised everyone.", "admission.confession", "彼女が自分の誤りを認めたことに皆が驚いた。", "認めること"),
    ("He applied for ___ to three universities.", "admission.entry", "彼は3つの大学に入学を出願した。", "入学（の許可）"),
], ["admission", "entrance", "entry", "confession"], ["admission"], {
    "entrance": "1文目には入るが、Her entrance that she had made a mistake は不可。",
    "entry": "1文目には入るが、2文目の「that 節で内容を認める」意味はない。",
    "confession": "2文目には入るが、Confession to the museum は意味が通らない。",
}, ["2文目は that 節で『何を』認めたかが続いています。"],
   "admission は動詞 admit（入れる／認める）の名詞です。そのため「入場・入学」と「（過ちを）認めること」の両方の意味になります。",
   difficulty=2)

common("c-outlet-1", "outlet", [
    ("Is there a free ___ near the desk? My laptop needs charging.", "outlet.socket", "机の近くに空いているコンセントはある？ノートPCを充電したい。", "コンセント"),
    ("The company opened a new retail ___ in Nagoya.", "outlet.store", "その会社は名古屋に新しい小売店を開いた。", "販売店"),
    ("Running is a good ___ for stress.", "outlet.release", "ランニングはストレスの良いはけ口だ。", "はけ口"),
], ["outlet", "socket", "store", "exit"], ["outlet"], {
    "socket": "1文目には入るが、retail socket は不可。",
    "store": "2文目には入るが、1文目 a free store（無料の店）は意味が違い、3文目 a good store for stress も不自然。",
    "exit": "「出口」の意味だけでは、充電にも小売にも合わない。",
}, ["1文目は充電の話です。", "メモの「出口」から、電気の出口・商品の出口・感情の出口と考えます。"],
   "outlet は「出口」が核で、電気の出口＝コンセント、商品の出口＝販売店、感情の出口＝はけ口と広がります。")

common("c-lean-1", "lean", [
    ("Don't ___ against the door; it might open.", "lean.rest", "ドアに寄りかからないで。開くかもしれない。", "寄りかかる"),
    ("He stays ___ by swimming every morning.", "lean.thin", "彼は毎朝泳いで引き締まった体を保っている。", "引き締まった"),
    ("Most of the committee members ___ toward the second plan.", "lean.toward", "委員の大半は2つ目の案に傾いている。", "（意見が）傾く"),
], ["lean", "rest", "thin", "slim"], ["lean"], {
    "rest": "1文目には入るが、He stays rest は文法的に不可。",
    "thin": "2文目には入るが、Don't thin against the door は不可。",
    "slim": "2文目には入るが、1・3文目の動詞の位置に入らない。",
}, ["1・3文目は動詞、2文目は形容詞の位置です。"],
   "lean は動詞で「傾く・寄りかかる」、そこから「意見が傾く」。形容詞では「脂肪のない・引き締まった」です。")

common("c-stall-1", "stall", [
    ("We bought fresh fruit at a ___ in the market.", "stall.booth", "市場の露店で新鮮な果物を買った。", "露店"),
    ("The talks may ___ if neither side compromises.", "stall.stop", "どちらも譲歩しなければ交渉は行き詰まるかもしれない。", "行き詰まる"),
    ("He tried to ___ for time by asking more questions.", "stall.delay", "彼はさらに質問をして時間稼ぎをしようとした。", "時間稼ぎをする"),
], ["stall", "stand", "stop", "delay"], ["stall"], {
    "stand": "1文目には入るが、The talks may stand は「行き詰まる」にならない。",
    "stop": "2文目には入るが、stop for time とは言わず、市場の露店の意味もない。",
    "delay": "1文目 at a delay in the market は意味が通らない。",
}, ["3文目の stall for time は決まった言い方です。"],
   "stall は「（家畜の）仕切り」→「露店」、また「（エンジンなどが）止まる」→「（交渉が）行き詰まる」「（わざと）引き延ばす」と使われます。",
   difficulty=2)

common("c-firm-1", "firm", [
    ("She works for a law ___ in Tokyo.", "firm.company", "彼女は東京の法律事務所で働いている。", "事務所・会社"),
    ("The CEO made a ___ decision to invest in new technology.", "firm.definite", "CEOは新技術に投資する断固とした決定を下した。", "断固とした"),
    ("This mattress is too ___ for me; I prefer a softer one.", "firm.solid", "このマットレスは私には硬すぎる。もっと柔らかいのがいい。", "固い"),
], ["firm", "company", "hard", "strong"], ["firm"], {
    "company": "3文目 too company は文法的に不可。1文目も law firm が定型。",
    "hard": "3文目には入るが、a law hard は不可。",
    "strong": "2文目には入るが、a law strong は不可。",
}, ["1文目は名詞、2・3文目は形容詞の位置です。", "リスト2の例文 made a firm decision の firm です。"],
   "firm は形容詞で「固い・ぐらつかない」→「断固とした」。名詞では「会社（特に法律・会計などの事務所）」です。")

# 未確認（出題対象外）：3文目（都市が主語の witness）の自然さと、see が3文目に入る余地の確認が未了
common("c-witness-draft", "witness", [
    ("Did anyone ___ the accident?", "witness.see", "誰か事故を目撃しましたか。", "目撃する"),
    ("She was called to court as a ___.", "witness.person", "彼女は証人として法廷に呼ばれた。", "証人"),
    ("This city will ___ big changes in the next ten years.", "witness.era", "この街は今後10年で大きな変化を経験するだろう。", "経験する"),
], ["witness", "see", "observe", "watch"], ["witness"], {
    "see": "2文目 as a see は不可。", "observe": "2文目は不可。", "watch": "2文目 as a watch は意味が違う。",
}, [], "witness は「目撃する」「証人」「（時代・場所が）経験する」。", status="draft")

# ---------------- 単語入れ替え ----------------
def swap(pid, targets, slots, explanation, hints, direct=None, difficulty=1):
    cids, sids, tiles, out = [], set(), [], []
    for i, (text, accept, sid, ja, why) in enumerate(slots):
        cid = C(f"{pid}.c{i}", sid, text.replace("___", accept[0]), ja)
        cids.append(cid)
        sids.add(sid)
        tiles.append(accept[0])
        out.append({"text": text, "accept": accept, "senseId": sid, "contextId": cid, "ja": ja, "why": why})
    tsenses = [s for s in sorted(sids) if s.split(".")[0] in [t.replace(" ", "") for t in targets]]
    puzzles.append({
        "id": pid, "type": "swap", "version": 1, "status": "approved", "review": REVIEW,
        "targetWords": targets, "senseIds": sorted(sids), "directSenseIds": direct if direct is not None else tsenses,
        "contextIds": cids, "difficulty": difficulty, "tiles": [{"id": t, "text": t} for t in tiles],
        "slots": out, "hints": hints, "explanation": explanation,
    })

swap("s-consist-1", ["consist", "comprise"], [
    ("The committee ___ of five members.", ["consists"], "consist.of", "委員会は5人で構成されている。", "後ろに of があるので consist。"),
    ("The committee ___ five members.", ["comprises", "includes"], "comprise.consist", "委員会は5人から成る。", "of なしで全体の構成を言うのは comprise。"),
    ("The price ___ breakfast and dinner.", ["includes"], "include.part", "料金には朝食と夕食が含まれる。", "料金の一部として含むのは include。"),
], "consist は必ず consist of、comprise は of を付けずに目的語を取ります。include は「一部として含む」で、全体の構成を言い切りません。", ["of の有無に注目してください。"])

swap("s-outcome-1", ["outcome", "consequence"], [
    ("Nobody can predict the ___ of tomorrow's vote.", ["outcome", "result"], "outcome.result", "明日の投票の結果は誰にも予想できない。", "投票・交渉の最終的な結末は outcome（result も可）。"),
    ("Breaking the contract could have serious ___ for the company.", ["consequences"], "consequence.result", "契約違反は会社に深刻な影響をもたらしうる。", "行為が引き起こす（悪い）結果は consequences。"),
    ("As a ___ of the storm, all flights were canceled.", ["result"], "result.result", "嵐の結果、全便が欠航した。", "As a result of ～ は定型。冠詞 a と単数形が必要。"),
], "outcome は「最終的にどう決着したか」、consequence は「ある行為・出来事が引き起こした結果（しばしば好ましくない）」です。", ["3文目は As a ___ of の決まった形です。"])

swap("s-comply-1", ["comply"], [
    ("All visitors must ___ with the safety rules.", ["comply"], "comply.obey", "来訪者は全員、安全規則に従わなければならない。", "with を取るのは comply。"),
    ("Children should ___ their parents.", ["obey"], "obey.obey", "子どもは親の言うことを聞くべきだ。", "人に従うのは obey（with 不要）。"),
    ("Please ___ the instructions on the screen.", ["follow", "obey"], "follow.instructions", "画面の指示に従ってください。", "指示に沿って進めるのは follow。"),
], "comply は comply with ～ の形で規則・要求に従います。obey は人や命令に直接従い、follow は手順・指示に沿って行動します。", ["with の有無に注目してください。"])

swap("s-outstanding-1", ["outstanding"], [
    ("The bill is still ___; please pay it by Friday.", ["outstanding", "overdue"], "outstanding.unpaid", "請求書はまだ未払いです。金曜までにお支払いください。", "未払いの意味の outstanding。"),
    ("His work is ___; he's the best on the team.", ["excellent", "outstanding"], "excellent.great", "彼の仕事は優秀で、チームで一番だ。", "優れているのは excellent（outstanding も可）。"),
    ("The library book is ___; please return it today.", ["overdue"], "overdue.late", "図書館の本が返却期限を過ぎています。今日返してください。", "返却期限切れは overdue。"),
], "outstanding は「優れた」と「未払いの」の両方に使えます。overdue は「期限を過ぎた」で、図書館の本には outstanding は使いません。", ["3文目に入る語は1つだけです。"], difficulty=2)

swap("s-fare-1", ["fare"], [
    ("The bus ___ went up to 250 yen.", ["fare"], "fare.price", "バスの運賃が250円に上がった。", "乗り物の運賃は fare。"),
    ("He had to pay a ___ for parking illegally.", ["fine"], "fine.penalty", "彼は違法駐車で罰金を払わなければならなかった。", "罰金は fine。"),
    ("The museum's entrance ___ is 1,000 yen.", ["fee"], "fee.fee", "博物館の入場料は1,000円だ。", "入場・サービスの料金は fee。"),
], "料金を表す語の使い分け：乗り物は fare、入場・手数料は fee、罰金は fine。", ["乗り物・罰則・施設のどれかを考えます。"])

swap("s-modest-1", ["modest"], [
    ("Despite winning the award, he remained ___.", ["humble", "modest"], "humble.humble", "受賞しても彼は謙虚なままだった。", "人の態度は humble（modest も可）。"),
    ("There was only a ___ increase in sales.", ["modest", "slight"], "modest.small", "売上はささやかな伸びにとどまった。", "数量が控えめなのは modest。"),
    ("I have a ___ headache, but it's not serious.", ["slight"], "slight.small", "軽い頭痛がするが深刻ではない。", "症状が軽いのは slight。modest headache とは言わない。"),
], "modest は「謙虚な」と「（量・規模が）ささやかな」の両方の意味を持ちます。症状の軽さには slight を使います。", ["まず3文目に入る語を決めると解けます。"], difficulty=2)

swap("s-complimentary-1", ["complimentary"], [
    ("Breakfast is ___ for all hotel guests.", ["complimentary"], "complimentary.free", "宿泊客は全員、朝食が無料です。", "無料サービスは complimentary。"),
    ("The two colors are ___; they look great together.", ["complementary"], "complementary.match", "その2色は互いを引き立て合い、よく合う。", "補い合うのは complementary（e のつづり）。"),
    ("She paid me a ___ on my presentation.", ["compliment"], "compliment.praise", "彼女は私の発表をほめてくれた。", "pay a compliment で「ほめる」。名詞。"),
], "complimentary（無料の・称賛の）と complementary（補完的な）はつづり1字違いです。compliment は名詞・動詞の「ほめ言葉／ほめる」。", ["2文目は『補い合う』です。"])

swap("s-content-1", ["content"], [
    ("She seemed ___ with the results of the annual review.", ["content", "satisfied"], "content.satisfied", "彼女は年次評価の結果に満足している様子だった。", "be content with ～ ＝満足して。satisfied も可。"),
    ("The ___ of the box were damaged during shipping.", ["contents"], "content.inside", "箱の中身が輸送中に破損した。", "中身は複数形 contents。"),
    ("Customers were ___ with the new service.", ["satisfied", "content"], "satisfied.satisfied", "顧客は新サービスに満足していた。", "satisfied with ～。content も可。"),
], "content は形容詞で「満足して」（発音は後ろにアクセント）、名詞で「中身・内容」（前にアクセント）。中身の意味では contents と複数形にすることが多いです。1文目と3文目は content と satisfied のどちらでも正解です。", ["2文目は were に合う複数形です。"])

# ---------------- 会話修復 ----------------
def dialogue(pid, targets, scene, lines, cards, blanks, key, clue, explanation, hints, difficulty=1):
    cids, sids = [], set()
    for c in cards:
        if c.get("senseId"):
            cid = C(f"{pid}.{c['id']}", c["senseId"], c["text"], c["ja"], scene)
            c["contextId"] = cid
            cids.append(cid)
            sids.add(c["senseId"])
    keysense = next(c["senseId"] for c in cards if c["id"] == key)
    puzzles.append({
        "id": pid, "type": "dialogue", "version": ver(pid), "status": "approved", "review": REVIEW,
        "targetWords": targets, "senseIds": sorted(sids), "directSenseIds": [keysense],
        "contextIds": [next(c["contextId"] for c in cards if c["id"] == key)], "difficulty": difficulty,
        "scene": scene, "lines": lines, "cards": cards, "blanks": [{"accept": b} for b in blanks],
        "keyCardId": key, "clue": clue, "hints": hints, "explanation": explanation,
    })

def L(sp, text=None, blank=None):
    return {"speaker": sp, "text": text} if blank is None else {"speaker": sp, "blank": blank}

dialogue("d-complimentary-1", ["complimentary"], "ホテルのフロントで、宿泊客が朝食について尋ねる。", [
    L("宿泊客", "Excuse me, how much is the breakfast?"), L("スタッフ", blank=0),
    L("宿泊客", "Oh, great! What time does it start?"), L("スタッフ", blank=1)],
    [{"id": "a", "text": "It's complimentary for all guests staying with us.", "senseId": "complimentary.free", "ja": "ご宿泊の方は全員無料です。"},
     {"id": "b", "text": "It's served from 6:30 to 10:00 in the lobby.", "ja": "ロビーで6時半から10時まで提供しています。"},
     {"id": "c", "text": "Thank you for your complimentary remarks.", "senseId": "complimentary.praise", "ja": "おほめの言葉をありがとうございます。"}],
    [["a"], ["b"]], "a", "値段の質問に「Oh, great!」と喜んでいるので、1つ目は無料だと伝えるセリフ。2つ目は時間の質問への答え。",
    "complimentary は「無料の」と「称賛の」の2つの意味。値段を聞かれた場面なので「無料の」です。", ["宿泊客は値段を聞いています。"])

dialogue("d-outstanding-1", ["outstanding"], "経理担当者が取引先に電話をかける。", [
    L("A", "Hello, I'm calling about invoice No. 512."), L("B", blank=0), L("A", blank=1),
    L("B", "I'm sorry. We'll transfer the money today.")],
    [{"id": "a", "text": "Yes? Is there a problem with it?", "ja": "はい、何か問題がありましたか。"},
     {"id": "b", "text": "The payment is still outstanding. It was due last Friday.", "senseId": "outstanding.unpaid", "ja": "お支払いがまだです。期限は先週の金曜でした。"},
     {"id": "c", "text": "Your team did an outstanding job on it.", "senseId": "outstanding.excellent", "ja": "御社チームの仕事は素晴らしかったです。"}],
    [["a"], ["b"]], "b", "最後に B が謝って「今日送金します」と言うので、直前は支払いが済んでいないという指摘。",
    "outstanding は請求書・支払いについて言うと「未払いの」。ほめ言葉の outstanding job では謝罪と送金につながりません。", ["最後のセリフは謝罪と送金です。"])

dialogue("d-assume-1", ["assume"], "社内の休憩スペースで、同僚が人事の話をしている。", [
    L("A", "Mr. Ito is retiring in March."), L("B", blank=0), L("A", "Ms. Mori. It was announced this morning."),
    L("B", blank=1), L("A", "Yes, she's worked there for ten years.")],
    [{"id": "a", "text": "Really? Who will assume his position?", "senseId": "assume.take_on", "ja": "本当？誰が後任になるの？"},
     {"id": "b", "text": "Good choice. She knows the sales team well, doesn't she?", "ja": "いい人選だね。彼女は営業チームをよく知っているよね？"},
     {"id": "c", "text": "I assume he'll have a farewell party.", "senseId": "assume.suppose", "ja": "送別会があるんだろうね。"}],
    [["a"], ["b"]], "a", "A が「Ms. Mori.」と人名で答えているので、直前は「誰が」と聞く質問。最後の Yes は付加疑問 doesn't she? への答え。",
    "assume his position は「彼の役職を引き継ぐ」。I assume ～ は「～だと思う」で、人名の答えにはつながりません。", ["A は人の名前だけで答えています。"], difficulty=2)

dialogue("d-yield-1", ["yield"], "銀行の窓口で、顧客が投資先を相談する。", [
    L("顧客", "Which plan would you recommend for five years?"), L("担当者", blank=0), L("顧客", blank=1),
    L("担当者", "There's some risk, but it's been stable for ten years.")],
    [{"id": "a", "text": "This bond fund yields about 3% a year.", "senseId": "yield.produce", "ja": "この債券ファンドは年に約3%の利回りです。"},
     {"id": "b", "text": "That sounds good. Is it safe?", "ja": "いいですね。安全ですか。"},
     {"id": "c", "text": "Please yield to cars coming from the right.", "senseId": "yield.give_way", "ja": "右から来る車に道を譲ってください。"}],
    [["a"], ["b"]], "a", "おすすめを聞かれた担当者の答えで、最後に「リスク」と「安定」の話が続く。投資の利回りの話。",
    "yield は投資では「（利益を）生む」。銀行の場面で「道を譲る」は合いません。", ["銀行の投資相談です。"])

dialogue("d-comply-1", ["comply"], "工場見学の受付で、見学者がヘルメットについて尋ねる。", [
    L("見学者", "Do I really need to wear this helmet? We're only walking through."), L("スタッフ", blank=0),
    L("見学者", blank=1), L("スタッフ", "Thank you. Please follow me.")],
    [{"id": "a", "text": "I'm afraid so. Everyone must comply with our safety rules.", "senseId": "comply.obey", "ja": "申し訳ありませんが必要です。全員が安全規則に従う必要があります。"},
     {"id": "b", "text": "All right. I'll put it on.", "ja": "わかりました。かぶります。"},
     {"id": "c", "text": "It's complimentary for all visitors.", "senseId": "complimentary.free", "ja": "見学者の方は無料です。"}],
    [["a"], ["b"]], "a", "「本当に必要？」に対して、見学者が「わかりました。かぶります」と応じているので、規則で必要だと伝えるセリフが入る。",
    "comply with ～ は「（規則に）従う」。つづりの似た complimentary（無料の）は、必要かどうかの質問に答えていません。", ["つづりの似た語に注意。"], difficulty=2)

dialogue("d-fare-1", ["fare"], "友人同士の会話。A は今朝、転職の面接を受けた。", [
    L("A", "I had my job interview this morning."), L("B", blank=0), L("A", blank=1),
    L("B", "That's great! When will you hear back?")],
    [{"id": "a", "text": "Oh, how did you fare?", "senseId": "fare.do", "ja": "へえ、どうだった？"},
     {"id": "b", "text": "Better than I expected. They seemed to like me.", "ja": "思ったより良かった。気に入ってもらえたみたい。"},
     {"id": "c", "text": "The taxi fare to the office was 3,000 yen.", "senseId": "fare.price", "ja": "会社までのタクシー代が3,000円だった。"}],
    [["a"], ["b"]], "a", "A の答え「思ったより良かった」は、出来ばえを聞く質問への返事。How did you fare? は「どうだった？」。",
    "fare は名詞で「運賃」ですが、動詞で「（物事が）うまくいく・やっていく」の意味もあります。タクシー代の話では B の「That's great!」につながりません。", ["A は出来ばえを答えています。"], difficulty=2)

dialogue("d-witness-1", ["witness"], "交差点で事故があり、警察官が周囲の人に話を聞いている。", [
    L("警察官", "Did anyone see what happened?"), L("通行人", blank=0), L("警察官", blank=1),
    L("通行人", "Sure. It's 090-1234-5678.")],
    [{"id": "a", "text": "Yes, I witnessed it. The truck didn't stop at the red light.", "senseId": "witness.see", "ja": "はい、見ました。トラックが赤信号で止まりませんでした。"},
     {"id": "b", "text": "Thank you. Could you give me your phone number?", "ja": "ありがとうございます。電話番号を教えていただけますか。"},
     {"id": "c", "text": "This town has witnessed many changes over the years.", "senseId": "witness.era", "ja": "この町は長年多くの変化を見てきました。"}],
    [["a"], ["b"]], "a", "「誰か見ましたか」への答えで、具体的な目撃内容が続く。最後に電話番号を答えるので、2つ目は番号を尋ねるセリフ。",
    "witness は人が主語だと「目撃する」。町や時代が主語の witness は「（変化などを）経験してきた」で、事故の目撃にはなりません。", ["警察官は事故を見た人を探しています。"])

dialogue("d-decline-1", ["decline"], "同僚同士の会話。B は銀行から内定をもらっていた。", [
    L("A", "Did you accept the job offer from Sakura Bank?"), L("B", blank=0), L("A", blank=1),
    L("B", "Mostly the long commute. It would take two hours each way.")],
    [{"id": "a", "text": "No, I decided to decline it.", "senseId": "decline.refuse", "ja": "いや、辞退することにしたよ。"},
     {"id": "b", "text": "Really? Why?", "ja": "本当？どうして？"},
     {"id": "c", "text": "Their sales declined by 5% last year.", "senseId": "decline.decrease", "ja": "あそこは去年売上が5%落ちたんだ。"}],
    [["a"], ["b"]], "a", "「内定を受けたか」への答えで、その後「どうして？」「通勤が長いから」と続くので、断った理由を聞く流れ。",
    "decline は人が申し出を主語に取ると「（丁寧に）断る」、売上などが主語だと「減少する」。", ["最後のセリフは断った理由です。"])

# ---------------- 意味ルート ----------------
# レイアウト：S=始点, G=終点, 英字=カードID
def route(pid, word, layout, cards, conds, explanation, hints, difficulty=2):
    rows = [r.split() for r in layout.strip().split("\n")]
    cells, start, goal = [], None, None
    for r, row in enumerate(rows):
        for c, k in enumerate(row):
            if k == "S": start = [r, c]
            elif k == "G": goal = [r, c]
            else: cells.append({"r": r, "c": c, "cardId": k})
    cl = []
    cids = []
    for k, (text, w, sid, ja) in cards.items():
        cid = C(f"{pid}.{k}", sid, text, ja)
        cids.append(cid)
        cl.append({"id": k, "text": text, "word": w, "senseId": sid, "ja": ja, "contextId": cid})
    puzzles.append({
        "id": pid, "type": "route", "version": ver(pid), "status": "approved", "review": REVIEW,
        "targetWords": [word], "senseIds": sorted({c["senseId"] for c in conds}), "directSenseIds": [],
        "contextIds": cids, "difficulty": difficulty,
        "board": {"rows": len(rows), "cols": len(rows[0]), "start": start, "goal": goal, "cells": cells},
        "cards": cl, "conditions": conds, "hints": hints, "explanation": explanation,
    })

def cond(sid, word, ja, en):
    return {"senseId": sid, "word": word, "ja": ja, "en": en}

T1 = """
S A B
C D E
F H G
"""
T3 = """
S A G
C D E
F H I
"""

route("r-yield-1", "yield", T1, {
    "A": ("He would not yield to pressure from his boss.", "yield", "yield.give_in", "彼は上司の圧力に屈しなかった。"),
    "B": ("The new process yielded better results.", "yield", "yield.produce", "新しい工程はより良い結果を生んだ。"),
    "C": ("These apple trees yield a lot of fruit.", "yield", "yield.produce", "このリンゴの木はたくさん実をつける。"),
    "D": ("Yield to buses leaving the bus stop.", "yield", "yield.give_way", "バス停を出るバスに道を譲ること。"),
    "E": ("The investment yielded a 5% return.", "yield", "yield.produce", "その投資は5%の利益を生んだ。"),
    "F": ("The union refused to yield on wages.", "yield", "yield.give_in", "労働組合は賃金について譲歩を拒んだ。"),
    "H": ("The company finally yielded to customer demands.", "yield", "yield.give_in", "会社はついに顧客の要求に応じた。"),
}, [cond("yield.produce", "yield", "yield が「生む・産出する」", "yield = produce"),
    cond("yield.give_way", "yield", "yield が「道を譲る」", "yield = give way"),
    cond("yield.give_in", "yield", "yield が「屈する・応じる」", "yield = give in")],
    "yield の3つの用法をたどります。目的語が作物・利益・結果なら「生む」、to ＋車・人で交通の場面なら「道を譲る」、to ＋圧力・要求、または on ＋争点なら「屈する・譲歩する」です。", ["左上から下へ進むのが近道とは限りません。"])

route("r-outstanding-1", "outstanding", T1, {
    "A": ("The hotel offers outstanding service.", "outstanding", "outstanding.excellent", "そのホテルのサービスは際立って優れている。"),
    "B": ("She is an outstanding student.", "outstanding", "outstanding.excellent", "彼女は際立って優秀な学生だ。"),
    "C": ("Two outstanding issues will be discussed tomorrow.", "outstanding", "outstanding.unresolved", "未解決の2つの問題が明日話し合われる。"),
    "D": ("You have an outstanding balance of $200.", "outstanding", "outstanding.unpaid", "200ドルの未払い残高があります。"),
    "E": ("There are still some outstanding questions about the budget.", "outstanding", "outstanding.unresolved", "予算についてまだ未解決の疑問がある。"),
    "F": ("Please settle the outstanding amount by Friday.", "outstanding", "outstanding.unpaid", "未払い額を金曜までに清算してください。"),
    "H": ("He gave an outstanding performance last night.", "outstanding", "outstanding.excellent", "彼は昨夜すばらしい演技を見せた。"),
}, [cond("outstanding.excellent", "outstanding", "outstanding が「優れた」", "outstanding = excellent"),
    cond("outstanding.unpaid", "outstanding", "outstanding が「未払いの」", "outstanding = unpaid"),
    cond("outstanding.unresolved", "outstanding", "outstanding が「未解決の」", "outstanding = unresolved")],
    "同じ outstanding でも、人の働き・演技なら「優れた」、残高なら「未払いの」、問題・疑問なら「未解決の」です。", ["名詞が何かを見ます：service / balance / questions"])

route("r-lean-1", "lean", T3, {
    "A": ("The runner has a lean, strong body.", "lean", "lean.thin", "そのランナーは引き締まった強い体をしている。"),
    "C": ("Don't lean on the table; it's not stable.", "lean", "lean.rest", "テーブルに寄りかからないで。ぐらぐらしているから。"),
    "D": ("I'm leaning toward the cheaper option.", "lean", "lean.toward", "安い方の案に気持ちが傾いている。"),
    "E": ("We run a lean operation with only five staff.", "lean", "lean.efficient", "我々はたった5人で無駄のない運営をしている。"),
    "F": ("He leaned out of the window to wave.", "lean", "lean.rest", "彼は手を振るため窓から身を乗り出した。"),
    "H": ("Lean meat has less fat.", "lean", "lean.thin", "赤身の肉は脂肪が少ない。"),
    "I": ("Our team stayed lean during the slow season.", "lean", "lean.efficient", "閑散期の間、チームは少人数の無駄のない体制を保った。"),
}, [cond("lean.rest", "lean", "lean が「寄りかかる・体を傾ける」", "lean = rest your body"),
    cond("lean.toward", "lean", "lean が「（意見が）傾く」", "lean toward = prefer"),
    cond("lean.thin", "lean", "lean が「引き締まった・やせた」", "lean = thin and fit")],
    "lean は体の動きの「傾く」から意見の「傾く」へ。形容詞の lean は体なら「引き締まった」、組織なら「無駄のない」です。", ["終点は右上です。"])

route("r-stall-1", "stall", T1, {
    "A": ("He stalled for time by asking another question.", "stall", "stall.delay", "彼はもう一つ質問して時間稼ぎをした。"),
    "B": ("Farmers set up stalls along the road.", "stall", "stall.booth", "農家が道沿いに露店を出した。"),
    "C": ("She sells handmade soap at a stall near the station.", "stall", "stall.booth", "彼女は駅の近くの露店で手作り石けんを売っている。"),
    "D": ("The negotiations stalled over the price.", "stall", "stall.stop", "交渉は価格をめぐって行き詰まった。"),
    "E": ("We had lunch at a noodle stall.", "stall", "stall.booth", "麺の屋台で昼食をとった。"),
    "F": ("He stalled when I asked about the money.", "stall", "stall.delay", "お金のことを聞くと彼は答えをはぐらかした。"),
    "H": ("Stop stalling and give me an answer!", "stall", "stall.delay", "引き延ばしはやめて答えてくれ！"),
}, [cond("stall.booth", "stall", "stall が「露店・屋台」", "stall = booth"),
    cond("stall.stop", "stall", "stall が「止まる・行き詰まる」", "stall = stop making progress"),
    cond("stall.delay", "stall", "stall が「引き延ばす・時間稼ぎ」", "stall = delay on purpose")],
    "stall は名詞で「露店」、動詞で「（交渉・エンジンが）止まる」「（わざと）引き延ばす」。主語が交渉・車なら「止まる」、人が答えを避けているなら「引き延ばす」と見分けます。", ["名詞か動詞かをまず見ます。"])

route("r-outlet-1", "outlet", """
S A B
C D E
F H G
""", {
    "A": ("Plug the charger into the outlet by the window.", "outlet", "outlet.socket", "充電器を窓際のコンセントに差して。"),
    "B": ("Music is an outlet for my feelings.", "outlet", "outlet.release", "音楽は私の気持ちのはけ口だ。"),
    "C": ("Sports are a healthy outlet for young people's energy.", "outlet", "outlet.release", "スポーツは若者のエネルギーの健全なはけ口だ。"),
    "D": ("The brand has outlets in ten countries.", "outlet", "outlet.store", "そのブランドは10か国に販売店がある。"),
    "E": ("Painting is a creative outlet for her.", "outlet", "outlet.release", "絵を描くことは彼女の創造的なはけ口だ。"),
    "F": ("Is there an outlet near the sofa?", "outlet", "outlet.socket", "ソファの近くにコンセントはある？"),
    "H": ("Every seat on the train has a power outlet.", "outlet", "outlet.socket", "その列車は全席に電源コンセントがある。"),
}, [cond("outlet.socket", "outlet", "outlet が「コンセント」", "outlet = power socket"),
    cond("outlet.store", "outlet", "outlet が「販売店」", "outlet = store"),
    cond("outlet.release", "outlet", "outlet が「はけ口」", "outlet = a way to release feelings")],
    "outlet の核は「出口」。電気の出口、商品の出口、感情の出口と考えると3つの用法がつながります（歴史的な派生順の説明ではありません）。", ["充電・プラグの話か、店舗の話か、気持ちの話かで分けます。"])

route("r-admission-1", "admission", T3, {
    "A": ("Hospital admissions rise every winter.", "admission", "admission.hospital", "毎年冬には入院が増える。"),
    "C": ("Admission to the concert hall begins at 6 p.m.", "admission", "admission.entry", "コンサートホールへの入場は午後6時に始まる。"),
    "D": ("His silence was an admission of guilt.", "admission", "admission.confession", "彼の沈黙は罪を認めたも同然だった。"),
    "E": ("She gained admission to a top university.", "admission", "admission.entry", "彼女は一流大学への入学を許可された。"),
    "F": ("Admission is free for children under six.", "admission", "admission.entry", "6歳未満の子どもは入場無料です。"),
    "H": ("The report was an admission that the plan had failed.", "admission", "admission.confession", "その報告書は計画の失敗を認めるものだった。"),
    "I": ("Emergency admissions increased last month.", "admission", "admission.hospital", "先月、救急での入院が増えた。"),
}, [cond("admission.entry", "admission", "admission が「入場・入学」", "admission = entry"),
    cond("admission.confession", "admission", "admission が「認めること」", "admission = confession"),
    cond("admission.hospital", "admission", "admission が「入院」", "admission = entering a hospital")],
    "admission は admit（入れる／認める）の名詞。場所・学校に入れば「入場・入学」、病院なら「入院」、過ちなら「認めること」。", ["終点は右上です。"])

route("r-decline-1", "decline", T1, {
    "A": ("His health declined rapidly last year.", "decline", "decline.worsen", "去年、彼の健康は急速に衰えた。"),
    "B": ("He declined to comment on the rumor.", "decline", "decline.refuse", "彼はうわさについてのコメントを控えた。"),
    "C": ("There has been a steady decline in sales.", "decline", "decline.decrease", "売上が着実に減少している。"),
    "D": ("I'm afraid I must decline your invitation.", "decline", "decline.refuse", "残念ながらご招待を辞退しなければなりません。"),
    "E": ("Membership declined by 10% this year.", "decline", "decline.decrease", "今年、会員数は10%減った。"),
    "F": ("The town declined after the factory closed.", "decline", "decline.worsen", "工場が閉鎖されてから町は衰退した。"),
    "H": ("The quality of the service has declined since the merger.", "decline", "decline.worsen", "合併以来、サービスの質が落ちている。"),
}, [cond("decline.decrease", "decline", "decline が「減少（する）」", "decline = go down in number"),
    cond("decline.refuse", "decline", "decline が「（丁寧に）断る」", "decline = politely say no"),
    cond("decline.worsen", "decline", "decline が「（質・健康が）衰える」", "decline = get worse")],
    "decline は数が主語なら「減る」、人が申し出を目的語にすれば「断る」、健康・質が主語なら「衰える」。リスト2の例文 a steady decline in sales は「減少」です。", ["主語と目的語を見ます。"])

route("r-net-1", "net", T3, {
    "A": ("The sale netted the company $5 million.", "net", "net.earn", "その売却で会社は500万ドルの純益を得た。"),
    "C": ("The fishermen pulled in their nets.", "net", "net.mesh", "漁師たちは網を引き上げた。"),
    "D": ("The company reported a net profit of $2 million.", "net", "net.after", "会社は200万ドルの純利益を報告した。"),
    "E": ("The ball hit the net and went out.", "net", "net.mesh", "ボールはネットに当たって外に出た。"),
    "F": ("We use fine netting to filter the solution.", "net", "net.mesh", "溶液をこすのに目の細かい網を使う。"),
    "H": ("Our net income fell slightly this year.", "net", "net.after", "今年の純利益はわずかに減った。"),
    "I": ("The net weight of the coffee is 200 g.", "net", "net.after", "このコーヒーの正味重量は200グラムだ。"),
}, [cond("net.mesh", "net", "net が「網・ネット」", "net = mesh"),
    cond("net.after", "net", "net が「正味の・差し引き後の」", "net = after costs are taken away"),
    cond("net.earn", "net", "net が「純益として得る（動詞）」", "net = earn as profit")],
    "net は名詞で「網」、形容詞で「正味の（net profit / net weight）」、動詞で「純益を得る」。", ["終点は右上です。動詞の net は過去形 netted になっています。"])

pack = {
    "schemaVersion": 1,
    "packId": "list1-2-lead-v1",
    "packVersion": 3,
    "title": "リスト1・2 先行パック（20語）",
    "createdAt": TODAY,
    "note": "開発担当AI（Claude）が作成・確認した教材文。人による監修・辞書照合は未実施。",
    "words": [{"text": w} for w in sorted({w for p in puzzles for w in p["targetWords"]})],
    "senses": senses,
    "contexts": contexts,
    "puzzles": puzzles,
}
out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "data/pack-list1-2-v1.json")
out.write_text(json.dumps(pack, ensure_ascii=False, indent=1))
from collections import Counter
print(out, "puzzles", len(puzzles), Counter((p["type"], p["status"]) for p in puzzles), "targets", len(pack["words"]))
print(sorted(w["text"] for w in pack["words"]))
