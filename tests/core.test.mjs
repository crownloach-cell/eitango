// node --test tests/  （TZ=Asia/Tokyo で実行）
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { validatePack, mergeProblemLibrary, buildIndex, eligiblePuzzles, wordStatuses, matchWord, TYPES, containsWord } from '../js/core/packs.js';
import { judge, judgeRoute, solveRoute, solveSlots } from '../js/core/judge.js';
import { applyOutcome, classify, startOfTomorrow, isDue, progKey, addDays } from '../js/core/progress.js';
import { buildRound, arrange, recentPuzzleIds, RECENT_WINDOW_MS, bucketOf } from '../js/core/select.js';
import { buildMeaningQuiz } from '../js/core/meaning-quiz.js';
import { mulberry32 } from '../js/core/rng.js';
import { parseInput, planImport, applyImport, parseCSV, WORD_LIMIT } from '../js/core/importer.js';
import { makeBackup, validateBackup } from '../js/core/backup.js';

const root = new URL('..', import.meta.url).pathname;
const pack = JSON.parse(fs.readFileSync(root + 'data/pack-list1-2-v1.json', 'utf8'));
const pack2_ = JSON.parse(fs.readFileSync(root + 'data/pack-batch2-v1.json', 'utf8'));
const pack2 = pack2_;
const pack3 = JSON.parse(fs.readFileSync(root + 'data/pack-batch3-v1.json', 'utf8'));
const pack4 = JSON.parse(fs.readFileSync(root + 'data/pack-batch4-v1.json', 'utf8'));
const list1 = fs.readFileSync(root + 'data/user-list-1.txt', 'utf8');
const list2 = fs.readFileSync(root + 'data/user-list-2.txt', 'utf8');

test('意味クイズは登録なしで5語を出し、各4択に対象語の別の意味を含めない', () => {
  const index = buildIndex([pack, pack2, pack3, pack4]);
  for (let seed = 0; seed < 20; seed++) {
    const quiz = buildMeaningQuiz(index, [], {}, seed);
    assert.equal(quiz.length, 5);
    assert.equal(new Set(quiz.map(({ word }) => word.toLowerCase())).size, 5);
    for (const { word, answer, options } of quiz) {
      assert.equal(options.length, 4);
      assert.equal(new Set(options).size, 4);
      const meanings = Object.values(index.senses).filter((s) => s.word.toLowerCase() === word.toLowerCase());
      assert.deepEqual(options.filter((label) => meanings.some((s) => s.gloss.trim() === label)), [answer]);
    }
  }
});

test('意味クイズは出題停止と在庫不足を扱う', () => {
  const senses = Object.fromEntries(['one', 'two', 'three', 'four'].map((word, i) =>
    [word, { word, gloss: String(i) }]));
  const puzzles = Object.keys(senses).map((word) =>
    ({ id: word, status: 'approved', targetWords: [word], senseIds: [word] }));
  const index = { senses, puzzles, caseSensitive: {} };
  assert.equal(buildMeaningQuiz(index, [], {}, 0).length, 4);
  assert.deepEqual(buildMeaningQuiz(index, [], { one: { suspended: true } }, 0), []);
  assert.deepEqual(buildMeaningQuiz(index, [{ text: 'one', key: 'one', suspended: true }], {}, 0), []);
  puzzles[0].status = 'draft';
  assert.deepEqual(buildMeaningQuiz(index, [], {}, 0), []);
});

function importBoth() {
  let words = [];
  for (const [t, name] of [[list1, 'リスト1'], [list2, 'リスト2']]) {
    const parsed = parseInput(t);
    const choices = Object.fromEntries(parsed.links.map((l) => [l.line, l.defaultOn]));
    words = applyImport(planImport(parsed, words, choices), words, { source: { type: 'txt', name }, now: 1 });
  }
  return words;
}

