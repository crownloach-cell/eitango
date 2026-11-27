#!/usr/bin/env python3
"""問題パック 第2弾（作成待ちから20語）。作成・確認は開発担当AI（Claude）。人による監修・辞書照合は未実施。"""
import sys, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from packlib import S, C, common, swap, dialogue, L, route, cond, senses, contexts, puzzles

# ---------------- 用法 ----------------
S("provision.clause", "provision", "（契約・法律の）条項・規定", "名", "", ["clause"])
S("provision.supply", "provision", "供給・提供", "名", "the provision of ～")
S("provision.food", "provision", "（複数形で）食料・必需品", "名", "provisions")
S("minutes.record", "minutes", "議事録", "名", "take the minutes")
S("minutes.time", "minutes", "（時間の）分", "名")
S("subject.condition", "subject", "subject to ～：～を条件とする・～を受ける可能性がある", "形")
S("subject.school", "subject", "（学校の）科目", "名")
S("accommodate.house", "accommodate", "（人数を）収容する・宿泊させる", "動")
S("accommodate.meet", "accommodate", "（要望・事情に）応じる・配慮する", "動")
S("execute.carry_out", "execute", "（計画を）実行する", "動")
S("execute.sign", "execute", "（契約・文書を）正式に締結する・署名して成立させる", "動")
S("secure.obtain", "secure", "（苦労して）確保する・獲得する", "動")
S("secure.safe", "secure", "安全な・守られた", "形")
S("secure.fasten", "secure", "しっかり固定する", "動")
S("observe.obey", "observe", "（規則を）守る・遵守する", "動")
S("observe.watch", "observe", "観察する・（観察して）気づく", "動")
S("observe.celebrate", "observe", "（祝日・儀式を）祝う・守る", "動")
S("sustain.maintain", "sustain", "（長期間）維持する・持続させる", "動")
S("sustain.suffer", "sustain", "（損害・けがを）被る・受ける", "動")
S("sustain.support", "sustain", "（重さを）支える", "動")
S("address.deal", "address", "（問題に）取り組む・対処する", "動")
S("address.speak", "address", "（聴衆に）演説する・話しかける", "動")
S("address.location", "address", "住所・（メール）アドレス", "名")
S("address.direct", "address", "（手紙などを）～宛てにする", "動", "address A to B")
S("acknowledge.admit", "acknowledge", "（事実・誤りを）認める", "動")
S("acknowledge.receipt", "acknowledge", "（受け取ったことを）知らせる", "動", "acknowledge receipt of ～")
S("acknowledge.thank", "acknowledge", "（貢献に）謝意を表す・功績を認める", "動")
S("commit.crime", "commit", "（罪を）犯す", "動")
S("commit.dedicate", "commit", "be committed to ～：～に全力で取り組む・約束する", "動")
S("commit.allocate", "commit", "（資金・人員を）充てる・投入する", "動")
S("regard.consider", "regard", "～を（…と）みなす・評価する", "動", "highly regarded / regard A as B")
S("regard.point", "regard", "点・観点", "名", "in this regard")
S("regard.regards", "regard", "（複数形で）よろしくという挨拶", "名", "give my regards to ～")
S("regard.about", "regard", "with regard to ～：～に関して", "名")
S("spell.letters", "spell", "（語を）つづる", "動")
S("spell.period", "spell", "（天候などの）ひと続きの期間", "名", "a spell of ～")
S("spell.magic", "spell", "呪文・魔法", "名")
S("plain.obvious", "plain", "明らかな・わかりやすい", "形", "", ["plane"])
S("plain.simple", "plain", "飾りのない・無地の・質素な", "形")
S("plain.land", "plain", "平原・平野", "名")
S("corner.angle", "corner", "角・曲がり角", "名")
S("corner.monopolize", "corner", "（市場を）独占する", "動", "corner the market")
S("corner.trap", "corner", "（人を）追い詰める・つかまえて話す", "動")
S("relieve.ease", "relieve", "（痛み・不安を）和らげる", "動")
S("relieve.replace", "relieve", "（交代して）～の任務を引き継ぐ", "動")
S("appropriate.suitable", "appropriate", "適切な・ふさわしい", "形", "発音 /əˈproʊpriət/")
S("appropriate.allocate", "appropriate", "（資金を）充当する", "動", "発音 /əˈproʊprieɪt/")
S("brief.short", "brief", "短い・簡潔な", "形")
S("brief.inform", "brief", "（要点を）説明する", "動", "brief A on B")
S("exercise.physical", "exercise", "運動", "名")
S("exercise.use", "exercise", "（権利・注意などを）行使する・働かせる", "動")
S("exercise.practice", "exercise", "練習問題", "名")
S("dispatch.send", "dispatch", "（荷物を）発送する・（人を）派遣する", "動")
for sid, w, g in [
    ("handle.deal", "handle", "対処する"), ("contact.c", "contact", "連絡先"), ("speak.s", "speak", "話す"),
    ("follow.f", "follow", "従う・たどる"), ("watch.w", "watch", "見る"), ("celebrate.c", "celebrate", "祝う"),
    ("obtain.o", "obtain", "得る"), ("safe.s", "safe", "安全な"), ("fix.f", "fix", "固定する"),
    ("maintain.m", "maintain", "維持する"), ("suffer.s", "suffer", "被る"), ("support.s", "support", "支える"),
    ("clear.c", "clear", "明らかな"), ("simple.s", "simple", "簡単な"), ("field.f", "field", "野原"),
    ("dominate.d", "dominate", "支配する"), ("catch.c", "catch", "つかまえる"), ("side.s", "side", "側"),
    ("practice.p", "practice", "練習"), ("use.u", "use", "使う"), ("workout.w", "workout", "トレーニング"),
    ("short.s", "short", "短い"), ("inform.i", "inform", "知らせる"), ("update.u", "update", "最新情報を伝える"),
    ("meet.needs", "meet", "（要求を）満たす"), ("reach.r", "reach", "（合意に）達する"),
    ("comply.c", "comply", "従う"), ("monitor.m", "monitor", "監視する"),
    ("clause.c", "clause", "条項"), ("supply.s", "supply", "供給"),
    ("sign.s", "sign", "署名する"), ("implement.i", "implement", "実施する"),
    ("release.r", "release", "発売する"), ("reduce.r", "reduce", "減らす"),
    ("consider.c", "consider", "考慮する"), ("respect.r", "respect", "尊重する"),
    ("deliver.d", "deliver", "配達する"), ("assign.a", "assign", "割り当てる"),
    ("admit.a", "admit", "認める"), ("appreciate.a", "appreciate", "感謝する"),
    ("thank.t", "thank", "感謝"), ("notice.n", "notice", "気づく"), ("devote.d", "devote", "捧げる"),
    ("promise.p", "promise", "約束する"), ("letters.l", "letter", "文字"), ("best.b", "wish", "挨拶"),
]:
    S(sid, w, g, helper=True)

