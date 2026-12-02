// バックアップ JSON：schemaVersion、書出日時、全レコード
export const BACKUP_SCHEMA = 1;
export const APP_ID = 'eitango-shuffle';
export const DATA_KEYS = ['words', 'packs', 'progress', 'attempts', 'session', 'settings', 'reports', 'archive', 'scoreLog', 'dramaRun', 'dramaHistory'];

// 書き出し順：小さく大事なもの（単語・学習記録）を先に、パックは最後。
// 同梱パック（origin=bundled）はアプリ側に入っているので書き出さず、ID と版だけ残す。
// archive は途中盤面が参照する旧版の問題だけ残す。→ テキストのコピーでも切れにくい大きさになる。
export const EXPORT_ORDER = ['words', 'progress', 'attempts', 'session', 'settings', 'reports', 'scoreLog', 'dramaRun', 'dramaHistory', 'archive', 'packs'];

export function makeBackup(data, now = Date.now(), { full = false } = {}) {
  const out = { app: APP_ID, schemaVersion: BACKUP_SCHEMA, exportedAt: new Date(now).toISOString() };
  const packs = Array.isArray(data.packs) ? data.packs : [];
  const keepPacks = full ? packs : packs.filter((p) => p.origin !== 'bundled');
  const bundled = full ? [] : packs.filter((p) => p.origin === 'bundled').map((p) => {
    const paused = p.puzzles.filter((q) => q.pausedInLibrary).map((q) => q.id);
    return { packId: p.packId, packVersion: p.packVersion, disabled: !!p.disabled,
      ...(paused.length ? { pausedPuzzleIds: paused } : {}) };
  });
  let archive = data.archive ?? null;
  if (!full && archive && typeof archive === 'object') {
    const need = new Set();
    const ses = data.session;
    if (ses && Array.isArray(ses.ids) && ses.versions) for (const id of ses.ids) need.add(`${id}@${ses.versions[id]}`);
    archive = Object.fromEntries(Object.entries(archive).filter(([k]) => need.has(k)));
  }
  const d = {};
  for (const k of EXPORT_ORDER) d[k] = k === 'packs' ? keepPacks : k === 'archive' ? archive : (data[k] ?? null);
  if (bundled.length) out.bundledPacks = bundled;
  out.counts = countsOf(d);
  out.data = d;
  return out;
}

// 貼り付けテキストが読めないときの説明（途中で切れているかどうか）
export function diagnoseText(text) {
  const t = String(text || '').trim();
  try { return { ok: true, obj: JSON.parse(t) }; } catch (e) {
    const looksOurs = t.startsWith('{') && t.includes('"eitango-shuffle"');
    const cut = looksOurs && !/}\s*$/.test(t);
    return { ok: false, length: t.length, looksOurs, cut, message: e.message };
  }
}

export function countsOf(d) {
  return {
    words: Array.isArray(d.words) ? d.words.length : 0,
    packs: Array.isArray(d.packs) ? d.packs.length : 0,
    puzzles: Array.isArray(d.packs) ? d.packs.reduce((n, p) => n + (p.puzzles?.length || 0), 0) : 0,
    progress: d.progress && typeof d.progress === 'object' ? Object.keys(d.progress).length : 0,
    attempts: Array.isArray(d.attempts) ? d.attempts.length : 0,
  };
}

// 復元前検証。ok=false のときは何も書き込まない。
export function validateBackup(obj) {
  const errors = [];
  if (!obj || typeof obj !== 'object') return { ok: false, errors: ['JSONではありません'] };
  if (obj.app !== APP_ID) errors.push('このアプリのバックアップではありません');
  if (typeof obj.schemaVersion !== 'number') errors.push('schemaVersion がありません');
  else if (obj.schemaVersion > BACKUP_SCHEMA) errors.push(`新しい版(${obj.schemaVersion})のバックアップで、この版(${BACKUP_SCHEMA})では読めません`);
  const d = obj.data;
  if (!d || typeof d !== 'object') errors.push('data がありません');
  else {
    if (!Array.isArray(d.words)) errors.push('words が配列ではありません');
    else if (d.words.some((w) => !w || typeof w.id !== 'string' || typeof w.text !== 'string')) errors.push('words に不正なレコードがあります');
    if (d.packs != null && !Array.isArray(d.packs)) errors.push('packs が配列ではありません');
    if (d.progress != null && typeof d.progress !== 'object') errors.push('progress が不正です');
    if (d.attempts != null && !Array.isArray(d.attempts)) errors.push('attempts が不正です');
  }
  if (errors.length) return { ok: false, errors };
  const counts = countsOf(d);
  if (obj.counts) {
    for (const k of Object.keys(counts)) {
      if (obj.counts[k] != null && obj.counts[k] !== counts[k]) errors.push(`件数が一致しません（${k}: 記録 ${obj.counts[k]} / 実際 ${counts[k]}）`);
    }
  }
  return { ok: errors.length === 0, errors, counts, exportedAt: obj.exportedAt };
}
