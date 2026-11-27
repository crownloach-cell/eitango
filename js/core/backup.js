// バックアップ JSON：schemaVersion、書出日時、全レコード
export const BACKUP_SCHEMA = 1;
export const APP_ID = 'eitango-shuffle';
export const DATA_KEYS = ['words', 'packs', 'progress', 'attempts', 'session', 'settings', 'reports', 'archive', 'scoreLog', 'dramaRun', 'dramaHistory'];

export function makeBackup(data, now = Date.now()) {
  const out = { app: APP_ID, schemaVersion: BACKUP_SCHEMA, exportedAt: new Date(now).toISOString(), data: {} };
  for (const k of DATA_KEYS) out.data[k] = data[k] ?? null;
  out.counts = countsOf(out.data);
  return out;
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
    if (!Array.isArray(d.packs)) errors.push('packs が配列ではありません');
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