# ---------------- 共通単語探し ----------------
common("c2-address-1", "address", [
    ("We need to ___ customer complaints more quickly.", "address.deal", "顧客の苦情にもっと素早く対処する必要がある。", "対処する"),
    ("The CEO will ___ the shareholders at the annual meeting.", "address.speak", "CEOは年次総会で株主に向けて演説する。", "演説する"),
    ("Please write your name and ___ on the envelope.", "address.location", "封筒に名前と住所を書いてください。", "住所"),
], ["address", "handle", "contact", "speak"], ["address"], {
    "handle": "1文目には入るが、封筒に書くものとしては不自然。",
    "contact": "contact customer complaints（苦情に連絡する）は意味が通らない。",
    "speak": "speak the shareholders とは言えない（speak to が必要）。名詞として封筒にも書けない。",
}, ["3文目は封筒に書くものです。"],
   "address は動詞で「（問題に）取り組む」「（聴衆に）話す」、名詞で「住所」。TOEICでは address a concern / issue（懸念・問題に対処する）が頻出です。")

common("c2-observe-1", "observe", [
    ("Visitors must ___ the safety rules at all times.", "observe.obey", "来場者は常に安全規則を守らなければならない。", "守る"),
    ("Scientists ___ the birds' behavior for six months.", "observe.watch", "科学者たちは6か月間その鳥の行動を観察した。", "観察する"),
    ("Many offices ___ the holiday by closing early.", "observe.celebrate", "多くの会社は早めに閉めてその祝日を祝う。", "（祝日を）祝う・守る"),
], ["observe", "follow", "watch", "celebrate"], ["observe"], {
    "follow": "1・2文目には入るが、follow the holiday（祝日に従う）は不自然。",
    "watch": "watch the safety rules（規則を見る）では「守る」にならない。",
    "celebrate": "3文目には入るが、celebrate the safety rules は意味が通らない。",
}, ["1文目は規則、2文目は研究、3文目は祝日です。"],
   "observe は「よく見る」が核で、規則を見守る→守る、出来事を見る→観察する、行事を守る→祝う、と使われます（歴史的な派生順の説明ではありません）。")

common("c2-secure-1", "secure", [
    ("The startup managed to ___ funding from two investors.", "secure.obtain", "その新興企業は2社の投資家から資金を確保できた。", "確保する"),
    ("Keep your passport in a ___ place.", "secure.safe", "パスポートは安全な場所に保管してください。", "安全な"),
    ("Please ___ the boxes with tape before shipping.", "secure.fasten", "発送前に箱をテープでしっかり固定してください。", "固定する"),
], ["secure", "obtain", "safe", "fix"], ["secure"], {
    "obtain": "1文目には入るが、in a obtain place は不可（動詞）。",
    "safe": "2文目には入るが、safe funding / safe the boxes は不可。",
    "fix": "3文目には入るが、a fix place は不可。",
}, ["2文目は形容詞、1・3文目は動詞です。"],
   "secure は形容詞「安全な」、動詞「（努力して）確保する」「しっかり留める」。secure funding / a contract はビジネスで頻出です。")

common("c2-sustain-1", "sustain", [
    ("The company cannot ___ this level of growth forever.", "sustain.maintain", "その会社はこの成長水準をいつまでも維持できない。", "維持する"),
    ("The house could ___ serious damage in a strong storm.", "sustain.suffer", "強い嵐ではその家は深刻な被害を受けかねない。", "（損害を）受ける"),
    ("These columns ___ the weight of the roof.", "sustain.support", "これらの柱が屋根の重さを支えている。", "支える"),
], ["sustain", "maintain", "suffer", "support"], ["sustain"], {
    "maintain": "1文目には入るが、maintain serious damage（損害を維持する）は意味が逆。",
    "suffer": "2文目には入るが、suffer this level of growth は不自然。",
    "support": "1・3文目には入るが、support serious damage は意味が通らない。",
}, ["2文目は被害を『受ける』側の意味です。"],
   "sustain は「下から支え続ける」が核で、「維持する」「（重さを）支える」のほか、damage / injury を目的語にすると「（被害を）受ける」になります。")

