// 出題選択：形式ごとの割当、品質（承認済みのみ）、未習得語優先、同形式連続回避
import { mulberry32, shuffle } from './rng.js';
import { TYPES, TYPE_LABEL } from './packs.js';
import { progKey, isDue } from './progress.js';

const MAX_TRIES = 300;
const WORD_MAX_PER_ROUND = 2;

// 問題のバケット：due（復習期限超過）/ new（未学習の用法を含む）/ known（既習の確認）
export function bucketOf(p, progress, now) {
  const keys = [];
  for (const wid of p.wordIds) for (const sid of p.senseIds || []) keys.push(progKey(wid, sid));
  const recs = keys.map((k) => progress[k]).filter(Boolean);
  if (recs.some((r) => isDue(r, now))) return 'due';
  if (recs.length < keys.length) return 'new';
  return 'known';
}

/**
 * size: 8 または 4
 * 戻り値: { ids, types, notices[], requested, seed }
 */
export function buildRound({ eligible, size, progress = {}, now = Date.now(), seed, words = [] }) {
  const rnd = mulberry32(seed);
  const notices = [];
  const quota = Math.max(1, Math.floor(size / TYPES.length));
  const byType = {};
  for (const t of TYPES) byType[t] = eligible.filter((p) => p.type === t);

  const priorityOf = (p) => {
    let m = 0;
    for (const id of p.wordIds) {
      const w = words.find((x) => x.id === id);
      m = Math.max(m, w ? w.priority || 2 : 2);
    }
    return m;
  };

  // 形式ごとに候補を並べる：バケット抽選（due50/new30/known20）+ 優先度 + 乱数
  const weights = { due: 0.5, new: 0.3, known: 0.2 };
  const ordered = {};
  for (const t of TYPES) {
    const pool = shuffle(byType[t], rnd).map((p) => ({ p, b: bucketOf(p, progress, now), pr: priorityOf(p) }));
    const out = [];
    const rest = pool.slice();
    while (rest.length) {
      const r = rnd();
      const want = r < weights.due ? 'due' : r < weights.due + weights.new ? 'new' : 'known';
      const order = [want, ...['due', 'new', 'known'].filter((x) => x !== want)];
      let pick = -1;
      for (const b of order) {
        let best = -1;
        rest.forEach((x, i) => {
          if (x.b === b && (best < 0 || x.pr > rest[best].pr)) best = i;
        });
        if (best >= 0) { pick = best; break; }
      }
      out.push(rest.splice(pick, 1)[0].p);
    }
    ordered[t] = out;
  }

  // 割当：各形式 quota 問。同じ単語は原則2問まで。
  const wordCount = {};
  const chosen = [];
  const short = [];
  const takeFrom = (t, n) => {
    let got = 0;
    for (const p of ordered[t]) {
      if (got >= n) break;
      if (chosen.includes(p)) continue;
      if (p.wordIds.some((id) => (wordCount[id] || 0) >= WORD_MAX_PER_ROUND)) continue;
      chosen.push(p);
      p.wordIds.forEach((id) => (wordCount[id] = (wordCount[id] || 0) + 1));
      got++;
    }
    return got;
  };
  for (const t of TYPES) {
    const got = takeFrom(t, quota);
    if (got < quota) short.push({ type: t, need: quota, got, stock: byType[t].length });
  }
  // 不足分は他形式の余りで補う（同語制限を守る）
  let deficit = size - chosen.length;
  if (deficit > 0) {
    for (const t of shuffle(TYPES, rnd)) {
      if (deficit <= 0) break;
      deficit -= takeFrom(t, deficit);
    }
  }
  for (const s of short) {
    notices.push(
      s.stock === 0
        ? `「${TYPE_LABEL[s.type]}」の承認済み問題がありません（制作待ち）。`
        : `「${TYPE_LABEL[s.type]}」の出題可能な問題が ${s.got}/${s.need} 問でした（在庫 ${s.stock} 問・同じ単語は1ラウンド2問まで）。`
    );
  }

  // 並べ替え：同形式連続なし（必須）、同単語連続なし（できれば）
  const seq = arrange(chosen, rnd);
  if (seq.dropped.length) {
    notices.push(`同じ形式が続かないように ${seq.dropped.length} 問を外しました。`);
  }
  if (seq.list.length < size) {
    notices.push(`今回は ${size} 問ではなく ${seq.list.length} 問のラウンドです。問題の重複出題は行いません。`);
  }
  return {
    ids: seq.list.map((p) => p.id),
    types: seq.list.map((p) => p.type),
    notices,
    requested: size,
    seed,
    tries: seq.tries,
  };
}

function okSeq(list, strictWord) {
  for (let i = 1; i < list.length; i++) {
    if (list[i].type === list[i - 1].type) return false;
    if (strictWord && list[i].wordIds.some((w) => list[i - 1].wordIds.includes(w))) return false;
  }
  return true;
}

export function arrange(items, rnd) {
  if (items.length <= 1) return { list: items.slice(), dropped: [], tries: 0 };
  let tries = 0;
  for (const strictWord of [true, false]) {
    for (let i = 0; i < MAX_TRIES; i++) {
      tries++;
      const s = shuffle(items, rnd);
      if (okSeq(s, strictWord)) return { list: s, dropped: [], tries };
    }
  }
  // 試行上限：貪欲法で同形式連続を避けた最長列を作り、残りは外す
  const rest = shuffle(items, rnd);
  const list = [];
  while (rest.length) {
    const counts = {};
    rest.forEach((p) => (counts[p.type] = (counts[p.type] || 0) + 1));
    const last = list.length ? list[list.length - 1].type : null;
    let bestIdx = -1;
    rest.forEach((p, i) => {
      if (p.type === last) return;
      if (bestIdx < 0 || counts[p.type] > counts[rest[bestIdx].type]) bestIdx = i;
    });
    if (bestIdx < 0) break;
    list.push(rest.splice(bestIdx, 1)[0]);
  }
  return { list, dropped: rest, tries };
}
