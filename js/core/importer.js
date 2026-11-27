// 単語リスト取込
// 対応形式：
//  - CSV（word 必須, note, example, example_ja, priority, tags, replaces, note_from 任意。note_from があれば既存メモ中のその文字列だけを note に置換。example は「／」で複数可、tags は | ; 、区切り）
//  - 1行1単語（「単語：メモ」「単語 : メモ」「単語<TAB>メモ」「単語 日本語メモ」も可）
//  - 自由形式（「41. word」「👉 例文」、後ろにまとめた「word : メモ」行、日本語訳の行）
// 原表記とメモを保持。大文字小文字違い・活用形は候補表示のみで自動統合しない。
import { wordKey } from './packs.js';

export const WORD_LIMIT = 1000;
const VALID_WORD = /^[A-Za-z][A-Za-z0-9\s'’\-.\/()~～!?,]*$/;
const CJK = /[\u3040-\u30ff\u3400-\u9fff\uff01-\uff5e\u3000-\u303f]/;

export function stripBom(text) {
  return text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
}

// RFC4180 寄りの CSV パーサ（引用符、カンマ・改行を含むフィールド、"" エスケープ、CRLF）
export function parseCSV(text) {
  const rows = [];
  let row = [], field = '', i = 0, inQ = false, line = 1, rowLine = 1;
  while (i < text.length) {
    const ch = text[i];
    if (inQ) {
      if (ch === '"') {
        if (text[i + 1] === '"') { field += '"'; i += 2; continue; }
        inQ = false; i++; continue;
      }
      if (ch === '\n') line++;
      field += ch; i++; continue;
    }
    if (ch === '"' && field === '') { inQ = true; i++; continue; }
    if (ch === ',') { row.push(field); field = ''; i++; continue; }
    if (ch === '\r') { i++; continue; }
    if (ch === '\n') {
      row.push(field); rows.push({ cells: row, line: rowLine });
      row = []; field = ''; i++; line++; rowLine = line; continue;
    }
    field += ch; i++;
  }
  if (field !== '' || row.length) { row.push(field); rows.push({ cells: row, line: rowLine }); }
  return { rows, unterminated: inQ };
}

export function detectFormat(text) {
  const lines = text.split(/\r?\n/).filter((l) => l.trim() !== '');
  if (!lines.length) return 'lines';
  const cols = lines[0].split(',').map((c) => c.trim().replace(/^"|"$/g, '').toLowerCase());
  if (cols.includes('word')) return 'csv';
  const numbered = lines.filter((l) => /^\s*\d+\.\s*\S/.test(l)).length;
  if (lines.some((l) => l.includes('👉')) || numbered >= 3) return 'free';
  return 'lines';
}

function cleanExample(s) {
  return s.replace(/^👉\s*/, '').trim().replace(/^\*+|\*+$/g, '').trim();
}

// 「単語：メモ」「単語 : メモ」などを分割。分割できなければ null
function splitWordNote(t) {
  if (t.includes('\t')) {
    const [a, ...b] = t.split('\t');
    return { word: a.trim(), note: b.join(' ').trim() };
  }
  const fw = t.indexOf('：');
  const hw = t.search(/\s:\s|\s:$|:\s|:(?=[^\x00-\x7f])/);
  const cut = [fw, hw].filter((x) => x >= 0).sort((a, b) => a - b)[0];
  if (cut != null && cut > 0) {
    const left = t.slice(0, cut).trim();
    const right = t.slice(cut).replace(/^\s*[:：]\s*/, '').trim();
    if (/[A-Za-z]/.test(left) && !CJK.test(left.replace(/[～]/g, ''))) return { word: left, note: right };
  }
  // 英語の後ろに日本語（例: "complimentary [形] 無料の", "There won't be another like him　彼の…"）
  const idx = t.search(CJK);
  if (idx > 0) {
    let left = t.slice(0, idx);
    const open = left.lastIndexOf('[');
    if (open >= 0 && left.indexOf(']', open) < 0) left = left.slice(0, open);
    const word = left.trim();
    if (/[A-Za-z]/.test(word)) return { word, note: t.slice(word.length).trim() };
  }
  return null;
}

// 見出し末尾の「（再登場：意味別）」のような日本語注記を外す
function stripAnnotation(w) {
  const m = w.match(/^(.*?)[\s]*（([^）]*)）\s*$/);
  if (m && CJK.test(m[2])) return { word: m[1].trim(), tag: m[2].trim() };
  return { word: w.trim(), tag: '' };
}

function editDistance(a, b) {
  if (Math.abs(a.length - b.length) > 3) return 99;
  const dp = Array.from({ length: a.length + 1 }, (_, i) => [i, ...Array(b.length).fill(0)]);
  for (let j = 1; j <= b.length; j++) dp[0][j] = j;
  for (let i = 1; i <= a.length; i++)
    for (let j = 1; j <= b.length; j++)
      dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return dp[a.length][b.length];
}
const placeholderNorm = (s) => s.toLowerCase().replace(/(^|\s)(a|b|~|～|\.\.\.|…)(?=\s|$)/g, '$1*').replace(/\s+/g, ' ').trim();

// メモ行の見出しを、同じファイルの番号付き項目に対応付ける候補
function linkReason(head, itemText) {
  if (head === itemText) return 'exact';
  const h = head.toLowerCase(), t = itemText.toLowerCase();
  if (h === t) return '大文字小文字の違い';
  const hp = head.replace(/\s*\([^)]*\)\s*/g, '').trim();
  if (hp && hp.toLowerCase() === t) return '括弧書きの付記';
  if (placeholderNorm(head) === placeholderNorm(itemText)) return '「A」「~」などの置き換え表記';
  if (h.startsWith(t + ' ') || t.startsWith(h + ' ')) return '語の追加・省略';
  if (t.length >= 6 && editDistance(h, t) <= 2) return 'つづりの小さな違い';
  return null;
}

