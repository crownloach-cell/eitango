// 問題パック：スキーマ検証、解の存在検証、単語との対応付け、出題可能判定
import { solveRoute, solveSlots, cardAt } from './judge.js';

export const PACK_SCHEMA_VERSION = 1;
export const TYPES = ['common', 'swap', 'dialogue', 'route'];
export const TYPE_LABEL = {
  common: '共通単語探し',
  swap: '単語入れ替え',
  dialogue: '会話修復',
  route: '意味ルート',
};
// 出題対象になる確認状態。draft（未確認）と rejected は出題しない。
export const PLAYABLE_STATUS = ['approved'];
export const STATUS_LABEL = { draft: '未確認', approved: '承認済み', rejected: '却下' };

export function wordKey(text) {
  return String(text).trim().replace(/\s+/g, ' ').toLowerCase();
}

const isStr = (x) => typeof x === 'string' && x.length > 0;

// パック全体の検証。errors があれば取込不可。warnings は取込可だが表示する。
export function validatePack(pack) {
  const errors = [];
  const warnings = [];
  const report = { puzzles: 0, byType: {}, byStatus: {}, solutionCounts: {} };
  if (!pack || typeof pack !== 'object') return { ok: false, errors: ['JSONオブジェクトではありません'], warnings, report };
  if (pack.schemaVersion !== PACK_SCHEMA_VERSION) errors.push(`schemaVersion が ${PACK_SCHEMA_VERSION} ではありません`);
  if (!isStr(pack.packId)) errors.push('packId がありません');
  if (!Array.isArray(pack.senses)) errors.push('senses 配列がありません');
  if (!Array.isArray(pack.contexts)) errors.push('contexts 配列がありません');
  if (!Array.isArray(pack.puzzles)) errors.push('puzzles 配列がありません');
  if (errors.length) return { ok: false, errors, warnings, report };

  const senseIds = new Set();
  for (const s of pack.senses) {
    if (!isStr(s.id) || !isStr(s.word) || !isStr(s.gloss)) errors.push(`sense の id/word/gloss が不正: ${JSON.stringify(s).slice(0, 80)}`);
    if (senseIds.has(s.id)) errors.push(`sense id 重複: ${s.id}`);
    senseIds.add(s.id);
  }
  const ctxIds = new Set();
  for (const c of pack.contexts) {
    if (!isStr(c.id) || !isStr(c.senseId) || !isStr(c.en)) errors.push(`context が不正: ${c.id}`);
    if (!senseIds.has(c.senseId)) errors.push(`context ${c.id} の senseId ${c.senseId} が未定義`);
    if (ctxIds.has(c.id)) errors.push(`context id 重複: ${c.id}`);
    ctxIds.add(c.id);
  }
  const pids = new Set();
  for (const p of pack.puzzles) {
    const tag = `問題 ${p.id}`;
    report.puzzles++;
    report.byType[p.type] = (report.byType[p.type] || 0) + 1;
    report.byStatus[p.status] = (report.byStatus[p.status] || 0) + 1;
    if (!isStr(p.id)) { errors.push('id のない問題があります'); continue; }
    if (pids.has(p.id)) errors.push(`${tag}: id 重複`);
    pids.add(p.id);
    if (!TYPES.includes(p.type)) { errors.push(`${tag}: type 不正 ${p.type}`); continue; }
    if (!Number.isInteger(p.version) || p.version < 1) errors.push(`${tag}: version は1以上の整数`);
    if (!['draft', 'approved', 'rejected'].includes(p.status)) errors.push(`${tag}: status 不正`);
    if (!Array.isArray(p.targetWords) || p.targetWords.length === 0) errors.push(`${tag}: targetWords がありません`);
    for (const sid of [...(p.senseIds || []), ...(p.directSenseIds || [])]) {
      if (!senseIds.has(sid)) errors.push(`${tag}: senseId ${sid} が未定義`);
    }
    for (const cid of p.contextIds || []) if (!ctxIds.has(cid)) errors.push(`${tag}: contextId ${cid} が未定義`);
    if (!isStr(p.explanation)) errors.push(`${tag}: 解説(explanation)がありません`);
    if (p.status === 'approved' && !(p.review && isStr(p.review.reviewer))) errors.push(`${tag}: 承認済みなのに review.reviewer がありません`);

    let n = 0;
    try {
      n = checkPuzzleShape(p, errors, warnings, tag, ctxIds, report);
    } catch (e) {
      errors.push(`${tag}: 構造エラー ${e.message}`);
    }
    report.solutionCounts[p.id] = n;
    if (n === 0) errors.push(`${tag}: 解が存在しません`);
  }
  return { ok: errors.length === 0, errors, warnings, report };
}