common("c2-plain-1", "plain", [
    ("It was ___ to everyone that he was nervous.", "plain.obvious", "彼が緊張しているのは誰の目にも明らかだった。", "明らかな"),
    ("She wore a ___ white shirt with no pattern.", "plain.simple", "彼女は柄のない無地の白いシャツを着ていた。", "無地の"),
    ("The town lies on a wide ___ near the river.", "plain.land", "その町は川の近くの広い平野にある。", "平野"),
], ["plain", "clear", "simple", "field"], ["plain"], {
    "clear": "1文目には入るが、on a wide clear（名詞）は不可。",
    "simple": "2文目には入るが、It was simple to everyone that ～ は「明らか」の意味にならない。",
    "field": "3文目には入り得るが、1・2文目には入らない。",
}, ["3文目は名詞の位置です。"],
   "plain は「平らで飾りのない」が核で、「明らかな」「無地の・質素な」「平野」。同じ発音の plane（飛行機・平面）と混同しないように。")

common("c2-corner-1", "corner", [
    ("The bank is on the ___ of Main Street and 5th Avenue.", "corner.angle", "その銀行はメイン通りと5番街の角にある。", "角"),
    ("The company hopes to ___ the market for electric scooters.", "corner.monopolize", "その会社は電動スクーター市場の独占を狙っている。", "独占する"),
    ("Reporters tried to ___ the minister after the meeting.", "corner.trap", "記者たちは会議後に大臣をつかまえようとした。", "つかまえる・追い詰める"),
], ["corner", "dominate", "catch", "side"], ["corner"], {
    "dominate": "2文目には入るが、on the dominate of ～ は不可。",
    "catch": "3文目には入るが、on the catch of Main Street は不可。",
    "side": "1文目には入るが、動詞として市場や大臣には使えない。",
}, ["2・3文目は動詞です。"],
   "corner は名詞「角」、動詞で「（角に）追い詰める」→「（市場を）独占する」。corner the market はリスト2のメモ「買い占める」に当たる表現です。")

common("c2-exercise-1", "exercise", [
    ("Regular ___ keeps your heart healthy.", "exercise.physical", "定期的な運動は心臓を健康に保つ。", "運動"),
    ("Employees may ___ their right to request flexible hours.", "exercise.use", "従業員は柔軟な勤務時間を求める権利を行使できる。", "行使する"),
    ("Please complete the grammar ___ on page 12.", "exercise.practice", "12ページの文法の練習問題をやってください。", "練習問題"),
], ["exercise", "practice", "use", "workout"], ["exercise"], {
    "practice": "3文目には入り得るが、practice their right（権利を練習する）は不可。",
    "use": "2文目には入るが、Regular use keeps your heart healthy は意味が通らない。",
    "workout": "1文目には入るが、workout their right は不可。",
}, ["2文目は権利を『使う』意味です。"],
   "exercise は「運動」「練習問題」のほか、動詞で権利・注意・裁量を「行使する」。exercise caution / discretion はTOEIC頻出です。")

common("c2-brief-1", "brief", [
    ("Please keep your presentation ___; we only have ten minutes.", "brief.short", "発表は簡潔にしてください。10分しかありません。", "簡潔な"),
    ("The manager will ___ the team on the new project tomorrow.", "brief.inform", "マネージャーは明日チームに新プロジェクトについて説明する。", "説明する"),
    ("After a ___ pause, she continued speaking.", "brief.short", "少し間をおいて、彼女は話を続けた。", "短い"),
], ["brief", "short", "inform", "update"], ["brief"], {
    "short": "1・3文目には入るが、short the team は不可。",
    "inform": "2文目には入るが、keep your presentation inform は不可。",
    "update": "2文目には入るが、1・3文目の形容詞の位置には入らない。",
}, ["2文目は動詞（brief A on B）です。"],
   "brief は形容詞「短い・簡潔な」、動詞で「要点を説明する」（brief the team on ～）。名詞 briefing（説明会）も頻出です。")

# ---------------- 単語入れ替え ----------------
swap("s2-accommodate-1", ["accommodate"], [
    ("The hall can ___ up to 500 people.", ["accommodate"], "accommodate.house", "そのホールは最大500人を収容できる。", "人数を収容するのは accommodate。"),
    ("We will do our best to ___ your needs.", ["meet", "accommodate"], "meet.needs", "ご要望にお応えできるよう最善を尽くします。", "meet your needs（要望を満たす）。accommodate も可。"),
    ("We hope to ___ an agreement by Friday.", ["reach"], "reach.r", "金曜までに合意に達したい。", "reach an agreement は定型。"),
], "accommodate は「（人数を）収容する」と「（要望に）応じる」。meet は needs / requirements を満たす、reach は agreement / decision に達する。", ["3文目の agreement と組む動詞は1つです。"])

swap("s2-observe-1", ["observe"], [
    ("All staff must ___ with the new data rules.", ["comply"], "comply.c", "全スタッフは新しいデータ規則に従わなければならない。", "with を取るのは comply。"),
    ("Drivers must ___ the speed limit.", ["observe"], "observe.obey", "運転者は制限速度を守らなければならない。", "規則・制限を守るのは observe（with 不要）。"),
    ("The team will ___ how customers use the app.", ["monitor", "observe"], "monitor.m", "チームは顧客がアプリをどう使うかを見守る。", "継続的に見るのは monitor（observe も可）。"),
], "observe は with なしで規則を「守る」、comply は comply with ～。monitor は継続的に監視・追跡すること。", ["with の有無に注目。"])