// 入力テキスト → 行レコード
export function parseInput(rawText, sourceType = 'paste') {
  const text = stripBom(String(rawText || ''));
  const format = detectFormat(text);
  const out = { format, rows: [], noteLines: [], links: [], errors: [], warnings: [], sourceType };
  if (format === 'csv') {
    const { rows, unterminated } = parseCSV(text);
    if (unterminated) out.errors.push({ line: null, message: '閉じていない引用符があります（ファイル末尾まで1つのフィールドとして扱われました）' });
    const header = rows.shift().cells.map((c) => c.trim().toLowerCase());
    const idx = (n) => header.indexOf(n);
    for (const r of rows) {
      if (r.cells.every((c) => c.trim() === '')) continue;
      const get = (n) => (idx(n) >= 0 ? (r.cells[idx(n)] ?? '').trim() : '');
      out.rows.push({
        line: r.line, word: get('word'), note: get('note'),
        examples: get('example') ? get('example').split('／').map((x) => x.trim()).filter(Boolean) : [],
        exampleJa: get('example_ja'),
        priorityRaw: get('priority'),
        replaces: get('replaces'),
        noteFrom: get('note_from'),
        tags: get('tags') ? get('tags').split(/[;|、]/).map((t) => t.trim()).filter(Boolean) : [],
      });
    }
    return out;
  }
  const lines = text.split(/\r?\n/);
  if (format === 'lines') {
    lines.forEach((l, i) => {
      const t = l.trim();
      if (!t) return;
      const s = splitWordNote(t) || { word: t, note: '' };
      out.rows.push({ line: i + 1, word: s.word, note: s.note, examples: [], priorityRaw: '', tags: [] });
    });
    return out;
  }
  // 自由形式
  let last = null;
  lines.forEach((l, i) => {
    const t = l.trim();
    const line = i + 1;
    if (!t) return;
    if (t.startsWith('👉')) {
      if (last) last.examples.push(cleanExample(t));
      else out.warnings.push({ line, message: '対応する単語のない例文行を無視しました' });
      return;
    }
    const num = t.match(/^(\d+)\.\s*(.+)$/);
    if (num) {
      const body = num[2];
      const [head, ...ex] = body.split('👉');
      const { word, tag } = stripAnnotation(head);
      const item = { line, word, note: '', examples: ex.length ? [cleanExample(ex.join('👉'))] : [], priorityRaw: '', tags: tag ? [tag] : [], number: num[1] };
      out.rows.push(item);
      last = item;
      return;
    }
    if (!/[A-Za-z]/.test(t)) {
      // 日本語だけの行：直前の例文の訳として保持
      if (last && last.examples.length) last.exampleJa = (last.exampleJa ? last.exampleJa + ' / ' : '') + t;
      else out.warnings.push({ line, message: `英字のない行を保留しました: ${t.slice(0, 30)}` });
      return;
    }
    // 日本語(English  の形
    const jm = t.match(/^([^A-Za-z（(]+)[（(]\s*([A-Za-z][^)）]*?)\s*([)）])?\s*$/);
    if (jm && CJK.test(jm[1])) {
      const item = { line, word: jm[2].trim(), note: jm[1].trim(), examples: [], priorityRaw: '', tags: [] };
      if (!jm[3]) out.warnings.push({ line, message: `括弧が閉じていません（原文のまま登録）: ${t.slice(0, 40)}`, word: item.word });
      out.rows.push(item);
      last = item;
      return;
    }
    const s = splitWordNote(t) || { word: t, note: '' };
    out.noteLines.push({ line, head: s.word, note: s.note });
    last = null;
  });
  // メモ行を項目に対応付ける候補
  for (const nl of out.noteLines) {
    let best = null;
    for (const it of out.rows) {
      const r = linkReason(nl.head.trim(), it.word.trim());
      if (r && (!best || r === 'exact')) best = { item: it, reason: r };
      if (r === 'exact') break;
    }
    if (best) out.links.push({ line: nl.line, head: nl.head, note: nl.note, targetLine: best.item.line, targetWord: best.item.word, reason: best.reason, defaultOn: true });
  }
  return out;
}

