// 会話ショートドラマの受け入れ確認（仕様書「受け入れ確認」の表に対応）
import test from 'node:test';
import assert from 'node:assert/strict';
import { SCRIPT } from '../js/drama/script-rain.js';
import * as E from '../js/drama/engine.js';
import fs from 'node:fs';
import { validatePack, buildIndex, eligiblePuzzles, matchWord, TYPES } from '../js/core/packs.js';
import { parseInput, planImport, applyImport } from '../js/core/importer.js';
import { buildRound } from '../js/core/select.js';
const root = new URL('..', import.meta.url).pathname;
const prep = JSON.parse(fs.readFileSync(root + 'data/pack-drama-rain-prep-v1.json', 'utf8'));

// 指定の順で遊ぶ。opts.repair: 'R1' | 'R2' | null、opts.assist: ターンIDの配列（回答前に訳を見る）
function play(seq, { repair = null, assist = [], history = E.emptyHistory(), seed = 7 } = {}) {
  let run = E.start(E.newRun(SCRIPT, { seed, history }));
  for (const choiceId of seq) {
    const t = E.turnOf(SCRIPT, run);
    if (assist.includes(t.id)) run = E.viewMeaning(run, t.id);
    run = E.answer(run, SCRIPT, choiceId);
    const r = E.recordVocab(history, run, SCRIPT);
    history = r.history; run = r.run;
    run = E.next(run, SCRIPT);
    if (run.screen === 'repair') {
      if (repair) { run = E.answerRepair(run, SCRIPT, repair); }
      else { run = E.answerRepair(run, SCRIPT, 'R2'); }
      run = E.next(run, SCRIPT);
    }
  }
  assert.equal(run.screen, 'ending');
  run = E.next(run, SCRIPT);
  const m = E.markCompleted(history, run);
  return { run: m.run, history: m.history };
}

test('脚本の形：7ターン、各4択、A〜D固定ID、語彙評価は2・3・4', () => {
  assert.equal(SCRIPT.turns.length, 7);
  for (const t of SCRIPT.turns) {
    assert.deepEqual(t.choices.map((c) => c.id), ['A', 'B', 'C', 'D']);
    for (const c of t.choices) {
      assert.ok(c.E >= 0 && c.E <= 2 && c.C >= 0 && c.C <= 2 && c.R >= -1 && c.R <= 2, `${t.id}${c.id}`);
      assert.ok(c.ja && c.reaction.ja && c.note, `${t.id}${c.id} 訳・反応・振り返り`);
      assert.ok(c.reaction.face in SCRIPT.sprite.faces, `${t.id}${c.id} 表情`);
    }
  }
  assert.deepEqual(SCRIPT.turns.filter((t) => t.vocab).map((t) => t.id), ['t2', 't3', 't4']);
});

test('1A→2B→3C→4A→5C→6A→7B：E14/14、C14/14、R14、「次の約束」', () => {
  const { run } = play(['A', 'B', 'C', 'A', 'C', 'A', 'B']);
  const s = E.score(run, SCRIPT);
  assert.deepEqual([s.E, s.C, s.den, s.R, s.unassisted], [14, 14, 14, 14, 7]);
  assert.equal(E.ending(run, SCRIPT), 'promise');
});

test('同じ順で最後のみ7C：R14でも「温かな別れ」（辞退で減点なし）', () => {
  const { run } = play(['A', 'B', 'C', 'A', 'C', 'A', 'C']);
  assert.equal(E.score(run, SCRIPT).R, 14);
  assert.equal(E.ending(run, SCRIPT), 'warm');
});

test('1C→2C→3B→言い直さず→4C→5A→6D→7A：R−5、「静かな別れ」まで到達', () => {
  const { run } = play(['C', 'C', 'B', 'C', 'A', 'D', 'A'], { repair: 'R2' });
  assert.equal(E.score(run, SCRIPT).R, -5);
  assert.equal(E.ending(run, SCRIPT), 'quiet');
  assert.equal(run.screen, 'review');
  assert.equal(run.finished, true);
});

test('3Bから適切に言い直す：R+1、3BのE/Cは保持、修復成功', () => {
  const base = play(['A', 'B', 'B', 'A', 'C', 'A', 'B'], { repair: 'R2' }).run;
  const fixed = play(['A', 'B', 'B', 'A', 'C', 'A', 'B'], { repair: 'R1' }).run;
  const s0 = E.score(base, SCRIPT), s1 = E.score(fixed, SCRIPT);
  assert.equal(s1.R, s0.R + 1);
  assert.equal(s1.E, s0.E);
  assert.equal(s1.C, s0.C);
  assert.equal(s1.repairOk, true);
  assert.equal(s0.repairOk, false);
  // 3B以外では言い直しを出さない
  let r = E.start(E.newRun(SCRIPT, { seed: 1 }));
  for (const id of ['A', 'B', 'C']) { r = E.answer(r, SCRIPT, id); r = E.next(r, SCRIPT); }
  assert.equal(r.screen, 'turn');
  assert.equal(r.turn, 3);
});