swap("s2-provision-1", ["provision"], [
    ("The contract includes a ___ for early termination.", ["provision", "clause"], "provision.clause", "契約には早期解約に関する条項がある。", "契約の条項は provision / clause。"),
    ("Section 4 is a confidentiality ___.", ["clause", "provision"], "clause.c", "第4項は秘密保持条項だ。", "confidentiality clause が定型（provision も可）。"),
    ("Heavy rain cut off the water ___ to the village.", ["supply"], "supply.s", "大雨で村への給水が断たれた。", "water supply（給水）は定型。"),
], "契約の文脈では provision ≒ clause（条項）。provision には「供給」の意味もありますが、「給水」は water supply と言います。1・2文目は provision と clause のどちらでも正解です。", ["3文目に入る語は1つだけです。"], difficulty=2)

swap("s2-execute-1", ["execute"], [
    ("The two CEOs will formally ___ the contract tomorrow.", ["execute", "sign"], "execute.sign", "両社のCEOは明日、契約を正式に締結する。", "契約を正式に締結するのは execute（sign も可）。"),
    ("Please ___ your name at the bottom of the form.", ["sign"], "sign.s", "用紙の下に署名してください。", "名前を書くのは sign。"),
    ("The team will ___ the new plan in April.", ["implement", "execute"], "implement.i", "チームは4月に新計画を実施する。", "計画を実施するのは implement（execute も可）。"),
], "execute は「（計画を）実行する」のほか、契約書では「正式に締結する」。sign your name は「署名する」で execute は使いません。", ["2文目から決めると解けます。"], difficulty=2)

swap("s2-relieve-1", ["relieve"], [
    ("This medicine will ___ the pain.", ["relieve", "reduce"], "relieve.ease", "この薬は痛みを和らげる。", "痛みを和らげるのは relieve。"),
    ("The company plans to ___ its new phone in May.", ["release"], "release.r", "その会社は5月に新しい電話を発売する予定だ。", "発売するのは release。"),
    ("We must ___ costs by 10%.", ["reduce"], "reduce.r", "コストを10%削減しなければならない。", "数値で減らすのは reduce。relieve costs とは言わない。"),
], "relieve は痛み・不安・負担を「和らげる」。release（発売する・解放する）とはつづりが似ているので注意。", ["3文目の by 10% に注目。"])

swap("s2-regard-1", ["regard"], [
    ("Many people ___ her as the best designer in the company.", ["regard", "consider"], "regard.consider", "多くの人が彼女を社内で最高のデザイナーだとみなしている。", "regard A as B（AをBとみなす）。"),
    ("Please ___ the environment before printing this email.", ["consider"], "consider.c", "このメールを印刷する前に環境のことを考えてください。", "考慮するのは consider。"),
    ("We ___ your privacy and never share your data.", ["respect"], "respect.r", "当社はお客様のプライバシーを尊重し、データを共有しません。", "尊重するのは respect。"),
], "regard A as B は「AをBとみなす」。highly regarded（高く評価されている）も頻出。consider は「よく考える」、respect は「尊重する」。", ["as に注目。"])

swap("s2-dispatch-1", ["dispatch"], [
    ("The warehouse will ___ your order within 24 hours of payment.", ["dispatch", "deliver"], "dispatch.send", "倉庫は支払いから24時間以内に注文品を発送します。", "倉庫から送り出すのは dispatch。"),
    ("The driver will ___ the package directly to your door.", ["deliver"], "deliver.d", "ドライバーが荷物を玄関まで直接お届けします。", "玄関まで届けるのは deliver。"),
    ("The manager will ___ each employee a specific task.", ["assign"], "assign.a", "マネージャーは各社員に具体的な仕事を割り当てる。", "A に B を割り当てるのは assign A B。"),
], "dispatch は「（荷物を）発送する・（人を）派遣する」で出発側の動作、deliver は相手に「届ける」到着側の動作です。", ["2文目は『玄関まで』届ける側です。"])

swap("s2-acknowledge-1", ["acknowledge"], [
    ("Please ___ receipt of this email by replying.", ["acknowledge"], "acknowledge.receipt", "返信してこのメールの受領をお知らせください。", "acknowledge receipt of ～ は定型。"),
    ("He refused to ___ that he had made a mistake.", ["admit", "acknowledge"], "admit.a", "彼は自分が間違えたことを認めようとしなかった。", "誤りを認めるのは admit（acknowledge も可）。"),
    ("We really ___ your help with the event.", ["appreciate"], "appreciate.a", "イベントへのご協力に心から感謝します。", "感謝するのは appreciate。"),
], "acknowledge は「（事実を）認める」「（受け取ったことを）知らせる」。acknowledge receipt はビジネスメールの定型表現です。", ["1文目の receipt と組む語は1つです。"])

# ---------------- 会話修復 ----------------
dialogue("d2-minutes-1", ["minutes"], "会議の翌朝、同僚同士の会話。", [
    L("A", "I missed yesterday's meeting. What did I miss?"), L("B", blank=0), L("A", blank=1),
    L("B", "Sure. I'll forward them to you now.")],
    [{"id": "a", "text": "Quite a lot. Ms. Tanaka took the minutes, so you can read them.", "senseId": "minutes.record", "ja": "けっこうあったよ。田中さんが議事録を取ったから読めるよ。"},
     {"id": "b", "text": "Great. Could you send me a copy?", "ja": "よかった。コピーを送ってもらえる？"},
     {"id": "c", "text": "The meeting only lasted fifteen minutes.", "senseId": "minutes.time", "ja": "会議は15分しかなかったよ。"}],
    [["a"], ["b"]], "a", "A が「コピーを送って」と頼み、B が「それら（them）を転送する」と答えるので、前に送れる文書＝議事録の話が必要。",
    "minutes は会議の文脈では「議事録」（take the minutes＝議事録を取る）。時間の「分」の minutes では、送る物がありません。", ["最後の them が指すものは？"])

