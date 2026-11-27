// 修正前後のリストを同じ取込処理にかけ、メモが変わった語だけを CSV に出す
import fs from 'fs';
import { parseInput, planImport, applyImport } from '../js/core/importer.js';
const D = new URL('../data/', import.meta.url).pathname;
function load(files) {
  let words = [];
  for (const f of files) {
    const p = parseInput(fs.readFileSync(D + f, 'utf8'));
    const ch = Object.fromEntries(p.links.map((l) => [l.line, l.defaultOn]));
    words = applyImport(planImport(p, words, ch), words, { now: 1 });
  }
  return new Map(words.map((w) => [w.text, w.note]));
}
const before = load(['user-list-1.original.txt', 'user-list-2.original.txt']);
const after = load(['user-list-1.txt', 'user-list-2.txt']);
const q = (s) => '"' + s.replace(/"/g, '""') + '"';
const rows = [];
for (const [w, n] of after) {
  if (!before.has(w)) rows.push([w, n, 'new']);
  else if (before.get(w) !== n) rows.push([w, n, 'fix']);
}
for (const [w] of before) if (!after.has(w)) console.log('removed in fixed list:', w);
const RENAME = { "It's not as though": "IIt's not as though" };
const old = (w) => before.get(RENAME[w] || w) || '';
fs.writeFileSync(D + 'memo-fixes-2026-11-19.csv', 'word,note,replaces,note_from\n' + rows.map(([w, n]) => `${q(w)},${q(n)},${RENAME[w] ? q(RENAME[w]) : ''},${q(old(w))}`).join('\n') + '\n');
console.log('rows', rows.length, rows.filter((r) => r[2] === 'new').map((r) => r[0]));
console.log('total after', after.size);
