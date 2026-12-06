// 出題の偏りシミュレーション：同梱パックで「数日続けて遊ぶ」を再現し、同じ問題がどれだけ繰り返し出るかを数える。
// 使い方: node tools/sim_repeats.mjs [日数=7] [1日のラウンド数=3] [誤答率=0]
// 単語は同梱パックの対象語をすべて登録したものとし、優先度は5語に1語を3（残りは2）と仮定する。
// 出題ロジック（js/core/select.js・progress.js）を変えたら実行し、下の目安を下回らないことを確かめる。
//   目安（7日×3ラウンド・誤答率0）：一度も出ない問題 20問前後、最多の問題 6回前後、上位10問の割合 25%前後
//   （修正前の 743f657 では 60問・10回・45%）
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { buildIndex, eligiblePuzzles } from '../js/core/packs.js';
import { buildRound, recentPuzzleIds } from '../js/core/select.js';
import { applyOutcome } from '../js/core/progress.js';
import { mulberry32 } from '../js/core/rng.js';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DAYS = +(process.argv[2] || 7), PER = +(process.argv[3] || 3), WRONG = +(process.argv[4] || 0);
const idx = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/index.json'), 'utf-8'));
const packs = idx.packs.filter((f) => !f.includes('drama')).map((f) => JSON.parse(fs.readFileSync(path.join(ROOT, 'data', f), 'utf-8')));
const index = buildIndex(packs);
const texts = [...new Set(index.puzzles.flatMap((p) => p.targetWords))];
const words = texts.map((t, i) => ({ id: 'w' + i, text: t, priority: i % 5 === 0 ? 3 : 2 }));
const eligible = eligiblePuzzles(index, words);
const rnd = mulberry32(42);

let progress = {};
const attempts = [];
let lastSession = null;
const seen = {};
const lastDay = {};
let total = 0, within3 = 0;
for (let d = 0; d < DAYS; d++) {
  for (let r = 0; r < PER; r++) {
    const now = new Date(2026, 11, 6 + d, 20, r * 15).getTime();
    const recent = recentPuzzleIds({ attempts, lastSession, now });
    const round = buildRound({ eligible, size: 8, progress, now, seed: d * 100 + r + 1, words, recent });
    lastSession = { ids: round.ids, startedAt: now };
    for (const id of round.ids) {
      const p = eligible.find((x) => x.id === id);
      total++;
      if (lastDay[id] != null && d - lastDay[id] <= 2) within3++;
      lastDay[id] = d;
      seen[id] = (seen[id] || 0) + 1;
      attempts.push({ puzzleId: id, sessionId: `s${d}_${r}`, at: now });
      const entries = [];
      for (const wid of p.wordIds) for (const sid of p.senseIds || []) entries.push({ wordId: wid, senseId: sid, direct: (p.directSenseIds || []).includes(sid) });
      progress = applyOutcome(progress, { entries, outcome: rnd() < WRONG ? 'wrong' : 'clean', contextIds: p.contextIds || [], now, sessionId: `s${d}_${r}`, puzzleId: id, puzzleType: p.type, appliedInSession: new Set() }).progress;
    }
  }
}
const counts = Object.values(seen).sort((a, b) => b - a);
const top10 = counts.slice(0, 10).reduce((a, c) => a + c, 0);
console.log(`${DAYS}日×${PER}ラウンド（誤答率${WRONG}）：出題 ${total} 問、異なる問題 ${counts.length}/${eligible.length}、一度も出ない問題 ${eligible.length - counts.length}`);
console.log(`3日以内の再出題 ${(within3 / total * 100).toFixed(0)}%、最多の問題 ${counts[0]} 回、上位10問の割合 ${(top10 / total * 100).toFixed(0)}%`);