// 対応付けの選択を反映して最終行を作る（choices[line] === false なら別語として登録）
export function resolveRows(parsed, choices = {}) {
  const rows = parsed.rows.map((r) => ({ ...r, examples: r.examples.slice(), tags: r.tags.slice() }));
  const byLine = new Map(rows.map((r) => [r.line, r]));
  for (const nl of parsed.noteLines) {
    const link = parsed.links.find((l) => l.line === nl.line);
    const use = link && (link.reason === 'exact' || choices[nl.line] !== false);
    if (use) {
      const target = byLine.get(link.targetLine);
      if (nl.note) {
        const tagged = link.reason === 'exact' ? nl.note : `［見出し: ${nl.head}］${nl.note}`;
        target.note = target.note ? target.note + ' / ' + tagged : tagged;
      }
    } else {
      rows.push({ line: nl.line, word: nl.head, note: nl.note, examples: [], priorityRaw: '', tags: [] });
    }
  }
  rows.sort((a, b) => a.line - b.line);
  return rows;
}

function normalizeText(w) {
  // 前後空白除去、内部の連続空白は1つに（句動詞・複合語の内部スペースは保持）
  return w.trim().replace(/[\s　]+/g, ' ');
}

const SUFFIXES = [['ies', 'y'], ['ied', 'y'], ['ing', ''], ['ing', 'e'], ['ed', ''], ['ed', 'e'], ['d', ''], ['es', ''], ['s', ''], ['ly', ''], ['ion', 'e'], ['ion', '']];
function baseCandidates(w) {
  const lw = w.toLowerCase();
  const out = new Set();
  for (const [suf, rep] of SUFFIXES) {
    if (lw.length > suf.length + 2 && lw.endsWith(suf)) out.add(lw.slice(0, -suf.length) + rep);
  }
  const m = lw.match(/^(.*)([b-df-hj-np-tv-z])\2(ing|ed)$/);
  if (m) out.add(m[1] + m[2]);
  return [...out];
}