// ---- 問題パック ----
test('パックは検証を通り、全問に解が存在する', () => {
  const v = validatePack(pack);
  assert.equal(v.ok, true, v.errors.join('\n'));
  for (const p of pack.puzzles) assert.ok(v.report.solutionCounts[p.id] >= 1, p.id);
});
test('形式別の承認済み問題は各8問以上、合計32問以上', () => {
  const ap = pack.puzzles.filter((p) => p.status === 'approved');
  for (const t of TYPES) assert.ok(ap.filter((p) => p.type === t).length >= 8, t);
  assert.ok(ap.length >= 32);
});
test('正解配置は judge で正解になり、許容別解も受理される', () => {
  for (const p of pack.puzzles) {
    if (p.type === 'common') for (const a of p.answers) assert.ok(judge(p, { selected: a }).correct, p.id);
    if (p.type === 'swap' || p.type === 'dialogue') for (const sol of solveSlots(p)) assert.ok(judge(p, { placement: sol }).correct, p.id);
    if (p.type === 'route') for (const sol of solveRoute(p)) assert.ok(judge(p, { path: sol }).correct, p.id);
  }
  const content = pack.puzzles.find((p) => p.id === 's-content-1');
  assert.ok(judge(content, { placement: ['content', 'contents', 'satisfied'] }).correct);
  assert.ok(judge(content, { placement: ['satisfied', 'contents', 'content'] }).correct);
  assert.ok(!judge(content, { placement: ['contents', 'content', 'satisfied'] }).correct);
});
test('誤答は誤答になる（共通単語探しの誤答肢・ルートの条件違反）', () => {
  const c = pack.puzzles.find((p) => p.id === 'c-yield-1');
  for (const o of c.options.filter((o) => !c.answers.includes(o))) assert.equal(judge(c, { selected: o }).correct, false);
  const r = pack.puzzles.find((p) => p.id === 'r-yield-1');
  // 1枚目に「屈する」のカード（A）を選ぶ → 条件1違反
  assert.equal(judgeRoute(r, [[0, 1], [1, 1], [1, 2]]).reason, 'condition_mismatch');
  assert.equal(judgeRoute(r, [[1, 0], [2, 0], [2, 1]]).correct, false); // give way（別の語）は条件を満たさない
  assert.equal(judgeRoute(r, [[1, 0], [1, 1]]).reason, 'too_short');
  assert.equal(judgeRoute(r, [[1, 0], [0, 0]]).reason, 'revisit');
  assert.equal(judgeRoute(r, [[1, 1]]).reason, 'not_adjacent');
});
test('ルートの複数解はすべて受理される（合成盤面）', () => {
  const p = { type: 'route', board: { rows: 2, cols: 3, start: [0, 0], goal: [1, 2], cells: [{ r: 0, c: 1, cardId: 'a' }, { r: 0, c: 2, cardId: 'b' }, { r: 1, c: 0, cardId: 'c' }, { r: 1, c: 1, cardId: 'd' }] },
    cards: [{ id: 'a', senseId: 'x' }, { id: 'b', senseId: 'y' }, { id: 'c', senseId: 'x' }, { id: 'd', senseId: 'y' }], conditions: [{ senseId: 'x' }, { senseId: 'y' }] };
  const sols = solveRoute(p);
  assert.equal(sols.length, 3); // a→b, a→d, c→d
  for (const s of sols) assert.ok(judgeRoute(p, s).correct);
});
test('未確認(draft)の問題は出題候補にならない', () => {
  const words = importBoth();
  const idx = buildIndex([pack]);
  const el = eligiblePuzzles(idx, words, {});
  assert.ok(!el.some((p) => p.status !== 'approved'));
  assert.ok(!el.some((p) => p.id === 'c-witness-draft'));
  assert.equal(el.length, 32);
});
test('報告で停止した問題と、出題停止した単語の問題は出題しない', () => {
  const words = importBoth();
  const idx = buildIndex([pack]);
  const el = eligiblePuzzles(idx, words, { 'c-yield-1': { suspended: true } });
  assert.ok(!el.some((p) => p.id === 'c-yield-1'));
  const w2 = words.map((w) => (w.text === 'net' ? { ...w, suspended: true } : w));
  assert.ok(!eligiblePuzzles(idx, w2, {}).some((p) => p.targetWords.includes('net')));
});

test('第2〜4弾パック：検証を通り、各形式8問・20語、全問に解がある', () => {
  for (const pack2 of [pack2_, pack3, pack4]) {
  const v = validatePack(pack2);
  assert.equal(v.ok, true, v.errors.join('\n'));
  for (const t of TYPES) assert.equal(pack2.puzzles.filter((p) => p.type === t && p.status === 'approved').length, 8, t);
  assert.equal(new Set(pack2.puzzles.flatMap((p) => p.targetWords)).size, 20);
  for (const p of pack2.puzzles) {
    if (p.type === 'route') for (const sol of solveRoute(p)) assert.ok(judge(p, { path: sol }).correct, p.id);
    if (p.type === 'swap' || p.type === 'dialogue') for (const sol of solveSlots(p)) assert.ok(judge(p, { placement: sol }).correct, p.id);
  }
  }
});
test('各パックの対象語は重複せず、すべて登録語', () => {
  const words = importBoth();
  const l3 = applyImport(planImport(parseInput(fs.readFileSync(root + 'data/user-list-3-toeic700.csv', 'utf8')), words), words);
  const seen = new Set();
  for (const pk of [pack, pack2, pack3, pack4]) for (const w of new Set(pk.puzzles.filter((p) => p.status === 'approved').flatMap((p) => p.targetWords))) {
    assert.ok(!seen.has(w), w + ' が複数のパックで対象'); seen.add(w);
    assert.ok(matchWord(w, l3), w + ' が未登録');
  }
  assert.equal(seen.size, 80);
});
test('句動詞の活用形も対象語として認識', () => {
  assert.ok(containsWord('They brought up three children.', 'bring up'));
  assert.ok(containsWord("Don't bring it up today.", 'bring up'));
  assert.ok(!containsWord('Please pick up the map.', 'bring up'));
});
test('意味ルート：全カードが対象語、盤面の形だけでは3通り以上（両パック）', () => {
  for (const pk of [pack, pack2, pack3, pack4]) for (const p of pk.puzzles.filter((x) => x.type === 'route')) {
    for (const k of p.cards) assert.equal(k.word, p.targetWords[0], `${p.id} ${k.id}`);
    assert.ok(solveRoute(p, 1000, { ignoreSenses: true }).length >= 3, p.id);
    assert.equal(solveRoute(p).length, 1, p.id);
  }
});
test('別の語のカードを含むルート問題は検証で拒否', () => {
  const bad = JSON.parse(JSON.stringify(pack));
  const r = bad.puzzles.find((p) => p.id === 'r-stall-1');
  r.cards.find((k) => k.id === 'F').word = 'halt';
  r.cards.find((k) => k.id === 'F').text = 'The talks came to a halt.';
  const v = validatePack(bad);
  assert.equal(v.ok, false);
  assert.ok(v.errors.some((e) => e.includes('別の語のカード')));
});
test('盤面の形だけで絞れるルート問題は検証で拒否', () => {
  const bad = JSON.parse(JSON.stringify(pack));
  const r = bad.puzzles.find((p) => p.id === 'r-lean-1');
  // 中央を空けて、たどれるルートを減らす
  r.board.cells = r.board.cells.filter((c) => !(c.r === 1 && c.c === 1));
  assert.ok(validatePack(bad).errors.some((e) => e.includes('盤面の形だけ')));
});