dialogue("d2-subject-1", ["subject"], "旅行会社のカウンターで。", [
    L("客", "Can I change the date of my tour later?"), L("係員", blank=0), L("客", blank=1),
    L("係員", "It's 2,000 yen per change.")],
    [{"id": "a", "text": "Yes, but changes are subject to a fee.", "senseId": "subject.condition", "ja": "はい、ただし変更には手数料がかかります。"},
     {"id": "b", "text": "I see. How much is it?", "ja": "なるほど。おいくらですか。"},
     {"id": "c", "text": "My favorite subject in school was history.", "senseId": "subject.school", "ja": "学生時代の好きな科目は歴史でした。"}],
    [["a"], ["b"]], "a", "客が「いくら？」と聞き、係員が金額を答えるので、前に料金がかかるという話が必要。",
    "be subject to a fee は「手数料の対象になる」。subject to change（変更の可能性あり）、subject to approval（承認が条件）も同じ形です。", ["最後は金額の答えです。"])

dialogue("d2-accommodate-1", ["accommodate"], "ホテルへの予約電話。", [
    L("客", "One of us uses a wheelchair. Will that be a problem?"), L("スタッフ", blank=0), L("客", blank=1),
    L("スタッフ", "Certainly. I'll note that in your reservation.")],
    [{"id": "a", "text": "Not at all. We can easily accommodate guests with special needs.", "senseId": "accommodate.meet", "ja": "まったく問題ありません。特別な配慮が必要なお客様にも対応できます。"},
     {"id": "b", "text": "Wonderful. Could we have a room near the elevator?", "ja": "よかった。エレベーターの近くの部屋にできますか。"},
     {"id": "c", "text": "Our banquet hall can accommodate 300 people.", "senseId": "accommodate.house", "ja": "宴会場は300人収容できます。"}],
    [["a"], ["b"]], "a", "「問題になりますか」への答えで、客が「よかった」と続けるので、対応できると伝えるセリフ。",
    "accommodate は人数なら「収容する」、needs / requests なら「応じる・配慮する」。宴会場の収容人数は質問の答えになっていません。", ["客は『問題ないか』を聞いています。"])

dialogue("d2-commit-1", ["commit"], "採用面接で。", [
    L("面接官", "This job sometimes requires working on weekends."), L("応募者", blank=0), L("面接官", blank=1),
    L("応募者", "Yes. I led a team project during our busiest season last year.")],
    [{"id": "a", "text": "I understand. I'm fully committed to meeting deadlines.", "senseId": "commit.dedicate", "ja": "承知しています。締め切りを守ることに全力で取り組みます。"},
     {"id": "b", "text": "Good. Do you have experience working under pressure?", "ja": "結構です。プレッシャーの中で働いた経験はありますか。"},
     {"id": "c", "text": "The police say he committed the crime alone.", "senseId": "commit.crime", "ja": "警察は彼が単独で犯行に及んだと言っている。"}],
    [["a"], ["b"]], "a", "週末勤務の話への応募者の答えで、面接官が「結構です」と次の質問に進む流れ。",
    "be committed to ～ は「～に全力で取り組む・約束する」（to の後は名詞・動名詞）。commit a crime は「罪を犯す」。", ["面接の場面です。"])

dialogue("d2-relieve-1", ["relieve"], "ホテルのフロント。早番のスタッフ同士。", [
    L("A", "You've been at the front desk since 6 a.m."), L("B", blank=0), L("A", blank=1),
    L("B", "Thanks! I'll be back in an hour.")],
    [{"id": "a", "text": "I know. Is anyone coming to relieve me soon?", "senseId": "relieve.replace", "ja": "そうなんだ。誰か交代に来てくれるかな。"},
     {"id": "b", "text": "I can take over now. Go and have lunch.", "ja": "今から代わるよ。お昼に行ってきて。"},
     {"id": "c", "text": "This cream will relieve the itching.", "senseId": "relieve.ease", "ja": "このクリームでかゆみが和らぎます。"}],
    [["a"], ["b"]], "a", "A が「代わるよ」と申し出て、B が「1時間で戻る」と答えるので、前に交代を求めるセリフが必要。",
    "relieve は痛みを「和らげる」のほか、人を目的語にして「（交代して）任務から解放する」。relieve me＝私と交代する。", ["B は休憩に行きたい様子です。"], difficulty=2)

dialogue("d2-appropriate-1", ["appropriate"], "新入社員が上司に服装を相談する。", [
    L("新入社員", "What should I wear to the dinner with the client?"), L("上司", blank=0), L("新入社員", blank=1),
    L("上司", "No, a jacket is enough.")],
    [{"id": "a", "text": "Business casual is appropriate.", "senseId": "appropriate.suitable", "ja": "ビジネスカジュアルで適切だよ。"},
     {"id": "b", "text": "Should I wear a tie?", "ja": "ネクタイは必要ですか。"},
     {"id": "c", "text": "The city appropriated funds for a new park.", "senseId": "appropriate.allocate", "ja": "市は新しい公園に資金を充当した。"}],
    [["a"], ["b"]], "a", "服装の質問への答えで、最後に「いいえ、ジャケットで十分」と続くので、間にネクタイの質問が入る。",
    "appropriate は形容詞で「適切な」。動詞の appropriate は「（資金を）充当する」で、発音も違います（形容詞は語尾が「リット」、動詞は「リエイト」）。", ["上司の最後の答えは No で始まります。"])

