// 英単語シャッフルパズル：画面と状態管理
import { h, modal, confirmBox, toast, readFileText, download, fmtDate, speakButton, buzz } from './ui/dom.js';
import { RULES, initState, renderBoard, nextHint, answerOf, minSwaps, solutionView, wrongDiffView } from './ui/puzzles.js';
import { judge } from './core/judge.js';
import { validatePack, buildIndex, eligiblePuzzles, wordStatuses, WORD_STATUS_LABEL, TYPE_LABEL, TYPES, STATUS_LABEL, sensesForWord, matchWord, mergeProblemLibrary } from './core/packs.js';
import { applyOutcome, classify, progKey, isDue, STAGE_LABEL, dayStr } from './core/progress.js';
import { buildRound, recentPuzzleIds } from './core/select.js';
import { buildMeaningQuiz, MEANING_QUIZ_SIZE } from './core/meaning-quiz.js';
import { newSeed } from './core/rng.js';
import { parseInput, planImport, applyImport, WORD_LIMIT } from './core/importer.js';
import { makeBackup, validateBackup, diagnoseText, DATA_KEYS } from './core/backup.js';
import * as db from './core/storage.js';
import { renderDrama, dramaHomeCard } from './ui/drama.js';

import { makeGeminiDraft, needsGeminiAnswer, suggestedGeminiAnswer } from './core/gemini.js';

const GEMINI_DRAFTS_URL = 'https://eitango-gemini.crown-loach.workers.dev/drafts';
const GEMINI_ACCESS_KEY = 'eitango.gemini.author-token';
let geminiToken = '';

function savedGeminiToken() {
  try {
    return localStorage.getItem(GEMINI_ACCESS_KEY) || '';
  } catch {
    return '';
  }
}

function forgetGeminiToken() {
  geminiToken = '';
  try {
    localStorage.removeItem(GEMINI_ACCESS_KEY);
  } catch {
    return false;
  }
  return true;
}
let geminiBusy = false;
let geminiWorking = false;

const DEFAULT_SETTINGS = { fontScale: 1, reduceMotion: false, level: 'basic', reduceDrag: false };
const S = { words: [], packs: [], progress: {}, attempts: [], session: null, settings: { ...DEFAULT_SETTINGS }, reports: {}, archive: {}, scoreLog: [], dramaRun: null, dramaHistory: null };
let index = buildIndex([]);
let view = { name: 'home' };
const app = document.getElementById('app');

// ---------- 保存 ----------
async function save(...keys) {
  const obj = {};
  for (const k of keys) obj[k] = S[k];
  await db.putMany(obj);
}
function reindex() { index = buildIndex(S.packs); }

async function boot() {
  const got = await db.getMany(DATA_KEYS);
  for (const k of DATA_KEYS) if (got[k] !== undefined && got[k] !== null) S[k] = got[k];
  S.settings = { ...DEFAULT_SETTINGS, ...S.settings };
  try {
    const merged = mergeProblemLibrary(S.packs, [], S.archive);
    if (merged.packs !== S.packs) {
      await db.putMany(merged);
      Object.assign(S, merged);
    }
  } catch {
    toast('問題の統合ができなかったため、保存済みのデータで起動しました。');
  }
  await ensureBundledPacks();
  reindex();
  applySettings();
  if (!SINGLE && 'serviceWorker' in navigator && location.protocol !== 'file:') {
    navigator.serviceWorker.register('sw.js').catch(() => {});
  }
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(() => {});
  setupBackButton();
  setupPwaUpdate();
  render();
}

// GitHub Pages で公開した単一HTML版：オフライン用キャッシュ（sw.js）を登録し、新しい版が見つかったら
// 「新しいバージョンがあります」のバーを出す。［更新］で切り替えて再読み込み（進行は保存済み）。
// ファイルから開いた場合・claude.ai の試遊版では登録しない／できない。
function setupPwaUpdate() {
  if (!SINGLE || !('serviceWorker' in navigator) || !/^https?:$/.test(location.protocol) || !document.querySelector('link[rel="manifest"]')) return;
  const sw = navigator.serviceWorker;
  let reloading = false;
  const bar = (w) => {
    if (document.getElementById('upd')) return;
    const d = h('div', { id: 'upd', role: 'status' },
      h('span', null, '新しいバージョンがあります'),
      h('button', { onclick: () => { reloading = true; w.postMessage('skip'); } }, '更新'),
      h('button', { class: 'x', 'aria-label': 'あとで', onclick: () => d.remove() }, '×'));
    document.body.appendChild(d);
  };
  sw.addEventListener('controllerchange', () => { if (reloading) { leaving = true; location.reload(); } });
  sw.register('sw.js').then((reg) => {
    const watch = (w) => {
      if (!w) return;
      const f = () => { if (w.state === 'installed' && sw.controller) bar(w); };
      w.addEventListener('statechange', f);
      f();
    };
    if (reg.waiting && sw.controller) bar(reg.waiting);
    watch(reg.installing);
    reg.addEventListener('updatefound', () => watch(reg.installing));
    // 起動中も、画面に戻ったときと1時間ごとに新しい版を確認する
    document.addEventListener('visibilitychange', () => { if (!document.hidden) reg.update().catch(() => {}); });
    setInterval(() => reg.update().catch(() => {}), 3600 * 1000);
  }).catch(() => {});
}

// 単一HTML版（tools/build_single.py で作成）では、データと画像がファイル内に埋め込まれている
const SINGLE = typeof window !== 'undefined' && !!window.__EITANGO_SINGLE__;

// スマホの「戻る」：アプリ内で前の画面へ。ホームでは終了を確認する（進行は自動保存済み）
let leaving = false;
function setupBackButton() {
  try { history.pushState({ eitango: 1 }, ''); } catch (e) { return; }
  addEventListener('popstate', async () => {
    if (leaving) return;
    const root = document.getElementById('modal-root');
    if (root && root.children.length) { root.replaceChildren(); try { history.pushState({ eitango: 1 }, ''); } catch (e) {} return; }
    if (view.name !== 'home') {
      const back = { word: 'words', import: 'words' }[view.name] || 'home';
      try { history.pushState({ eitango: 1 }, ''); } catch (e) {}
      if (view.name === 'play' && S.session && !S.session.finished) { await save('session'); toast('中断しました。ホームの「続きから」で再開できます'); }
      go(back, back === 'words' ? { q: view.q, filter: view.filter } : {});
      return;
    }
    try { history.pushState({ eitango: 1 }, ''); } catch (e) {}
    const ok = await confirmBox(['アプリを終了しますか？', '進行状況は自動保存されています。'], '終了する');
    if (ok) { leaving = true; try { history.go(-2); } catch (e) {} try { window.close(); } catch (e) {} }
  });
}

// 同梱パック：初回取得時に端末内DBへ保存（以後はオフラインでもDBから遊べる）
async function ensureBundledPacks() {
  try {
    const res = await fetch('data/index.json', { cache: 'no-cache' });
    if (!res.ok) return;
    const idx = await res.json();
    for (const f of idx.packs) {
      const pr = await fetch('data/' + f, { cache: 'no-cache' });
      if (!pr.ok) continue;
      const pack = await pr.json();
      const cur = S.packs.find((p) => p.packId === pack.packId);
      if (!cur || (pack.packVersion || 0) > (cur.packVersion || 0)) installPack(pack, 'bundled');
    }
    await save('packs', 'archive');
  } catch (e) {
    // オフライン：保存済みパックで続行
  }
}

function installPack(pack, origin) {
  const v = validatePack(pack);
  if (!v.ok) return v;
  const cur = S.packs.find((p) => p.packId === pack.packId);
  if (cur) {
    // 旧版の問題を保管（履歴は当時の版を参照できる）
    for (const old of cur.puzzles) {
      const nu = pack.puzzles.find((x) => x.id === old.id);
      if (!nu || nu.version !== old.version) S.archive[`${old.id}@${old.version}`] = old;
    }
    const paused = new Set(cur.puzzles.filter((q) => q.pausedInLibrary).map((q) => q.id));
    const puzzles = pack.puzzles.map((q) => paused.has(q.id) ? { ...q, pausedInLibrary: true } : q);
    S.packs = S.packs.map((p) => (p.packId === pack.packId ? { ...pack, puzzles, origin, installedAt: Date.now(), disabled: cur.disabled } : p));
  } else S.packs = [...S.packs, { ...pack, origin, installedAt: Date.now() }];
  return v;
}

function applySettings() {
  document.documentElement.style.setProperty('--fs', S.settings.fontScale);
  document.body.classList.toggle('reduce', !!S.settings.reduceMotion);
}

// ---------- 集計 ----------
function summary() {
  const st = wordStatuses(index, S.words, S.reports);
  const el = eligiblePuzzles(index, S.words, S.reports);
  const counts = { total: S.words.length, ready: 0, pending: 0, reviewing: 0, suspended: 0 };
  for (const w of S.words) counts[st[w.id].status]++;
  const byType = {};
  for (const t of TYPES) byType[t] = el.filter((p) => p.type === t).length;
  let senseCount = 0, due = 0;
  const now = Date.now();
  for (const w of S.words) {
    const ss = sensesForWord(w, index).filter((s) => !s.helper);
    senseCount += ss.length;
    for (const s of ss) if (isDue(S.progress[progKey(w.id, s.id)], now)) due++;
  }
  const allApproved = index.puzzles.filter((p) => p.status === 'approved' && !p.pausedInLibrary).length;
  const drafts = index.puzzles.filter((p) => p.status === 'draft' && !p.pausedInLibrary).length;
  return { st, el, counts, byType, senseCount, due, allApproved, drafts };
}

