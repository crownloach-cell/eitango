#!/usr/bin/env python3
"""TOEIC700 語彙100（Markdown表）→ 取込用CSV。意味は note、表現は example / example_ja、分野は tags。"""
import re, csv, sys, pathlib
src = pathlib.Path(sys.argv[1]).read_text()
dst = pathlib.Path(sys.argv[2])
POINTS = {  # 「文脈で区別したいポイント」を該当語のメモに添える
 "outstanding": "人・業績には「傑出した」、請求・残高には「未払いの」",
 "complimentary": "サービスには「無料の」、発言には「称賛の」。complementary（補完的な）は別語",
 "minutes": "会議では「議事録」。時間の「分」だけで解釈しない",
 "provision": "契約では「条項」、物資・サービスでは「供給・提供」",
 "compensation": "雇用では「報酬」、損害・不利益では「補償」",
 "subject": "subject to の後ろで「変更される可能性」「承認などの条件」を読み分ける",
 "liable": "liable for damages＝損害賠償責任がある（eligible＝資格がある と区別）",
 "eligible": "eligible for benefits＝給付を受ける資格がある（liable＝責任がある と区別）",
 "waive": "waive a fee＝料金を免除する（be exempt from a fee＝免除されている）",
 "exempt": "be exempt from a fee＝料金を免除されている（waive a fee＝免除する）",
}
rows, cat = [], ""
for line in src.splitlines():
    m = re.match(r"^## (.+)$", line)
    if m: cat = m.group(1).strip(); continue
    m = re.match(r"^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|", line)
    if not m: continue
    no, word, pos, meaning, expr = m.groups()
    ens, jas = [], []
    for part in expr.split("／"):
        en, _, ja = part.partition("：")
        ens.append(en.strip()); jas.append(ja.strip())
    note = f"（{pos}）{meaning}"
    if word in POINTS: note += f"。{POINTS[word]}"
    rows.append({"word": word, "note": note, "example": "／".join(ens), "example_ja": "／".join(jas), "priority": "", "tags": f"TOEIC700|{cat}", "no": no})
assert len(rows) == 100, len(rows)
with dst.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["word", "note", "example", "example_ja", "priority", "tags"], extrasaction="ignore")
    w.writeheader(); w.writerows(rows)
print(len(rows), "rows ->", dst)
