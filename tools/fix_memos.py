#!/usr/bin/env python3
"""ユーザーリストのメモ修正（2026-11-19）。元ファイル *.original.txt から修正版を作る。"""
import pathlib, json
D = pathlib.Path(__file__).resolve().parent.parent / "data"
# (元の行, 修正後の行)
L1 = [
 ("IIt's not as though：～なわけではない", "It's not as though：～なわけではない"),
 ("Might as well～：せめて～するほうがいい。せっかくだから", "Might as well～：（どうせなら・せっかくだから）～したほうがいい"),
 ("consist : 一貫する", "consist : consist of で〜から成る（「一貫した」は consistent）"),
 ("assume：〜と信じる", "assume：（確かめずに）〜と思い込む・想定する／（役職・責任を）引き受ける"),
 ("outcome：成果", "outcome：結果・成り行き（良し悪しに中立）"),
 ("coincidence：一致", "coincidence：偶然の一致"),
 ("anticipation：predict", "anticipation：予期・期待（動詞は anticipate）"),
 ("incorporate：〜を合体させる", "incorporate：〜を組み込む・取り入れる"),
 ("cite：quate", "cite：〜を引用する・（例や理由として）挙げる（≒quote）"),
 ("sophisticate：洗練された", "sophisticate：（名）洗練された人（形容詞「洗練された」は sophisticated）"),
 ("regardless：不注意な", "regardless：（regardless of 〜）〜にかかわらず"),
 ("emission：放射", "emission：排出（物）・放出（CO2 emissions など）"),
 ("induce：〜を勧誘する", "induce：〜を誘発する・説得して〜させる"),
 ("endorse：〜を認可する", "endorse：〜を支持する・推薦する・承認する"),
 ("subsequence：結果", "subsequence：続いて起こること（「結果」は consequence、「その後の」は subsequent）"),
 ("spectacular：見世物の", "spectacular：壮観な・目を見張る（名詞で「豪華なショー」）"),
 ("harsh：不快", "harsh：厳しい・過酷な・（音や光が）不快な"),
 ("inventory：棚卸し表", "inventory：在庫（品）・在庫表（take inventory で棚卸しをする）"),
]
L2 = [
 ("belligerent : offensive", "belligerent : けんか腰の・好戦的な（hostile, aggressive）"),
 ("coddle : be sweet", "coddle : 甘やかす・過保護にする"),
 ("decline : power down", "decline : 減少（する）・低下／（申し出を）断る"),
 ("distinguish : identify", "distinguish : 区別する・見分ける（tell apart）"),
 ("involve : make relation", "involve : 含む・伴う・（人を）関わらせる"),
 ("specify : set to", "specify : 明確に指定する・明記する"),
 ("perception : way of see", "perception : 認識・受け止め方（how you see something）"),
 ("net : rare", "net : （形）正味の・純〜（net profit）"),
 ("latter : late", "latter : 後者の・後半の"),
 ("slight :  a few", "slight : わずかな（a little）"),
 ("dedication : sacrifice, contribution", "dedication : 献身・専念（commitment）"),
 ("faucet : snake head", "faucet : 蛇口（tap）"),
 ("prominently : figure out", "prominently : 目立つように・目立って"),
 ("criteria : level of judge", "criteria : （判断の）基準（単数形は criterion）"),
 ("delegate : head person", "delegate : （動）〜を任せる・委任する／（名）代表者"),
 ("commend : good comment", "commend : 〜を称賛する（praise）"),
 ("seclusion : separate", "seclusion : 人里離れていること・隔絶"),
 ("flourish : 栄える、生き生きと活用する", "flourish : 栄える・繁盛する・（植物が）よく育つ"),
 ("witness : 示す、証人", "witness : 目撃する・証人"),
 ("verbal : in talk", "verbal : 口頭の（spoken）"),
 ("messy : scatterd dirty", "messy : 散らかった・汚い（scattered, dirty）"),
 ("vital : LP=must be important", "vital : 極めて重要な・不可欠な"),
 ("given that ... : もし…ならば（≒if）", "given that ... : 〜を考慮すると・〜であることから（≒considering）"),
 ("barely : rarely", "barely : かろうじて・ほとんど〜ない（rarely は「めったに〜ない」）"),
 ("Leave it to me : Demand on me", "Leave it to me : 任せて（I'll take care of it）"),
 ("affair : buisiness, work", "affair : （業務上の）事柄・問題（business, matters）"),
 ("corner : 角、追い詰める、買い占める？", "corner : 角、追い詰める、（市場を）独占する・買い占める"),
 ("inclement : worth sky [天候が]厳しい", "inclement : [天候が]荒れた・厳しい"),
 ("urge A to do :  A had better to do Aに～することを強く勧める", "urge A to do : Aに～するよう強く促す・勧める"),
 ("once every two month : ２ヶ月に１度", "once every two months : ２ヶ月に１度"),
 ("bring up : be grow up 育てる", "bring up : （話題を）持ち出す・（子どもを）育てる"),
 ("accurate : collect 正確な", "accurate : 正確な（correct）"),
 ("Proverbs : Quatation : Maxim　諺", "Proverbs : 諺（≒saying, maxim）"),
 ("be aware of : I see", "be aware of : 〜に気づいている・〜を知っている"),
 ("dare : trying mind", "dare : 思い切って〜する・あえて〜する"),
 ("afford : forgive", "afford : （〜する）余裕がある（can't afford 〜）"),
 ("pollute : infected dirty", "pollute : 〜を汚染する"),
]
def apply(src, dst, fixes):
    lines = (D / src).read_text().split("\n")
    for old, new in fixes:
        idx = [i for i, l in enumerate(lines) if l.rstrip() == old.rstrip()]
        assert len(idx) == 1, (old, idx)
        lines[idx[0]] = new
    (D / dst).write_text("\n".join(lines))
apply("user-list-1.original.txt", "user-list-1.txt", L1)
apply("user-list-2.original.txt", "user-list-2.txt", L2)
(D / "memo-fixes-2026-11-19.json").write_text(json.dumps({"list1": L1, "list2": L2}, ensure_ascii=False, indent=1))
print("fixed", len(L1), len(L2))