test('2D・4D：用法理解あり。2DはE1、4DはR−1', () => {
  const { run, history } = play(['A', 'D', 'C', 'D', 'C', 'A', 'B']);
  const t2 = history.entries.find((e) => e.turnId === 't2');
  const t4 = history.entries.find((e) => e.turnId === 't4');
  assert.equal(t2.result, 'understood');
  assert.equal(t4.result, 'understood');
  assert.equal(E.choiceOf(SCRIPT.turns[1], 'D').E, 1);
  assert.equal(E.choiceOf(SCRIPT.turns[3], 'D').R, -1);
  assert.ok(run);
});

test('ターン2だけ訳を見て回答：補助なし6/7、分母12、ターン2は初見・補助なしの実績に入らない', () => {
  const { run, history } = play(['A', 'B', 'C', 'A', 'C', 'A', 'B'], { assist: ['t2'] });
  const s = E.score(run, SCRIPT);
  assert.equal(s.unassisted, 6);
  assert.equal(s.den, 12);
  assert.equal(s.E, 12);
  assert.equal(s.R, 14, '補助ありでも関係の変化には反映');
  const stats = E.firstSeenStats(history);
  assert.equal(stats['subtle.unnoticed'], undefined);
  assert.equal(stats['honest.frank'].understood, 1);
  assert.equal(history.entries.find((e) => e.turnId === 't2').assisted, true);
});

test('全ターンで訳を見たら「補助なしの回答なし」（unassisted=0）', () => {
  const { run } = play(['A', 'B', 'C', 'A', 'C', 'A', 'B'], { assist: ['t1', 't2', 't3', 't4', 't5', 't6', 't7'] });
  const s = E.score(run, SCRIPT);
  assert.equal(s.unassisted, 0);
  assert.equal(s.den, 0);
});

test('回答後に訳を見ても補助ありにならない／同じターンへの2回目の回答・連打は無視', () => {
  let r = E.start(E.newRun(SCRIPT, { seed: 3 }));
  r = E.answer(r, SCRIPT, 'A');
  r = E.viewMeaning(r, 't1');
  assert.equal(r.answers.t1.assisted, false);
  assert.equal(r.viewedAfter.t1, true);
  const again = E.answer(r, SCRIPT, 'C');
  assert.equal(again, r);
  assert.equal(again.answers.t1.choiceId, 'A');
  // 語彙記録の二重化を防ぐ
  let h = E.emptyHistory();
  r = E.next(r, SCRIPT); r = E.answer(r, SCRIPT, 'B');
  const r1 = E.recordVocab(h, r, SCRIPT);
  const r2 = E.recordVocab(r1.history, r1.run, SCRIPT);
  assert.equal(r2.history.entries.length, 1);
});

test('表示順はプレイごとに混ざり、判定は表示順に依存しない', () => {
  const orders = new Set();
  for (let s = 1; s <= 20; s++) orders.add(E.newRun(SCRIPT, { seed: s }).orders.t1.join(''));
  assert.ok(orders.size > 5);
  const a = play(['A', 'B', 'C', 'A', 'C', 'A', 'B'], { seed: 11 }).run;
  const b = play(['A', 'B', 'C', 'A', 'C', 'A', 'B'], { seed: 99 }).run;
  assert.deepEqual(E.score(a, SCRIPT), E.score(b, SCRIPT));
});