function checkPuzzleShape(p, errors, warnings, tag, ctxIds, report) {
  if (p.type === 'common') {
    if (!Array.isArray(p.sentences) || p.sentences.length < 2) errors.push(`${tag}: 文は2つ以上必要`);
    for (const s of p.sentences || []) {
      if (!isStr(s.text) || !s.text.includes('___')) errors.push(`${tag}: 空欄 ___ のない文`);
      if (s.contextId && !ctxIds.has(s.contextId)) errors.push(`${tag}: 文の contextId ${s.contextId} 未定義`);
    }
    if (!Array.isArray(p.options) || p.options.length < 3) errors.push(`${tag}: 選択肢は3つ以上`);
    if (!Array.isArray(p.answers) || !p.answers.every((a) => p.options.includes(a))) errors.push(`${tag}: answers が options に含まれない`);
    for (const o of p.options) {
      if (!p.answers.includes(o) && !(p.distractorNotes && p.distractorNotes[o])) warnings.push(`${tag}: 誤答 ${o} の理由(distractorNotes)がありません`);
    }
    return (p.answers || []).length;
  }
  if (p.type === 'swap') {
    if (!Array.isArray(p.tiles) || p.tiles.length < 3 || p.tiles.length > 5) errors.push(`${tag}: タイルは3〜5個`);
    if (!Array.isArray(p.slots) || p.slots.length !== p.tiles.length) errors.push(`${tag}: スロット数とタイル数が一致しない`);
    for (const s of p.slots) {
      if (!isStr(s.text) || !s.text.includes('___')) errors.push(`${tag}: 空欄のない文`);
      if (!Array.isArray(s.accept) || s.accept.length === 0) errors.push(`${tag}: accept がありません`);
    }
    const sols = solveSlots(p);
    if (sols.length > 1) warnings.push(`${tag}: 許容解が ${sols.length} 通り（別解として受理）`);
    return sols.length;
  }
  if (p.type === 'dialogue') {
    if (!Array.isArray(p.cards) || p.cards.length < 3 || p.cards.length > 4) errors.push(`${tag}: セリフカードは3〜4枚`);
    const blanks = (p.lines || []).filter((l) => l.blank != null).length;
    if (blanks !== (p.blanks || []).length) errors.push(`${tag}: lines の空欄数と blanks が不一致`);
    if (!isStr(p.keyCardId) || !p.cards.some((c) => c.id === p.keyCardId)) errors.push(`${tag}: keyCardId（対象語を含むセリフ）がありません`);
    else if (!p.blanks.some((b) => b.accept.includes(p.keyCardId))) errors.push(`${tag}: 対象語セリフが正解配置に関わっていません`);
    const sols = solveSlots(p);
    if (sols.length > 1) warnings.push(`${tag}: 許容解が ${sols.length} 通り`);
    return sols.length;
  }
  if (p.type === 'route') {
    const b = p.board;
    if (!b || !Number.isInteger(b.rows) || !Number.isInteger(b.cols)) { errors.push(`${tag}: board 不正`); return 0; }
    if (b.rows * b.cols > 16) errors.push(`${tag}: 盤面が大きすぎます`);
    if (!Array.isArray(p.conditions) || p.conditions.length < 2) errors.push(`${tag}: 条件は2つ以上`);
    for (const cell of b.cells) {
      if (!p.cards.some((k) => k.id === cell.cardId)) errors.push(`${tag}: セル(${cell.r},${cell.c})のカード未定義`);
    }
    for (let r = 0; r < b.rows; r++) for (let c = 0; c < b.cols; c++) {
      const isSG = (b.start[0] === r && b.start[1] === c) || (b.goal[0] === r && b.goal[1] === c);
      if (!isSG && !cardAt(p, r, c)) warnings.push(`${tag}: 空きセル(${r},${c})`);
    }
    // 意味を考えずに解けないこと：全カードが対象語を含み、盤面の形だけでは絞り込めない
    const targets = (p.targetWords || []).map((w) => w.toLowerCase());
    for (const k of p.cards) {
      const stem = String(k.word || '').toLowerCase();
      if (!targets.includes(stem)) errors.push(`${tag}: カード ${k.id} が対象語（${targets.join('/')}）ではなく「${k.word}」です。別の語のカードは意味を考えずに除外できるため使えません`);
      else if (!containsWord(k.text, stem)) errors.push(`${tag}: カード ${k.id} の英文に対象語が見当たりません`);
    }
    const geo = solveRoute(p, 1000, { ignoreSenses: true }).length;
    report.geometricRoutes = report.geometricRoutes || {};
    report.geometricRoutes[p.id] = geo;
    if (geo < 3) errors.push(`${tag}: 盤面の形だけでたどれるルートが ${geo} 通りしかなく、意味を考えずに絞り込めます（3通り以上必要）`);
    const sols = solveRoute(p);
    if (sols.length > 1) warnings.push(`${tag}: ルート解が ${sols.length} 通り（すべて受理）`);
    // 紛らわしいカードがあるか（条件に合わないカードが1枚以上）
    // 紛らわしいカード：条件の意味でも順番・位置が合わない同じ語のカードがあるか
    const onSol = new Set(sols.flat().map((x) => x.join(',')));
    const condSenses = new Set(p.conditions.map((c) => c.senseId));
    if (!b.cells.some((c) => !onSol.has(c.r + ',' + c.c) && condSenses.has(p.cards.find((k) => k.id === c.cardId)?.senseId))) warnings.push(`${tag}: 条件の意味を持つ紛らわしいカードがありません`);
    // 語形だけで用法が分かる（例：条件の用法のカードだけが複数形 provisions）と、意味を考えずに選べる
    for (const f of routeFormShortcuts(p)) warnings.push(`${tag}: 条件「${f.label}」の用法のカードだけが語形 ${f.forms.join('/')} で、意味を考えずに選べます（他の用法のカードにも同じ語形を混ぜてください）`);
    return sols.length;
  }
  return 0;
}