/**
 * 取込計画（保存前プレビュー用）
 */
export function planImport(parsed, existing, choices = {}, { noteMode = 'append' } = {}) {
  const rows = resolveRows(parsed, choices);
  const plan = {
    format: parsed.format,
    add: [], update: [], unchanged: [], rename: [], exactDup: [], caseCandidates: [], inflectionCandidates: [], spellingCandidates: [],
    links: parsed.links.filter((l) => l.reason !== 'exact'),
    errors: parsed.errors.slice(), warnings: parsed.warnings.slice(), overLimit: false, total: rows.length,
  };
  const byText = new Map(existing.map((w) => [w.text, w]));
  const seen = new Map();
  for (const r of rows) {
    const text = normalizeText(r.word || '');
    if (!text) { plan.errors.push({ line: r.line, message: 'word が空欄です' }); continue; }
    if (text.length > 80) { plan.errors.push({ line: r.line, message: `長すぎます（${text.length}文字）`, word: text.slice(0, 30) }); continue; }
    if (!VALID_WORD.test(text)) { plan.errors.push({ line: r.line, message: '使用できない文字を含みます', word: text.slice(0, 40) }); continue; }
    let priority = 2;
    if (r.priorityRaw) {
      const n = Number(r.priorityRaw);
      if ([1, 2, 3].includes(n)) priority = n;
      else plan.warnings.push({ line: r.line, message: `priority「${r.priorityRaw}」は1〜3ではないため2にしました`, word: text });
    }
    const rec = { line: r.line, text, key: wordKey(text), replaces: r.replaces ? normalizeText(r.replaces) : '', noteFrom: r.noteFrom || '', note: r.note || '', examples: r.examples || [], exampleJa: r.exampleJa || '', priority, tags: r.tags || [] };
    if (seen.has(text)) {
      const first = seen.get(text);
      plan.exactDup.push({ text, line: r.line, firstLine: first.line });
      if (rec.note && !first.note.includes(rec.note)) first.note = first.note ? first.note + ' / ' + rec.note : rec.note;
      for (const e of rec.examples) if (!first.examples.includes(e)) first.examples.push(e);
      first.tags = [...new Set([...first.tags, ...rec.tags])];
      continue;
    }
    seen.set(text, rec);
    if (/^([A-Z])\1[a-z]/.test(text)) plan.spellingCandidates.push({ text, line: r.line, message: '先頭の文字が重なっている可能性があります（原表記のまま登録）' });
    if ((text.match(/\(/g) || []).length !== (text.match(/\)/g) || []).length) plan.spellingCandidates.push({ text, line: r.line, message: '括弧の数が合いません（原表記のまま登録）' });
  }
  const recs = [...seen.values()];
  const allTexts = [...new Set([...existing.map((w) => w.text), ...recs.map((r) => r.text)])];
  for (const rec of recs) {
    // 表記の修正：replaces の語を新しい表記に改名（ID＝学習履歴はそのまま）
    if (rec.replaces && !byText.has(rec.text) && byText.has(rec.replaces)) {
      plan.rename.push({ ...rec, existingId: byText.get(rec.replaces).id, from: rec.replaces });
      continue;
    }
    const ex = byText.get(rec.text);
    if (ex) {
      const exEx = ex.examples || [];
      const exNote = ex.note || '';
      const noteChanged = rec.note && (rec.noteFrom ? !exNote.includes(rec.note)
        : noteMode === 'overwrite' ? rec.note !== exNote : !exNote.includes(rec.note));
      const changed = noteChanged || rec.examples.some((e) => !exEx.includes(e)) || (rec.priorityRaw && rec.priority !== ex.priority) || rec.tags.some((t) => !(ex.tags || []).includes(t));
      (changed ? plan.update : plan.unchanged).push({ ...rec, existingId: ex.id });
    } else plan.add.push(rec);
    const sameKey = allTexts.filter((t) => t !== rec.text && wordKey(t) === rec.key);
    if (sameKey.length) plan.caseCandidates.push({ text: rec.text, others: sameKey, line: rec.line });
    const bases = baseCandidates(rec.text).filter((b) => b !== rec.key && allTexts.some((t) => t.toLowerCase() === b));
    if (bases.length) plan.inflectionCandidates.push({ text: rec.text, bases, line: rec.line });
  }
  const seenPair = new Set();
  plan.caseCandidates = plan.caseCandidates.filter((c) => {
    const k = [c.text, ...c.others].sort().join('|');
    if (seenPair.has(k)) return false;
    seenPair.add(k);
    return true;
  });
  if (existing.length + plan.add.length > WORD_LIMIT) plan.overLimit = true;
  plan.noteMode = noteMode;
  return plan;
}