dialogue("d2-spell-1", ["spell"], "電話で予約を受ける。", [
    L("スタッフ", "Could I have your name, please?"), L("客", "It's Siobhan Kelly."), L("スタッフ", blank=0),
    L("客", blank=1), L("スタッフ", "Thank you, Ms. Kelly. Your table is booked for seven.")],
    [{"id": "a", "text": "Sorry, could you spell your first name?", "senseId": "spell.letters", "ja": "すみません、名前のつづりを教えていただけますか。"},
     {"id": "b", "text": "Sure. It's S-I-O-B-H-A-N.", "ja": "はい。S-I-O-B-H-A-N です。"},
     {"id": "c", "text": "We've had a long spell of dry weather.", "senseId": "spell.period", "ja": "乾燥した天気が長く続いていますね。"}],
    [["a"], ["b"]], "a", "客が1文字ずつ答えているので、その前はつづりを尋ねるセリフ。",
    "spell は動詞で「つづる」。a spell of ～ は「（天候などの）ひと続きの期間」で、名前の確認とは関係ありません。", ["客は文字を1つずつ言っています。"])

dialogue("d2-secure-1", ["secure"], "出張の準備をする同僚同士。", [
    L("A", "The conference hotel is almost fully booked."), L("B", blank=0), L("A", blank=1),
    L("B", "Perfect. Then we won't need a taxi every morning.")],
    [{"id": "a", "text": "Then let's book today to secure rooms for the whole team.", "senseId": "secure.obtain", "ja": "じゃあ今日予約してチーム全員の部屋を確保しよう。"},
     {"id": "b", "text": "Good idea. I'll reserve three rooms within walking distance of the venue.", "ja": "そうだね。会場から歩ける距離で3部屋予約するよ。"},
     {"id": "c", "text": "Please keep your laptop in a secure place.", "senseId": "secure.safe", "ja": "ノートPCは安全な場所に保管してください。"}],
    [["a"], ["b"]], "a", "ホテルがほぼ満室という話に対し、A が「いい考え。3部屋予約する」と応じるので、前に予約の提案が必要。",
    "secure は動詞で「（努力して）確保する」（secure rooms / funding / a contract）。形容詞の secure は「安全な」。", ["A は B の提案に賛成しています。"])

# ---------------- 意味ルート ----------------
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

route("r2-provision-1", "provision", LA, {
    "a": ("The contract has a provision for early cancellation.", "provision", "provision.clause", "契約には早期解約の条項がある。"),
    "b": ("The city is responsible for the provision of clean water.", "provision", "provision.supply", "市はきれいな水の供給に責任を負う。"),
    "c": ("The hikers carried provisions for three days.", "provision", "provision.food", "登山者たちは3日分の食料を持っていた。"),
    "d": ("A new provision was added to the lease.", "provision", "provision.clause", "賃貸契約に新しい条項が加えられた。"),
    "e": ("We bought provisions for the camping trip.", "provision", "provision.food", "キャンプ旅行用の食料を買った。"),
    "f": ("The provision of free meals helped many families.", "provision", "provision.supply", "無料の食事の提供は多くの家族を助けた。"),
    "g": ("The lease includes a provision on pets.", "provision", "provision.clause", "賃貸契約にはペットに関する条項がある。"),
    "h": ("Provisions ran low during the storm.", "provision", "provision.food", "嵐の間に食料が乏しくなった。"),
    "i": ("The provision of training is free for new staff.", "provision", "provision.supply", "新しいスタッフへの研修の提供は無料だ。"),
    "j": ("Under this provision, either side may cancel.", "provision", "provision.clause", "この条項に基づき、どちらの側も解約できる。"),
}, [cond("provision.clause", "provision", "provision が「条項」", "provision = a clause in a contract"),
    cond("provision.supply", "provision", "provision が「供給・提供」", "provision = the act of supplying"),
    cond("provision.food", "provision", "provisions が「食料」", "provisions = food and supplies")],
    "provision は契約では「条項」、the provision of ～ で「～の供給・提供」、複数形 provisions で「食料・必需品」。契約の話か、of ～ が続く提供の話か、複数形で物資の話かで見分けます。", ["終点は右側の2段目です。"])

route("r2-address-1", "address", LD, {
    "k": ("I changed my email address last week.", "address", "address.location", "先週メールアドレスを変えた。"),
    "l": ("We must address these safety concerns.", "address", "address.deal", "これらの安全上の懸念に対処しなければならない。"),
    "m": ("Please address the letter to the sales manager.", "address", "address.direct", "手紙は営業部長宛てにしてください。"),
    "n": ("She addressed the audience in three languages.", "address", "address.speak", "彼女は3か国語で聴衆に語りかけた。"),
    "o": ("The new manager quickly addressed the staff shortage.", "address", "address.deal", "新任のマネージャーは人手不足にすぐ対処した。"),
    "p": ("The president will address the nation tonight.", "address", "address.speak", "大統領は今夜国民に向けて演説する。"),
    "q": ("Please send the invoice to our new address.", "address", "address.location", "請求書は新しい住所に送ってください。"),
}, [cond("address.deal", "address", "address が「対処する」", "address = deal with"),
    cond("address.speak", "address", "address が「演説する・話しかける」", "address = speak to"),
    cond("address.location", "address", "address が「住所・アドレス」", "address = where you live / receive mail")],
    "address の目的語が問題・懸念なら「対処する」、聴衆・国民なら「演説する」、名詞なら「住所」。address A to B は「A を B 宛てにする」です。", ["始点と終点は真ん中の段の左右です。"])

