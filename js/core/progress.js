// 習得記録：単語×用法単位。ゲーム得点とは独立。
// 復習間隔（日）は初期ルールの提案値であり、効果を保証するものではない。
export const INTERVALS = [1, 3, 7, 14, 30];
export const MAX_STAGE = INTERVALS.length;
const DAY = 86400000;

export function dayStr(t) {
  const d = new Date(t);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
export function startOfTomorrow(t) {
  const d = new Date(t);
  return new Date(d.getFullYear(), d.getMonth(), d.getDate() + 1, 0, 0, 0, 0).getTime();
}
export function addDays(t, n) {
  const d = new Date(t);
  return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n, d.getHours(), d.getMinutes(), d.getSeconds(), d.getMilliseconds()).getTime();
}
// 期限ちょうどは復習対象（due <= now）
export function isDue(rec, now) {
  return !!rec && rec.due != null && rec.due <= now;
}

export function progKey(wordId, senseId) {
  return wordId + '|' + senseId;
}

function blank(wordId, senseId) {
  return {
    wordId,
    senseId,
    stage: 0,
    due: null,
    lastAdvanceDay: null,
    lastAdvanceContexts: [],
    direct: { clean: 0, hint: 0, wrong: 0, skip: 0, noAdvance: 0 },
    aux: { success: 0, fail: 0, skip: 0 },
    byType: {},
    history: [],
  };
}

// 1問の結果を分類する
// skip: 判定せずにスキップ / wrong: 誤判定が1回以上 / hint: ヒント使用で正解 / clean: ヒントなし初回正解
export function classify({ skipped, wrongJudges, hintsUsed, solved }) {
  if (wrongJudges > 0) return 'wrong';
  if (skipped || !solved) return 'skip';
  if (hintsUsed > 0) return 'hint';
  return 'clean';
}

/**
 * 結果を記録に反映する（純関数：新しい progress を返す）
 * entries: [{wordId, senseId, direct:boolean}]
 * appliedInSession: Set<string> 同一ラウンドで既に段階更新したキー
 */
export function applyOutcome(progress, { entries, outcome, contextIds = [], now, sessionId, puzzleId, puzzleType, appliedInSession }) {
  const next = { ...progress };
  const today = dayStr(now);
  const changes = [];
  for (const e of entries) {
    const k = progKey(e.wordId, e.senseId);
    const rec = next[k] ? JSON.parse(JSON.stringify(next[k])) : blank(e.wordId, e.senseId);
    rec.byType[puzzleType] = rec.byType[puzzleType] || { success: 0, fail: 0, skip: 0 };
    const bt = rec.byType[puzzleType];
    if (outcome === 'clean' || outcome === 'hint') bt.success++;
    else if (outcome === 'wrong') bt.fail++;
    else bt.skip++;

    const h = { at: now, sessionId, puzzleId, outcome, direct: !!e.direct, contextIds, effect: 'none' };
    if (!e.direct) {
      // 補助記録：段階は動かさない
      if (outcome === 'clean' || outcome === 'hint') rec.aux.success++;
      else if (outcome === 'wrong') rec.aux.fail++;
      else rec.aux.skip++;
      h.effect = 'aux';
    } else if (appliedInSession && appliedInSession.has(k)) {
      // 同一ラウンドの繰り返し：段階を動かさない
      h.effect = 'retry_in_round';
    } else {
      const before = rec.stage;
      if (outcome === 'clean') {
        const sameDay = rec.lastAdvanceDay === today;
        const sameCtx = contextIds.some((c) => rec.lastAdvanceContexts.includes(c));
        if (!sameDay && !sameCtx) {
          rec.stage = Math.min(MAX_STAGE, rec.stage + 1);
          rec.due = addDays(now, INTERVALS[rec.stage - 1]);
          rec.lastAdvanceDay = today;
          rec.lastAdvanceContexts = contextIds.slice();
          rec.direct.clean++;
          h.effect = 'advance';
        } else {
          rec.direct.noAdvance++;
          if (sameDay) {
            if (rec.due == null) rec.due = startOfTomorrow(now);
          } else {
            // 別日・同じ例文で正解：段階は進めないが、復習は済んだので期限を今の段階の間隔ぶん先へ延ばす。
            // （延ばさないと期限切れのまま残り、同じ問題が毎回優先して出続ける）
            const next = addDays(now, INTERVALS[Math.max(rec.stage, 1) - 1]);
            rec.due = Math.max(rec.due ?? 0, next);
          }
          h.effect = sameDay ? 'same_day' : 'same_context';
        }
      } else if (outcome === 'wrong') {
        rec.stage = Math.max(0, rec.stage - 1);
        rec.due = startOfTomorrow(now);
        rec.direct.wrong++;
        h.effect = 'demote';
      } else {
        // hint / skip：進めず翌日候補
        rec.due = startOfTomorrow(now);
        rec.direct[outcome]++;
        h.effect = 'tomorrow';
      }
      h.stageBefore = before;
      h.stageAfter = rec.stage;
      if (appliedInSession) appliedInSession.add(k);
    }
    rec.history.push(h);
    if (rec.history.length > 50) rec.history = rec.history.slice(-50);
    next[k] = rec;
    changes.push({ key: k, wordId: e.wordId, senseId: e.senseId, ...h });
  }
  return { progress: next, changes };
}

export const STAGE_LABEL = ['未学習', '1日後', '3日後', '7日後', '14日後', '30日後'];