// ---- 取込 ----
test('リスト1：88語を全件、原表記とメモを保持して登録', () => {
  const parsed = parseInput(list1);
  const plan = planImport(parsed, []);
  assert.equal(plan.add.length, 88);
  assert.equal(plan.errors.length, 0);
  const w = Object.fromEntries(plan.add.map((a) => [a.text, a]));
  assert.equal(w['complimentary'].note, '[形] 無料の');
  assert.equal(w['warranty'].note, '(名) 品質保証書');
  assert.equal(w['I got the hang(knack) of it.'].note, 'コツがわかった。');
  assert.equal(w['Might as well～'].note, '（どうせなら・せっかくだから）～したほうがいい');
  assert.equal(w['There won\'t be another like him'].note, '彼のような人物はもういないだろう');
  assert.ok(w["It's not as though"], '修正版リスト');
  assert.equal(w['consist'].note, 'consist of で〜から成る（「一貫した」は consistent）');
  // 元のリストでは綴りを黙って直さず、候補として表示する
  const orig = planImport(parseInput(fs.readFileSync(root + 'data/user-list-1.original.txt', 'utf8')), []);
  assert.equal(orig.add.length, 88);
  assert.ok(orig.spellingCandidates.some((s) => s.text === "IIt's not as though"));
  assert.ok(orig.add.some((a) => a.text === "IIt's not as though"));
});
test('リスト2：番号・👉例文・後置メモを対応付け、重複は統合し例文を結合', () => {
  const parsed = parseInput(list2);
  assert.equal(parsed.format, 'free');
  const choices = Object.fromEntries(parsed.links.map((l) => [l.line, l.defaultOn]));
  const plan = planImport(parsed, [], choices);
  const w = Object.fromEntries(plan.add.map((a) => [a.text, a]));
  assert.equal(plan.add.length, 108);
  assert.equal(w['bizarre'].examples[0].startsWith('The design of the product'), true);
  assert.equal(w['bizarre'].note, 'strange');
  assert.equal(w['barely'].note, 'かろうじて・ほとんど〜ない（rarely は「めったに〜ない」）');
  assert.equal(w['once every two months'].note, '２ヶ月に１度', '見出しのつづり修正で対応付けが exact に');
  assert.equal(w['witness'].examples.length, 2);
  assert.ok(w['witness'].tags.includes('再登場：意味別'));
  assert.equal(w['net'].examples.length, 2);
  assert.ok(w['quaint'].note.includes('quaint(kwei)'), '原表記をメモに残す');
  assert.ok(w['further'].exampleJa.includes('理事会'));
  assert.equal(w['obey'].examples[0], 'All staff are expected to obey the instructions of their supervisors.');
  assert.ok(w['the board of directors']);
  assert.ok(w['The Emancipation Proclamation']);
  assert.ok(w['be humble'] && w['given that ...'] && w['urge ~ to do']);
});
test('メモ行の対応付けを外すと別語として登録する', () => {
  const parsed = parseInput(list2);
  const link = parsed.links.find((l) => l.head === 'magnificent in');
  const plan = planImport(parsed, [], { [link.line]: false });
  assert.ok(plan.add.some((a) => a.text === 'magnificent in'));
});
test('リスト1→2の順に取り込むと195語、complimentary は更新（メモ追記・例文追加）', () => {
  const words = importBoth();
  assert.equal(words.length, 195);
  const c = words.find((w) => w.text === 'complimentary');
  assert.ok(c.note.includes('[形] 無料の') && c.note.includes('free'));
  assert.equal(c.examples.length, 1);
});
test('活用形・大文字小文字は候補表示のみで統合しない', () => {
  let words = applyImport(planImport(parseInput(list1), []), []);
  const plan = planImport(parseInput('sophisticated\nUS\nus\nrunning\nrun'), words);
  assert.ok(plan.inflectionCandidates.some((c) => c.text === 'sophisticated' && c.bases.includes('sophisticate')));
  assert.ok(plan.caseCandidates.some((c) => [c.text, ...c.others].sort().join() === 'US,us'));
  assert.ok(plan.inflectionCandidates.some((c) => c.text === 'running'));
  assert.equal(plan.add.length, 5);
});
test('CSV：BOM、CRLF、引用符、カンマを含むメモ、空行、priority', () => {
  const csv = '﻿word,note,example,priority,tags\r\nsharp,"刃以外の意味も, 覚えたい",,3,多義語\r\n\r\nrun,"経営する ""run a shop""",She runs a small shop.,9,\r\nlook up,句動詞,,,\r\n,空欄,,,\r\n<script>,x,,,\r\n';
  const parsed = parseInput(csv);
  assert.equal(parsed.format, 'csv');
  const plan = planImport(parsed, []);
  const w = Object.fromEntries(plan.add.map((a) => [a.text, a]));
  assert.equal(w['sharp'].note, '刃以外の意味も, 覚えたい');
  assert.equal(w['sharp'].priority, 3);
  assert.equal(w['run'].note, '経営する "run a shop"');
  assert.equal(w['run'].priority, 2);
  assert.ok(plan.warnings.some((x) => x.word === 'run'));
  assert.ok(w['look up'], '句動詞の内部スペースを保持');
  assert.equal(plan.errors.length, 2);
  assert.equal(parseCSV('a,"b\nc"\n').rows[0].cells[1], 'b\nc');
});
test('登録上限1000語を超える取込は保存前に止める', () => {
  const big = Array.from({ length: WORD_LIMIT + 1 }, (_, i) => 'word' + String.fromCharCode(97 + (i % 26)) + 'x'.repeat(Math.floor(i / 26))).join('\n');
  const plan = planImport(parseInput(big), []);
  assert.equal(plan.overLimit, true);
  assert.throws(() => applyImport(plan, []));
});
test('再取込で学習履歴（wordId）が変わらず、メモは追記', () => {
  const words = importBoth();
  const id = words.find((w) => w.text === 'yield').id;
  const progress = { [progKey(id, 'yield.produce')]: { stage: 3 } };
  const again = applyImport(planImport(parseInput('yield：利回り'), words), words);
  const y = again.find((w) => w.text === 'yield');
  assert.equal(y.id, id);
  assert.ok(y.note.includes('産出する') && y.note.includes('利回り'));
  assert.equal(progress[progKey(y.id, 'yield.produce')].stage, 3);
  assert.equal(again.length, words.length);
});