// ---------- 共通レイアウト ----------
function layout(title, body, { nav = true, headerRight = null } = {}) {
  if (geminiWorking) {
    title = 'Geminiで作問中';
    body = [h('div', { class: 'card', role: 'status', 'aria-live': 'polite', tabindex: -1, id: 'gemini-progress' },
      h('progress', { 'aria-label': 'Geminiからの回答を待っています' }),
      h('p', null, '例文と選択肢を作っています。完了すると下書きを確認できます。'))];
    nav = false;
    headerRight = null;
  }
  const tabs = [['home', 'ホーム'], ['words', '単語帳'], ['data', 'データ']];
  app.replaceChildren(...[
    h('header', { class: 'top' }, h('h1', null, title), headerRight),
    h('main', null, body),
    nav ? h('nav', { class: 'bottom', 'aria-label': 'メイン' }, h('div', { class: 'inner' }, tabs.map(([k, l]) =>
      h('button', { 'aria-current': view.name === k || (k === 'words' && ['word', 'import', 'drafts'].includes(view.name)) ? 'page' : null, onclick: () => go(k) }, l)))) : null,
  ].filter(Boolean));
  window.scrollTo(0, view.keepScroll ? window.scrollY : 0);
}
function go(name, extra = {}) { view = { name, ...extra }; render(); }
function actionBar(buttons) {
  app.appendChild(h('div', { class: 'actions' + (buttons.length === 1 ? ' one' : ' two') }, h('div', { class: 'inner' }, buttons)));
}
function dramaCtx() {
  return {
    S, view, save, go, toast, layout, actions: actionBar, rerender: () => { view.keepScroll = false; render(); },
    index, startPreview: (packId) => startRound(8, { packId }), importList: importBundledList,
  };
}

function render() {
  const fn = { drama: () => renderDrama(dramaCtx()), home: renderHome, play: renderPlay, results: renderResults, quiz: renderMeaningQuiz, words: renderWords, drafts: renderDraftList, word: renderWordDetail, import: renderImport, data: renderData }[view.name] || renderHome;
  fn();
}

// ---------- ホーム ----------
function renderHome() {
  const sm = summary();
  const sess = S.session && !S.session.finished ? S.session : null;
  const body = [];
  if (!db.persistent) body.push(h('div', { class: 'notice warn' }, 'この環境では端末内保存が使えないため、閉じると記録が消えます。'));
  if (sess) {
    body.push(h('div', { class: 'card' }, h('h2', null, '中断中のラウンド'),
      h('p', null, `${sess.pos + 1}/${sess.ids.length} 問目から再開できます（得点 ${sess.score}）。`),
      h('button', { class: 'primary big', onclick: () => go('play') }, '続きから')));
  }
  if (S.attempts.length) body.push(todayCard(sm));
  body.push(h('div', { class: 'card' },
    h('button', { class: 'primary big', onclick: () => startRound(8), disabled: !sm.el.length }, 'シャッフルで遊ぶ（8問）'),
    h('div', { style: { height: '.5rem' } }),
    h('button', { class: 'big', onclick: () => startRound(4), disabled: !sm.el.length }, '短く遊ぶ（4問）'),
    sess ? h('p', { class: 'muted small' }, '新しく始めると中断中のラウンドは終了扱いになります。') : null,
    !S.words.length ? h('p', { class: 'notice' }, 'まだ単語が登録されていません。単語帳 → 取り込み から登録してください。') : (!sm.el.length ? h('p', { class: 'notice' }, '出題可能な問題がありません。単語帳で下書きを作り、確認して出題に追加してください。') : null)));
  body.push(h('div', { class: 'card' },
    h('button', { class: 'big', onclick: startMeaningQuiz }, `単語の意味クイズ（4択・${MEANING_QUIZ_SIZE}問）`)));
  body.push(dramaHomeCard(dramaCtx()));
  body.push(h('div', { class: 'card' }, h('h2', null, '単語の状況'),
    h('div', { class: 'stats' },
      stat('登録語数', sm.counts.total), stat('出題可能語数', sm.counts.ready),
      stat('問題作成待ち', sm.counts.pending), stat('問題確認中', sm.counts.reviewing),
      stat('用法数（出題可能語）', sm.senseCount), stat('復習期限の用法', sm.due)),
    h('details', null, h('summary', { class: 'small' }, '形式別の出題可能な問題'),
    h('table', { class: 'mini' }, TYPES.map((t) => h('tr', null, h('td', null, TYPE_LABEL[t]), h('td', null, `${sm.byType[t]} 問`), h('td', null, sm.byType[t] < 2 ? h('span', { class: 'badge pending' }, '不足') : '')))),
    sm.drafts ? h('p', { class: 'muted small' }, `未確認（出題対象外）の問題：${sm.drafts} 問`) : null)));
  layout('英単語シャッフルパズル', body);
}
const DAILY_GOAL = 8;
const dayKey = (t) => { const d = new Date(t); return d.getFullYear() * 10000 + (d.getMonth() + 1) * 100 + d.getDate(); };
// 連続日数・今日解いた数・自己ベスト（パズルの試行記録と得点記録から計算。保存データは増やさない）
function playStats() {
  const days = new Set(S.attempts.map((a) => dayKey(a.at)));
  const d = new Date(); d.setHours(12, 0, 0, 0);
  const playedToday = days.has(dayKey(d));
  if (!playedToday) d.setDate(d.getDate() - 1);
  let streak = 0;
  while (days.has(dayKey(d))) { streak++; d.setDate(d.getDate() - 1); }
  const start = new Date(); start.setHours(0, 0, 0, 0);
  const today = S.attempts.filter((a) => a.at >= start.getTime());
  const rounds = S.scoreLog.filter((x) => !x.practice && x.n === 8);
  return { streak, playedToday, today: today.length, best: rounds.reduce((m, x) => Math.max(m, x.score), 0) };
}
function todayCard(sm) {
  const ps = playStats();
  const pct = Math.min(100, Math.round((ps.today / DAILY_GOAL) * 100));
  const msg = ps.today >= DAILY_GOAL ? '今日の目標達成！'
    : ps.playedToday ? `あと ${DAILY_GOAL - ps.today} 問で今日の目標です。` : ps.streak ? `今日1問解くと ${ps.streak + 1} 日連続になります。` : '今日の1ラウンドを始めましょう。';
  return h('div', { class: 'card', 'aria-label': '今日の記録' },
    h('div', { class: 'today' },
      stat(ps.playedToday ? '連続日数' : '連続（今日まだ）', `${ps.streak} 日`),
      stat('今日解いた問題', `${ps.today} / ${DAILY_GOAL}`),
      stat('復習期限', `${sm.due} 用法`)),
    h('div', { class: 'meter', role: 'progressbar', 'aria-label': '今日の目標', 'aria-valuemin': 0, 'aria-valuemax': DAILY_GOAL, 'aria-valuenow': Math.min(ps.today, DAILY_GOAL) }, h('span', { style: { width: pct + '%' } })),
    h('p', { class: 'small muted' }, msg, sm.due ? ' 期限の来た用法は「シャッフルで遊ぶ」で多めに出ます。' : '', ps.best ? `　8問の自己ベスト ${ps.best} 点` : ''));
}
const stat = (label, n) => h('div', { class: 'stat' }, h('span', { class: 'small muted' }, label), h('b', null, String(n)));

function startMeaningQuiz() {
  const questions = buildMeaningQuiz(index, S.words, S.reports, newSeed());
  if (!questions.length) { toast('4択クイズに使える単語と意味が足りません。'); return; }
  go('quiz', { questions, answers: [], pos: 0 });
  app.querySelector('main h2').focus();
}

function renderMeaningQuiz() {
  const { questions, answers, pos } = view;
  const question = questions[pos];
  const home = h('button', { onclick: () => go('home') }, 'ホーム');
  if (!question) {
    const correct = questions.filter(({ answer }, i) => answer === answers[i]).length;
    layout('単語の意味クイズ', h('section', { class: 'card' },
      h('h2', { tabindex: -1 }, `${questions.length}問中 ${correct}問正解`),
      h('ul', { class: 'plain' }, questions.map(({ word, answer }, i) =>
        h('li', null, answers[i] === answer ? '正解　' : '不正解　', h('b', { lang: 'en' }, word), ` — ${answer}`))),
      h('button', { class: 'primary big', onclick: startMeaningQuiz }, 'もう一度遊ぶ')), { nav: false, headerRight: home });
    return;
  }

  const { word, answer, options } = question;
  const selected = answers[pos];
  const answered = selected !== undefined;
  const correct = selected === answer;
  const next = h('button', { class: 'primary big', onclick: () => {
    view.pos++;
    renderMeaningQuiz();
    app.querySelector('main h2').focus();
  } }, pos + 1 === questions.length ? '結果を見る' : '次の問題へ');
  layout('単語の意味クイズ', h('section', { class: 'card' },
    h('p', { class: 'progress' }, `${pos + 1} / ${questions.length} 問`),
    h('div', { class: 'row' }, h('h2', { lang: 'en', tabindex: -1, class: 'grow' }, word), speakButton(word, '発音')),
    h('p', { class: 'rule' }, 'この単語の意味を選んでください。'),
    h('div', { class: 'tray' }, options.map((option) => h('button', {
      disabled: answered,
      class: option === selected ? 'chosen' : '',
      onclick: () => {
        answers[pos] = option;
        renderMeaningQuiz();
        app.querySelector('.feedback').focus();
      },
    }, option))),
    answered ? h('p', { class: `feedback ${correct ? 'ok' : 'ng'}`, tabindex: -1 },
      correct ? `正解！ ${answer}` : `不正解。正解は「${answer}」です。`) : null,
    answered ? next : null), { nav: false, headerRight: home });
}