export function makeWordId(text) {
  return 'w_' + encodeURIComponent(text);
}

/**
 * 計画を既存単語に適用（学習履歴は wordId で保持されるため消えない）
 * noteMode: 'keep'（既存メモが空のときだけ入れる）| 'append'（追記・既定）| 'overwrite'
 */
export function applyImport(plan, existing, { noteMode = 'append', source = { type: 'paste', name: '' }, now = Date.now() } = {}) {
  if (plan.overLimit) throw new Error(`登録上限 ${WORD_LIMIT} 語を超えます`);
  const words = existing.map((w) => ({ ...w, examples: (w.examples || []).slice() }));
  const byId = new Map(words.map((w) => [w.id, w]));
  for (const u of plan.update) {
    const w = byId.get(u.existingId);
    if (!w) continue;
    if (u.note && u.noteFrom && (w.note || '').includes(u.note)) {
      // 修正済み：何もしない
    } else if (u.note && u.noteFrom && (w.note || '').includes(u.noteFrom)) {
      // メモ修正：旧メモの部分だけを置き換え、後から追記された内容は残す
      w.note = w.note.replace(u.noteFrom, u.note);
    } else if (u.note && u.noteFrom) {
      if (!(w.note || '').includes(u.note)) w.note = w.note ? w.note + ' / ' + u.note : u.note;
    } else if (u.note) {
      if (noteMode === 'overwrite' || !w.note) w.note = u.note;
      else if (noteMode === 'append' && !w.note.includes(u.note)) w.note = w.note + ' / ' + u.note;
    }
    for (const e of u.examples) if (!w.examples.includes(e)) w.examples.push(e);
    if (u.exampleJa && !w.exampleJa) w.exampleJa = u.exampleJa;
    w.priority = u.priority;
    if (u.tags.length) w.tags = [...new Set([...(w.tags || []), ...u.tags])];
    w.sources = [...(w.sources || [w.source]).filter(Boolean), { ...source, importedAt: now, line: u.line }];
    w.updatedAt = now;
  }
  for (const r of plan.rename || []) {
    const w = byId.get(r.existingId);
    if (!w) continue;
    w.previousTexts = [...(w.previousTexts || []), w.text];
    w.text = r.text; w.key = r.key;
    if (r.note) w.note = noteMode === 'append' && w.note && !w.note.includes(r.note) ? w.note + ' / ' + r.note : r.note;
    w.updatedAt = now;
  }
  for (const a of plan.add) {
    words.push({
      id: makeWordId(a.text), text: a.text, key: a.key, note: a.note, examples: a.examples, exampleJa: a.exampleJa,
      priority: a.priority, tags: a.tags, source: { ...source, importedAt: now, line: a.line },
      suspended: false, createdAt: now, updatedAt: now,
    });
  }
  return words;
}