test("メモ修正CSV：元リスト取込済みの語を上書きし、IIt's は改名して学習記録IDを維持", () => {
  let words = [];
  for (const f of ['user-list-1.original.txt', 'user-list-2.original.txt']) {
    const p = parseInput(fs.readFileSync(root + 'data/' + f, 'utf8'));
    words = applyImport(planImport(p, words, Object.fromEntries(p.links.map((l) => [l.line, l.defaultOn]))), words);
  }
  const oldId = words.find((w) => w.text === "IIt's not as though").id;
  const plan = planImport(parseInput(fs.readFileSync(root + 'data/memo-fixes-2026-11-19.csv', 'utf8')), words);
  assert.equal(plan.errors.length, 0);
  assert.equal(plan.add.length, 0);
  assert.equal(plan.rename.length, 1);
  assert.equal(plan.update.length, 53); // once every two months は意味が正しいため据え置き（原表記の見出しを残す）
  const fixed = applyImport(plan, words);
  assert.equal(fixed.length, 195);
  const its = fixed.find((w) => w.text === "It's not as though");
  assert.equal(its.id, oldId);
  assert.deepEqual(its.previousTexts, ["IIt's not as though"]);
  assert.ok(!fixed.some((w) => w.text === "IIt's not as though"));
  assert.equal(fixed.find((w) => w.text === 'afford').note, '（〜する）余裕がある（can\'t afford 〜）');
  // 修正版リストを直接取り込んだ結果とメモが一致
  const direct = importBoth();
  for (const w of direct) if (w.text !== 'once every two months') assert.equal(fixed.find((x) => x.text === w.text)?.note, w.note, w.text);
});

test('リスト3（TOEIC700 語彙100 CSV）：91語追加・既存9語は更新、例文・訳・分野タグを保持', () => {
  const words = importBoth();
  const plan = planImport(parseInput(fs.readFileSync(root + 'data/user-list-3-toeic700.csv', 'utf8')), words);
  assert.equal(plan.errors.length, 0);
  assert.equal(plan.add.length, 91);
  assert.deepEqual(plan.update.map((u) => u.text).sort(), ['assume', 'compensation', 'complimentary', 'comply', 'delegate', 'endorse', 'inventory', 'outstanding', 'yield']);
  const all = applyImport(plan, words);
  assert.equal(all.length, 286);
  const a = all.find((w) => w.text === 'address');
  assert.deepEqual(a.examples, ['address a concern', 'address the audience']);
  assert.equal(a.exampleJa, '懸念に対処する／聴衆に話しかける');
  assert.deepEqual(a.tags, ['TOEIC700', '意味を広げる語']);
  assert.ok(all.find((w) => w.text === 'minutes').note.includes('議事録'));
  const y = all.find((w) => w.text === 'yield');
  assert.ok(y.note.startsWith('産出する') && y.note.includes('（動・名）生み出す'), '既存メモに追記');
  assert.equal(y.id, words.find((w) => w.text === 'yield').id, '学習記録IDは同じ');
});

test('元リスト→リスト3→メモ修正の順でも、リスト3の追記を残して旧メモだけ直す', () => {
  let words = [];
  for (const f of ['user-list-1.original.txt', 'user-list-2.original.txt', 'user-list-3-toeic700.csv']) {
    const p = parseInput(fs.readFileSync(root + 'data/' + f, 'utf8'));
    words = applyImport(planImport(p, words, Object.fromEntries(p.links.map((l) => [l.line, l.defaultOn]))), words);
  }
  const plan = planImport(parseInput(fs.readFileSync(root + 'data/memo-fixes-2026-11-19.csv', 'utf8')), words);
  words = applyImport(plan, words);
  const assume = words.find((w) => w.text === 'assume').note;
  assert.ok(!assume.includes('〜と信じる'));
  assert.ok(assume.startsWith('（確かめずに）〜と思い込む') && assume.includes('（動）仮定する、引き受ける'), assume);
  assert.equal(words.length, 286);
  // 2回目の適用では変更なし
  assert.equal(planImport(parseInput(fs.readFileSync(root + 'data/memo-fixes-2026-11-19.csv', 'utf8')), words).update.length, 0);
});

