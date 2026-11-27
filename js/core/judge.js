// 判定：問題データに記録した条件だけで判定する（AI採点や主観判定はしない）

// 共通単語探し: state.selected が answers に含まれれば正解
export function judgeCommon(p, state) {
  const sel = state && state.selected;
  if (!sel) return { correct: false, incomplete: true };
  const correct = p.answers.includes(sel);
  return {
    correct,
    wrongOption: correct ? null : sel,
    why: correct ? null : (p.distractorNotes && p.distractorNotes[sel]) || null,
  };
}

// 単語入れ替え・会話修復: 各スロットの accept 集合で判定（許容別解はここに含める）
export function slotsOf(p) {
  return p.type === 'swap' ? p.slots : p.blanks;
}

export function judgeSlots(p, placement) {
  const slots = slotsOf(p);
  if (!Array.isArray(placement) || placement.length !== slots.length) {
    return { correct: false, incomplete: true };
  }
  if (placement.some((x) => x == null)) return { correct: false, incomplete: true };
  // 同じタイルの二重使用は不可
  if (new Set(placement).size !== placement.length) return { correct: false, invalid: true };
  const wrongSlots = [];
  slots.forEach((s, i) => {
    if (!s.accept.includes(placement[i])) wrongSlots.push(i);
  });
  return { correct: wrongSlots.length === 0, wrongCount: wrongSlots.length, wrongSlots };
}

// 意味ルート
export function cellKey(r, c) {
  return r + ',' + c;
}
export function adjacent(a, b) {
  return Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) === 1;
}
export function cardAt(p, r, c) {
  const cell = p.board.cells.find((x) => x.r === r && x.c === c);
  if (!cell) return null;
  return p.cards.find((k) => k.id === cell.cardId) || null;
}

// path: [[r,c], ...] 始点・終点を除くカードのセル列
export function judgeRoute(p, path) {
  const { start, goal } = p.board;
  const conds = p.conditions;
  if (!Array.isArray(path) || path.length === 0) return { correct: false, incomplete: true };
  const seen = new Set();
  let prev = start;
  for (let i = 0; i < path.length; i++) {
    const cur = path[i];
    if (!adjacent(prev, cur)) return { correct: false, reason: 'not_adjacent', step: i };
    const k = cellKey(cur[0], cur[1]);
    if (seen.has(k) || k === cellKey(start[0], start[1]) || k === cellKey(goal[0], goal[1])) {
      return { correct: false, reason: 'revisit', step: i };
    }
    seen.add(k);
    prev = cur;
  }
  if (path.length !== conds.length) {
    return { correct: false, reason: path.length < conds.length ? 'too_short' : 'too_long' };
  }
  for (let i = 0; i < conds.length; i++) {
    const card = cardAt(p, path[i][0], path[i][1]);
    if (!card || card.senseId !== conds[i].senseId) {
      return { correct: false, reason: 'condition_mismatch', step: i };
    }
  }
  if (!adjacent(path[path.length - 1], goal)) return { correct: false, reason: 'not_reach_goal' };
  return { correct: true };
}

// 探索で全解を列挙（解の存在検証・複数解の受理確認用）
export function solveRoute(p, limit = 1000, { ignoreSenses = false } = {}) {
  const { rows, cols, start, goal } = p.board;
  const n = p.conditions.length;
  const sols = [];
  const used = new Set([cellKey(...start), cellKey(...goal)]);
  const path = [];
  function dfs(pos) {
    if (sols.length >= limit) return;
    if (path.length === n) {
      if (adjacent(pos, goal) && (ignoreSenses || judgeRoute(p, path).correct)) sols.push(path.map((x) => x.slice()));
      return;
    }
    const dirs = [[1, 0], [-1, 0], [0, 1], [0, -1]];
    for (const [dr, dc] of dirs) {
      const r = pos[0] + dr, c = pos[1] + dc;
      if (r < 0 || c < 0 || r >= rows || c >= cols) continue;
      const k = cellKey(r, c);
      if (used.has(k)) continue;
      const card = cardAt(p, r, c);
      if (!card || (!ignoreSenses && card.senseId !== p.conditions[path.length].senseId)) continue;
      used.add(k);
      path.push([r, c]);
      dfs([r, c]);
      path.pop();
      used.delete(k);
    }
  }
  dfs(start);
  return sols;
}

// スロット型: 全ての配置を列挙して解の数を数える
export function solveSlots(p, limit = 5000) {
  const slots = slotsOf(p);
  const pool = p.type === 'swap' ? p.tiles.map((t) => t.id) : p.cards.map((c) => c.id);
  const sols = [];
  const cur = [];
  const used = new Set();
  function rec(i) {
    if (sols.length >= limit) return;
    if (i === slots.length) {
      sols.push(cur.slice());
      return;
    }
    for (const id of pool) {
      if (used.has(id) || !slots[i].accept.includes(id)) continue;
      used.add(id);
      cur.push(id);
      rec(i + 1);
      cur.pop();
      used.delete(id);
    }
  }
  rec(0);
  return sols;
}

export function judge(p, state) {
  switch (p.type) {
    case 'common':
      return judgeCommon(p, state);
    case 'swap':
    case 'dialogue':
      return judgeSlots(p, state.placement);
    case 'route':
      return judgeRoute(p, state.path);
    default:
      return { correct: false, invalid: true };
  }
}