route("r2-observe-1", "observe", LA, {
    "a": ("We observed a change in customer behavior.", "observe", "observe.watch", "顧客の行動に変化があることに気づいた。"),
    "b": ("Many families observe the holiday quietly.", "observe", "observe.celebrate", "多くの家族はその祝日を静かに過ごす。"),
    "c": ("Did you observe anything unusual last night?", "observe", "observe.watch", "昨夜、何か変わったことに気づきましたか。"),
    "d": ("All drivers must observe the speed limit.", "observe", "observe.obey", "すべての運転者は制限速度を守らなければならない。"),
    "e": ("Researchers observed the animals at night.", "observe", "observe.watch", "研究者たちは夜に動物を観察した。"),
    "f": ("Japan observes Respect for the Aged Day in September.", "observe", "observe.celebrate", "日本では9月に敬老の日を祝う。"),
    "g": ("Visitors must observe the dress code.", "observe", "observe.obey", "来訪者は服装規定を守らなければならない。"),
    "h": ("Please observe the no-smoking rule.", "observe", "observe.obey", "禁煙の規則を守ってください。"),
    "i": ("Astronomers observe the stars from this hill.", "observe", "observe.watch", "天文学者はこの丘から星を観測する。"),
    "j": ("The company observes all national holidays.", "observe", "observe.celebrate", "その会社は国民の祝日をすべて休みにしている。"),
}, [cond("observe.obey", "observe", "observe が「守る」", "observe = obey a rule"),
    cond("observe.watch", "observe", "observe が「観察する・気づく」", "observe = watch carefully"),
    cond("observe.celebrate", "observe", "observe が「（祝日を）祝う」", "observe = celebrate a holiday")],
    "observe の目的語が規則なら「守る」、動物・変化なら「観察する・気づく」、祝日なら「祝う（休日として守る）」です。", ["1枚目は『守る』のカードです。"])

route("r2-acknowledge-1", "acknowledge", LD, {
    "k": ("He acknowledged that he had made an error.", "acknowledge", "acknowledge.admit", "彼は自分が誤りを犯したことを認めた。"),
    "l": ("Please acknowledge receipt of this email.", "acknowledge", "acknowledge.receipt", "このメールの受領をお知らせください。"),
    "m": ("We acknowledge the support of our sponsors.", "acknowledge", "acknowledge.thank", "スポンサーのご支援に感謝します。"),
    "n": ("She acknowledged my message with a short reply.", "acknowledge", "acknowledge.receipt", "彼女は短い返信で私のメッセージを受け取ったと知らせてきた。"),
    "o": ("The author acknowledged her editor in the book.", "acknowledge", "acknowledge.thank", "著者は本の中で編集者への謝意を記した。"),
    "p": ("The company acknowledged the problem publicly.", "acknowledge", "acknowledge.admit", "会社は問題を公に認めた。"),
    "q": ("I am writing to acknowledge your application.", "acknowledge", "acknowledge.receipt", "ご応募を受け付けたことをお知らせします。"),
}, [cond("acknowledge.admit", "acknowledge", "acknowledge が「認める」", "acknowledge = admit"),
    cond("acknowledge.receipt", "acknowledge", "acknowledge が「受け取ったと知らせる」", "acknowledge = confirm you received"),
    cond("acknowledge.thank", "acknowledge", "acknowledge が「謝意を表す」", "acknowledge = thank publicly")],
    "acknowledge は「（存在・事実を）認める」が核で、誤りを認める、受け取ったことを認めて知らせる、貢献を認めて謝意を表す、と使われます。", ["始点と終点は真ん中の段の左右です。"])

route("r2-exercise-1", "exercise", LA, {
    "a": ("Doctors recommend 30 minutes of exercise a day.", "exercise", "exercise.physical", "医師は1日30分の運動を勧めている。"),
    "b": ("Shareholders can exercise their right to vote.", "exercise", "exercise.use", "株主は議決権を行使できる。"),
    "c": ("Do the listening exercises in Unit 3.", "exercise", "exercise.practice", "第3課のリスニング練習問題をやりなさい。"),
    "d": ("Managers should exercise caution with new suppliers.", "exercise", "exercise.use", "管理職は新しい取引先に注意を払うべきだ。"),
    "e": ("Try the exercises at the end of the chapter.", "exercise", "exercise.practice", "章末の練習問題をやってみよう。"),
    "f": ("Swimming is good exercise for the whole body.", "exercise", "exercise.physical", "水泳は全身に良い運動だ。"),
    "g": ("Daily exercise improves sleep.", "exercise", "exercise.physical", "毎日の運動は睡眠を改善する。"),
    "h": ("These exercises help you learn new words.", "exercise", "exercise.practice", "これらの練習問題で新しい単語を覚えられる。"),
    "i": ("Judges must exercise great care in such cases.", "exercise", "exercise.use", "裁判官はそのような事件では細心の注意を払わなければならない。"),
    "j": ("Stretching is a gentle form of exercise.", "exercise", "exercise.physical", "ストレッチは穏やかな運動だ。"),
}, [cond("exercise.physical", "exercise", "exercise が「運動」", "exercise = physical activity"),
    cond("exercise.use", "exercise", "exercise が「（権利・注意を）行使する」", "exercise = use a right or quality"),
    cond("exercise.practice", "exercise", "exercise が「練習問題」", "exercise = a practice task")],
    "exercise は名詞で「運動」「練習問題」、動詞で権利・注意・裁量を「行使する・働かせる」。数えられる exercises は練習問題のことが多いです。", ["2枚目は動詞の exercise です。"])