// ---- 単語の状態 ----
test('単語状態：出題可能20語・確認中0・制作待ち175（witness は承認済みあり）', () => {
  const words = importBoth();
  const st = wordStatuses(buildIndex([pack]), words, {});
  const c = { ready: 0, pending: 0, reviewing: 0 };
  for (const w of words) c[st[w.id].status]++;
  assert.equal(c.ready, 20);
  assert.equal(c.pending, 175);
  // 第2弾を加えると、リスト1・2のうち8語（commit, regard, spell, plain, corner, relieve, appropriate, brief）が出題可能に
  const st2 = wordStatuses(buildIndex([pack, pack2]), words, {});
  assert.equal(words.filter((w) => st2[w.id].status === 'ready').length, 28);
  // 問題パックがなければ全語「問題作成待ち」
  const st0 = wordStatuses(buildIndex([]), words, {});
  assert.ok(words.every((w) => st0[w.id].status === 'pending'));
});
test('Constitution（大文字）はパックの小文字語とも照合できるが、caseSensitive 語は厳密一致', () => {
  const words = [{ id: 'a', text: 'Net', key: 'net' }];
  assert.equal(matchWord('net', words)?.id, 'a');
  assert.equal(matchWord('net', words, true), null);
});

// ---- 出題 ----
function eligibleReal() {
  return eligiblePuzzles(buildIndex([pack]), importBoth(), {});
}
test('8問：4形式×2、同形式連続なし、ID重複なし（200シード）', () => {
  const el = eligibleReal();
  for (let seed = 1; seed <= 200; seed++) {
    const r = buildRound({ eligible: el, size: 8, seed, words: importBoth() });
    assert.equal(r.ids.length, 8);
    assert.equal(new Set(r.ids).size, 8);
    for (const t of TYPES) assert.equal(r.types.filter((x) => x === t).length, 2);
    for (let i = 1; i < 8; i++) assert.notEqual(r.types[i], r.types[i - 1]);
  }
});
test('4問：各形式1問', () => {
  const r = buildRound({ eligible: eligibleReal(), size: 4, seed: 7 });
  assert.deepEqual([...r.types].sort(), [...TYPES].sort());
});
test('同じシードなら同じ出題順', () => {
  const el = eligibleReal();
  assert.deepEqual(buildRound({ eligible: el, size: 8, seed: 42 }).ids, buildRound({ eligible: el, size: 8, seed: 42 }).ids);
});
test('同じ単語は1ラウンド2問まで', () => {
  const el = eligibleReal();
  for (let seed = 1; seed <= 100; seed++) {
    const r = buildRound({ eligible: el, size: 8, seed });
    const cnt = {};
    for (const id of r.ids) for (const w of el.find((p) => p.id === id).wordIds) cnt[w] = (cnt[w] || 0) + 1;
    assert.ok(Object.values(cnt).every((n) => n <= 2), JSON.stringify(cnt));
  }
});
test('在庫不足：形式が欠けても無限ループせず短縮・理由を返す', () => {
  const el = eligibleReal();
  const onlyTwo = el.filter((p) => p.type === 'common' || p.type === 'route');
  const r = buildRound({ eligible: onlyTwo, size: 8, seed: 3 });
  assert.ok(r.ids.length <= 8 && r.ids.length >= 4);
  for (let i = 1; i < r.types.length; i++) assert.notEqual(r.types[i], r.types[i - 1]);
  assert.ok(r.notices.some((n) => n.includes('会話修復')));
  const one = buildRound({ eligible: el.filter((p) => p.type === 'swap').slice(0, 3), size: 8, seed: 3 });
  assert.equal(one.ids.length, 1, '同形式しかない場合は1問だけ');
  assert.ok(one.notices.length > 0);
  const none = buildRound({ eligible: [], size: 8, seed: 1 });
  assert.equal(none.ids.length, 0);
});
test('復習枠：期限切れでも、最後に段階を上げたときと同じ例文だけの問題は復習枠に入れない', () => {
  const now = new Date(2026, 11, 6, 21, 0, 0).getTime();
  const rec = { due: now - 1, lastAdvanceContexts: ['c1'] };
  const progress = { [progKey('w1', 's1')]: rec };
  const same = { wordIds: ['w1'], senseIds: ['s1'], contextIds: ['c1'] };
  const other = { wordIds: ['w1'], senseIds: ['s1'], contextIds: ['c2'] };
  assert.equal(bucketOf(same, progress, now), 'known');
  assert.equal(bucketOf(other, progress, now), 'due');
  // 誤答などで一度も段階を上げていない用法は、同じ問題でも復習枠
  assert.equal(bucketOf(same, { [progKey('w1', 's1')]: { due: now - 1, lastAdvanceContexts: [] } }, now), 'due');
});
test('最近出た問題：直近2ラウンドと24時間以内の問題、直前ラウンドの未回答も含む', () => {
  const now = new Date(2026, 11, 6, 21, 0, 0).getTime();
  const old = now - 3 * RECENT_WINDOW_MS;
  const attempts = [
    { puzzleId: 'p-old', sessionId: 's1', at: old },
    { puzzleId: 'p-2', sessionId: 's2', at: old + 1000 },
    { puzzleId: 'p-3', sessionId: 's3', at: old + 2000 },
    { puzzleId: 'p-today', sessionId: 's4', at: now - 3600e3 },
  ];
  const r = recentPuzzleIds({ attempts, lastSession: { ids: ['p-unanswered', 'p-today'], startedAt: now - 3600e3 }, now });
  assert.ok(r.has('p-today'), '24時間以内');
  assert.ok(r.has('p-3'), '直近2ラウンド（s4 と s3）');
  assert.ok(!r.has('p-2') && !r.has('p-old'), '3ラウンド以上前かつ24時間より前は対象外');
  assert.ok(r.has('p-unanswered'), '直前ラウンドで未回答の問題');
  assert.equal(recentPuzzleIds({ now }).size, 0);
});
test('最近出た問題は在庫が足りれば出さず、足りなければ古いものから使って理由を表示', () => {
  const el = eligibleReal();
  const first = buildRound({ eligible: el, size: 8, seed: 11 });
  for (let seed = 1; seed <= 50; seed++) {
    const r = buildRound({ eligible: el, size: 8, seed, recent: first.ids });
    assert.equal(r.ids.length, 8);
    assert.ok(r.ids.every((id) => !first.ids.includes(id)), `seed ${seed}`);
    assert.ok(!r.notices.some((n) => n.includes('最近出た')));
  }
  // 形式ごとの在庫をすべて「最近出た」にすると、古いものから使う
  const recent = new Map(el.map((p, i) => [p.id, i]));
  const r = buildRound({ eligible: el, size: 8, seed: 5, recent });
  assert.equal(r.ids.length, 8);
  assert.ok(r.notices.some((n) => n.includes('最近出た問題を 8 問')));
  // 同じ単語は2問までの制限で飛ばすことはあるが、全体として古いものから選ばれる
  for (const t of TYPES) {
    const ranks = el.filter((p) => p.type === t).map((p) => recent.get(p.id)).sort((a, b) => a - b);
    const picked = r.ids.filter((id) => el.find((p) => p.id === id).type === t).map((id) => recent.get(id));
    const median = ranks[Math.floor(ranks.length / 2)];
    assert.ok(picked.every((v) => v < median), `${t}: ${picked} / median ${median}`);
  }
});
test('最近出た問題を避けて続けて遊ぶと、在庫の問題を一巡する', () => {
  const el = eligibleReal();
  const attempts = [];
  const seen = new Set();
  let now = new Date(2026, 11, 6, 9, 0, 0).getTime();
  for (let r = 0; r < 4; r++) {
    const round = buildRound({ eligible: el, size: 8, seed: 100 + r, now, recent: recentPuzzleIds({ attempts, now }) });
    for (const id of round.ids) { assert.ok(!seen.has(id) || seen.size >= el.length - 8, `${id} が一巡前に再出題`); seen.add(id); attempts.push({ puzzleId: id, sessionId: 's' + r, at: now }); }
    now += 600e3;
  }
});
test('arrange の貪欲法は同形式連続を作らない', () => {
  const items = [...Array(5)].map((_, i) => ({ id: 'a' + i, type: 'common', wordIds: [] })).concat([{ id: 'b', type: 'swap', wordIds: [] }]);
  const r = arrange(items, mulberry32(1));
  for (let i = 1; i < r.list.length; i++) assert.notEqual(r.list[i].type, r.list[i - 1].type);
  assert.equal(r.list.length, 3);
});