// 意味ルート：条件の用法のカードの語形（複数形・過去形など）が他の用法のカードと重ならないものを返す
export function routeFormShortcuts(p) {
  const form = (k) => {
    const head = String(k.word || '').split(/\s+/)[0].toLowerCase();
    const m = head && k.text.toLowerCase().match(new RegExp(`\\b(${head.slice(0, Math.max(3, head.length - 2)).replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\w*)`));
    return m ? m[1] : null;
  };
  const bySense = {};
  for (const k of p.cards || []) { const f = form(k); if (f) (bySense[k.senseId] ||= new Set()).add(f); }
  const out = [];
  const seen = new Set();
  for (const c of p.conditions || []) {
    if (seen.has(c.senseId)) continue;
    seen.add(c.senseId);
    const mine = bySense[c.senseId];
    if (!mine) continue;
    const others = new Set(Object.entries(bySense).filter(([s]) => s !== c.senseId).flatMap(([, v]) => [...v]));
    if (others.size && [...mine].every((f) => !others.has(f))) out.push({ senseId: c.senseId, label: c.ja || c.senseId, forms: [...mine] });
  }
  return out;
}

// 英文に対象語（活用形を含む）があるか。句動詞は「動詞の頭2文字＋間に最大2語＋不変化詞」で判定（brought up / bring it up）
export function containsWord(text, word) {
  const t = text.toLowerCase();
  const parts = word.toLowerCase().split(/\s+/);
  if (parts.length === 1) return t.includes(word.slice(0, Math.max(3, word.length - 2)));
  const esc = (x) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp(`\\b${esc(parts[0].slice(0, 2))}\\w*\\s+(\\w+\\s+){0,2}${parts.slice(1).map(esc).join('\\s+')}\\b`);
  return re.test(t);
}

// パックの単語を利用者の単語に対応付ける（大文字小文字で意味が変わる語は caseSensitive で厳密一致）
export function matchWord(packWordText, words, caseSensitive = false) {
  const exact = words.find((w) => w.text.trim() === packWordText);
  if (exact) return exact;
  if (caseSensitive) return null;
  const k = wordKey(packWordText);
  const cands = words.filter((w) => w.key === k);
  return cands.length === 1 ? cands[0] : null;
}

const PERSONAL_LIBRARY_ID = 'eitango-personal-library';

