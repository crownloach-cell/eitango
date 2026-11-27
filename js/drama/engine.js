// 会話ショートドラマの進行・採点・記録（画面に依存しない純関数）
import { mulberry32, shuffle } from '../core/rng.js';

export const SCREENS = ['intro', 'turn', 'reaction', 'repair', 'repairReaction', 'ending', 'review'];

export function exampleKey(text) {
  return String(text).toLowerCase().replace(/[’']/g, "'").replace(/\s+/g, ' ').trim();
}

export function emptyHistory() {
  return { entries: [], seen: {}, completed: {} };
}

// 新しいプレイ。replay：この話を以前に最後まで遊んだことがあるか
export function newRun(script, { seed, now = Date.now(), history = emptyHistory() } = {}) {
  const rnd = mulberry32(seed);
  const orders = {};
  for (const t of script.turns) orders[t.id] = shuffle(t.choices.map((c) => c.id), rnd);
  return {
    runId: 'd' + now.toString(36) + '-' + (seed % 1000),
    scenarioId: script.scenarioId, version: script.version, seed,
    replay: (history.completed[script.scenarioId] || 0) > 0,
    screen: 'intro', turn: 0, orders, answers: {}, assisted: {}, viewedAfter: {},
    repair: null, recorded: {}, finished: false, startedAt: now, updatedAt: now,
  };
}

export const turnOf = (script, run) => script.turns[run.turn];
export const choiceOf = (turn, id) => turn.choices.find((c) => c.id === id);

export function start(run) {
  if (run.screen !== 'intro') return run;
  return { ...run, screen: 'turn' };
}

// 「意味を見る」：回答前ならそのターンを補助ありにする
export function viewMeaning(run, turnId) {
  if (run.answers[turnId]) return { ...run, viewedAfter: { ...run.viewedAfter, [turnId]: true } };
  if (run.assisted[turnId]) return run;
  return { ...run, assisted: { ...run.assisted, [turnId]: true } };
}

// 回答の確定（同じターンに2回目の回答は無視＝二重加点しない）
export function answer(run, script, choiceId, now = Date.now()) {
  const t = turnOf(script, run);
  if (!t || run.screen !== 'turn' || run.answers[t.id]) return run;
  if (!choiceOf(t, choiceId)) return run;
  const pos = run.orders[t.id].indexOf(choiceId);
  return {
    ...run, screen: 'reaction', updatedAt: now,
    answers: { ...run.answers, [t.id]: { choiceId, at: now, assisted: !!run.assisted[t.id], shownPosition: pos } },
  };
}

export function needsRepair(run, script) {
  const t = turnOf(script, run);
  return !!(t && t.repair && !run.repair && run.answers[t.id] && t.repair.after.includes(run.answers[t.id].choiceId));
}

export function answerRepair(run, script, optionId, now = Date.now()) {
  const t = turnOf(script, run);
  if (run.screen !== 'repair' || run.repair || !t.repair) return run;
  const opt = t.repair.options.find((o) => o.id === optionId);
  if (!opt) return run;
  return { ...run, screen: 'repairReaction', repair: { turnId: t.id, optionId, at: now }, updatedAt: now };
}

// 「次へ」
export function next(run, script, now = Date.now()) {
  if (run.screen === 'reaction' && needsRepair(run, script)) return { ...run, screen: 'repair', updatedAt: now };
  if (run.screen === 'reaction' || run.screen === 'repairReaction') {
    if (run.turn + 1 < script.turns.length) return { ...run, turn: run.turn + 1, screen: 'turn', updatedAt: now };
    return { ...run, screen: 'ending', updatedAt: now };
  }
  if (run.screen === 'ending') return { ...run, screen: 'review', finished: true, updatedAt: now };
  return run;
}

export function score(run, script) {
  let E = 0, C = 0, R = 0, unassisted = 0;
  for (const t of script.turns) {
    const a = run.answers[t.id];
    if (!a) continue;
    const ch = choiceOf(t, a.choiceId);
    R += ch.R;
    if (!a.assisted) { E += ch.E; C += ch.C; unassisted++; }
  }
  let repairOk = false;
  if (run.repair) {
    const t = script.turns.find((x) => x.id === run.repair.turnId);
    const opt = t.repair.options.find((o) => o.id === run.repair.optionId);
    R += opt.R;
    repairOk = !!opt.appropriate;
  }
  return { E, C, R, unassisted, total: script.turns.length, den: unassisted * 2, repairOk };
}

export function ending(run, script) {
  const s = score(run, script);
  const last = script.turns[script.turns.length - 1];
  const a = run.answers[last.id];
  const accepted = !!(a && choiceOf(last, a.choiceId).accepts);
  if (s.R >= script.thresholds.promise && accepted) return 'promise';
  return s.R >= script.thresholds.warm ? 'warm' : 'quiet';
}

// 7ターン目の場面・背景は6ターン目の返事で分岐
export function stageFor(run, script, turn) {
  if (!turn.stageByChoice) return { stage: turn.stage, bg: turn.bg };
  const prev = run.answers[turn.stageByChoice.from];
  const b = (prev && turn.stageByChoice[prev.choiceId]) || turn.stageByChoice.default;
  return { stage: b.stage, bg: b.bg };
}

/**
 * 語彙評価の記録（回答確定時に呼ぶ）。
 * - 例文は英文の正規化キーで「確定済み」を管理し、途中でやめても・脚本の版が変わっても初見に戻さない
 * - 初見かつ補助なしの回答だけを「初見・補助なし」の実績にする
 * - 1つのプレイで同じターンを二重に記録しない（run.recorded）
 */
export function recordVocab(history, run, script, now = Date.now()) {
  const t = turnOf(script, run);
  if (!t || !t.vocab || run.recorded[t.id] || !run.answers[t.id]) return { history, run };
  const a = run.answers[t.id];
  const ch = choiceOf(t, a.choiceId);
  const key = exampleKey(t.vocab.exampleEn);
  const firstSeen = !history.seen[key];
  const entry = {
    scenarioId: script.scenarioId, version: script.version, runId: run.runId, turnId: t.id,
    word: t.vocab.word, senseId: t.vocab.senseId, exampleId: t.vocab.exampleId, exampleKey: key,
    choiceId: a.choiceId, result: ch.vocabResult || 'pending', assisted: a.assisted,
    firstSeen, replay: run.replay || !firstSeen, at: now,
  };
  return {
    history: { ...history, entries: [...history.entries, entry], seen: { ...history.seen, [key]: history.seen[key] || { at: now, runId: run.runId } } },
    run: { ...run, recorded: { ...run.recorded, [t.id]: true } },
  };
}

export function markCompleted(history, run) {
  if (run.completedCounted) return { history, run };
  return {
    history: { ...history, completed: { ...history.completed, [run.scenarioId]: (history.completed[run.scenarioId] || 0) + 1 } },
    run: { ...run, completedCounted: true },
  };
}

export const VOCAB_LABEL = { understood: '理解を示した', misunderstood: '取り違え', pending: '判定保留' };

// 復習候補：用法ごとの最新の結果が「取り違え」「判定保留」のもの
export function reviewCandidates(history) {
  const latest = {};
  for (const e of history.entries) latest[e.senseId] = e;
  return Object.values(latest).filter((e) => e.result !== 'understood');
}

// 初見・補助なしの実績（用法別）
export function firstSeenStats(history) {
  const out = {};
  for (const e of history.entries) {
    if (!e.firstSeen || e.assisted) continue;
    out[e.senseId] = out[e.senseId] || { word: e.word, understood: 0, misunderstood: 0, pending: 0 };
    out[e.senseId][e.result]++;
  }
  return out;
}