// ---- 習得記録 ----
const W = 'w_yield';
const T0 = new Date(2026, 10, 19, 10, 0, 0).getTime();
const entry = (direct = true, senseId = 'yield.produce') => [{ wordId: W, senseId, direct }];
test('結果の分類：ヒントあり・誤答・スキップ・ヒントなし', () => {
  assert.equal(classify({ skipped: false, wrongJudges: 0, hintsUsed: 0, solved: true }), 'clean');
  assert.equal(classify({ skipped: false, wrongJudges: 0, hintsUsed: 1, solved: true }), 'hint');
  assert.equal(classify({ skipped: false, wrongJudges: 1, hintsUsed: 0, solved: true }), 'wrong');
  assert.equal(classify({ skipped: true, wrongJudges: 0, hintsUsed: 0, solved: false }), 'skip');
});
test('ヒントなし正解で1段階、同一ラウンド・同日・同じ例文では進まない', () => {
  let p = {};
  const ap = new Set();
  p = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['c1'], now: T0, appliedInSession: ap, puzzleType: 'dialogue' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 1);
  // 同一ラウンドの再挑戦
  p = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['c2'], now: T0 + 1000, appliedInSession: ap, puzzleType: 'dialogue' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 1);
  // 別ラウンド・同日
  p = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['c2'], now: T0 + 3600e3, appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 1);
  // 翌日・同じ例文
  p = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['c1'], now: addDays(T0, 1), appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 1);
  // 翌日・別の例文
  p = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['c2'], now: addDays(T0, 1), appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 2);
  assert.equal(p[progKey(W, 'yield.produce')].due, addDays(addDays(T0, 1), 3));
});
test('別日に同じ例文で正解：段階は進まないが期限は今の段階の間隔ぶん延びる（期限切れのまま残らない）', () => {
  const k = progKey(W, 'yield.produce');
  let p = applyOutcome({}, { entries: entry(), outcome: 'clean', contextIds: ['c1'], now: T0, appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p[k].stage, 1);
  // 3日後（期限切れ）に同じ例文で正解
  const t3 = addDays(T0, 3);
  assert.ok(isDue(p[k], t3));
  p = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['c1'], now: t3, appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p[k].stage, 1);
  assert.equal(p[k].due, addDays(t3, 1));
  assert.ok(!isDue(p[k], t3 + 3600e3), '同日中は期限切れでなくなる');
  assert.equal(p[k].history.at(-1).effect, 'same_context');
  // 段階3で同じ例文：段階3の間隔（7日）ぶん延びる
  p[k] = { ...p[k], stage: 3, due: t3 - 1, lastAdvanceDay: null, lastAdvanceContexts: ['c1'] };
  p = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['c1'], now: t3, appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p[k].stage, 3);
  assert.equal(p[k].due, addDays(t3, 7));
  // 先の期限が既にあれば縮めない
  p[k] = { ...p[k], stage: 1, due: addDays(t3, 20) };
  p = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['c1'], now: addDays(t3, 1), appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p[k].due, addDays(t3, 20));
});
test('誤答は1段階戻して翌日、ヒント・スキップは据え置きで翌日', () => {
  let p = { [progKey(W, 'yield.produce')]: { wordId: W, senseId: 'yield.produce', stage: 3, due: 0, lastAdvanceDay: null, lastAdvanceContexts: [], direct: { clean: 0, hint: 0, wrong: 0, skip: 0, noAdvance: 0 }, aux: { success: 0, fail: 0, skip: 0 }, byType: {}, history: [] } };
  p = applyOutcome(p, { entries: entry(), outcome: 'wrong', now: T0, appliedInSession: new Set(), puzzleType: 'swap' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 2);
  assert.equal(p[progKey(W, 'yield.produce')].due, startOfTomorrow(T0));
  p = applyOutcome(p, { entries: entry(), outcome: 'hint', now: T0, appliedInSession: new Set(), puzzleType: 'swap' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 2);
  p = applyOutcome(p, { entries: entry(), outcome: 'skip', now: T0, appliedInSession: new Set(), puzzleType: 'swap' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 2);
  assert.equal(p[progKey(W, 'yield.produce')].direct.skip, 1);
  assert.equal(p[progKey(W, 'yield.produce')].direct.hint, 1);
});
test('補助記録（複数用法の問題）は段階を動かさない', () => {
  const p = applyOutcome({}, { entries: [{ wordId: W, senseId: 'yield.produce', direct: false }, { wordId: W, senseId: 'yield.give_in', direct: false }], outcome: 'clean', now: T0, appliedInSession: new Set(), puzzleType: 'route' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 0);
  assert.equal(p[progKey(W, 'yield.produce')].aux.success, 1);
});
test('一用法の正解で他の用法は習得扱いにならない', () => {
  const p = applyOutcome({}, { entries: entry(true, 'yield.produce'), outcome: 'clean', now: T0, appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].stage, 1);
  assert.equal(p[progKey(W, 'yield.give_way')], undefined);
});
test('最高段階でも復習対象に残る', () => {
  let p = {};
  for (let d = 0; d < 7; d++) p = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['c' + d], now: addDays(T0, d * 40), appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  const r = p[progKey(W, 'yield.produce')];
  assert.equal(r.stage, 5);
  assert.ok(r.due > 0);
});
test('復習期限の境界：期限ちょうどは対象、1ms前は対象外。日付境界は翌日0時', () => {
  const rec = { due: T0 };
  assert.equal(isDue(rec, T0), true);
  assert.equal(isDue(rec, T0 - 1), false);
  const late = new Date(2026, 10, 19, 23, 59, 59, 999).getTime();
  assert.equal(startOfTomorrow(late), new Date(2026, 10, 20, 0, 0, 0, 0).getTime());
  // 23:59 に1段階 → 翌日 23:59 が期限
  const p = applyOutcome({}, { entries: entry(), outcome: 'clean', now: late, appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p[progKey(W, 'yield.produce')].due, addDays(late, 1));
  // 0:00 を跨いだ直後は別日として進級可能
  const p2 = applyOutcome(p, { entries: entry(), outcome: 'clean', contextIds: ['z'], now: late + 1, appliedInSession: new Set(), puzzleType: 'dialogue' }).progress;
  assert.equal(p2[progKey(W, 'yield.produce')].stage, 2);
});

// ---- バックアップ ----
test('バックアップの書出しと検証で件数が一致', () => {
  const data = { words: importBoth(), packs: [pack], progress: { a: { stage: 1 } }, attempts: [{ x: 1 }], session: null, settings: {}, reports: {}, archive: {}, scoreLog: [] };
  const b = JSON.parse(JSON.stringify(makeBackup(data)));
  const v = validateBackup(b);
  assert.equal(v.ok, true);
  assert.equal(v.counts.words, 195);
  assert.deepEqual(b.data.words, data.words);
});
test('不正なバックアップは拒否', () => {
  assert.equal(validateBackup(null).ok, false);
  assert.equal(validateBackup({ app: 'other', schemaVersion: 1, data: {} }).ok, false);
  assert.equal(validateBackup({ app: 'eitango-shuffle', schemaVersion: 99, data: { words: [], packs: [] } }).ok, false);
  const b = makeBackup({ words: [{ id: 'a', text: 'a' }], packs: [] });
  b.data.words.push({ id: 'b', text: 'b' });
  assert.equal(validateBackup(b).ok, false, '件数不一致');
  assert.equal(validateBackup({ app: 'eitango-shuffle', schemaVersion: 1, data: { words: [{}], packs: [] } }).ok, false);
});
test('壊れた問題パックは拒否（解なしルート・空欄なし）', () => {
  const bad = JSON.parse(JSON.stringify(pack));
  const r = bad.puzzles.find((p) => p.type === 'route');
  r.conditions = [...r.conditions].reverse();
  r.conditions[0] = { ...r.conditions[0], senseId: 'net.mesh' };
  const v = validatePack(bad);
  assert.equal(v.ok, false);
  assert.ok(v.errors.some((e) => e.includes('解が存在しません')));
});

import { makeBackup as mb2, validateBackup as vb2, diagnoseText as dt2 } from '../js/core/backup.js';
test('backup: 同梱パックを省き、単語と記録を先に置く／途中切れを検出', () => {
  const S = { words: [{ id: 'w1', text: 'stall' }], packs: [{ packId: 'a', origin: 'bundled', packVersion: 3, puzzles: [{ id: 'x' }] }, { packId: 'b', origin: 'imported', packVersion: 1, puzzles: [] }], progress: { k: {} }, attempts: [], session: { ids: ['p1'], versions: { p1: 2 } }, archive: { 'p1@2': {}, 'p9@1': {} } };
  const b = mb2(S); const t = JSON.stringify(b);
  assert.deepEqual(b.data.packs.map((p) => p.packId), ['b']);
  assert.deepEqual(b.bundledPacks.map((p) => p.packId), ['a']);
  assert.deepEqual(Object.keys(b.data.archive), ['p1@2']);
  assert.ok(t.indexOf('"words"') < t.indexOf('"packs"'));
  assert.equal(vb2(JSON.parse(t)).ok, true);
  const noPacks = JSON.parse(t); delete noPacks.data.packs; delete noPacks.counts;
  assert.equal(vb2(noPacks).ok, true);
  const d = dt2(t.slice(0, 40)); assert.equal(d.ok, false); assert.equal(d.cut, true);
});


test('legacy personal packs consolidate by problem ID and keep prior versions and paused state', () => {
  const word = { id: 'w', text: 'yield', key: 'yield' };
  const prompt = (id, version, status = 'approved') => ({ id, version, status, targetWords: ['yield'] });
  const starter = { packId: 'bundled-drama', origin: 'bundled', senses: [], contexts: [], puzzles: [prompt('drama', 1)] };
  const old = { packId: 'old', origin: 'imported', disabled: true, senses: [], contexts: [],
    puzzles: [prompt('repeat', 1), prompt('stopped', 1)] };
  const draft = { packId: 'ai', origin: 'gemini', senses: [], contexts: [], puzzles: [prompt('draft', 1, 'draft')] };
  const extra = { packId: 'later', senses: [], contexts: [], puzzles: [prompt('repeat', 2), prompt('new', 1)] };
  const merged = mergeProblemLibrary([starter, old, draft], [extra]);
  const [bundled, personal] = merged.packs;
  assert.equal(bundled, starter);
  assert.equal(personal.origin, 'library');
  assert.deepEqual(personal.puzzles.map((p) => [p.id, p.version]), [['repeat', 2], ['stopped', 1], ['draft', 1], ['new', 1]]);
  assert.equal(merged.archive['repeat@1'].version, 1);
  assert.deepEqual(eligiblePuzzles(buildIndex(merged.packs), [word]).map((p) => [p.id, p.packId]),
    [['drama', 'bundled-drama'], ['new', personal.packId]]);
  assert.equal(wordStatuses(buildIndex(merged.packs), [word]).w.draft, 1);
  assert.equal(mergeProblemLibrary(merged.packs).packs, merged.packs);

  const round = { ids: ['repeat'], versions: { repeat: 1 } };
  const backup = makeBackup({ ...merged, words: [word], session: round });
  assert.equal(validateBackup(backup).ok, true);
  assert.equal(backup.data.packs.length, 1);
  assert.equal(backup.data.archive['repeat@1'].version, 1);
});

test('backup carries disabled bundled problems at question level', () => {
  const backup = makeBackup({ words: [], packs: [{ origin: 'bundled', packId: 'builtin', packVersion: 2,
    puzzles: [{ id: 'p1', pausedInLibrary: true }, { id: 'p2' }] }] });
  assert.deepEqual(backup.bundledPacks[0].pausedPuzzleIds, ['p1']);
});

import { routeFormShortcuts } from '../js/core/packs.js';
test('意味ルート：条件の用法だけが別の語形だと警告対象になる', () => {
  const p = { conditions: [{ senseId: 'p.food', ja: '食料' }],
    cards: [{ word: 'provision', senseId: 'p.food', text: 'Provisions ran low.' }, { word: 'provision', senseId: 'p.clause', text: 'The contract has a provision.' }] };
  assert.deepEqual(routeFormShortcuts(p).map((x) => x.forms), [['provisions']]);
  p.cards.push({ word: 'provision', senseId: 'p.clause', text: 'The provisions of the lease are strict.' });
  assert.equal(routeFormShortcuts(p).length, 0);
});
