#!/usr/bin/env python3
"""問題パック 第4弾（作成待ちから20語）。作成・確認は開発担当AI（Claude）。人による監修・辞書照合は未実施。
意味ルートは全カードが対象語（別の語のカードは使わない）。"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from packlib import S, C, common, swap, dialogue, L, route, cond, senses, contexts, puzzles

# ---------------- 用法 ----------------
S("exclusive.only", "exclusive", "独占的な・限定の", "形", "exclusive rights / interview")
S("exclusive.members", "exclusive", "会員制の・高級な", "形", "exclusive club / neighborhood")
S("exclusive.of", "exclusive", "exclusive of ～：～を除いて・別で", "形", "exclusive of tax")
S("exclusive.mutual", "exclusive", "mutually exclusive：両立しない", "形")
S("courtesy.manners", "courtesy", "礼儀・思いやり", "名")
S("courtesy.free", "courtesy", "無料の（サービス）", "名", "courtesy bus / car")
S("courtesy.of", "courtesy", "courtesy of ～：～の提供・厚意による", "名")
S("terminate.end", "terminate", "（契約などを）終了させる・終わる", "動")
S("terminate.dismiss", "terminate", "解雇する", "動")
S("terminate.stop", "terminate", "（列車・バスが）終点に着く", "動")
S("peer.colleague", "peer", "同僚・同等の立場の人", "名", "peer pressure")
S("peer.look", "peer", "（よく見ようと）じっと見る・のぞく", "動", "peer at / into")
S("embrace.hug", "embrace", "抱きしめる", "動")
S("embrace.accept", "embrace", "（考え・変化を）受け入れる", "動")
S("liability.legal", "liability", "（法的）責任", "名")
S("liability.debt", "liability", "（複数形で）負債", "名", "assets の反対")
S("liability.burden", "liability", "お荷物・不利になるもの", "名")
S("champion.winner", "champion", "優勝者", "名")
S("champion.supporter", "champion", "（主義などの）擁護者", "名", "a champion of ～")
S("champion.support", "champion", "擁護する・推進する", "動")
S("endorse.support", "endorse", "（公に）支持する・承認する", "動")
S("endorse.advertise", "endorse", "（広告で商品を）推奨する", "動")
S("endorse.sign", "endorse", "（小切手に）裏書きする", "動")
S("further.additional", "further", "さらなる・追加の", "形")
S("further.promote", "further", "促進する・推し進める", "動")
S("further.more", "further", "さらに・それ以上", "副")
S("redeem.exchange", "redeem", "（券・ポイントを）引き換える", "動")
S("redeem.recover", "redeem", "（失敗の）埋め合わせをする・挽回する", "動", "redeem oneself")
S("accessible.reach", "accessible", "（場所に）行きやすい", "形")
S("accessible.disabled", "accessible", "（障害のある人が）利用しやすい", "形", "wheelchair-accessible")
S("accessible.understand", "accessible", "わかりやすい", "形")
S("remotely.distance", "remotely", "遠隔で・離れた場所から", "副")
S("remotely.slightly", "remotely", "（否定で）少しも・まったく", "副", "not remotely")
S("shallow.depth", "shallow", "浅い", "形")
S("shallow.superficial", "shallow", "浅はかな・表面的な", "形")
S("incorporate.include", "incorporate", "（一部として）組み込む・取り入れる", "動")
S("incorporate.company", "incorporate", "法人化する・会社組織にする", "動")
S("binding.legal", "binding", "（法的）拘束力のある", "形")
S("binding.book", "binding", "（本の）製本・装丁", "名")
S("discretion.judgment", "discretion", "裁量・自由な判断", "名", "at one's discretion")
S("discretion.care", "discretion", "慎重さ・口の堅さ", "名")
S("waive.fee", "waive", "（料金・権利を）免除する・放棄する", "動", "", ["exempt"])
S("exempt.free", "exempt", "（義務を）免除された", "形", "be exempt from ～", ["waive"])
S("reimburse.pay", "reimburse", "（立て替えた費用を）払い戻す", "動", "", ["refund", "repay"])
S("afford.money", "afford", "（お金・時間の）余裕がある", "動", "can't afford")
S("afford.provide", "afford", "（眺め・機会を）与える・提供する", "動", "改まった言い方")
for sid, w, g in [
    ("more.m", "more", "もっと"), ("additional.a", "additional", "追加の"), ("promote.p", "promote", "促進する"),
    ("exchange.e", "exchange", "交換する"), ("use.u", "use", "使う"), ("recover.r", "recover", "取り戻す"),
    ("available.a", "available", "利用できる"), ("convenient.c", "convenient", "便利な"), ("simple.s", "simple", "簡単な"),
    ("online.o", "online", "オンラインで"), ("distantly.d", "distantly", "遠くに"), ("slightly.s", "slightly", "わずかに"),
    ("low.l", "low", "低い"), ("thin.t", "thin", "薄い"),
    ("include.i", "include", "含む"), ("add.a", "add", "加える"), ("register.r", "register", "登録する"),
    ("valid.v", "valid", "有効な"), ("cover.c", "cover", "表紙"), ("final.f", "final", "最終の"),
    ("decision.d", "decision", "決定"), ("care.c", "care", "注意"), ("choice.c", "choice", "選択"),
    ("deduct.d", "deduct", "差し引く"), ("refund.r", "refund", "返金する"), ("repay.r", "repay", "返済する"),
    ("inclusive.i", "inclusive", "含んだ"), ("expensive.e", "expensive", "高価な"),
    ("allow.a", "allow", "許す"), ("offer.o", "offer", "提供する"), ("approve.a", "approve", "承認する"), ("sign.s", "sign", "署名する"),
    ("cancel.c", "cancel", "取り消す"), ("postpone.p", "postpone", "延期する"),
    ("colleague.c", "colleague", "同僚"), ("client.c", "client", "顧客"),
    ("responsibility.r", "responsibility", "責任・務め"), ("asset.a", "asset", "財産・強み"),
]:
    S(sid, w, g, helper=True)

# ---------------- 共通単語探し ----------------
common("c4-further-1", "further", [
    ("For ___ information, please visit our website.", "further.additional", "詳しくは当社ウェブサイトをご覧ください。", "さらなる・追加の"),
    ("Our goal is to ___ cooperation between the two cities.", "further.promote", "目標は2都市間の協力を推し進めることだ。", "促進する"),
    ("We cannot discuss the matter any ___ today.", "further.more", "今日はこれ以上その件を話し合えない。", "それ以上"),
], ["further", "more", "additional", "promote"], ["further"], {
    "more": "1・3文目には入るが、to more cooperation（動詞の位置）は不可。",
    "additional": "1文目には入るが、any additional today は不可。",
    "promote": "2文目には入るが、For promote information は不可。",
}, ["2文目は to の後の動詞です。"],
   "further は形容詞「さらなる」（further information / questions）、副詞「それ以上」、動詞「促進する」（further cooperation）。リスト2の例文 further clarification は形容詞です。")

common("c4-redeem-1", "redeem", [
    ("You can ___ this voucher at any of our stores.", "redeem.exchange", "このクーポンは全店舗で引き換えられます。", "引き換える"),
    ("He worked hard to ___ himself after the mistake.", "redeem.recover", "彼はミスの後、名誉を挽回しようと懸命に働いた。", "挽回する"),
    ("Customers can ___ their points for free coffee.", "redeem.exchange", "客はポイントを無料のコーヒーと交換できる。", "引き換える"),
], ["redeem", "exchange", "use", "recover"], ["redeem"], {
    "exchange": "1・3文目には入るが、exchange himself は不可。",
    "use": "1文目には入るが、use himself は意味が通らない。",
    "recover": "2文目（立ち直る）には入り得るが、recover this voucher は不可。",
}, ["2文目は oneself を目的語にとる形です。"],
   "redeem は券・ポイントなら「引き換える」（redeem a voucher）、redeem oneself で「（失敗の）埋め合わせをする・名誉を挽回する」。")

common("c4-accessible-1", "accessible", [
    ("The museum is fully ___ to wheelchair users.", "accessible.disabled", "その博物館は車いすの人も完全に利用できる。", "利用しやすい"),
    ("The hotel is easily ___ by train from the airport.", "accessible.reach", "そのホテルは空港から電車で簡単に行ける。", "行きやすい"),
    ("The book explains science in an ___ way for young readers.", "accessible.understand", "その本は若い読者にわかりやすく科学を説明している。", "わかりやすい"),
], ["accessible", "available", "convenient", "simple"], ["accessible"], {
    "available": "1文目には入り得るが、easily available by train は不自然。",
    "convenient": "easily convenient by train は不可。",
    "simple": "冠詞 an に合わず、fully simple to wheelchair users も不可。",
}, ["3文目の冠詞 an にも注目。"],
   "accessible は access（近づく・利用する）できる、が核で、場所なら「行きやすい」、設備なら「（障害のある人も）利用しやすい」、説明なら「わかりやすい」。")

common("c4-remotely-1", "remotely", [
    ("Many employees now work ___ from home.", "remotely.distance", "今では多くの社員が自宅からリモートで働いている。", "遠隔で"),
    ("The air conditioner can be controlled ___ using an app.", "remotely.distance", "エアコンはアプリで遠隔操作できる。", "遠隔で"),
    ("I'm not ___ interested in moving to Tokyo.", "remotely.slightly", "東京に引っ越すことにはまったく興味がない。", "少しも（～ない）"),
], ["remotely", "online", "distantly", "slightly"], ["remotely"], {
    "online": "1・2文目には入るが、not online interested は不可。",
    "distantly": "distantly は「（親戚関係が）遠く」の意味で、1・2文目に合わない。",
    "slightly": "3文目には入り得るが、work slightly from home は意味が通らない。",
}, ["3文目は not と組んで強く否定します。"],
   "remotely は「遠隔で」（work remotely）のほか、not remotely ＋形容詞で「少しも～ない」。リスト2のメモ「ほとんどない」はこの用法です。", difficulty=2)

common("c4-shallow-1", "shallow", [
    ("The water is ___ here, so children can play safely.", "shallow.depth", "ここは水が浅いので、子どもが安全に遊べる。", "浅い"),
    ("His analysis was too ___ to be useful.", "shallow.superficial", "彼の分析は表面的すぎて役に立たなかった。", "表面的な"),
    ("Plant the seeds in a ___ hole.", "shallow.depth", "浅い穴に種をまきなさい。", "浅い"),
], ["shallow", "low", "simple", "thin"], ["shallow"], {
    "low": "1文目には入り得るが、a low hole は不自然。",
    "simple": "1文目 The water is simple は不可。",
    "thin": "2文目には入り得るが、The water is thin は意味が違う。",
}, ["水深と考えの深さの両方に使える語です。"],
   "shallow は水・穴が「浅い」、考え・分析が「浅はかな・表面的な」。反対は deep です。")

common("c4-incorporate-1", "incorporate", [
    ("We will ___ your suggestions into the final design.", "incorporate.include", "皆さんの提案を最終デザインに取り入れます。", "取り入れる"),
    ("They plan to ___ the business next year.", "incorporate.company", "彼らは来年その事業を法人化する予定だ。", "法人化する"),
    ("The new phone will ___ a faster chip.", "incorporate.include", "新しい電話はより高速なチップを組み込む。", "組み込む"),
], ["incorporate", "include", "add", "register"], ["incorporate"], {
    "include": "3文目には入るが、include ～ into（中へ）や include the business（法人化）は不可。",
    "add": "1文目には入り得るが、add the business は意味が通らない。",
    "register": "2文目には入り得るが、register your suggestions into は不可。",
}, ["1文目は into と組みます。"],
   "incorporate は「体（corpus）の中に入れる」が核で、「（一部として）取り入れる」と「法人化する」（Inc.＝Incorporated）。リスト1のメモ「組み込む」の意味です。", difficulty=2)

common("c4-binding-1", "binding", [
    ("The contract is legally ___ once both sides sign it.", "binding.legal", "双方が署名すれば、契約は法的拘束力を持つ。", "拘束力のある"),
    ("Both parties agreed that the decision would be ___.", "binding.legal", "両当事者はその決定に拘束力があることに合意した。", "拘束力のある"),
    ("The book's ___ came apart after years of use.", "binding.book", "長年使ったので本の製本がばらばらになった。", "製本"),
], ["binding", "valid", "cover", "final"], ["binding"], {
    "valid": "1・2文目には入るが、The book's valid は不可（形容詞）。",
    "cover": "3文目には入るが、legally cover は不可。",
    "final": "2文目には入るが、legally final は不自然。",
}, ["3文目は名詞です。"],
   "binding は bind（縛る）から、契約・決定が「拘束力のある」（legally binding）、本の「製本・装丁」。")

common("c4-discretion-1", "discretion", [
    ("Bonuses are paid at the manager's ___.", "discretion.judgment", "賞与はマネージャーの裁量で支払われる。", "裁量"),
    ("Please use ___ when discussing client information.", "discretion.care", "顧客情報を話すときは慎重にしてください。", "慎重さ"),
    ("You may leave early at your own ___.", "discretion.judgment", "自分の判断で早退してかまいません。", "（自由な）判断"),
], ["discretion", "decision", "care", "choice"], ["discretion"], {
    "decision": "at the manager's decision は不自然で、use decision も不可。",
    "care": "2文目には入るが、at the manager's care（世話）は意味が違う。",
    "choice": "at your own choice は不自然で、use choice も不可。",
}, ["at one's ___ の形が2つあります。"],
   "discretion は「判断する力」で、at one's discretion＝～の裁量で、use discretion＝慎重に（口外せず）判断する。")

# ---------------- 単語入れ替え ----------------
swap("s4-waive-1", ["waive", "exempt"], [
    ("The bank agreed to ___ the late fee this time.", ["waive"], "waive.fee", "銀行は今回は延滞料を免除することに同意した。", "料金を免除するのは waive（動詞）。"),
    ("Small businesses are ___ from this tax.", ["exempt"], "exempt.free", "小規模事業者はこの税を免除されている。", "be exempt from ～（免除されている）。"),
    ("The company will ___ tax from your salary.", ["deduct"], "deduct.d", "会社は給与から税金を差し引く。", "差し引くのは deduct A from B。"),
], "waive a fee は（側が）「免除する」、be exempt from a fee は（受ける側が）「免除されている」。deduct は「差し引く」。", ["2文目は are の後で、from が続きます。"], difficulty=2)

swap("s4-reimburse-1", ["reimburse"], [
    ("The company will ___ you for travel expenses.", ["reimburse"], "reimburse.pay", "会社は旅費を立て替え分として払い戻します。", "立て替えた経費の精算は reimburse A for B。"),
    ("The store will ___ your money if you are not satisfied.", ["refund"], "refund.r", "ご満足いただけなければ返金いたします。", "代金を返すのは refund。"),
    ("I'll ___ the loan within five years.", ["repay"], "repay.r", "ローンを5年以内に返済します。", "借金を返すのは repay。"),
], "reimburse は「立て替えた費用を払い戻す」、refund は「（買い物の）代金を返す」、repay は「（借りた金を）返済する」。", ["1文目は you for ～ の形です。"])

swap("s4-exclusive-1", ["exclusive"], [
    ("The magazine got an ___ interview with the CEO.", ["exclusive"], "exclusive.only", "その雑誌はCEOへの独占インタビューを取った。", "独占の・その媒体だけの、は exclusive。"),
    ("The price is ___ of tax.", ["inclusive", "exclusive"], "inclusive.i", "価格は税込みです。", "inclusive of tax（税込み）。exclusive of tax（税別）も文法上は可。"),
    ("The hotel is too ___ for us.", ["expensive"], "expensive.e", "そのホテルは私たちには高すぎる。", "値段が高いのは expensive。"),
], "exclusive は「独占の・限定の」、exclusive of ～ は「～を除いて（別で）」、inclusive of ～ は「～を含めて」。", ["1文目の冠詞 an に注目。"])

swap("s4-afford-1", ["afford"], [
    ("We can't ___ a new car right now.", ["afford"], "afford.money", "今は新車を買う余裕がない。", "can't afford ～（～の余裕がない）。"),
    ("My parents won't ___ me to stay out late.", ["allow"], "allow.a", "両親は私が夜遅くまで出歩くのを許さない。", "allow A to do（Aが～するのを許す）。"),
    ("The hotel can ___ guests a free breakfast.", ["offer", "afford"], "offer.o", "そのホテルは宿泊客に無料の朝食を提供できる。", "offer A B（AにBを提供する）。afford も改まった言い方で可。"),
], "afford は can't afford で「余裕がない」。リスト2のメモ（forgive）の意味ではありません。allow は「許す」、offer は「提供する」。", ["2文目は me to ～ の形です。"])

swap("s4-endorse-1", ["endorse"], [
    ("The famous athlete agreed to ___ the sports drink in TV ads.", ["endorse"], "endorse.advertise", "その有名選手はテレビ広告でスポーツドリンクを推奨することに同意した。", "広告で推奨するのは endorse。"),
    ("The board must ___ the budget before spending begins.", ["approve", "endorse"], "approve.a", "支出開始前に取締役会が予算を承認しなければならない。", "予算を承認するのは approve（endorse も可）。"),
    ("Please ___ your name on the last page.", ["sign"], "sign.s", "最後のページに署名してください。", "名前を書くのは sign。"),
], "endorse は「（公に）支持・承認する」「（広告で）推奨する」「（小切手に）裏書きする」。approve は「承認する」、sign は「署名する」。", ["1文目は広告の話です。"])

swap("s4-terminate-1", ["terminate"], [
    ("The landlord can ___ the lease with 30 days' notice.", ["terminate", "cancel"], "terminate.end", "家主は30日前の通知で賃貸契約を終了できる。", "契約を終了させるのは terminate。"),
    ("We had to ___ the meeting until next week.", ["postpone"], "postpone.p", "会議を来週に延期しなければならなかった。", "until ～ と組むのは postpone（延期）。"),
    ("Please ___ my order; I don't need it anymore.", ["cancel"], "cancel.c", "注文を取り消してください。もう必要ありません。", "注文の取り消しは cancel。"),
], "terminate は契約・雇用を「（正式に）終了させる」、cancel は予定・注文を「取り消す」、postpone は「延期する」。", ["2文目の until に注目。"])

swap("s4-peer-1", ["peer"], [
    ("Teenagers often feel pressure from their ___.", ["peers"], "peer.colleague", "10代はよく仲間からの圧力を感じる。", "同年代・同じ立場の仲間は peers。"),
    ("She discussed the problem with her ___ at work.", ["colleagues", "peers"], "colleague.c", "彼女は職場の同僚とその問題を話し合った。", "職場の同僚は colleagues（peers も可）。"),
    ("Most of our ___ are small businesses.", ["clients"], "client.c", "当社の顧客の多くは中小企業だ。", "顧客は clients。"),
], "peer は「同等の立場の人・仲間」（peer pressure＝同調圧力）。colleague は「職場の同僚」。動詞の peer は「じっと見る」です。", ["1文目は10代の話です。"])

swap("s4-liability-1", ["liability"], [
    ("The company denied ___ for the accident.", ["liability", "responsibility"], "liability.legal", "会社は事故の法的責任を否定した。", "法的責任は liability。"),
    ("Taking care of the dog is your ___.", ["responsibility"], "responsibility.r", "犬の世話はあなたの務めだ。", "日常の務め・役目は responsibility。"),
    ("Our employees are our greatest ___.", ["asset"], "asset.a", "社員は当社の最大の財産だ。", "財産・強みは asset（liability の反対）。"),
], "liability は「（法的）責任」「負債」「お荷物」。responsibility は日常的な「責任・務め」、asset は「財産・強み」で liability の反対語です。", ["3文目は greatest と組むほめ言葉です。"])

# ---------------- 会話修復 ----------------
dialogue("d4-courtesy-1", ["courtesy"], "ホテルのフロントで。", [
    L("宿泊客", "How can I get to the airport tomorrow morning?"), L("スタッフ", blank=0), L("宿泊客", blank=1),
    L("スタッフ", "No, it's free for all guests.")],
    [{"id": "a", "text": "We have a courtesy shuttle that leaves every hour.", "senseId": "courtesy.free", "ja": "1時間ごとに無料送迎バスが出ています。"},
     {"id": "b", "text": "Great. Do I need to pay for it?", "ja": "いいですね。料金はかかりますか。"},
     {"id": "c", "text": "Thank you for your courtesy and patience.", "senseId": "courtesy.manners", "ja": "ご丁寧なご対応とご辛抱に感謝します。"}],
    [["a"], ["b"]], "a", "空港への行き方の質問への答えで、最後に「無料です」と続くので、送迎バスの案内が入る。",
    "courtesy は「礼儀・厚意」のほか、courtesy shuttle / bus / car で「無料の（サービス）」。リスト3の a courtesy shuttle と同じです。", ["空港への行き方の答えです。"])

dialogue("d4-redeem-1", ["redeem"], "カフェのレジで。", [
    L("客", "I have a coupon for a free drink."), L("店員", blank=0), L("客", blank=1), L("店員", "Coming right up.")],
    [{"id": "a", "text": "Sure, you can redeem it today.", "senseId": "redeem.exchange", "ja": "はい、本日お使いいただけます。"},
     {"id": "b", "text": "Great, then I'll have a large latte.", "ja": "よかった。じゃあラテのLで。"},
     {"id": "c", "text": "He redeemed himself with a great second half.", "senseId": "redeem.recover", "ja": "彼は後半の活躍で名誉を挽回した。"}],
    [["a"], ["b"]], "a", "クーポンの話への店員の返事で、客が注文を続ける。",
    "redeem はクーポン・ポイントを「引き換える・使う」。redeem oneself は「挽回する」で、レジの場面には合いません。", ["客はクーポンを使いたいと言っています。"])

dialogue("d4-accessible-1", ["accessible"], "劇場への電話。", [
    L("客", "My father uses a wheelchair. Can he get to his seat easily?"), L("係員", blank=0), L("客", blank=1),
    L("係員", "Yes, right next to the main entrance.")],
    [{"id": "a", "text": "Yes, the whole building is wheelchair accessible.", "senseId": "accessible.disabled", "ja": "はい、建物全体が車いすで利用できます。"},
     {"id": "b", "text": "That's a relief. Is there an elevator?", "ja": "安心しました。エレベーターはありますか。"},
     {"id": "c", "text": "The lecture was accessible even to beginners.", "senseId": "accessible.understand", "ja": "その講義は初心者にもわかりやすかった。"}],
    [["a"], ["b"]], "a", "車いすで席まで行けるかの質問への答えで、客が「安心した」と続ける。",
    "accessible は設備について「（車いすなどで）利用しやすい」、説明・講義について「わかりやすい」。", ["客は車いすで行けるかを聞いています。"])

dialogue("d4-embrace-1", ["embrace"], "社内の打ち合わせで。", [
    L("A", "The new software changes how we handle orders."), L("B", blank=0), L("A", blank=1),
    L("B", "Good idea. I'll book a meeting room.")],
    [{"id": "a", "text": "Some staff don't like it, but we need to embrace the change.", "senseId": "embrace.accept", "ja": "嫌がる人もいるけど、変化を受け入れないとね。"},
     {"id": "b", "text": "Agreed. Let's offer training sessions next week.", "ja": "同感。来週研修を開こう。"},
     {"id": "c", "text": "She embraced her son at the airport.", "senseId": "embrace.hug", "ja": "彼女は空港で息子を抱きしめた。"}],
    [["a"], ["b"]], "a", "新しいソフトの話題への意見で、A が「同感。研修を開こう」と応じるので、変化への姿勢を述べるセリフ。",
    "embrace は人なら「抱きしめる」、変化・考えなら「受け入れる」。embrace new technology / change はビジネスでよく使います。", ["新しいソフトへの姿勢の話です。"])

dialogue("d4-further-1", ["further"], "社内発表の質疑応答。", [
    L("発表者", "That concludes my presentation."), L("司会", blank=0), L("参加者", blank=1),
    L("発表者", "We plan to launch it in April.")],
    [{"id": "a", "text": "Thank you. Does anyone have any further questions?", "senseId": "further.additional", "ja": "ありがとうございました。ほかにご質問はありますか。"},
     {"id": "b", "text": "Yes. When will the new service start?", "ja": "はい。新サービスはいつ始まりますか。"},
     {"id": "c", "text": "We hope this project will further our goals.", "senseId": "further.promote", "ja": "このプロジェクトが目標の推進につながることを願う。"}],
    [["a"], ["b"]], "a", "発表の終わりの司会のセリフで、参加者が「はい」と質問しているので、質問を募るセリフが入る。",
    "further questions は「ほかの・さらなる質問」。動詞の further は「促進する」で、質問を募る場面には合いません。", ["参加者が Yes と答えています。"])

dialogue("d4-discretion-1", ["discretion"], "新入社員が上司に質問する。", [
    L("社員", "Can I work from home on Fridays?"), L("上司", blank=0), L("社員", blank=1), L("上司", "Yes, that's the best way.")],
    [{"id": "a", "text": "That's at your team leader's discretion, so please ask her.", "senseId": "discretion.judgment", "ja": "それはチームリーダーの裁量だから、彼女に聞いて。"},
     {"id": "b", "text": "OK. Should I send her an email?", "ja": "わかりました。メールで聞けばいいですか。"},
     {"id": "c", "text": "Please handle this matter with discretion.", "senseId": "discretion.care", "ja": "この件は慎重に（内密に）扱ってください。"}],
    [["a"], ["b"]], "a", "在宅勤務の可否の質問に、誰が決めるかを答え、社員が「その人にメールで？」と聞いている。",
    "at one's discretion は「～の裁量で」、with discretion は「慎重に・内密に」。", ["社員は誰に聞けばいいかを確認しています。"], difficulty=2)

dialogue("d4-terminate-1", ["terminate"], "賃貸の入居者と不動産会社。", [
    L("入居者", "I have to move to Osaka for work next month."), L("担当者", blank=0), L("入居者", blank=1),
    L("担当者", "Thank you. I'll prepare the documents.")],
    [{"id": "a", "text": "Then you'll need to terminate your lease. We need 30 days' notice.", "senseId": "terminate.end", "ja": "では賃貸契約の解約が必要です。30日前の通知が必要です。"},
     {"id": "b", "text": "I see. I'll send the notice today.", "ja": "わかりました。今日通知を送ります。"},
     {"id": "c", "text": "This train terminates at Tokyo Station.", "senseId": "terminate.stop", "ja": "この電車は東京駅止まりです。"}],
    [["a"], ["b"]], "a", "転居の話への担当者の答えで、入居者が「今日通知を送る」と続ける。",
    "terminate a lease は「賃貸契約を終了する」。電車の terminate は「終点に着く」で、引っ越しの話には合いません。", ["入居者は通知を送ると言っています。"])

dialogue("d4-afford-1", ["afford"], "友人同士の会話。", [
    L("A", "Are you buying the new laptop?"), L("B", blank=0), L("A", blank=1), L("B", "Good idea. Prices usually drop then.")],
    [{"id": "a", "text": "I'd like to, but I can't afford it right now.", "senseId": "afford.money", "ja": "買いたいけど、今は余裕がないんだ。"},
     {"id": "b", "text": "Why not wait for the summer sale?", "ja": "夏のセールまで待ったら？"},
     {"id": "c", "text": "The hill affords a great view of the city.", "senseId": "afford.provide", "ja": "その丘からは街がよく見渡せる。"}],
    [["a"], ["b"]], "a", "買うかどうかの質問への答えで、A がセールを勧め、B が「値段が下がるから」と応じる。",
    "can't afford ～ は「～を買う余裕がない」。改まった文の afford は「（眺め・機会を）与える」。リスト2のメモ「forgive」は修正済みです。", ["A は安く買う方法を勧めています。"])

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

route("r4-exclusive-1", "exclusive", LA, {
    "a": ("The magazine got an exclusive interview with the CEO.", "exclusive", "exclusive.only", "その雑誌はCEOへの独占インタビューを取った。"),
    "b": ("They live in an exclusive neighborhood near the park.", "exclusive", "exclusive.members", "彼らは公園近くの高級住宅街に住んでいる。"),
    "c": ("The price is 5,000 yen, exclusive of tax.", "exclusive", "exclusive.of", "価格は税別で5,000円だ。"),
    "d": ("Members get access to an exclusive lounge.", "exclusive", "exclusive.members", "会員は会員専用ラウンジを使える。"),
    "e": ("We have exclusive rights to sell the product in Japan.", "exclusive", "exclusive.only", "当社は日本でその製品の独占販売権を持つ。"),
    "f": ("This exclusive club accepts only 50 new members a year.", "exclusive", "exclusive.members", "この会員制クラブは年に50人しか新会員を受け入れない。"),
    "g": ("The room rate is exclusive of breakfast.", "exclusive", "exclusive.of", "室料に朝食は含まれていない。"),
    "h": ("The two options are not mutually exclusive.", "exclusive", "exclusive.mutual", "2つの選択肢は両立しないわけではない。"),
    "i": ("This deal is exclusive to online customers.", "exclusive", "exclusive.only", "この特価はオンラインのお客様限定だ。"),
    "j": ("She stayed at an exclusive resort.", "exclusive", "exclusive.members", "彼女は高級リゾートに泊まった。"),
}, [cond("exclusive.only", "exclusive", "exclusive が「独占的な・限定の」", "exclusive = only for one"),
    cond("exclusive.members", "exclusive", "exclusive が「会員制の・高級な」", "exclusive = for a select few"),
    cond("exclusive.of", "exclusive", "exclusive of が「～を除いて」", "exclusive of = not including")],
    "exclusive は「締め出す」が核で、他を締め出す＝独占の・限定の、一般の人を締め出す＝会員制の・高級な、exclusive of ～＝～を除いて。", ["of が続くかどうかも手がかりです。"])

route("r4-courtesy-1", "courtesy", LD, {
    "k": ("A courtesy car is provided while yours is being repaired.", "courtesy", "courtesy.free", "修理中は無料の代車をお貸しします。"),
    "l": ("The hotel offers a courtesy bus to the station.", "courtesy", "courtesy.free", "ホテルは駅への無料バスを出している。"),
    "m": ("Photo courtesy of the city tourism office.", "courtesy", "courtesy.of", "写真提供：市観光課。"),
    "n": ("Please show courtesy to other passengers.", "courtesy", "courtesy.manners", "ほかの乗客への思いやりをお願いします。"),
    "o": ("Lunch is courtesy of the organizers.", "courtesy", "courtesy.of", "昼食は主催者の提供です。"),
    "p": ("It's common courtesy to reply to emails.", "courtesy", "courtesy.manners", "メールに返信するのは当然の礼儀だ。"),
    "q": ("The flowers were courtesy of our sponsor.", "courtesy", "courtesy.of", "花はスポンサーの厚意によるものだった。"),
}, [cond("courtesy.manners", "courtesy", "courtesy が「礼儀・思いやり」", "courtesy = polite behavior"),
    cond("courtesy.free", "courtesy", "courtesy が「無料の（サービス）」", "courtesy bus = a free bus"),
    cond("courtesy.of", "courtesy", "courtesy of が「～の提供・厚意で」", "courtesy of = provided by")],
    "courtesy は「礼儀」が核で、礼儀としての無料サービス（courtesy bus / car）、courtesy of ～（～の厚意で・提供）と広がります（歴史的な派生順の説明ではありません）。", ["1枚目は真ん中のカードです。"], difficulty=3)

route("r4-terminate-1", "terminate", T1, {
    "A": ("Either party may terminate the contract with 60 days' notice.", "terminate", "terminate.end", "どちらの当事者も60日前の通知で契約を終了できる。"),
    "B": ("The company terminated two employees for misconduct.", "terminate", "terminate.dismiss", "会社は不正行為で2人の社員を解雇した。"),
    "C": ("The bus terminates at the airport.", "terminate", "terminate.stop", "そのバスは空港が終点だ。"),
    "D": ("We decided to terminate the agreement early.", "terminate", "terminate.end", "合意を早期に終了することに決めた。"),
    "E": ("This train terminates at Shinjuku.", "terminate", "terminate.stop", "この電車は新宿止まりだ。"),
    "F": ("He was terminated after only three months.", "terminate", "terminate.dismiss", "彼はたった3か月で解雇された。"),
    "H": ("The subscription will terminate automatically in March.", "terminate", "terminate.end", "定期購読は3月に自動的に終了する。"),
}, [cond("terminate.end", "terminate", "terminate が「（契約などを）終了させる」", "terminate = end an agreement"),
    cond("terminate.dismiss", "terminate", "terminate が「解雇する」", "terminate = fire an employee"),
    cond("terminate.stop", "terminate", "terminate が「（電車が）終点に着く」", "terminate = end its route")],
    "terminate は「終わりにする」。目的語が契約なら「終了させる」、人なら「解雇する」、主語が電車・バスなら「終点に着く」。", ["中央を通らないルートもあります。"])

route("r4-peer-1", "peer", LA, {
    "a": ("Her peers voted her the best manager of the year.", "peer", "peer.colleague", "同僚たちは彼女をその年の最優秀マネージャーに選んだ。"),
    "b": ("We peered into the dark room.", "peer", "peer.look", "私たちは暗い部屋の中をのぞき込んだ。"),
    "c": ("Doctors' work is checked by their peers.", "peer", "peer.colleague", "医師の仕事は同業者によって確認される。"),
    "d": ("She peered through the window to see who was there.", "peer", "peer.look", "彼女は誰がいるのか窓越しにじっと見た。"),
    "e": ("Students learn a lot from their peers.", "peer", "peer.colleague", "学生は仲間から多くを学ぶ。"),
    "f": ("He peered at the small print on the contract.", "peer", "peer.look", "彼は契約書の小さな文字に目を凝らした。"),
    "g": ("Teens often feel peer pressure.", "peer", "peer.colleague", "10代はよく同調圧力を感じる。"),
    "h": ("The cat peered out from under the bed.", "peer", "peer.look", "猫がベッドの下からのぞいた。"),
    "i": ("She is respected by her peers in the industry.", "peer", "peer.colleague", "彼女は業界の同業者から尊敬されている。"),
    "j": ("I peered over his shoulder at the screen.", "peer", "peer.look", "私は彼の肩越しに画面をのぞき込んだ。"),
}, [cond("peer.look", "peer", "peer が「じっと見る・のぞく」", "peer = look closely"),
    cond("peer.colleague", "peer", "peer が「同僚・同等の立場の人」", "peer = a person of equal standing"),
    cond("peer.look", "peer", "peer が「じっと見る・のぞく」（2回目）", "peer = look closely (again)")],
    "peer は名詞で「同等の立場の人・同僚」、動詞で「（よく見えないものを）じっと見る」。peer の後に at / into / through / out が続けば動詞です。", ["前置詞が続くかどうかを見ます。"])

route("r4-embrace-1", "embrace", LD, {
    "k": ("Our company embraces new technology quickly.", "embrace", "embrace.accept", "当社は新技術をすぐに取り入れる。"),
    "l": ("The mother embraced her son at the airport.", "embrace", "embrace.hug", "母親は空港で息子を抱きしめた。"),
    "m": ("Many customers have embraced online shopping.", "embrace", "embrace.accept", "多くの客がネット通販を受け入れている。"),
    "n": ("The two friends embraced and said goodbye.", "embrace", "embrace.hug", "2人の友人は抱き合って別れを告げた。"),
    "o": ("He embraced his daughter after the game.", "embrace", "embrace.hug", "彼は試合後に娘を抱きしめた。"),
    "p": ("We should embrace change, not fear it.", "embrace", "embrace.accept", "変化を恐れず受け入れるべきだ。"),
    "q": ("The old couple embraced warmly.", "embrace", "embrace.hug", "老夫婦は温かく抱き合った。"),
}, [cond("embrace.accept", "embrace", "embrace が「受け入れる」", "embrace = accept willingly"),
    cond("embrace.hug", "embrace", "embrace が「抱きしめる」", "embrace = hug"),
    cond("embrace.accept", "embrace", "embrace が「受け入れる」（2回目）", "embrace = accept willingly (again)")],
    "embrace は目的語が人なら「抱きしめる」（目的語なしで「抱き合う」）、技術・変化・考えなら「（喜んで）受け入れる」。", ["目的語が人か物事かを見ます。"])

route("r4-liability-1", "liability", LA, {
    "a": ("The company accepted liability for the accident.", "liability", "liability.legal", "会社は事故の責任を認めた。"),
    "b": ("Without insurance, you may face legal liability.", "liability", "liability.legal", "保険がないと法的責任を負うかもしれない。"),
    "c": ("The old factory is now a liability, not an asset.", "liability", "liability.burden", "古い工場は今や財産ではなくお荷物だ。"),
    "d": ("The bank reported total liabilities of $2 billion.", "liability", "liability.debt", "銀行は総額20億ドルの負債を報告した。"),
    "e": ("Our liabilities now exceed our assets.", "liability", "liability.debt", "当社の負債は今や資産を上回っている。"),
    "f": ("His poor attitude has become a liability to the team.", "liability", "liability.burden", "彼の態度の悪さはチームのお荷物になっている。"),
    "g": ("We accept no liability for lost items.", "liability", "liability.legal", "紛失物について当方は一切責任を負いません。"),
    "h": ("Short-term liabilities must be paid within a year.", "liability", "liability.debt", "短期負債は1年以内に支払わなければならない。"),
    "i": ("In bad weather, the old car is a real liability.", "liability", "liability.burden", "悪天候だと、その古い車は本当に足手まといだ。"),
    "j": ("The airline's liability for lost bags is limited.", "liability", "liability.legal", "紛失手荷物に対する航空会社の責任には上限がある。"),
}, [cond("liability.legal", "liability", "liability が「（法的）責任」", "liability = legal responsibility"),
    cond("liability.debt", "liability", "liabilities が「負債」", "liabilities = debts"),
    cond("liability.burden", "liability", "liability が「お荷物・不利になるもの」", "a liability = a disadvantage")],
    "liability は「（法的）責任」、複数形 liabilities で「負債」（assets の反対）、a liability で「お荷物・足手まとい」。リスト1のメモ「責任」に加えて、残り2つも覚えておきましょう。", ["複数形かどうか、a が付くかどうかも手がかりです。"])

route("r4-champion-1", "champion", LD, {
    "k": ("She championed the idea of a four-day week.", "champion", "champion.support", "彼女は週4日勤務の考えを推進した。"),
    "l": ("The champions celebrated with their fans.", "champion", "champion.winner", "優勝チームはファンと祝った。"),
    "m": ("She is a champion of environmental responsibility.", "champion", "champion.supporter", "彼女は環境責任の擁護者だ。"),
    "n": ("The mayor has championed the new bike lanes.", "champion", "champion.support", "市長は新しい自転車レーンを推進してきた。"),
    "o": ("She became the national tennis champion at 19.", "champion", "champion.winner", "彼女は19歳でテニスの全国チャンピオンになった。"),
    "p": ("He is a champion of workers' rights.", "champion", "champion.supporter", "彼は労働者の権利の擁護者だ。"),
    "q": ("The defending champion lost in the first round.", "champion", "champion.winner", "前回優勝者は1回戦で敗れた。"),
}, [cond("champion.winner", "champion", "champion が「優勝者」", "champion = winner"),
    cond("champion.supporter", "champion", "champion が「擁護者（名詞）」", "a champion of = a strong supporter"),
    cond("champion.support", "champion", "champion が「擁護する・推進する（動詞）」", "champion = support strongly")],
    "champion は「優勝者」のほか、a champion of ～ で「～の擁護者」、動詞で「擁護する・推進する」。リスト2の例文 a champion of environmental responsibility は擁護者です。", ["名詞か動詞かを見ます。"], difficulty=3)

route("r4-endorse-1", "endorse", T1, {
    "A": ("The athlete was paid to endorse the shoes.", "endorse", "endorse.advertise", "その選手はそのシューズを宣伝する報酬を受け取った。"),
    "B": ("You must endorse the back of the check.", "endorse", "endorse.sign", "小切手の裏に裏書きしなければならない。"),
    "C": ("The committee endorsed the new safety plan.", "endorse", "endorse.support", "委員会は新しい安全計画を承認した。"),
    "D": ("Most members endorsed her proposal.", "endorse", "endorse.support", "ほとんどの会員が彼女の提案を支持した。"),
    "E": ("Several stars endorse the new phone in TV ads.", "endorse", "endorse.advertise", "何人ものスターがテレビ広告で新しい電話を推奨している。"),
    "F": ("A famous actor endorses this brand of coffee.", "endorse", "endorse.advertise", "有名俳優がこのコーヒーのブランドを宣伝している。"),
    "H": ("Please endorse the check before depositing it.", "endorse", "endorse.sign", "預け入れる前に小切手に裏書きしてください。"),
}, [cond("endorse.support", "endorse", "endorse が「支持する・承認する」", "endorse = officially support"),
    cond("endorse.advertise", "endorse", "endorse が「（広告で）推奨する」", "endorse = promote a product"),
    cond("endorse.sign", "endorse", "endorse が「（小切手に）裏書きする」", "endorse = sign the back of a check")],
    "endorse は、計画・提案なら「支持・承認する」、有名人が商品を「（広告で）推奨する」、小切手なら「裏書きする」。リスト3の endorse a product は広告の意味です。", ["中央を通らないルートもあります。"])

pack = {
    "schemaVersion": 1,
    "packId": "batch4-v1",
    "packVersion": 1,
    "title": "第4弾：作成待ちから20語",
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