async function startRound(size, opts = {}) {
  if (S.session && !S.session.finished) {
    const ok = await confirmBox('中断中のラウンドを終了して新しく始めますか？（ここまでの記録は保存済みです）', '新しく始める');
    if (!ok) return;
    S.session.finished = true;
  }
  const seed = opts.seed ?? newSeed();
  const eligible = eligiblePuzzles(index, S.words, S.reports).filter((p) => !opts.packId || p.packId === opts.packId);
  // 最近出た問題（直近2ラウンド・24時間以内）は、在庫が足りるあいだは出さない。予習パズル（固定の8問）は対象外
  const recent = opts.packId ? null : recentPuzzleIds({ attempts: S.attempts, lastSession: S.session, now: Date.now() });
  const round = buildRound({ eligible, size, progress: S.progress, now: Date.now(), seed, words: S.words, recent });
  if (!round.ids.length) { toast(opts.packId ? '予習問題の単語が単語帳にありません。先に単語を追加してください' : '出題できる問題がありません'); return; }
  S.session = {
    id: 's' + Date.now().toString(36), seed, size, ids: round.ids, notices: round.notices, pos: 0, states: {}, results: {},
    score: 0, applied: [], startedAt: Date.now(), finished: false, packId: opts.packId || null, versions: Object.fromEntries(round.ids.map((id) => [id, index.puzzles.find((p) => p.id === id).version])),
  };
  await save('session');
  go('play');
}

// ---------- プレイ ----------
function sessionPuzzle(session, id) {
  const version = session.versions?.[id];
  const current = index.puzzles.find((p) => p.id === id);
  if (version == null || current?.version === version) return current;
  return S.archive[`${id}@${version}`] || current;
}

function currentPuzzle() {
  return sessionPuzzle(S.session, S.session.ids[S.session.pos]);
}

function renderPlay() {
  const sess = S.session;
  if (!sess || sess.finished) return go('home');
  const p = currentPuzzle();
  if (!p) {
    // 問題が削除された：飛ばす
    sess.pos++;
    if (sess.pos >= sess.ids.length) return finishRound();
    return renderPlay();
  }
  if (!sess.states[p.id]) { sess.states[p.id] = initState(p, sess.seed, S.settings); save('session'); }
  const st = sess.states[p.id];
  const update = (patch) => {
    Object.assign(st, patch);
    save('session');
    view.keepScroll = true;
    renderPlay();
    view.keepScroll = false;
  };
  const ctx = { update, settings: S.settings, reduceDrag: S.settings.reduceDrag };
  const body = [];
  if (sess.pos === 0 && sess.notices.length && !st.judgeCount && !st.done) {
    body.push(h('div', { class: 'notice' }, h('b', null, 'ラウンドの調整：'), h('ul', null, sess.notices.map((n) => h('li', null, n)))));
  }
  body.push(h('div', { class: 'ptop' }, h('span', { class: 'progress' }, `${sess.pos + 1} / ${sess.ids.length}`), h('span', { class: 'ptype' }, TYPE_LABEL[p.type]), h('span', { class: 'muted small' }, `得点 ${sess.score}`)));
  body.push(h('p', { class: 'rule' }, RULES[p.type]));
  body.push(renderBoard(p, st, ctx));
  for (const t of st.hintsShown) body.push(h('div', { class: 'hintbox' }, '💡 ', t));
  if (st.feedback) body.push(h('div', { class: 'feedback ' + (st.feedback.ok ? 'ok' : 'ng'), role: 'alert' }, st.feedback.ok ? '○ ' : '✕ ', st.feedback.text));
  if (st.done) body.push(explanationView(p, st));
  const header = h('button', { onclick: suspendRound, 'aria-label': 'ラウンドを中断してホームへ' }, '中断');
  layout('パズル', body, { nav: false, headerRight: header });
  app.appendChild(st.done
    ? h('div', { class: 'actions two' }, h('div', { class: 'inner' },
        h('button', { onclick: () => reportPuzzle(p) }, '問題を報告'),
        h('button', { class: 'primary', onclick: nextPuzzle }, sess.pos + 1 >= sess.ids.length ? '結果を見る' : '次の問題へ')))
    : h('div', { class: 'actions' }, h('div', { class: 'inner' },
        h('button', { onclick: () => useHint(p, st, update) }, 'ヒント'),
        h('button', { onclick: () => undo(p, st, update), disabled: !canUndo(p, st) }, '戻す'),
        h('button', { onclick: () => skip(p, st) }, st.wrongJudges ? '答え' : 'スキップ'),
        h('button', { class: 'primary', onclick: () => doJudge(p, st, update), disabled: !canJudge(p, st) }, '判定'))));
}

function canUndo(p, s) {
  if (p.type === 'route') return s.path.length > 0;
  if (p.type === 'common') return !!s.selected;
  if (p.type === 'swap') return s.moves > 0;
  if (p.type === 'dialogue') return s.placement.some((x) => x);
  return false;
}
function undo(p, s, update) {
  if (p.type === 'route') return update({ path: s.path.slice(0, -1), feedback: null });
  if (p.type === 'common') return update({ selected: null, feedback: null });
  if (p.type === 'swap') return update({ placement: s.initial.slice(), selected: null, feedback: null });
  if (p.type === 'dialogue') return update({ placement: s.placement.map(() => null), selected: null, feedback: null });
}
function canJudge(p, s) {
  if (p.type === 'common') return !!s.selected;
  if (p.type === 'route') return s.path.length === p.conditions.length;
  if (p.type === 'dialogue') return s.placement.every((x) => x);
  return true;
}
function useHint(p, s, update) {
  const hint = nextHint(p, s, S.settings);
  if (hint.none) return toast(hint.text);
  update({ hintsUsed: s.hintsUsed + 1, hintsShown: [...s.hintsShown, hint.text], ...(hint.patch || {}) });
}

const ROUTE_REASON = {
  condition_mismatch: (st) => `${st + 1}枚目のカードが条件${st + 1}に合っていません。`,
  not_reach_goal: () => '最後のカードから G に進めません。',
  too_short: () => 'カードの枚数が足りません。',
  too_long: () => 'カードが多すぎます。',
  not_adjacent: () => '隣り合っていないカードがあります。',
  revisit: () => '同じカードは2回通れません。',
};

async function doJudge(p, s, update) {
  const r = judge(p, s);
  if (r.incomplete) return toast('まだすべて配置されていません');
  const ans = answerOf(p, s);
  const patch = { judgeCount: s.judgeCount + 1, lastAnswer: ans };
  if (s.firstAnswer == null) patch.firstAnswer = ans;
  if (r.correct) {
    Object.assign(s, patch);
    await finalize(p, s, false);
    return;
  }
  patch.wrongJudges = s.wrongJudges + 1;
  patch.lastWrong = p.type === 'common' ? s.selected : p.type === 'route' ? null : s.placement.slice();
  let text = 'まだ成立していません。';
  if (p.type === 'common') text = `「${s.selected}」は3文すべてには入りません。`;
  if (p.type === 'swap' || p.type === 'dialogue') text = `${r.wrongCount}か所が合っていません。`;
  if (p.type === 'route') { text = (ROUTE_REASON[r.reason] || (() => '条件を満たしていません。'))(r.step); patch.lastWrongReason = text; }
  patch.feedback = { ok: false, text: text + ' もう一度どうぞ。' };
  buzz([15, 60, 15]);
  update(patch);
}

async function skip(p, s) {
  const ok = await confirmBox(s.wrongJudges ? '答えと解説を表示しますか？' : 'この問題をスキップして答えを見ますか？', '表示する');
  if (!ok) return;
  s.skipped = true;
  await finalize(p, s, true);
}

// 1問の確定：得点、習得記録、試行記録
async function finalize(p, s, skipped) {
  const sess = S.session;
  const solved = !skipped;
  const outcome = classify({ skipped, wrongJudges: s.wrongJudges, hintsUsed: s.hintsUsed, solved });
  let pts = 0;
  const parts = [];
  if (solved) {
    pts += 100; parts.push('クリア100');
    if (!s.hintsUsed) { pts += 50; parts.push('ヒントなし50'); }
    if (s.wrongJudges === 0) { pts += 50; parts.push('初回判定成功50'); }
    if (p.type === 'swap' && s.moves <= minSwaps(p, s.initial)) { pts += 20; parts.push('最短手数20'); }
  }
  sess.score += pts;
  // 習得記録の対象：登録語に属する用法のみ（補助語は記録しない）
  const entries = [];
  for (const sid of p.senseIds) {
    const sense = index.senses[sid];
    if (!sense || sense.helper) continue;
    const w = matchWord(sense.word, S.words, !!index.caseSensitive[sense.word]);
    if (!w) continue;
    entries.push({ wordId: w.id, senseId: sid, direct: (p.directSenseIds || []).includes(sid) });
  }
  const applied = new Set(sess.applied);
  const now = Date.now();
  const res = applyOutcome(S.progress, { entries, outcome, contextIds: p.contextIds || [], now, sessionId: sess.id, puzzleId: p.id, puzzleType: p.type, appliedInSession: applied });
  S.progress = res.progress;
  sess.applied = [...applied];
  S.attempts.push({
    puzzleId: p.id, version: p.version, sessionId: sess.id, type: p.type, firstAnswer: s.firstAnswer, lastAnswer: s.lastAnswer ?? answerOf(p, s),
    hintsUsed: s.hintsUsed, judgeCount: s.judgeCount, wrongJudges: s.wrongJudges, skipped, outcome, contextIds: p.contextIds || [],
    startedAt: s.startedAt, at: now, durationMs: now - s.startedAt, points: pts,
  });
  if (S.attempts.length > 5000) S.attempts = S.attempts.slice(-5000);
  sess.results[p.id] = { outcome, pts, parts, changes: res.changes };
  s.done = true; s.outcome = outcome;
  s.feedback = solved ? { ok: true, text: `正解！ +${pts}点（${parts.join('・')}）` } : null;
  if (solved) buzz(30);
  await save('session', 'progress', 'attempts');
  view.keepScroll = false;
  renderPlay();
  setTimeout(() => document.querySelector('.explain')?.scrollIntoView({ behavior: S.settings.reduceMotion ? 'auto' : 'smooth', block: 'start' }), 30);
}