route("r2-spell-1", "spell", LD, {
    "k": ("In the story, the princess was under a spell.", "spell", "spell.magic", "物語の中で、王女は魔法にかけられていた。"),
    "l": ("How do you spell 'receipt'?", "spell", "spell.letters", "receipt はどうつづりますか。"),
    "m": ("The team went through a difficult spell last year.", "spell", "spell.period", "そのチームは昨年、苦しい時期を過ごした。"),
    "n": ("We had a cold spell in early April.", "spell", "spell.period", "4月の初めに寒い日が続いた。"),
    "o": ("Could you spell your last name for me?", "spell", "spell.letters", "名字のつづりを教えていただけますか。"),
    "p": ("A brief spell of rain delayed the delivery.", "spell", "spell.period", "短い間の雨で配達が遅れた。"),
    "q": ("The witch cast a spell on the prince.", "spell", "spell.magic", "魔女は王子に魔法をかけた。"),
}, [cond("spell.letters", "spell", "spell が「つづる」", "spell = say or write the letters"),
    cond("spell.period", "spell", "spell が「ひと続きの期間」", "spell = a short period"),
    cond("spell.magic", "spell", "spell が「呪文・魔法」", "spell = magic words")],
    "spell は動詞で「つづる」、名詞で「（天候などの）ひと続きの期間」「呪文・魔法」。リスト2の a brief spell of rain は期間の意味です。", ["始点と終点は真ん中の段の左右です。"])

route("r2-regard-1", "regard", LA, {
    "a": ("We have no complaints in that regard.", "regard", "regard.point", "その点については不満はない。"),
    "b": ("Many regard him as the best chef in town.", "regard", "regard.consider", "多くの人が彼を町一番の料理人だとみなしている。"),
    "c": ("Regards, Emily Chen", "regard", "regard.regards", "よろしくお願いします。エミリー・チェン"),
    "d": ("She is highly regarded in the industry.", "regard", "regard.consider", "彼女は業界で高く評価されている。"),
    "e": ("In this regard, the new plan is better.", "regard", "regard.point", "この点では、新しい案のほうが良い。"),
    "f": ("Please give my regards to your parents.", "regard", "regard.regards", "ご両親によろしくお伝えください。"),
    "g": ("With regard to your request, we need more time.", "regard", "regard.about", "ご依頼に関しては、もう少し時間が必要です。"),
    "h": ("He regards the plan as too risky.", "regard", "regard.consider", "彼はその計画を危険すぎるとみなしている。"),
    "i": ("In many regards, this year was a success.", "regard", "regard.point", "多くの点で、今年は成功だった。"),
    "j": ("Kind regards, Ken Sato", "regard", "regard.regards", "敬具　佐藤健"),
}, [cond("regard.consider", "regard", "regard が「みなす・評価する」", "regard = consider / think highly of"),
    cond("regard.point", "regard", "regard が「点・観点」", "in this regard = on this point"),
    cond("regard.regards", "regard", "regards が「よろしくという挨拶」", "regards = good wishes")],
    "regard は動詞で「みなす・評価する」（highly regarded）、名詞で「点」（in this regard）、複数形 regards で「よろしく」（メール末尾の Kind regards）。with regard to ～ は「～に関して」です。", ["1枚目は動詞の regard です。"])

route("r2-commit-1", "commit", """
S A B
C D E
F H G
""", {
    "A": ("The firm committed two engineers to the new client.", "commit", "commit.allocate", "その会社は新しい顧客に技術者2人を充てた。"),
    "B": ("She is deeply committed to her students.", "commit", "commit.dedicate", "彼女は生徒たちに深く献身している。"),
    "C": ("The suspect committed the robbery last night.", "commit", "commit.crime", "容疑者は昨夜その強盗をはたらいた。"),
    "D": ("We are committed to reducing plastic waste.", "commit", "commit.dedicate", "当社はプラスチックごみの削減に全力で取り組んでいます。"),
    "E": ("Who committed this serious offense?", "commit", "commit.crime", "この重大な違反を犯したのは誰か。"),
    "F": ("Few people commit crimes in this quiet town.", "commit", "commit.crime", "この静かな町で罪を犯す人はほとんどいない。"),
    "H": ("The government committed $3 million to the project.", "commit", "commit.allocate", "政府はその事業に300万ドルを投じた。"),
}, [cond("commit.crime", "commit", "commit が「（罪を）犯す」", "commit = do something illegal"),
    cond("commit.dedicate", "commit", "be committed to が「全力で取り組む」", "be committed to = be dedicated to"),
    cond("commit.allocate", "commit", "commit が「（資金・人員を）充てる」", "commit = allocate money or people")],
    "commit は「（自分を・物を）ゆだねる」が核で、罪を犯す、～に全力を注ぐ、資金・人員を投入する、と広がります（歴史的な派生順の説明ではありません）。", ["2枚目は be committed to です。"])

pack = {
    "schemaVersion": 1,
    "packId": "batch2-v1",
    "packVersion": 1,
    "title": "第2弾：作成待ちから20語",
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
