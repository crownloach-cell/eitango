#!/usr/bin/env python3
"""問題パック 第3弾（作成待ちから20語）。作成・確認は開発担当AI（Claude）。人による監修・辞書照合は未実施。
意味ルートは全カードが対象語（別の語のカードは使わない）。"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from packlib import S, C, common, swap, dialogue, L, route, cond, senses, contexts, puzzles

# ---------------- 用法 ----------------
S("outgoing.sociable", "outgoing", "社交的な・外向的な", "形")
S("outgoing.leaving", "outgoing", "（役職を）退任する・去っていく", "形", "the outgoing CEO")
S("outgoing.out", "outgoing", "外へ出ていく・発信の", "形", "outgoing mail / calls")
S("constitution.law", "constitution", "憲法", "名")
S("constitution.rules", "constitution", "（団体の）規約・定款", "名")
S("constitution.health", "constitution", "体質・体力", "名")
S("constitution.makeup", "constitution", "構成", "名")
S("allowance.pay", "allowance", "手当", "名", "housing / travel allowance")
S("allowance.limit", "allowance", "許容量・限度", "名", "baggage allowance")
S("allowance.consider", "allowance", "make allowance(s) for ～：～を考慮に入れる・大目に見る", "名")
S("bring up.topic", "bring up", "（話題を）持ち出す", "動")
S("bring up.child", "bring up", "（子どもを）育てる", "動")
S("bring up.screen", "bring up", "（画面に）表示する・呼び出す", "動")
S("retain.keep", "retain", "保持する・保つ", "動")
S("retain.staff", "retain", "（人材を）引き留める", "動")
S("retain.hire", "retain", "（弁護士などを）雇う・依頼する", "動")
S("associate.link", "associate", "（AをBと）結びつけて考える・連想する", "動", "associate A with B")
S("associate.colleague", "associate", "仕事仲間・同僚", "名")
S("associate.title", "associate", "準～・副～（肩書き）", "形", "associate professor")
S("digest.food", "digest", "（食べ物を）消化する", "動")
S("digest.understand", "digest", "（情報を）よく理解する・のみこむ", "動")
S("digest.summary", "digest", "要約・ダイジェスト", "名")
S("moderate.amount", "moderate", "適度な・ほどほどの", "形")
S("moderate.chair", "moderate", "（討論の）司会をする", "動")
S("moderate.reduce", "moderate", "（調子・要求を）和らげる・抑える", "動")
S("circulate.share", "circulate", "（文書を）回覧する", "動")
S("circulate.flow", "circulate", "（空気・血液が）循環する", "動")
S("circulate.spread", "circulate", "（うわさが）広まる", "動")
S("initiative.plan", "initiative", "（新しい）取り組み・計画", "名")
S("initiative.self", "initiative", "自発性・主体性", "名")
S("initiative.lead", "initiative", "主導権", "名", "take the initiative")
S("liable.responsible", "liable", "（法的に）責任がある", "形", "be liable for ～", ["eligible"])
S("liable.likely", "liable", "～しがちである・～する可能性がある", "形", "be liable to do")
S("cite.quote", "cite", "引用する・出典として示す", "動")
S("cite.reason", "cite", "（理由・例として）挙げる", "動")
S("cite.summon", "cite", "（違反で）呼び出す・召喚する", "動", "米語。be cited for speeding")
S("desert.sand", "desert", "砂漠", "名", "", ["dessert"])
S("desert.abandon", "desert", "見捨てる", "動")
S("desert.empty", "desert", "人の住まない", "形", "desert island＝無人島")
S("compensation.damage", "compensation", "（損害への）補償・埋め合わせ", "名")
S("compensation.pay", "compensation", "報酬・給与", "名", "compensation package")
S("valid.effective", "valid", "（書類・切符が）有効な", "形")
S("valid.reasonable", "valid", "（主張が）妥当な・もっともな", "形")
S("fairly.just", "fairly", "公平に", "副")
S("fairly.quite", "fairly", "かなり・まあまあ", "副")
S("eligible.qualified", "eligible", "（～の）資格がある・対象になる", "形", "be eligible for ～", ["liable"])
S("vacancy.job", "vacancy", "欠員・求人", "名")
S("vacancy.room", "vacancy", "空室", "名")
S("foster.promote", "foster", "促進する・育む", "動")
S("foster.care", "foster", "（里親として）育てる", "動")
S("involve.include", "involve", "（必然的に）伴う・含む", "動")
for sid, w, g in [
    ("distribute.d", "distribute", "配る"), ("rotate.r", "rotate", "交代で回る"), ("flow.f", "flow", "流れる"), ("spread.s", "spread", "広まる"),
    ("project.p", "project", "計画"), ("effort.e", "effort", "努力"), ("lead.l", "lead", "先頭"),
    ("responsible.r", "responsible", "責任がある"), ("likely.l", "likely", "ありそうな"), ("subject.s", "subject", "対象となる"),
    ("quote.q", "quote", "引用する"), ("name.n", "name", "名前を挙げる"), ("fine.f", "fine", "罰金を科す"),
    ("abandon.a", "abandon", "捨てる"), ("leave.l", "leave", "去る"), ("lonely.l", "lonely", "寂しい"),
    ("salary.s", "salary", "給料"), ("payment.p", "payment", "支払い"), ("reward.r", "reward", "報酬"), ("commission.c", "commission", "歩合"),
    ("current.c", "current", "現在の"), ("fair.f", "fair", "公正な"), ("legal.l", "legal", "法律の"),
    ("equally.e", "equally", "等しく"), ("quite.q", "quite", "かなり"), ("rather.r", "rather", "やや"),
    ("vacation.v", "vacation", "休暇"), ("vacant.v", "vacant", "空いている"),
    ("maintain.m", "maintain", "維持する"), ("obtain.o", "obtain", "得る"),
    ("adopt.a", "adopt", "養子にする"), ("promote.p", "promote", "宣伝する"),
    ("effective.e", "effective", "効力のある"), ("efficient.e", "efficient", "効率の良い"),
    ("include.i", "include", "含む"), ("invite.i", "invite", "招く"),
]:
    S(sid, w, g, helper=True)

# ---------------- 共通単語探し ----------------
common("c3-circulate-1", "circulate", [
    ("Please ___ this memo to all department heads.", "circulate.share", "このメモを全部長に回覧してください。", "回覧する"),
    ("Ceiling fans help air ___ in the room.", "circulate.flow", "天井の扇風機は部屋の空気の循環を助ける。", "循環する"),
    ("Rumors began to ___ that the CEO would resign.", "circulate.spread", "CEOが辞任するといううわさが広まり始めた。", "広まる"),
], ["circulate", "distribute", "flow", "spread"], ["circulate"], {
    "distribute": "1文目には入るが、air distribute（空気が配る）は不可。",
    "flow": "2文目には入るが、flow this memo は不可。",
    "spread": "3文目には入るが、2文目の空気の循環は spread では表せない。",
}, ["2文目は空気がぐるぐる回る様子です。"],
   "circulate は「ぐるりと回る」が核で、文書を回す（回覧）、空気・血液が回る（循環）、うわさが出回る（広まる）。名詞 circulation（発行部数・循環）も頻出です。")

common("c3-initiative-1", "initiative", [
    ("The city launched a new ___ to reduce traffic.", "initiative.plan", "市は交通量を減らす新たな取り組みを始めた。", "取り組み"),
    ("She showed great ___ by solving the problem herself.", "initiative.self", "彼女は自分で問題を解決し、大いに主体性を示した。", "自発性"),
    ("Our company has taken the ___ in green energy.", "initiative.lead", "当社はグリーンエネルギーで主導権を握ってきた。", "主導権"),
], ["initiative", "project", "effort", "lead"], ["initiative"], {
    "project": "1文目には入るが、showed great project は不可。",
    "effort": "1・2文目には入るが、take the effort とは言わない。",
    "lead": "3文目（take the lead）には入るが、launched a new lead は不可。",
}, ["3文目は take the ___ の決まった形です。"],
   "initiative は「最初の一歩」が核で、新しい取り組み、自分から動く力（自発性）、take the initiative（主導権を握る・率先する）。")

common("c3-liable-1", "liable", [
    ("The company is ___ for any damage caused by its products.", "liable.responsible", "会社は製品による損害に責任を負う。", "責任がある"),
    ("Prices are ___ to change without notice.", "liable.likely", "価格は予告なく変わることがある。", "～する可能性がある"),
    ("Old pipes are ___ to burst in very cold weather.", "liable.likely", "古い水道管はひどく寒いと破裂しやすい。", "～しがち"),
], ["liable", "responsible", "likely", "subject"], ["liable"], {
    "responsible": "1文目には入るが、responsible to change（変わる責任）は不可。",
    "likely": "2・3文目には入るが、likely for any damage は不可。",
    "subject": "2文目（subject to change）には入るが、subject for any damage は不可。",
}, ["1文目は for、2・3文目は to ＋動詞です。"],
   "liable は be liable for ～ で「～に（法的）責任がある」、be liable to do で「～しがちだ」。リスト3の eligible（資格がある）と混同しないように。", difficulty=2)

common("c3-cite-1", "cite", [
    ("Her research has been ___ in many textbooks.", "cite.quote", "彼女の研究は多くの教科書で引用されている。", "引用される"),
    ("He ___ health problems as the reason for his resignation.", "cite.reason", "彼は辞任の理由に健康問題を挙げた。", "（理由として）挙げた"),
    ("The driver was ___ for speeding.", "cite.summon", "その運転手はスピード違反で呼び出しを受けた。", "（違反で）呼び出された"),
], ["cited", "quoted", "named", "fined"], ["cited"], {
    "quoted": "1文目には入るが、quoted for speeding は不可。",
    "named": "1・2文目には入り得るが、named for speeding は「スピード違反にちなんで名付けられた」になる。",
    "fined": "3文目には入るが、1・2文目には入らない。",
}, ["3文目は交通違反の場面です。"],
   "cite は「（証拠として）呼び出す」が核で、文献を引用する、理由・例を挙げる、（主に米語で）違反で呼び出す。リスト1のメモ「quote」に近いのは1文目です。", difficulty=2, fill="cited")

common("c3-desert-1", "desert", [
    ("Camels can travel across the ___ for days without water.", "desert.sand", "ラクダは水なしで何日も砂漠を移動できる。", "砂漠"),
    ("He would never ___ his friends when they needed help.", "desert.abandon", "彼は友人が助けを必要としているときに見捨てたりしない。", "見捨てる"),
    ("The sailors lived on a ___ island for three months.", "desert.empty", "船乗りたちは3か月間、無人島で暮らした。", "人の住まない"),
], ["desert", "abandon", "leave", "lonely"], ["desert"], {
    "abandon": "2文目には入るが、across the abandon は不可。",
    "leave": "2文目には入るが、a leave island は不可。",
    "lonely": "3文目には入るが、across the lonely は不可。",
}, ["3文目の ___ island は決まった言い方です。"],
   "desert は名詞「砂漠」、動詞「見捨てる」、desert island で「無人島」。つづりの似た dessert（デザート）は s が2つです。")

common("c3-compensation-1", "compensation", [
    ("She received ___ for the injury she suffered at work.", "compensation.damage", "彼女は仕事中のけがに対する補償を受けた。", "補償"),
    ("The job offers a competitive ___ package.", "compensation.pay", "その仕事は他社に負けない報酬・福利厚生を提示している。", "報酬"),
    ("As ___ for the delay, the airline gave us free meals.", "compensation.damage", "遅延の埋め合わせとして、航空会社は無料の食事をくれた。", "埋め合わせ"),
], ["compensation", "salary", "payment", "reward"], ["compensation"], {
    "salary": "2文目には入り得るが、salary for the injury は不可。",
    "payment": "1文目には入り得るが、As payment for the delay は意味が通らない。",
    "reward": "As reward for the delay（遅延へのごほうび）は不自然。",
}, ["3文目は損失の埋め合わせです。"],
   "compensation は雇用の文脈では「報酬」（compensation package＝給与・福利厚生一式）、損害の文脈では「補償・埋め合わせ」。")

common("c3-valid-1", "valid", [
    ("Please bring a ___ passport to the airport.", "valid.effective", "空港には有効なパスポートを持ってきてください。", "有効な"),
    ("That's a ___ point, and we should think about it.", "valid.reasonable", "それはもっともな指摘で、検討すべきだ。", "妥当な"),
    ("This ticket is ___ for three days.", "valid.effective", "この切符は3日間有効だ。", "有効な"),
], ["valid", "current", "fair", "legal"], ["valid"], {
    "current": "1文目には入るが、a current point は意味が通らない。",
    "fair": "2文目には入るが、a fair passport は不可。",
    "legal": "1・3文目では「合法の」になり有効期限の意味にならない。",
}, ["2文目は意見について言っています。"],
   "valid は書類・切符なら「有効な」、意見・理由なら「妥当な・もっともな」。反対語は invalid です。")

common("c3-fairly-1", "fairly", [
    ("The rules should be applied ___ to everyone.", "fairly.just", "規則は全員に公平に適用されるべきだ。", "公平に"),
    ("The test was ___ easy, so most people passed.", "fairly.quite", "試験はかなり易しかったので、ほとんどの人が合格した。", "かなり"),
    ("I'm ___ sure he'll come to the party.", "fairly.quite", "彼はパーティーに来るとかなり確信している。", "かなり"),
], ["fairly", "equally", "quite", "rather"], ["fairly"], {
    "equally": "1文目には入るが、equally easy（同じくらい易しい）は比べる相手がない。",
    "quite": "2・3文目には入るが、applied quite to everyone は不可。",
    "rather": "2文目には入るが、applied rather to everyone は不可。",
}, ["2・3文目は形容詞を強める位置です。"],
   "fairly は動詞を修飾すると「公平に」、形容詞の前では「かなり・まあまあ」。リスト2のメモにある通り両方の意味があります。")

# ---------------- 単語入れ替え ----------------
swap("s3-liable-1", ["liable", "eligible"], [
    ("You may be ___ for any damage to the rental car.", ["liable"], "liable.responsible", "レンタカーの損傷については責任を負う場合があります。", "損害の責任は liable for。"),
    ("Employees are ___ for a bonus after one year.", ["eligible"], "eligible.qualified", "従業員は1年経つとボーナスの対象になる。", "受ける資格は eligible for。"),
    ("It's ___ to rain this afternoon.", ["likely", "liable"], "likely.l", "午後は雨が降りそうだ。", "可能性は likely to（liable to も可）。"),
], "liable for は「責任がある（悪いことを負う）」、eligible for は「資格がある（良いものを受け取れる）」。どちらも for を取るので意味で見分けます。", ["for の後ろが『損害』か『ボーナス』かを見ます。"], difficulty=2)

swap("s3-vacancy-1", ["vacancy"], [
    ("We have a ___ for a sales manager.", ["vacancy"], "vacancy.job", "営業部長のポストに欠員がある。", "欠員・求人は vacancy。"),
    ("I'm taking a week of ___ in August.", ["vacation"], "vacation.v", "8月に1週間休暇を取る。", "休暇は vacation。"),
    ("The apartment next door has been ___ for months.", ["vacant"], "vacant.v", "隣の部屋は何か月も空いている。", "空いているは形容詞 vacant。"),
], "vacancy（名：欠員・空室）、vacant（形：空いている）、vacation（名：休暇）はつづりが似ています。品詞と意味で見分けます。", ["3文目は has been の後なので形容詞です。"])

swap("s3-retain-1", ["retain"], [
    ("We need to ___ our best employees.", ["retain"], "retain.staff", "優秀な社員を引き留める必要がある。", "人材を引き留めるのは retain。"),
    ("Regular checks help ___ the equipment.", ["maintain"], "maintain.m", "定期点検は設備の維持に役立つ。", "設備を整備・維持するのは maintain。"),
    ("You must ___ a permit before building.", ["obtain"], "obtain.o", "建築の前に許可を取得しなければならない。", "取得するのは obtain。"),
], "retain（保持する・引き留める）、maintain（整備・維持する）、obtain（手に入れる）は -tain の仲間です。", ["2文目は設備の手入れです。"])

swap("s3-circulate-1", ["circulate"], [
    ("Please ___ this report to the whole team.", ["circulate", "distribute"], "circulate.share", "この報告書をチーム全員に回覧してください。", "文書を回すのは circulate（distribute も可）。"),
    ("We will ___ free samples at the station.", ["distribute"], "distribute.d", "駅で無料サンプルを配ります。", "物を配るのは distribute。"),
    ("Staff ___ between the two offices every month.", ["rotate"], "rotate.r", "スタッフは毎月2つの事務所を交代で回る。", "交代で回るのは rotate。"),
], "circulate は「（順に）回して読ませる」、distribute は「（多くの人に）配る」、rotate は「交代する・回転する」。", ["2文目のサンプルは配るものです。"])

swap("s3-compensation-1", ["compensation"], [
    ("Victims received ___ for their losses.", ["compensation"], "compensation.damage", "被害者は損失への補償を受けた。", "損失への補償は compensation。"),
    ("Sales staff earn a 5% ___ on every sale.", ["commission"], "commission.c", "販売員は売上ごとに5%の歩合を得る。", "売上に応じた歩合は commission。"),
    ("Her monthly ___ is paid on the 25th.", ["salary", "compensation"], "salary.s", "彼女の月給は25日に支払われる。", "月給は salary。"),
], "compensation は損失への「補償」と、雇用の「報酬」全体。commission は売上に応じた「歩合・手数料」、salary は「月給・固定給」です。", ["2文目は売上の％です。"])

swap("s3-foster-1", ["foster"], [
    ("The program aims to ___ creativity in children.", ["foster", "promote"], "foster.promote", "その計画は子どもの創造性を育むことを目指している。", "能力や関係を育むのは foster。"),
    ("The couple decided to ___ a baby girl.", ["adopt", "foster"], "adopt.a", "その夫婦は女の子を養子にすることに決めた。", "養子にするのは adopt（foster は一時的に里親として育てる）。"),
    ("The company will ___ the new product on TV.", ["promote"], "promote.p", "その会社は新製品をテレビで宣伝する。", "宣伝するのは promote。"),
], "foster は「（才能・関係を）育む」「（里親として一時的に）育てる」。adopt は法的に「養子にする」、promote は「宣伝する・促進する」。", ["3文目は宣伝です。"], difficulty=2)

swap("s3-valid-1", ["valid"], [
    ("The new rule becomes ___ on April 1.", ["effective"], "effective.e", "新しい規則は4月1日から施行される。", "（法律・規則が）施行されるは become effective。"),
    ("Your passport is ___ for ten years.", ["valid", "effective"], "valid.effective", "パスポートは10年間有効だ。", "期間有効は valid。"),
    ("This printer is fast and energy-___.", ["efficient"], "efficient.e", "このプリンターは速くて省エネだ。", "energy-efficient（省エネの）。"),
], "valid は書類の「有効な」、effective は規則が「効力を持つ・施行される」、efficient は「効率の良い」。", ["3文目は energy-___ の決まった形です。"])

swap("s3-involve-1", ["involve"], [
    ("The new role will ___ a lot of travel.", ["involve", "include"], "involve.include", "新しい役職には出張が多く伴う。", "仕事に必然的に伴うのは involve。"),
    ("Does the price ___ tax?", ["include"], "include.i", "価格に税は含まれていますか。", "（一部として）含むは include。"),
    ("Let's ___ Ken to the party.", ["invite"], "invite.i", "ケンをパーティーに招待しよう。", "招待は invite。"),
], "involve は「（必然的に）伴う・（人を）巻き込む」、include は「（一部として）含む」。リスト2の例文 involve close collaboration は「緊密な連携を伴う」です。", ["2文目の tax と組むのは？"])

# ---------------- 会話修復 ----------------
dialogue("d3-outgoing-1", ["outgoing"], "店長同士が受付担当を相談している。", [
    L("A", "We need someone to greet visitors at the front desk."), L("B", blank=0), L("A", blank=1),
    L("B", "Yes, she chats with every customer who comes in.")],
    [{"id": "a", "text": "How about Aya? She's very outgoing.", "senseId": "outgoing.sociable", "ja": "アヤはどう？とても社交的だよ。"},
     {"id": "b", "text": "Good idea. Is she comfortable talking to strangers?", "ja": "いいね。知らない人と話すのは平気かな。"},
     {"id": "c", "text": "The outgoing president will give a farewell speech.", "senseId": "outgoing.leaving", "ja": "退任する社長がお別れのスピーチをする。"}],
    [["a"], ["b"]], "a", "受付の人選の話で、最後に「客みんなとおしゃべりする」と続くので、人柄を勧めるセリフ。",
    "outgoing は人の性格なら「社交的な」、役職名の前なら「退任する」（the outgoing CEO）。", ["人選の相談です。"])

dialogue("d3-bringup-1", ["bring up"], "同僚同士の会話。", [
    L("A", "Did you ask the manager about working from home?"), L("B", blank=0), L("A", blank=1),
    L("B", "Maybe tomorrow. She was very busy today.")],
    [{"id": "a", "text": "No, I didn't get a chance to bring it up.", "senseId": "bring up.topic", "ja": "いや、話を切り出す機会がなかった。"},
     {"id": "b", "text": "So when will you ask her?", "ja": "じゃあ、いつ聞くの？"},
     {"id": "c", "text": "I was brought up in a small town.", "senseId": "bring up.child", "ja": "私は小さな町で育った。"}],
    [["a"], ["b"]], "a", "「マネージャーに聞いた？」への答えで、その後「いつ聞くの？」「明日かな」と続くので、まだ話していないという答え。",
    "bring ～ up は「（話題を）持ち出す」。受け身の be brought up は「育てられる＝育つ」。リスト2のメモの「育てる」と例文の「持ち出す」の両方があります。", ["まだ聞けていない様子です。"])

dialogue("d3-retain-1", ["retain"], "部長会議で。", [
    L("A", "Three engineers quit last month."), L("B", blank=0), L("A", blank=1),
    L("B", "Good point. Let's compare them with other companies.")],
    [{"id": "a", "text": "We need a better plan to retain our staff.", "senseId": "retain.staff", "ja": "社員を引き留めるもっと良い計画が必要だ。"},
     {"id": "b", "text": "I agree. Maybe we should review salaries first.", "ja": "同感だ。まず給与を見直すべきかもしれない。"},
     {"id": "c", "text": "Please retain your receipt for returns.", "senseId": "retain.keep", "ja": "返品の際はレシートを保管してください。"}],
    [["a"], ["b"]], "a", "退職が続いた話に対する対策の提案で、A が「同感。給与の見直しを」と応じている。",
    "retain は物なら「保管する」、人材なら「引き留める」。retain skilled employees はリスト3にある表現です。", ["退職が続いている話です。"])

dialogue("d3-eligible-1", ["eligible"], "映画館の窓口で。", [
    L("客", "I'm 65. Can I get a discount on this ticket?"), L("係員", blank=0), L("客", blank=1),
    L("係員", "Yes, please. Any photo ID is fine.")],
    [{"id": "a", "text": "Yes, you're eligible for our senior discount.", "ja": "はい、シニア割引の対象です。", "senseId": "eligible.qualified"},
     {"id": "b", "text": "Great. Do you need to see my ID?", "ja": "よかった。身分証は必要ですか。"},
     {"id": "c", "text": "You may be liable for any damage to the seats.", "senseId": "liable.responsible", "ja": "座席の損傷については責任を負っていただく場合があります。"}],
    [["a"], ["b"]], "a", "割引を受けられるかの質問への答えで、客が「よかった」と続ける。",
    "eligible for ～ は「（良いものを受ける）資格がある」。似た形の liable for ～ は「（損害などに）責任がある」で、割引の答えになりません。", ["客は割引を受けたいと言っています。"], difficulty=2)

dialogue("d3-vacancy-1", ["vacancy"], "ホテルへの電話。", [
    L("客", "Do you have any rooms for this Saturday?"), L("スタッフ", blank=0), L("客", blank=1),
    L("スタッフ", "Yes, we have two rooms available on Sunday.")],
    [{"id": "a", "text": "I'm sorry, we have no vacancies that night.", "senseId": "vacancy.room", "ja": "申し訳ありません、その夜は空室がございません。"},
     {"id": "b", "text": "What about Sunday?", "ja": "日曜はどうですか。"},
     {"id": "c", "text": "We have a vacancy for a night receptionist.", "senseId": "vacancy.job", "ja": "夜間の受付係の求人があります。"}],
    [["a"], ["b"]], "a", "土曜の空きを聞かれ、客が「日曜は？」と聞き直しているので、土曜は空いていないという答え。",
    "vacancy はホテルでは「空室」（No Vacancy＝満室）、会社では「欠員・求人」。", ["客は別の日を聞き直しています。"])

dialogue("d3-allowance-1", ["allowance"], "新入社員が人事担当に質問する。", [
    L("社員", "Will the company pay for my train to the office?"), L("人事", blank=0), L("社員", blank=1),
    L("人事", "Yes, it's paid together with your salary on the 25th.")],
    [{"id": "a", "text": "Yes, you'll receive a monthly transportation allowance.", "senseId": "allowance.pay", "ja": "はい、毎月交通費の手当が支給されます。"},
     {"id": "b", "text": "Is it included in my salary payment?", "ja": "給与と一緒に支払われますか。"},
     {"id": "c", "text": "The baggage allowance is 20 kilograms.", "senseId": "allowance.limit", "ja": "手荷物の許容量は20キロです。"}],
    [["a"], ["b"]], "a", "通勤費の質問への答えで、その後に支払い方法の話が続く。",
    "allowance は会社では「手当」（transportation / housing allowance）、空港では「許容量」（baggage allowance）。", ["通勤費の話です。"])

dialogue("d3-fairly-1", ["fairly"], "TOEIC受験の翌日、同僚同士。", [
    L("A", "How was the TOEIC test yesterday?"), L("B", blank=0), L("A", blank=1), L("B", "In about three weeks.")],
    [{"id": "a", "text": "It was fairly difficult, but I finished all the questions.", "senseId": "fairly.quite", "ja": "かなり難しかったけど、全問解き終えたよ。"},
     {"id": "b", "text": "Nice! When will you get your score?", "ja": "すごい！スコアはいつ出るの？"},
     {"id": "c", "text": "The judges treated every team fairly.", "senseId": "fairly.just", "ja": "審査員はどのチームも公平に扱った。"}],
    [["a"], ["b"]], "a", "試験の感想を聞かれた答えで、その後スコアの時期の話になる。",
    "fairly は形容詞 difficult の前では「かなり」、動詞 treated を修飾すると「公平に」。", ["試験の感想を答えます。"])

dialogue("d3-cite-1", ["cite"], "社内の休憩室で。", [
    L("A", "Why did Mr. Ono leave the company?"), L("B", blank=0), L("A", blank=1),
    L("B", "Ms. Ito, starting next week.")],
    [{"id": "a", "text": "He cited family reasons, but I'm not sure.", "senseId": "cite.reason", "ja": "家庭の事情を理由に挙げていたけど、本当かはわからない。"},
     {"id": "b", "text": "I see. Who's taking over his projects?", "ja": "そうか。彼の担当は誰が引き継ぐの？"},
     {"id": "c", "text": "The report cites three recent studies.", "senseId": "cite.quote", "ja": "その報告書は最近の研究を3つ引用している。"}],
    [["a"], ["b"]], "a", "退職の理由を聞かれた答えで、最後に後任者の名前が出るので、2つ目は引き継ぎを尋ねるセリフ。",
    "cite は理由・例を「挙げる」（cite family reasons）と、文献を「引用する」（cite a study）。", ["A は退職の理由を聞いています。"], difficulty=2)

# ---------------- 意味ルート（全カードが対象語） ----------------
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
T1 = """
S A B
C D E
F H G
"""

route("r3-outgoing-1", "outgoing", LD, {
    "k": ("Outgoing calls cost 10 yen per minute.", "outgoing", "outgoing.out", "発信通話は1分10円です。"),
    "l": ("Outgoing people often enjoy sales jobs.", "outgoing", "outgoing.sociable", "社交的な人は営業の仕事を楽しむことが多い。"),
    "m": ("The outgoing chair handed over to her successor.", "outgoing", "outgoing.leaving", "退任する議長は後任に引き継いだ。"),
    "n": ("The outgoing mayor will leave office in May.", "outgoing", "outgoing.leaving", "退任する市長は5月に職を離れる。"),
    "o": ("Our new receptionist is friendly and outgoing.", "outgoing", "outgoing.sociable", "新しい受付係は親しみやすく社交的だ。"),
    "p": ("The outgoing CEO thanked the staff for their support.", "outgoing", "outgoing.leaving", "退任するCEOは社員の支えに感謝した。"),
    "q": ("Outgoing mail is collected at 4 p.m.", "outgoing", "outgoing.out", "発送する郵便物は午後4時に集荷される。"),
}, [cond("outgoing.sociable", "outgoing", "outgoing が「社交的な」", "outgoing = sociable"),
    cond("outgoing.leaving", "outgoing", "outgoing が「退任する」", "outgoing = about to leave a position"),
    cond("outgoing.out", "outgoing", "outgoing が「外へ出ていく・発信の」", "outgoing = going out")],
    "outgoing は人の性格なら「社交的な」、役職名（CEO・mayor・chair）の前なら「退任する」、郵便・電話なら「外へ出ていく・発信の」。反対は incoming（着信の・新任の）です。", ["始点と終点は真ん中の段の左右です。"])

route("r3-constitution-1", "constitution", LA, {
    "a": ("The right to vote is protected by the constitution.", "constitution", "constitution.law", "選挙権は憲法で守られている。"),
    "b": ("You need a strong constitution to work night shifts.", "constitution", "constitution.health", "夜勤をするには丈夫な体が必要だ。"),
    "c": ("Japan's constitution took effect in 1947.", "constitution", "constitution.law", "日本国憲法は1947年に施行された。"),
    "d": ("The company's constitution requires equal benefits for all employees.", "constitution", "constitution.rules", "会社の定款は全従業員に平等な福利厚生を定めている。"),
    "e": ("Under the club's constitution, members elect a president every year.", "constitution", "constitution.rules", "クラブの規約により、会員は毎年会長を選ぶ。"),
    "f": ("She has a strong constitution and rarely gets sick.", "constitution", "constitution.health", "彼女は体が丈夫でめったに病気にならない。"),
    "g": ("Several countries are rewriting their constitutions.", "constitution", "constitution.law", "いくつかの国が憲法を書き直している。"),
    "h": ("He has a weak constitution and catches colds easily.", "constitution", "constitution.health", "彼は体が弱く、すぐかぜをひく。"),
    "i": ("The association amended its constitution last year.", "constitution", "constitution.rules", "その協会は昨年規約を改正した。"),
    "j": ("The constitution of the committee was changed to include students.", "constitution", "constitution.makeup", "委員会の構成が変わり、学生も加わった。"),
}, [cond("constitution.law", "constitution", "constitution が「憲法」", "constitution = a country's basic law"),
    cond("constitution.rules", "constitution", "constitution が「（団体の）規約・定款」", "constitution = an organization's rules"),
    cond("constitution.health", "constitution", "constitution が「体質・体力」", "constitution = physical health")],
    "constitution は「成り立ち」が核で、国の成り立ち＝憲法、団体の決まり＝規約・定款、体の成り立ち＝体質、メンバーの成り立ち＝構成。リスト2の例文 the company's constitution は「定款」です。", ["国・団体・人の体のどれについての文かを見ます。"])

route("r3-allowance-1", "allowance", T1, {
    "A": ("Check the daily data allowance on your phone plan.", "allowance", "allowance.limit", "スマホのプランの1日あたりのデータ容量を確認して。"),
    "B": ("The schedule makes allowance for possible delays.", "allowance", "allowance.consider", "その日程は遅れの可能性を考慮に入れている。"),
    "C": ("Employees receive a monthly housing allowance.", "allowance", "allowance.pay", "従業員は毎月住宅手当を受け取る。"),
    "D": ("Staff get a travel allowance for business trips.", "allowance", "allowance.pay", "社員は出張で旅費手当を受け取る。"),
    "E": ("Is there a weight allowance for carry-on bags?", "allowance", "allowance.limit", "機内持ち込み手荷物に重量制限はありますか。"),
    "F": ("The baggage allowance on this flight is 23 kilograms.", "allowance", "allowance.limit", "この便の手荷物許容量は23キロだ。"),
    "H": ("We should make allowances for his lack of experience.", "allowance", "allowance.consider", "彼の経験不足は大目に見るべきだ。"),
}, [cond("allowance.pay", "allowance", "allowance が「手当」", "allowance = money paid for a purpose"),
    cond("allowance.limit", "allowance", "allowance が「許容量・限度」", "allowance = the amount allowed"),
    cond("allowance.consider", "allowance", "make allowance(s) for が「考慮する」", "make allowance for = take into account")],
    "allowance は allow（許す）の名詞で、許されたお金＝手当、許された量＝許容量、make allowance(s) for＝（事情を）許して考慮に入れる。", ["中央を通らないルートもあります。"])

route("r3-bringup-1", "bring up", LA, {
    "a": ("They brought up three children while running a shop.", "bring up", "bring up.child", "彼らは店を営みながら3人の子どもを育てた。"),
    "b": ("Please bring up the map on your phone.", "bring up", "bring up.screen", "スマホに地図を表示してください。"),
    "c": ("Don't bring up the budget issue today.", "bring up", "bring up.topic", "今日は予算の問題を持ち出さないで。"),
    "d": ("She brought up an interesting point during the meeting.", "bring up", "bring up.topic", "彼女は会議中に興味深い点を持ち出した。"),
    "e": ("He was brought up by his grandparents in Osaka.", "bring up", "bring up.child", "彼は大阪で祖父母に育てられた。"),
    "f": ("Can you bring up the sales figures on the screen?", "bring up", "bring up.screen", "売上の数字を画面に出してもらえますか。"),
    "g": ("I'll bring up your idea at the next meeting.", "bring up", "bring up.topic", "あなたの案を次の会議で出しておきます。"),
    "h": ("Bringing up kids in a big city is expensive.", "bring up", "bring up.child", "大都市で子育てをするのはお金がかかる。"),
    "i": ("Click here to bring up the search menu.", "bring up", "bring up.screen", "ここをクリックすると検索メニューが出ます。"),
    "j": ("Who brought up the topic of salaries?", "bring up", "bring up.topic", "給与の話を持ち出したのは誰？"),
}, [cond("bring up.topic", "bring up", "bring up が「（話題を）持ち出す」", "bring up = mention a topic"),
    cond("bring up.child", "bring up", "bring up が「（子どもを）育てる」", "bring up = raise a child"),
    cond("bring up.screen", "bring up", "bring up が「（画面に）表示する」", "bring up = display on a screen")],
    "bring up は目的語が話題・案なら「持ち出す」、子どもなら「育てる」、地図・数字・メニューなら「画面に出す」。", ["目的語を見ます。"])

route("r3-retain-1", "retain", LD, {
    "k": ("Please retain your receipt for 30 days.", "retain", "retain.keep", "レシートは30日間保管してください。"),
    "l": ("It's hard to retain good engineers in this market.", "retain", "retain.staff", "この市場では優秀な技術者を引き留めるのが難しい。"),
    "m": ("This fabric retains its color after washing.", "retain", "retain.keep", "この生地は洗濯しても色が落ちない。"),
    "n": ("The company retained a lawyer to handle the case.", "retain", "retain.hire", "会社はその件の対応に弁護士を雇った。"),
    "o": ("We retained a consultant to review our systems.", "retain", "retain.hire", "システムの見直しにコンサルタントを雇った。"),
    "p": ("Higher pay helps retain experienced nurses.", "retain", "retain.staff", "給与を上げると経験豊かな看護師を引き留めやすい。"),
    "q": ("Keep the lid on to retain the heat.", "retain", "retain.keep", "熱を保つためにふたをしておいて。"),
}, [cond("retain.keep", "retain", "retain が「保持する・保つ」", "retain = keep"),
    cond("retain.staff", "retain", "retain が「（人材を）引き留める」", "retain = keep employees from leaving"),
    cond("retain.hire", "retain", "retain が「（専門家を）雇う」", "retain = hire a professional")],
    "retain は「保つ」が核。物・熱・色なら「保持する」、社員なら「辞めないよう引き留める」、弁護士・コンサルタントなら「（契約して）雇う」。", ["3枚目は終点の隣です。"], difficulty=3)

route("r3-associate-1", "associate", T1, {
    "A": ("Many people associate the color red with danger.", "associate", "associate.link", "多くの人は赤い色を危険と結びつける。"),
    "B": ("She discussed the plan with her business associates.", "associate", "associate.colleague", "彼女はその計画を仕事仲間と話し合った。"),
    "C": ("Ms. Park is an associate professor of economics.", "associate", "associate.title", "パクさんは経済学の准教授だ。"),
    "D": ("I always associate this song with my school days.", "associate", "associate.link", "この歌を聞くといつも学生時代を思い出す。"),
    "E": ("He was promoted to associate director last year.", "associate", "associate.title", "彼は昨年、副部長に昇進した。"),
    "F": ("He met an old associate from his first job.", "associate", "associate.colleague", "彼は最初の職場の昔の仲間に会った。"),
    "H": ("Customers associate our brand with quality.", "associate", "associate.link", "顧客は当社のブランドを品質と結びつけている。"),
}, [cond("associate.link", "associate", "associate が「結びつけて考える」", "associate A with B = connect in your mind"),
    cond("associate.colleague", "associate", "associate が「仕事仲間」", "associate = a business partner or colleague"),
    cond("associate.title", "associate", "associate が「準～・副～（肩書き）」", "associate = a lower rank in a title")],
    "associate は動詞 associate A with B で「AをBと結びつけて考える」、名詞で「仕事仲間」、肩書きの前で「准～・副～」。リスト1のメモ「連想する」は動詞の用法です。", ["右上の角を回るルートもあります。"])

route("r3-digest-1", "digest", LA, {
    "a": ("Some people find it hard to digest milk.", "digest", "digest.food", "牛乳を消化しにくい人もいる。"),
    "b": ("Give me a moment to digest this news.", "digest", "digest.understand", "この知らせを受け止めるのに少し時間をちょうだい。"),
    "c": ("It takes time to digest such a long report.", "digest", "digest.understand", "そんなに長い報告書を理解するには時間がかかる。"),
    "d": ("Read the digest before the meeting.", "digest", "digest.summary", "会議の前に要約を読んでおいて。"),
    "e": ("Rice is easy to digest.", "digest", "digest.food", "米は消化しやすい。"),
    "f": ("The newsletter includes a weekly digest of industry news.", "digest", "digest.summary", "そのニュースレターには業界ニュースの週間まとめが載っている。"),
    "g": ("Fruit is digested quickly.", "digest", "digest.food", "果物はすぐ消化される。"),
    "h": ("I'm still digesting what she told me.", "digest", "digest.understand", "彼女に言われたことをまだのみこめていない。"),
    "i": ("We send a monthly email digest to members.", "digest", "digest.summary", "会員に月1回のメールのまとめを送っている。"),
    "j": ("Chewing well helps you digest your food.", "digest", "digest.food", "よく噛むと食べ物の消化を助ける。"),
}, [cond("digest.food", "digest", "digest が「消化する」", "digest = break down food"),
    cond("digest.understand", "digest", "digest が「よく理解する・のみこむ」", "digest = understand fully"),
    cond("digest.summary", "digest", "digest が「要約・まとめ（名詞）」", "digest = a summary")],
    "digest は食べ物なら「消化する」、情報・知らせなら「（時間をかけて）理解する」、名詞なら「要約・まとめ」。", ["3枚目は名詞の digest です。"])

route("r3-moderate-1", "moderate", LD, {
    "k": ("Who's going to moderate tonight's debate?", "moderate", "moderate.chair", "今夜の討論会の司会は誰？"),
    "l": ("Please moderate your language in front of clients.", "moderate", "moderate.reduce", "取引先の前では言葉づかいを控えめにしてください。"),
    "m": ("Do moderate exercise three times a week.", "moderate", "moderate.amount", "週3回、適度な運動をしなさい。"),
    "n": ("He moderated his tone after the customer complained.", "moderate", "moderate.reduce", "客が苦情を言うと、彼は口調を和らげた。"),
    "o": ("A moderate amount of coffee is fine for most people.", "moderate", "moderate.amount", "ほとんどの人にとって適量のコーヒーは問題ない。"),
    "p": ("Professor Kim will moderate the panel discussion.", "moderate", "moderate.chair", "キム教授がパネル討論の司会をする。"),
    "q": ("Prices at this hotel are moderate.", "moderate", "moderate.amount", "このホテルの料金は手ごろだ。"),
}, [cond("moderate.amount", "moderate", "moderate が「適度な・ほどほどの」", "moderate = not too much"),
    cond("moderate.chair", "moderate", "moderate が「（討論の）司会をする」", "moderate = lead a discussion"),
    cond("moderate.reduce", "moderate", "moderate が「和らげる・抑える」", "moderate = make less extreme")],
    "moderate は形容詞で「適度な」、動詞で討論を「司会する」、口調・要求を「和らげる」。討論・パネルが目的語なら司会、tone / language / demands なら抑える、と見分けます。", ["3枚目は終点の隣です。"], difficulty=3)

pack = {
    "schemaVersion": 1,
    "packId": "batch3-v1",
    "packVersion": 1,
    "title": "第3弾：作成待ちから20語",
    "createdAt": "2026-11-19",
    "note": "開発担当AI（Claude）が作成・確認した教材文。人による監修・辞書照合は未実施。",
    "words": [{"text": w} for w in sorted({w for p in puzzles for w in p["targetWords"]})],
    "senses": senses, "contexts": contexts, "puzzles": puzzles,
}
out = pathlib.Path(sys.argv[1])
out.write_text(json.dumps(pack, ensure_ascii=False, indent=1))
from collections import Counter
print(out, len(puzzles), Counter((p["type"], p["status"]) for p in puzzles), "targets", len(pack["words"]))
print(" ".join(w["text"] for w in pack["words"]))