test('再演は初見実績を増やさない。途中でやり直しても確定済みの例文は初見に戻らない', () => {
  const first = play(['A', 'B', 'C', 'A', 'C', 'A', 'B']);
  const st1 = E.firstSeenStats(first.history);
  assert.equal(st1['subtle.unnoticed'].understood, 1);
  const again = play(['A', 'B', 'C', 'A', 'C', 'A', 'B'], { history: first.history, seed: 5 });
  assert.equal(again.run.replay, true);
  assert.deepEqual(E.firstSeenStats(again.history), st1);
  assert.ok(again.history.entries.filter((e) => e.turnId === 't2').every((e, i) => i === 0 || !e.firstSeen));
  // 途中終了：ターン2まで答えてやめ、最初からやり直す
  let h = E.emptyHistory();
  let r = E.start(E.newRun(SCRIPT, { seed: 2, history: h }));
  r = E.answer(r, SCRIPT, 'A'); r = E.next(r, SCRIPT);
  r = E.answer(r, SCRIPT, 'C');
  h = E.recordVocab(h, r, SCRIPT).history;
  const restart = play(['A', 'B', 'C', 'A', 'C', 'A', 'B'], { history: h, seed: 4 });
  const t2 = restart.history.entries.filter((e) => e.turnId === 't2');
  assert.equal(t2[0].firstSeen, true);
  assert.equal(t2[1].firstSeen, false, 'やり直し後の t2 は初見ではない');
  assert.equal(restart.run.replay, false, '完走前なので再演ではない');
});

test('脚本の版が変わっても、英文が同じ例文は初見に戻らない', () => {
  const first = play(['A', 'B', 'C', 'A', 'C', 'A', 'B']);
  const v2 = { ...SCRIPT, version: 2 };
  let r = E.start(E.newRun(v2, { seed: 8, history: first.history }));
  r = E.answer(r, v2, 'A'); r = E.next(r, v2); r = E.answer(r, v2, 'B');
  const rec = E.recordVocab(first.history, r, v2);
  assert.equal(rec.history.entries.at(-1).firstSeen, false);
});

test('ターン7の場面は6の返事で分岐（Aは通用口、それ以外は正面入口）', () => {
  let r = E.start(E.newRun(SCRIPT, { seed: 1 }));
  for (const id of ['A', 'B', 'C', 'A', 'C']) { r = E.answer(r, SCRIPT, id); r = E.next(r, SCRIPT); }
  const rA = E.next(E.answer(r, SCRIPT, 'A'), SCRIPT);
  const rC = E.next(E.answer(r, SCRIPT, 'C'), SCRIPT);
  assert.equal(E.stageFor(rA, SCRIPT, SCRIPT.turns[6]).bg, 'sidedoor');
  assert.equal(E.stageFor(rC, SCRIPT, SCRIPT.turns[6]).bg, 'entrance');
});

test('復習候補：取り違え・判定保留の用法', () => {
  const { history } = play(['C', 'C', 'A', 'C', 'A', 'D', 'A']);
  const c = E.reviewCandidates(history).map((e) => `${e.word}:${e.result}`).sort();
  assert.deepEqual(c, ['honest:pending', 'subtle:misunderstood', 'take it personally:misunderstood']);
});

test('ドラマ予習パック：検証を通り、各形式2問、ドラマ本文と同じ例文を使わない', () => {
  const v = validatePack(prep);
  assert.equal(v.ok, true, v.errors.join('\n'));
  for (const t of TYPES) assert.equal(prep.puzzles.filter((p) => p.type === t).length, 2, t);
  const norm = (s) => s.toLowerCase().replace(/[^a-z ]/g, '').replace(/\s+/g, ' ').trim();
  const drama = new Set(SCRIPT.turns.flatMap((t) => [t.line.en, ...t.choices.flatMap((c) => [c.en, c.reaction.en])]).map(norm));
  for (const c of prep.contexts) assert.ok(!drama.has(norm(c.en)), c.en);
  // ドラマの語彙評価と同じ用法IDを使う
  const ids = new Set(prep.senses.map((s) => s.id));
  for (const t of SCRIPT.turns.filter((x) => x.vocab)) assert.ok(ids.has(t.vocab.senseId), t.vocab.senseId);
});
test('ドラマの単語8語を取り込むと照合でき、予習ラウンドは8問（各形式2問）', () => {
  const plan = planImport(parseInput(fs.readFileSync(root + 'data/drama-rain-words.csv', 'utf8')), []);
  assert.equal(plan.errors.length, 0);
  assert.equal(plan.add.length, 8);
  const words = applyImport(plan, []);
  for (const t of SCRIPT.turns.filter((x) => x.vocab)) assert.ok(matchWord(t.vocab.word, words), t.vocab.word);
  assert.ok(words.every((w) => w.tags.includes('ドラマ') && w.examples.length === 0), '例文はドラマの答えにならないよう空');
  const el = eligiblePuzzles(buildIndex([{ ...prep }]), words, {}).map((p) => ({ ...p, packId: prep.packId }));
  const r = buildRound({ eligible: el, size: 8, seed: 3 });
  assert.equal(r.ids.length, 8);
  for (const t of TYPES) assert.equal(r.types.filter((x) => x === t).length, 2);
});