// Keep the v1 backup envelope while storing all personal questions in one collection.
export function mergeProblemLibrary(packs, additions = [], archive = {}) {
  const personal = [...packs.filter((p) => p.origin !== 'bundled'), ...additions];
  if (!additions.length && (personal.length === 0 ||
      (personal.length === 1 && personal[0].origin === 'library' && personal[0].packId === PERSONAL_LIBRARY_ID))) {
    return { packs, archive };
  }
  const library = { schemaVersion: 1, packVersion: 1, packId: PERSONAL_LIBRARY_ID, origin: 'library',
    title: '追加した問題', words: [], senses: [], contexts: [], puzzles: [] };
  const nextArchive = { ...archive };
  const puzzles = new Map();
  const words = new Map();
  const senses = new Map();
  const contexts = new Map();
  for (const pack of personal) {
    for (const word of pack.words || []) {
      const previous = words.get(word.text);
      words.set(word.text, { ...previous, ...word, caseSensitive: !!(previous?.caseSensitive || word.caseSensitive) });
    }
    for (const sense of pack.senses || []) senses.set(sense.id, sense);
    for (const context of pack.contexts || []) contexts.set(context.id, context);
    for (const puzzle of pack.puzzles || []) {
      const incoming = pack.disabled ? { ...puzzle, pausedInLibrary: true } : puzzle;
      const current = puzzles.get(puzzle.id);
      if (!current) {
        puzzles.set(puzzle.id, incoming);
      } else if (incoming.version > current.version) {
        nextArchive[`${current.id}@${current.version}`] = current;
        puzzles.set(puzzle.id, current.pausedInLibrary ? { ...incoming, pausedInLibrary: true } : incoming);
      } else if (incoming.version < current.version) {
        nextArchive[`${incoming.id}@${incoming.version}`] = incoming;
      } else if (current.pausedInLibrary && !incoming.pausedInLibrary) {
        puzzles.set(puzzle.id, incoming);
      }
    }
  }
  library.words = [...words.values()];
  library.senses = [...senses.values()];
  library.contexts = [...contexts.values()];
  library.puzzles = [...puzzles.values()];
  return { packs: [...packs.filter((p) => p.origin === 'bundled'), library], archive: nextArchive };
}

// 全パックから索引を作る
export function buildIndex(packs) {
  const puzzles = [];
  const senses = {};
  const contexts = {};
  const caseSensitive = {};
  for (const pack of packs) {
    for (const s of pack.senses) senses[s.id] = s;
    for (const c of pack.contexts) contexts[c.id] = c;
    for (const w of pack.words || []) if (w.caseSensitive) caseSensitive[w.text] = true;
    for (const p of pack.puzzles) puzzles.push({ ...p, packId: pack.packId, pausedInLibrary: !!(pack.disabled || p.pausedInLibrary) });
  }
  return { puzzles, senses, contexts, caseSensitive };
}

// 問題の対象語 → 利用者の単語ID
export function puzzleWordIds(p, words, index) {
  const ids = [];
  for (const t of p.targetWords) {
    const w = matchWord(t, words, !!index.caseSensitive[t]);
    if (w) ids.push(w.id);
  }
  return ids;
}

// 出題候補：承認済み、報告停止されていない、対象語の1つ以上が登録済みかつ出題停止されていない
export function eligiblePuzzles(index, words, reports = {}) {
  const out = [];
  for (const p of index.puzzles) {
    if (!PLAYABLE_STATUS.includes(p.status) || p.pausedInLibrary) continue;
    if (reports[p.id] && reports[p.id].suspended) continue;
    const ids = puzzleWordIds(p, words, index);
    if (ids.length === 0) continue;
    const suspended = ids.some((id) => words.find((w) => w.id === id)?.suspended);
    if (suspended) continue;
    out.push({ ...p, wordIds: ids });
  }
  return out;
}

// 単語の制作状態
export function wordStatuses(index, words, reports = {}) {
  const st = {};
  for (const w of words) st[w.id] = { status: 'pending', approved: 0, draft: 0, byType: {} };
  for (const p of index.puzzles) {
    if (p.pausedInLibrary) continue;
    for (const id of puzzleWordIds(p, words, index)) {
      const s = st[id];
      if (!s) continue;
      const stopped = reports[p.id] && reports[p.id].suspended;
      if (PLAYABLE_STATUS.includes(p.status) && !stopped) {
        s.approved++;
        s.byType[p.type] = (s.byType[p.type] || 0) + 1;
      } else if (p.status === 'draft') s.draft++;
    }
  }
  for (const w of words) {
    const s = st[w.id];
    s.status = w.suspended ? 'suspended' : s.approved > 0 ? 'ready' : s.draft > 0 ? 'reviewing' : 'pending';
  }
  return st;
}
export const WORD_STATUS_LABEL = {
  pending: '問題作成待ち',
  reviewing: '問題確認中',
  ready: '出題可能',
  suspended: '出題停止中',
};

// 単語に属する用法（パックから）
export function sensesForWord(word, index) {
  return Object.values(index.senses).filter((s) => {
    const m = matchWord(s.word, [word], !!index.caseSensitive[s.word]);
    return !!m;
  });
}