const OUTCOME_LABEL = { clean: 'ヒントなし正解', hint: 'ヒントあり正解', wrong: '誤答あり', skip: 'スキップ' };
const WRONG_ANSWER_REASONS = ['単語を覚えていない', '知らない意味があった', '意味の覚え間違い', '単語の見間違い'];
const EFFECT_LABEL = { advance: '復習段階UP', same_day: '同日のため段階据え置き', same_context: '同じ例文のため据え置き', demote: '段階を1つ戻し翌日に復習', tomorrow: '段階据え置き・翌日に復習', retry_in_round: '同じラウンド・再挑戦のため記録のみ', aux: '補助記録（複数用法の問題）' };

function explanationView(p, s) {
  const att = S.session.results[p.id];
  const cls = s.outcome === 'skip' ? 'skipped' : s.outcome === 'wrong' ? 'wrong' : '';
  const flag = s.misjudge;
  return h('section', { class: 'explain ' + cls, 'aria-label': '解説' },
    h('h3', null, s.outcome === 'skip' ? '答えと解説' : '解説', ' ', h('span', { class: 'badge' }, OUTCOME_LABEL[s.outcome])),
    solutionView(p),
    h('p', null, p.explanation),
    wrongDiffView(p, s),
    att && att.changes.length ? h('details', null, h('summary', { class: 'small' }, '学習記録への反映'), h('ul', { class: 'small' }, att.changes.map((c) => h('li', null, `${index.senses[c.senseId]?.word} ／ ${index.senses[c.senseId]?.gloss}：${EFFECT_LABEL[c.effect] || c.effect}`)))) : null,
    s.wrongJudges ? h('div', { class: 'row small' }, '間違いの理由（任意）：',
      WRONG_ANSWER_REASONS.map((l) => h('button', { class: flag === l ? 'chosen' : '', onclick: () => {
        s.misjudge = l;
        const a = [...S.attempts].reverse().find((x) => x.puzzleId === p.id && x.sessionId === S.session.id);
        if (a) a.selfReport = l;
        save('session', 'attempts'); view.keepScroll = true; renderPlay(); view.keepScroll = false;
      } }, l))) : null);
}

async function reportPuzzle(p) {
  const reasons = ['英文が不自然', '答えが複数ありそう', '解説・意味が誤り', '難しすぎる/易しすぎる', 'その他'];
  let picked = reasons[0];
  const sel = h('select', { onchange: (e) => (picked = e.target.value) }, reasons.map((r) => h('option', null, r)));
  const ok = await modal(h('div', null, h('h2', null, '問題を報告'), h('p', { class: 'small' }, '報告した問題は出題を停止します（データ管理から再開できます）。'), sel), [
    { label: 'キャンセル', value: false }, { label: '報告して停止', value: true, class: 'danger' }]);
  if (!ok) return;
  S.reports[p.id] = { suspended: true, reason: picked, at: Date.now(), version: p.version };
  await save('reports');
  toast('この問題の出題を停止しました');
}

async function nextPuzzle() {
  const sess = S.session;
  sess.pos++;
  if (sess.pos >= sess.ids.length) return finishRound();
  renderPlay(); // 盤面状態を作ってから保存（renderPlay 内で保存される）
}
async function suspendRound() {
  await save('session');
  toast('中断しました。ホームの「続きから」で再開できます');
  go('home');
}
async function finishRound() {
  const sess = S.session;
  sess.finished = true;
  sess.finishedAt = Date.now();
  S.scoreLog.push({ sessionId: sess.id, seed: sess.seed, score: sess.score, n: sess.ids.length, at: sess.finishedAt, ...(sess.practice ? { practice: true } : {}) });
  await save('session', 'scoreLog');
  go('results');
}

// ---------- 結果 ----------
function renderResults() {
  const sess = S.session;
  if (!sess) return go('home');
  const rows = sess.ids.map((id) => {
    const p = sessionPuzzle(sess, id);
    return { p, r: sess.results[id] };
  }).filter((x) => x.p);
  const touched = {};
  for (const { r } of rows) for (const c of r?.changes || []) {
    touched[c.key] = touched[c.key] || { senseId: c.senseId, effects: [] };
    touched[c.key].effects.push(c);
  }
  const retry = rows.filter(({ r }) => r && r.outcome !== 'clean');
  const solved = rows.filter(({ r }) => r && r.outcome !== 'skip').length;
  const clean = rows.filter(({ r }) => r?.outcome === 'clean').length;
  // 自己ベスト：今回より前の通常8問ラウンドと比べる
  const prevBest = S.scoreLog.filter((x) => !x.practice && x.n === 8 && x.sessionId !== sess.id).reduce((m, x) => Math.max(m, x.score), 0);
  const isBest = !sess.practice && sess.ids.length === 8 && sess.score > 0 && sess.score > prevBest;
  const entries = Object.entries(touched);
  const senseLine = ([k, t]) => {
    const sense = index.senses[t.senseId];
    const rec = S.progress[k];
    const direct = t.effects.some((e) => e.direct);
    return h('li', null, h('b', { lang: 'en' }, sense?.word), ' ', sense?.gloss, h('div', { class: 'small muted' },
      direct ? `復習段階：${STAGE_LABEL[rec?.stage || 0]}　次回 ${fmtDate(rec?.due)}　${[...new Set(t.effects.filter((e) => e.direct).map((e) => EFFECT_LABEL[e.effect]))].join(' / ')}` : '補助記録（段階は変わりません）'));
  };
  const directOnes = entries.filter(([, t]) => t.effects.some((e) => e.direct));
  const auxOnes = entries.filter(([, t]) => !t.effects.some((e) => e.direct));
  const body = [
    h('div', { class: 'card' },
      h('h2', null, sess.practice ? '解き直しの結果' : `得点 ${sess.score}`, isBest ? h('span', { class: 'best' }, '自己ベスト更新！') : null),
      h('p', null, h('b', null, `${rows.length} 問中 ${solved} 問正解`), `（ヒントなし一発正解 ${clean} 問）`),
      h('p', { class: 'muted small' }, sess.practice ? '解き直しは記録だけ残り、復習段階・自己ベストには入りません。　' : prevBest && !isBest ? `自己ベスト ${prevBest} 点　` : '', `シード ${sess.seed}（不具合時の再現用）`),
      h('table', { class: 'mini' }, rows.map(({ p, r }) => h('tr', null, h('td', null, TYPE_LABEL[p.type]), h('td', { lang: 'en' }, p.targetWords.join(', ')), h('td', null, r ? OUTCOME_LABEL[r.outcome] : '未回答'), h('td', null, r ? `${r.pts}点` : ''))))),
    retry.length ? h('div', { class: 'card' }, h('h2', null, '再挑戦候補'),
      h('p', { class: 'small muted' }, `ヒント・誤答・スキップのあった問題：${[...new Set(retry.flatMap(({ p }) => p.targetWords))].join(', ')}。解き直しは記録だけ残り、復習段階は動きません（答えを見た直後のため）。`),
      h('button', { class: 'big', onclick: () => startRetry(sess, retry.map(({ p }) => p.id)) }, `この問題を解き直す（${retry.length}問）`)) : null,
    h('div', { class: 'card' }, h('h2', null, '今回触れた意味'),
      entries.length ? [
        directOnes.length ? h('ul', { class: 'plain' }, directOnes.map(senseLine)) : h('p', { class: 'small muted' }, '復習段階が動く用法はありませんでした。'),
        auxOnes.length ? h('details', null, h('summary', { class: 'small' }, `補助記録だけの用法（${auxOnes.length}）`), h('ul', { class: 'plain' }, auxOnes.map(senseLine))) : null,
      ] : h('p', { class: 'muted' }, '登録語の用法はありませんでした。')),
    h('button', { class: 'primary big', onclick: () => startRound(sess.practice ? 8 : sess.size) }, sess.practice ? '新しいラウンドを遊ぶ（8問）' : 'もう一度遊ぶ'),
    h('div', { style: { height: '.5rem' } }),
    h('button', { class: 'big', onclick: () => go('home') }, 'ホームへ'),
  ];
  layout('結果', body);
}

// 再挑戦候補だけの解き直し。元のラウンドで記録した用法は「同じラウンドの再挑戦」と同じ扱いにして、段階を動かさない
async function startRetry(prev, ids) {
  const keys = new Set(prev.applied || []);
  for (const id of ids) for (const c of prev.results[id]?.changes || []) keys.add(c.key);
  const versions = Object.fromEntries(ids.map((id) => [id, prev.versions?.[id] ?? sessionPuzzle(prev, id)?.version]));
  S.session = {
    id: 's' + Date.now().toString(36), seed: newSeed(), size: ids.length, ids, notices: [], pos: 0, states: {}, results: {},
    score: 0, applied: [...keys], startedAt: Date.now(), finished: false, packId: null, practice: true, retryOf: prev.id, versions,
  };
  await save('session');
  go('play');
}

// ---------- 単語帳 ----------
function reviewableDrafts() {
  const registered = new Set(S.words.map((w) => w.text));
  return S.packs.flatMap((collection) => collection.origin === 'bundled' || collection.disabled ? [] :
    collection.puzzles.filter((q) => q.type === 'common' && q.status === 'draft' && !q.pausedInLibrary
      && q.targetWords.some((word) => registered.has(word))).map((puzzle) => ({ collection, puzzle })));
}

function wordDrafts(word) {
  return reviewableDrafts().filter(({ puzzle }) => puzzle.targetWords.includes(word.text));
}

function visibleDrafts() {
  const ids = view.draftIds ? new Set(view.draftIds) : null;
  return reviewableDrafts().filter(({ puzzle }) => !ids || ids.has(puzzle.id));
}

async function generateGemini(words) {
  if (geminiBusy || !words.length) return;
  geminiBusy = true;
  let remember = false;
  try {
    const consent = `登録済みの英語と意味をGeminiに送って下書きを作ります：${words.map((w) => w.text).join('、')}`;
    geminiToken ||= savedGeminiToken();
    const token = geminiToken ? null : h('input', { type: 'password', autocomplete: 'off', 'aria-label': '作問アクセスコード' });
    const keep = h('input', { type: 'checkbox' });
    if (!(await modal(h('div', null, h('p', null, consent),
      token ? h('label', null, '作問アクセスコード', token) : null,
      token ? h('label', { class: 'chk' }, keep, 'この端末にアクセスコードを保存する') : null), [
      { label: 'キャンセル', value: false },
      { label: '下書きを作る', value: true, class: 'primary' },
    ]))) return;
    if (token) {
      if (!token.value.trim()) throw new Error('作問アクセスコードを入力してください。');
      geminiToken = token.value.trim();
      remember = keep.checked;
    }
    const tokenUsed = geminiToken;
    const expression = words.length === 1 && needsGeminiAnswer(words[0].text);
    let automatic = expression;
    let payload = words.map((w) => ({ word: w.text, note: (w.note || '').slice(0, 500) }));
    const requestDraft = (url, data) => fetch(url, {
      redirect: 'error', credentials: 'omit',
      method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${tokenUsed}` },
      body: JSON.stringify(data), signal: AbortSignal.timeout(45000),
    });
    geminiWorking = true;
    render();
    document.getElementById('gemini-progress')?.focus();
    const expressionUrl = new URL(GEMINI_DRAFTS_URL);
    expressionUrl.searchParams.set('mode', 'expression');
    if (expression) {
      const probe = await fetch(expressionUrl.href, {
        redirect: 'error', credentials: 'omit', cache: 'no-store', signal: AbortSignal.timeout(8000),
      });
      if (probe.status !== 204) {
        const answer = suggestedGeminiAnswer(words[0].text);
        if (!answer) throw new Error('この英文から作問するには、作問サーバーの更新が必要です。');
        automatic = false;
        payload = [{ word: answer, note: `元の英文：${words[0].text}\n登録済みの意味：${payload[0].note}`.slice(0, 500) }];
      }
    }
    const res = await requestDraft(automatic ? expressionUrl.href : GEMINI_DRAFTS_URL, payload);
    if (res.status === 401) {
      forgetGeminiToken();
      throw new Error('作問アクセスコードが無効です。もう一度入力してください。');
    }
    if (!res.ok) throw new Error(`作問サーバーが応答しました（HTTP ${res.status}）`);
    const result = await res.json();
    if (!Array.isArray(result) || result.length !== words.length) throw new Error('作問の回答件数が一致しません。');
    if (geminiToken !== tokenUsed || words.some((w) => !S.words.some((x) => x.id === w.id && x.text === w.text))) {
      throw new Error('作問中に対象の単語帳が変更されました。');
    }
    if (remember && geminiToken === tokenUsed) {
      try {
        localStorage.setItem(GEMINI_ACCESS_KEY, tokenUsed);
      } catch {
        toast('このブラウザではアクセスコードを保存できません。');
      }
    }
    const drafts = [];
    const errors = [];
    words.forEach((w, i) => {
      try {
        const answer = automatic && typeof result[i]?.word === 'string' ? result[i].word.trim() : payload[i].word;
        if (automatic && (answer.length > 80 || !/^[a-z][a-z0-9'’ -]*$/i.test(answer)
          || answer.toLowerCase() === w.text.trim().replace(/[.!?]+$/, '').toLowerCase())) {
          throw new Error('元の英文から空欄にする英語表現を選べませんでした。');
        }
        drafts.push(makeGeminiDraft(w, result[i], sensesForWord(w, index), newSeed, answer));
      } catch (e) {
        errors.push(e.message);
      }
    });
    if (drafts.length) {
      await storeProblemLibrary(mergeProblemLibrary(S.packs, drafts, S.archive));
      if (words.length > 1) {
        geminiWorking = false;
        go('drafts', { draftIds: drafts.flatMap((pack) => pack.puzzles.map((q) => q.id)) });
      }
    }
    if (errors.length) {
      geminiWorking = false;
      render();
      await modal(h('div', null, h('p', null, drafts.length ? `${drafts.length}問の下書きを保存しました。` : '下書きを作成できませんでした。'),
        errors.map((message) => h('p', null, message))), [{ label: '閉じる', value: true, class: 'primary' }]);
    } else {
      toast(`下書き ${drafts.length} 問を保存しました。`);
    }
  } catch (e) {
    if (remember) geminiToken = '';
    toast(e.message || '作問できませんでした。');
  } finally {
    geminiBusy = false;
    if (geminiWorking) {
      geminiWorking = false;
      render();
      document.getElementById('gemini-review')?.focus();
    }
  }
}

async function storeProblemLibrary({ packs, archive = S.archive }) {
  await db.putMany({ packs, archive });
  Object.assign(S, { packs, archive });
  reindex();
}

async function reviewDrafts(entries, approved) {
  if (geminiBusy || !entries.length) return;
  geminiBusy = true;
  const currentView = view;
  try {
    const changes = new Map();
    for (const { collection, puzzle } of entries) {
      if (!S.packs.includes(collection) || !collection.puzzles.includes(puzzle) || puzzle.status !== 'draft') {
        throw new Error('下書きが更新されました。もう一度確認してください。');
      }
      if (!changes.has(collection)) changes.set(collection, new Map());
      changes.get(collection).set(puzzle, {
        ...puzzle, status: approved ? 'approved' : 'rejected', review: { reviewer: '単語帳ユーザー' },
      });
    }
    for (const [collection, reviewed] of changes) {
      if (!validatePack({ ...collection, puzzles: [...reviewed.values()] }).ok) {
        throw new Error('追加できない下書きが含まれています。個別に確認してください。');
      }
    }
    const packs = S.packs.map((collection) => {
      const reviewed = changes.get(collection);
      return reviewed ? { ...collection, puzzles: collection.puzzles.map((q) => reviewed.get(q) || q) } : collection;
    });
    await storeProblemLibrary({ packs });
    if (view === currentView) {
      if (approved && (view.name === 'word' || !visibleDrafts().length)) go('words');
      else render();
    }
    if (approved) toast(`${entries.length}問を出題に追加しました。`);
    else toast('下書きを見送りました。');
  } catch (e) {
    toast(e.message || '下書きの更新に失敗しました。');
  } finally {
    geminiBusy = false;
  }
}

function renderGeminiDraft(entry, showTitle = false) {
  const { collection, puzzle } = entry;
  const contexts = (puzzle.contextIds || []).map((id) => collection.contexts.find((c) => c.id === id)).filter(Boolean);
  return h('div', { class: 'card' },
    showTitle ? h('h2', null, puzzle.targetWords.join('、')) : null,
    h('ul', null, contexts.length ? contexts.map((c) => h('li', null, c.en, ' ／ ', c.ja))
      : puzzle.sentences.map((sentence) => h('li', null, sentence.text))),
    h('p', null, '選択肢：', puzzle.options.join(' ・ ')),
    h('p', null, '正解：', puzzle.answers[0], ' ／ ', puzzle.explanation),
    h('div', { class: 'row' },
      h('button', { class: 'primary', onclick: () => reviewDrafts([entry], true) }, '出題に追加'),
      h('button', { onclick: () => reviewDrafts([entry], false) }, '見送る')));
}

function renderDraftList() {
  const drafts = visibleDrafts();
  layout('下書きの確認', [
    drafts.length ? h('p', null, view.draftIds ? `今回作成した下書き ${drafts.length} 問` : `未確認の下書き ${drafts.length} 問`)
      : h('p', null, '確認待ちの下書きはありません。'),
    ...drafts.map((entry) => renderGeminiDraft(entry, true)),
  ], { nav: !drafts.length, headerRight: h('button', { onclick: () => go('words') }, '単語帳へ') });
  if (drafts.length > 1) {
    actionBar([h('button', { class: 'primary', onclick: () => reviewDrafts(drafts, true) },
      `表示中の${drafts.length}問をまとめて出題に追加`)]);
  }
}

function renderWords() {
  const st = wordStatuses(index, S.words, S.reports);
  const q = (view.q || '').toLowerCase();
  const filter = view.filter || 'all';
  const list = S.words.filter((w) => (!q || w.text.toLowerCase().includes(q) || (w.note || '').toLowerCase().includes(q)) && (filter === 'all' || st[w.id].status === filter));
  const search = h('input', { type: 'search', placeholder: '検索（英語・意味）', value: view.q || '', 'aria-label': '検索', oninput: (e) => { view.q = e.target.value; clearTimeout(view._t); view._t = setTimeout(() => { renderWords(); const el = document.querySelector('input[type=search]'); el.focus(); el.setSelectionRange(el.value.length, el.value.length); }, 250); } });
  const chips = [['all', 'すべて'], ['ready', '出題可能'], ['reviewing', '確認中'], ['pending', '作成待ち'], ['suspended', '停止中']];
  const totalDrafts = reviewableDrafts().length;
  const pending = list.filter((w) => !w.suspended && !needsGeminiAnswer(w.text) && st[w.id].status === 'pending').slice(0, 5);
  const body = [
    totalDrafts ? h('button', { class: 'primary big', onclick: () => go('drafts') }, `下書きを確認（${totalDrafts}問）`) : null,
    pending.length ? h('button', { onclick: () => generateGemini(pending) }, `作問待ちの先頭${pending.length}語をGeminiで作問`) : null,
    h('div', { class: 'row' }, h('button', { class: 'primary', onclick: () => go('import') }, '単語を追加'), h('span', { class: 'muted small grow' }, `${S.words.length} / ${WORD_LIMIT} 語`)),
    h('div', { style: { margin: '.6rem 0' } }, search),
    h('div', { class: 'row', role: 'group', 'aria-label': '絞り込み' }, chips.map(([k, l]) => h('button', { class: filter === k ? 'chosen' : '', onclick: () => go('words', { q: view.q, filter: k }) }, l))),
    h('ul', { class: 'plain' }, list.slice(0, 400).map((w) => h('li', null, h('button', { style: { width: '100%', textAlign: 'left', border: 0, background: 'none' }, onclick: () => go('word', { id: w.id, q: view.q, filter }) },
      h('div', { class: 'row' }, h('b', { class: 'grow' }, w.text), h('span', { class: 'badge ' + st[w.id].status }, WORD_STATUS_LABEL[st[w.id].status])),
      w.note ? h('div', { class: 'muted small' }, w.note.slice(0, 60)) : null)))),
    list.length > 400 ? h('p', { class: 'muted small' }, '先頭400件を表示しています。検索で絞り込んでください。') : null,
  ];
  layout('単語帳', body);
}

function renderWordDetail() {
  const w = S.words.find((x) => x.id === view.id);
  if (!w) return go('words');
  const st = wordStatuses(index, S.words, S.reports)[w.id];
  const senses = sensesForWord(w, index).filter((s) => !s.helper);
  const drafts = wordDrafts(w);
  const note = h('textarea', { 'aria-label': '意味' }, w.note || '');
  note.value = w.note || '';
  const pri = h('select', { 'aria-label': '優先度' }, [1, 2, 3].map((n) => h('option', { value: n, selected: w.priority === n }, `優先度 ${n}${n === 3 ? '（高）' : n === 1 ? '（低）' : ''}`)));
  const update = h('button', { disabled: true, hidden: true, onclick: async () => {
    const revised = { ...w, note: note.value, priority: Number(pri.value), updatedAt: Date.now() };
    update.disabled = true;
    try {
      await db.putMany({ words: S.words.map((entry) => entry === w ? revised : entry) });
      Object.assign(w, revised);
      renderWordDetail();
      toast('単語の情報を更新しました。');
    } catch {
      update.disabled = false;
      toast('更新できませんでした。');
    }
  } }, '更新');
  const edit = h('div', { hidden: true }, h('label', null, '意味', note), h('label', null, '優先度', pri), update);
  const toggleEdit = h('button', { onclick: () => {
    edit.hidden = !edit.hidden;
    toggleEdit.textContent = edit.hidden ? '編集' : '編集を閉じる';
    authorButton.disabled = !edit.hidden;
    if (!edit.hidden) note.focus();
  } }, '編集');
  const authorButton = h('button', { class: 'primary big', style: { width: '100%' },
    onclick: () => generateGemini([w]) }, 'Geminiで下書きを作る');
  function checkDirty() {
    update.hidden = note.value === (w.note || '') && Number(pri.value) === w.priority;
    update.disabled = update.hidden;
  }
  note.addEventListener('input', checkDirty);
  pri.addEventListener('change', checkDirty);
  const body = [
    h('div', { class: 'card' }, h('div', { class: 'row' }, h('h2', { class: 'grow', lang: 'en' }, w.text), speakButton(w.text, '発音'), h('span', { class: 'badge ' + st.status }, WORD_STATUS_LABEL[st.status])),
      w.note ? h('p', null, w.note) : null,
      drafts.length ? null : authorButton),
    drafts.length ? h('section', null, h('h2', { id: 'gemini-review', tabindex: -1 }, '問題の下書き'), drafts.map((entry) => renderGeminiDraft(entry))) : null,
    h('div', { class: 'card' }, h('div', { class: 'row' }, h('h2', { class: 'grow' }, '単語の情報'), toggleEdit), edit,
      (w.examples || []).length ? [h('h3', null, '例文（取込時）'), h('ul', null, w.examples.map((e) => h('li', null, e, ' ', speakButton(e)))), w.exampleJa ? h('p', { class: 'small muted' }, w.exampleJa) : null] : null,
      (w.tags || []).length ? h('p', { class: 'small' }, 'タグ：', w.tags.join('、')) : null,
      h('p', { class: 'small muted' }, `取込元：${w.source?.name || w.source?.type || '—'} ${w.source?.line ? `${w.source.line}行目` : ''}`)),
    h('div', { class: 'card' }, h('h2', null, '用法別の状態'),
      senses.length ? h('table', { class: 'mini' }, h('tr', null, h('th', null, '用法'), h('th', null, '段階'), h('th', null, '次回'), h('th', null, '記録')),
        senses.map((s) => {
          const r = S.progress[progKey(w.id, s.id)];
          return h('tr', null, h('td', null, s.gloss), h('td', null, STAGE_LABEL[r?.stage || 0]), h('td', null, fmtDate(r?.due)),
            h('td', { class: 'small' }, r ? `直接 ○${r.direct.clean}/ヒ${r.direct.hint}/✕${r.direct.wrong}/飛${r.direct.skip}　補助 ○${r.aux.success}/✕${r.aux.fail}` : '—'));
        })) : h('p', { class: 'muted' }, '用法データはまだありません。')),
    h('div', { class: 'card' },
      h('label', { class: 'chk' }, h('input', { type: 'checkbox', checked: !!w.suspended, onchange: async (e) => { w.suspended = e.target.checked; await save('words'); renderWordDetail(); } }), h('span', null, 'この単語を出題停止にする')),
      h('button', { class: 'danger', onclick: async () => {
        if (!(await confirmBox([`「${w.text}」を削除しますか？`, '学習記録は残り、同じ表記で再登録すると引き継がれます。'], '削除', true))) return;
        S.words = S.words.filter((x) => x.id !== w.id); await save('words'); go('words', { q: view.q, filter: view.filter });
      } }, 'この単語を削除')),
  ];
  layout('単語の詳細', body, { headerRight: h('button', { onclick: () => go('words', { q: view.q, filter: view.filter }) }, '戻る') });
}

// ---------- 取り込み ----------
function renderImport() {
  const v = view;
  const ta = h('textarea', { placeholder: '1行1単語。例：\nsharp\nrun：経営する用法が苦手\n\nCSV（word,note,example,priority,tags）や、番号付き＋👉例文の形式も可', 'aria-label': '貼り付け' });
  if (v.text && !v.plan) ta.value = v.text;
  const file = h('input', { type: 'file', accept: '.txt,.csv,text/plain,text/csv', 'aria-label': 'ファイルを選択', onchange: async (e) => {
    const f = e.target.files[0]; if (!f) return;
    const text = await readFileText(f);
    preparePlan(text, { type: f.name.toLowerCase().endsWith('.csv') ? 'csv' : 'txt', name: f.name });
  } });
  const body = [];
  if (!v.plan) {
    body.push(h('div', { class: 'card' }, h('h2', null, '貼り付け'), ta, h('div', { class: 'row', style: { marginTop: '.5rem' } },
      h('button', { class: 'primary', onclick: () => preparePlan(ta.value, { type: 'paste', name: '貼り付け' }) }, '確認する'))));
    body.push(h('div', { class: 'card' }, h('h2', null, 'ファイル（TXT / CSV, UTF-8）'), file));
    body.push(h('div', { class: 'card' }, h('h2', null, '同梱のリスト'), h('p', { class: 'small muted' }, '開発時に受け取ったリストです。'),
      h('div', { class: 'row' }, (v.bundled || []).map((l) => h('button', { onclick: async () => {
        try { const t = await (await fetch('data/' + l.file)).text(); preparePlan(t, { type: l.file.endsWith('.csv') ? 'csv' : 'txt', name: l.label }, l.noteMode); } catch (e) { toast('読み込めませんでした'); }
      } }, l.label)))));
    if (!v.bundled) fetch('data/index.json').then((r) => r.json()).then((j) => { if (view.name === 'import' && !view.plan) { view.bundled = j.lists || []; renderImport(); } }).catch(() => {});
    if (v.report) body.unshift(importReportView(v.report));
  } else body.push(planView(v.plan, v.parsed, v.source));
  layout('単語の取り込み', body, { headerRight: h('button', { onclick: () => go('words') }, '戻る') });
}

// 同梱リストを取り込み画面（確認つき）で開く
async function importBundledList(file, label) {
  try {
    const t = await (await fetch('data/' + file)).text();
    view = { name: 'import' };
    preparePlan(t, { type: file.endsWith('.csv') ? 'csv' : 'txt', name: label });
  } catch (e) { toast('読み込めませんでした'); }
}

function preparePlan(text, source, noteMode = 'append') {
  if (!text.trim()) return toast('内容が空です');
  const parsed = parseInput(text, source.type);
  const choices = {};
  for (const l of parsed.links) if (l.reason !== 'exact') choices[l.line] = l.defaultOn;
  const plan = planImport(parsed, S.words, choices, { noteMode });
  go('import', { plan, parsed, source, choices, noteMode, bundled: view.bundled });
}

function planView(plan, parsed, source) {
  const v = view;
  const sec = (title, items, fmt) => items.length ? h('details', { open: items.length <= 12 }, h('summary', null, `${title}（${items.length}）`), h('ul', { class: 'small' }, items.map((x) => h('li', null, fmt(x))))) : null;
  const linkBox = plan.links.length ? h('div', { class: 'card' }, h('h3', null, `メモ行の対応付け（${plan.links.length}）`),
    h('p', { class: 'small muted' }, '後ろにまとめて書かれたメモの見出しが、番号付きの単語と少し違う表記です。チェックを外すと別の語として登録します。原表記はメモ内に残します。'),
    plan.links.map((l) => h('label', { class: 'chk' }, h('input', { type: 'checkbox', checked: v.choices[l.line] !== false, onchange: (e) => {
      v.choices[l.line] = e.target.checked;
      v.plan = planImport(parsed, S.words, v.choices, { noteMode: v.noteMode }); view.keepScroll = true; renderImport(); view.keepScroll = false;
    } }), h('span', null, `${l.line}行目「${l.head}」→「${l.targetWord}」（${l.reason}）`)))) : null;
  const mode = h('select', { onchange: (e) => { v.noteMode = e.target.value; v.plan = planImport(parsed, S.words, v.choices, { noteMode: v.noteMode }); view.keepScroll = true; renderImport(); view.keepScroll = false; } }, [['append', '既存メモに追記（既定）'], ['keep', '既存メモを残す（空欄のみ補完）'], ['overwrite', '新しいメモで上書き']].map(([k, l]) => h('option', { value: k, selected: v.noteMode === k }, l)));
  return h('div', null,
    h('div', { class: 'card' }, h('h2', null, '取り込みの確認（まだ保存していません）'),
      h('p', { class: 'small muted' }, `形式：${{ csv: 'CSV', lines: '1行1単語', free: '自由形式（番号・例文つき）' }[plan.format]} ／ 取込元：${source.name}`),
      h('div', { class: 'stats' }, stat('読み取った項目', plan.total), stat('新規追加', plan.add.length), stat('更新（既存語）', plan.update.length), stat('変更なし', plan.unchanged.length), stat('ファイル内の完全重複', plan.exactDup.length), stat('エラー行', plan.errors.length)),
      plan.overLimit ? h('p', { class: 'notice warn' }, `登録上限 ${WORD_LIMIT} 語を超えるため保存できません。行数を減らしてください。`) : null),
    linkBox,
    h('div', { class: 'card' },
      sec('新規追加', plan.add, (x) => [h('b', null, x.text), x.note ? `：${x.note}` : '', x.examples.length ? `（例文${x.examples.length}）` : '']),
      sec('更新', plan.update, (x) => [h('b', null, x.text), `：${x.note}`]),
      sec('表記の修正（改名）', plan.rename, (x) => [h('b', null, x.from), ' → ', h('b', null, x.text)]),
      sec('ファイル内の完全重複（1つにまとめ、メモと例文は結合）', plan.exactDup, (x) => `${x.text}（${x.firstLine}行目と${x.line}行目）`),
      sec('大文字小文字違いの候補（自動統合しません）', plan.caseCandidates, (x) => `${x.text} ⇔ ${x.others.join(', ')}`),
      sec('活用形・派生形の候補（別の語として登録します）', plan.inflectionCandidates, (x) => `${x.text} ← ${x.bases.join(', ')}`),
      sec('表記の確認候補（原表記のまま登録）', plan.spellingCandidates, (x) => `${x.line}行目 ${x.text}：${x.message}`),
      sec('注意', plan.warnings, (x) => `${x.line ?? ''}行目 ${x.message}`),
      sec('エラー行（登録しません）', plan.errors, (x) => `${x.line ?? ''}行目 ${x.word ? `「${x.word}」` : ''}${x.message}`)),
    plan.update.length || plan.rename.length ? h('div', { class: 'card' }, h('h3', null, '既存語のメモの扱い'), mode, plan.update.some((u) => u.noteFrom) ? h('p', { class: 'small' }, 'メモ修正用のファイルです。旧メモの部分だけを置き換え、ほかの追記は残します（上の選択に関係なく適用）。') : null, h('p', { class: 'small muted' }, '再取り込みしても学習履歴は消えません。')) : null,
    h('div', { class: 'row' },
      h('button', { onclick: () => go('import', { bundled: v.bundled }) }, 'やめる'),
      h('button', { class: 'primary grow', disabled: plan.overLimit || (!plan.add.length && !plan.update.length && !plan.rename.length), onclick: async () => {
        const before = S.words.length;
        S.words = applyImport(plan, S.words, { noteMode: v.noteMode, source: { type: source.type, name: source.name } });
        await save('words');
        const st = wordStatuses(index, S.words, S.reports);
        const added = plan.add.map((a) => a.text);
        const addedW = S.words.filter((w) => added.includes(w.text));
        const report = { source: source.name, added: plan.add.length, updated: plan.update.length, total: S.words.length, before,
          ready: addedW.filter((w) => st[w.id].status === 'ready').length, pending: addedW.filter((w) => st[w.id].status === 'pending').length,
          reviewing: addedW.filter((w) => st[w.id].status === 'reviewing').length, errors: plan.errors.length };
        go('import', { report, bundled: v.bundled });
      } }, `登録する（追加 ${plan.add.length}・更新 ${plan.update.length}${plan.rename.length ? `・表記修正 ${plan.rename.length}` : ''}）`)));
}

function importReportView(r) {
  return h('div', { class: 'card notice' }, h('h2', null, '取込報告'),
    h('p', null, `${r.source}：追加 ${r.added} 語、更新 ${r.updated} 語、エラー ${r.errors} 行。登録語数 ${r.before} → ${r.total}。`),
    h('p', null, `追加した語のうち 出題可能 ${r.ready} ／ 問題確認中 ${r.reviewing} ／ 問題作成待ち ${r.pending}`),
    h('p', { class: 'small muted' }, '問題作成待ちの語は、単語帳から作問できます。'));
}

// ---------- データ管理 ----------
function renderData() {
  const restoreInput = h('input', { type: 'file', accept: '.json,.txt,application/json,text/plain', 'aria-label': 'バックアップファイル', onchange: (e) => restoreFrom(e.target.files[0]) });
  const packInput = h('input', { type: 'file', accept: '.json,application/json', 'aria-label': '問題パックファイル', onchange: (e) => importPackFile(e.target.files[0]) });
  const stopped = Object.entries(S.reports).filter(([, r]) => r.suspended);
  const body = [
    h('div', { class: 'card' }, h('h2', null, 'バックアップと復元'),
      h('p', { class: 'small muted' }, '登録した単語、作成した問題と下書き、学習記録、途中のゲームをまとめて保存できます。'),
      h('div', { class: 'row' }, h('button', { class: 'primary', onclick: exportBackup }, 'バックアップを書き出す'),
        h('button', { onclick: showBackupText }, 'テキストで表示')),
      h('h3', null, 'バックアップを復元'),
      restoreInput, h('div', { class: 'row' }, h('button', { onclick: pasteRestore }, 'テキストを貼り付けて復元')),
      h('details', null, h('summary', null, '以前の問題ファイルを取り込む'),
        h('p', { class: 'small muted' }, '旧形式のJSONファイルの問題を、ひとつの問題集に追加します。'),
        packInput)),
    index.puzzles.some((q) => q.pausedInLibrary) ? h('details', { class: 'card' },
      h('summary', null, '以前の設定で停止中の問題'),
      h('ul', { class: 'plain' }, index.puzzles.filter((q) => q.pausedInLibrary).map((q) => h('li', { class: 'row' },
        h('span', { class: 'grow' }, q.targetWords.join('、')),
        h('button', { onclick: async () => {
          try {
            const packs = S.packs.map((c) => c.packId !== q.packId ? c : { ...c, disabled: false,
              puzzles: c.puzzles.map((p) => ({ ...p, pausedInLibrary: p.id !== q.id && !!(c.disabled || p.pausedInLibrary) })) });
            await storeProblemLibrary({ packs });
            renderData();
          } catch { toast('出題設定を更新できませんでした。'); }
        } }, '出題停止を解除'))))) : null,
    stopped.length ? h('div', { class: 'card' }, h('h2', null, '報告で停止中の問題'), h('ul', { class: 'plain' }, stopped.map(([id, r]) => h('li', { class: 'row' }, h('span', { class: 'grow small' }, `${id}：${r.reason}`), h('button', { onclick: async () => { delete S.reports[id]; await save('reports'); renderData(); } }, '再開'))))) : null,
    h('div', { class: 'card' }, h('h2', null, '設定'),
      h('h3', null, '文字の大きさ'), h('div', { class: 'row' }, [[1, '標準'], [1.15, '大'], [1.3, '特大']].map(([v, l]) => h('button', { class: S.settings.fontScale === v ? 'chosen' : '', onclick: () => setSetting('fontScale', v) }, l))),
      h('h3', null, '難易度'), h('div', { class: 'row' }, [['basic', '初級（全文表示・日本語条件）'], ['advanced', '上級（1文から・英語条件）']].map(([v, l]) => h('button', { class: S.settings.level === v ? 'chosen' : '', onclick: () => setSetting('level', v) }, l))),
      h('label', { class: 'chk' }, h('input', { type: 'checkbox', checked: S.settings.reduceMotion, onchange: (e) => setSetting('reduceMotion', e.target.checked) }), '動きを減らす'),
      h('label', { class: 'chk' }, h('input', { type: 'checkbox', checked: S.settings.reduceDrag, onchange: (e) => setSetting('reduceDrag', e.target.checked) }), 'ドラッグ操作を無効にする（タップのみ）')),
    h('div', { class: 'card' }, h('h2', null, 'オフライン'), h('p', { id: 'offline-status', class: 'small' }, offlineText())),
    h('div', { class: 'card' }, h('h2', null, 'Gemini作問'),
      h('button', { onclick: () => {
        toast(forgetGeminiToken() ? '作問アクセスコードの保存を解除しました。' : '保存領域を操作できませんでした。');
      } }, '作問アクセスコードの保存を解除')),
    h('div', { class: 'card' }, h('h2', null, '全削除'), h('p', { class: 'small muted' }, 'この端末の単語・問題・学習記録をすべて消します。先にバックアップしてください。'), h('button', { class: 'danger', onclick: wipeAll }, 'すべて削除')),
  ];
  layout('データ管理', body);
  if (navigator.serviceWorker && navigator.serviceWorker.controller) {
    navigator.serviceWorker.addEventListener('message', (e) => {
      if (e.data?.type === 'sw-status') { const el = document.getElementById('offline-status'); if (el) el.textContent = offlineText(e.data); }
    }, { once: true });
    navigator.serviceWorker.controller.postMessage('status');
  }
}
function offlineText(sw) {
  if (SINGLE) {
    const pwa = navigator.serviceWorker && navigator.serviceWorker.controller ? 'この端末にアプリをキャッシュ済みです（通信なしで起動できます）。' : '';
    const where = { idb: '端末内データベース（IndexedDB）', ls: 'ブラウザの保存領域（localStorage）', memory: 'メモリのみ（閉じると消えます）' }[db.backendName()] || '端末内';
    return `${navigator.onLine ? 'オンライン' : 'オフライン'}。${pwa}単一HTML版です。アプリ本体・同梱の問題・単語リスト・画像はこのファイル1つに入っているので、通信なしで動きます。記録の保存先：${where}。ファイルを差し替えたり開き方を変えたりすると保存先が変わることがあるので、先にバックアップを書き出してください。`;
  }
  const net = navigator.onLine ? 'オンライン' : 'オフライン';
  const packs = `保存済みの問題 ${index.puzzles.length} 問は端末内にあり、通信なしで遊べます。`;
  if (sw) return `${net}。アプリ本体のオフライン準備：${sw.cached >= sw.expected ? '完了' : `${sw.cached}/${sw.expected}`}（${sw.version}）。${packs}`;
  if (!('serviceWorker' in navigator)) return `${net}。この環境ではアプリ本体のオフライン保存（サービスワーカー）が使えません。${packs}`;
  return `${net}。アプリ本体のオフライン準備を確認中…（初回読み込み直後は再読み込みで有効になります）。${packs}`;
}
async function setSetting(k, v) { S.settings[k] = v; applySettings(); await save('settings'); renderData(); }

function backupText() { return JSON.stringify(makeBackup(S)); }
function exportBackup() {
  const name = `eitango-backup-${dayStr(Date.now())}.json`;
  if (!download(name, backupText())) showBackupText();
  else toast('書き出しました（ダウンロードされない場合は「テキストで表示」）');
}
async function showBackupText() {
  const txt = backupText();
  const ta = h('textarea', { readonly: true, style: { minHeight: '14rem', fontSize: '.7rem' } }); ta.value = txt;
  const c = makeBackup(S).counts;
  const btns = [
    { label: 'コピー', value: () => {
      const fallback = () => { ta.focus(); ta.select(); try { document.execCommand('copy'); toast('コピーしました'); } catch (e) { toast('自動コピーできません。長押しで全選択してコピーしてください'); } };
      if (navigator.clipboard?.writeText) navigator.clipboard.writeText(txt).then(() => toast(`コピーしました（${txt.length.toLocaleString()}文字）`)).catch(fallback); else fallback();
      }, stay: true, class: 'primary' }];
  if (navigator.share) btns.push({ label: '共有', value: () => { navigator.share({ title: 'eitango バックアップ', text: txt }).catch(() => {}); }, stay: true });
  btns.push({ label: '閉じる', value: true });
  await modal(h('div', null, h('h2', null, 'バックアップJSON'),
    h('p', { class: 'small' }, `全部で ${txt.length.toLocaleString()} 文字（単語 ${c.words}・学習記録 ${c.progress}・試行 ${c.attempts}）。アプリに同梱の問題は含めていません。作成した問題と下書きは含まれます。`),
    h('p', { class: 'small' }, '「コピー」して、新しいアプリの［データ］→［テキストを貼り付けて復元］に貼り付けてください。メモ帳などに保存する場合は、最後が } で終わっているか確認してください。'), ta), btns);
}
async function pasteRestore() {
  const ta = h('textarea', { style: { minHeight: '12rem', fontSize: '.7rem' }, placeholder: 'ここにバックアップのテキストを貼り付け', 'aria-label': 'バックアップテキスト' });
  const text = await modal(h('div', null, h('h2', null, 'テキストから復元'), ta), [
    { label: 'キャンセル', value: false }, { label: '確認へ進む', value: () => ta.value, class: 'primary' }]);
  if (text) await restoreFromText(text);
}
async function restoreFrom(file) {
  if (!file) return;
  await restoreFromText(await readFileText(file));
}
async function restoreFromText(text) {
  const r = diagnoseText(text);
  if (!r.ok) {
    const msg = r.cut ? [`テキストが途中で切れています（${r.length.toLocaleString()}文字で終わっています）。`, '書き出し元で「テキストで表示」→「コピー」をやり直してください。最後は } で終わります。']
      : r.looksOurs ? ['バックアップの形が崩れていて読めませんでした。', r.message] : ['このアプリのバックアップとして読めませんでした。'];
    return modal(h('div', null, msg.map((m) => h('p', null, m)), h('p', { class: 'small muted' }, '現在のデータはそのままです。')), [{ label: 'OK', value: true }]);
  }
  const obj = r.obj;
  const v = validateBackup(obj);
  if (!v.ok) return modal(h('div', null, h('p', null, '復元できません。現在のデータはそのままです。'), h('ul', null, v.errors.map((e) => h('li', null, e)))), [{ label: 'OK', value: true }]);
  const c = v.counts;
  const bundled = Array.isArray(obj.bundledPacks) ? obj.bundledPacks : [];
  const ok = await confirmBox([`書出日時：${v.exportedAt}`, `単語 ${c.words}・学習記録 ${c.progress}・試行 ${c.attempts}・保存された問題 ${c.puzzles}`, '同梱の問題はこのアプリのものを使います。', '現在のデータをこの内容で置き換えますか？'], '復元する', true);
  if (!ok) return;
  const next = {};
  for (const k of DATA_KEYS) next[k] = obj.data[k] ?? (k === 'words' || k === 'packs' || k === 'attempts' || k === 'scoreLog' ? [] : ['session', 'dramaRun', 'dramaHistory'].includes(k) ? null : {});
  // 同梱問題は現在の版を残し、バックアップから出題停止状態を復元する。
  const given = new Set(next.packs.map((p) => p.packId));
  const flags = new Map(bundled.map((b) => [b.packId, b]));
  const keepBundled = S.packs.filter((p) => p.origin === 'bundled' && !given.has(p.packId)).map((p) => {
    const flag = flags.get(p.packId);
    if (!flag) return p;
    const paused = new Set(Array.isArray(flag.pausedPuzzleIds) ? flag.pausedPuzzleIds : []);
    return { ...p, disabled: !!flag.disabled,
      puzzles: p.puzzles.map((q) => ({ ...q, pausedInLibrary: paused.has(q.id) })) };
  });
  next.packs = [...keepBundled, ...next.packs];
  next.archive = { ...S.archive, ...(next.archive || {}) };
  try {
    Object.assign(next, mergeProblemLibrary(next.packs, [], next.archive));
    await db.putMany(next, { replaceAll: true });
  } catch (e) {
    return modal(h('p', null, '書き込みに失敗しました。現在のデータはそのままです。'), [{ label: 'OK', value: true }]);
  }
  Object.assign(S, next);
  S.settings = { ...DEFAULT_SETTINGS, ...S.settings };
  await ensureBundledPacks();
  reindex(); applySettings();
  toast('復元しました');
  go('home');
}
async function importPackFile(file) {
  if (!file) return;
  let pack;
  try { pack = JSON.parse(await readFileText(file)); } catch (e) { return modal(h('p', null, 'JSONとして読めませんでした。'), [{ label: 'OK', value: true }]); }
  const v = validatePack(pack);
  const by = v.report.byType || {};
  const content = h('div', null, h('h2', null, v.ok ? '問題パックの確認' : '取り込めません'),
    h('p', null, `${pack.title || pack.packId}：問題 ${v.report.puzzles} 問（${Object.entries(by).map(([t, n]) => `${TYPE_LABEL[t] || t}${n}`).join('・')}）`),
    h('p', { class: 'small' }, `確認状態：${Object.entries(v.report.byStatus || {}).map(([k, n]) => `${STATUS_LABEL[k] || k}${n}`).join('・')}。承認済みだけが出題されます。`),
    v.errors.length ? h('ul', { class: 'small' }, v.errors.slice(0, 20).map((e) => h('li', null, e))) : null,
    v.warnings.length ? h('details', null, h('summary', { class: 'small' }, `注意 ${v.warnings.length}`), h('ul', { class: 'small' }, v.warnings.map((e) => h('li', null, e)))) : null);
  const ok = await modal(content, v.ok ? [{ label: 'キャンセル', value: false }, { label: '追加する', value: true, class: 'primary' }] : [{ label: '閉じる', value: false }]);
  if (!ok) return;
  try {
    await storeProblemLibrary(mergeProblemLibrary(S.packs, [pack], S.archive));
  } catch {
    return toast('問題を保存できませんでした。');
  }
  toast('問題集に追加しました');
  renderData();
}
async function wipeAll() {
  const inp = h('input', { type: 'text', placeholder: '削除 と入力', 'aria-label': '確認入力' });
  const ok = await modal(h('div', null, h('h2', null, 'すべて削除'), h('p', null, '元に戻せません。確認のため「削除」と入力してください。'), inp), [
    { label: 'キャンセル', value: false }, { label: '削除する', value: () => inp.value.trim() === '削除', class: 'danger' }]);
  if (!ok) return;
  forgetGeminiToken();
  await db.clearAll();
  Object.assign(S, { words: [], packs: [], progress: {}, attempts: [], session: null, settings: { ...DEFAULT_SETTINGS }, reports: {}, archive: {}, scoreLog: [], dramaRun: null, dramaHistory: null });
  await ensureBundledPacks(); reindex(); applySettings();
  toast('削除しました'); go('home');
}

window.addEventListener('online', () => view.name === 'data' && renderData());
window.addEventListener('offline', () => view.name === 'data' && renderData());
// テスト・不具合調査用（UIからは使わない）
window.__eitango = { S, get index() { return index; }, startRound };
boot();
