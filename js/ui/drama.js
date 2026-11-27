// 会話ショートドラマの画面
import { h } from './dom.js';
import { SCRIPT } from '../drama/script-rain.js';
import * as E from '../drama/engine.js';
import { newSeed } from '../core/rng.js';
import { matchWord } from '../core/packs.js';

export const DRAMA_SCRIPTS = [SCRIPT];
// ドラマごとの単語リストと予習パック
export const DRAMA_EXTRAS = { 'rain-until-it-stops': { wordsFile: 'drama-rain-words.csv', wordsLabel: 'ドラマ「雨がやむまで」の単語（8語）', words: ['subtle', 'honest', 'take it personally', 'screening', 'sting', "catch one's breath", 'ease up', 'grip'], prepPack: 'drama-rain-prep-v1' } };

function prepBlock(ctx, script) {
  const ex = DRAMA_EXTRAS[script.scenarioId];
  if (!ex) return null;
  const missing = ex.words.filter((w) => !matchWord(w, ctx.S.words));
  const prepCount = ctx.index.puzzles.filter((p) => p.packId === ex.prepPack && p.status === 'approved').length;
  return h('div', { class: 'card' }, h('h3', null, 'ドラマの予習'),
    h('p', { class: 'small' }, `ドラマに出る ${ex.words.length} 語（${ex.words.join(', ')}）。予習問題はドラマとは別の例文で出ます。`),
    missing.length ? h('button', { class: 'big', onclick: () => ctx.importList(ex.wordsFile, ex.wordsLabel) }, `ドラマの単語を単語帳に追加（未登録 ${missing.length} 語）`)
      : h('p', { class: 'small' }, h('span', { class: 'badge ready' }, '登録済み'), ' 8語とも単語帳にあります。'),
    h('div', { style: { height: '.4rem' } }),
    h('button', { class: missing.length ? 'big' : 'primary big', disabled: missing.length === ex.words.length || !prepCount, onclick: () => ctx.startPreview(ex.prepPack) }, `予習パズル（${prepCount}問）`),
    missing.length === ex.words.length ? h('p', { class: 'small muted' }, '予習パズルは、単語を追加すると遊べます。') : null);
}

// 立ち絵：位置とサイズは固定し、表情シートの表示位置だけを切り替える
export function portrait(script, face, { dim = false } = {}) {
  const sp = script.sprite;
  const idx = sp.faces[face] ?? 0;
  const col = idx % sp.cols, row = Math.floor(idx / sp.cols);
  const x = sp.cols > 1 ? (col * 100) / (sp.cols - 1) : 0;
  const y = sp.rows > 1 ? (row * 100) / (sp.rows - 1) : 0;
  return h('div', {
    class: 'portrait' + (dim ? ' dim' : ''), role: 'img', 'aria-label': `${sp.alt}（${FACE_LABEL[face] || '通常'}）`, 'data-face': face,
    style: { backgroundImage: `url(${sp.src})`, backgroundSize: `${sp.cols * 100}% ${sp.rows * 100}%`, backgroundPosition: `${x}% ${y}%` },
  });
}
const FACE_LABEL = { neutral: '通常', smile: '微笑み', happy: '喜び', surprised: '戸惑い', sad: '曇った表情', relieved: 'ほっとした表情' };

function scene(script, bg, face, stage, opts = {}) {
  return h('div', { class: 'stage bg-' + bg },
    portrait(script, face, opts),
    stage ? h('p', { class: 'togaki' }, stage) : null);
}

// ホームのカード
export function dramaHomeCard(ctx) {
  const { S } = ctx;
  const run = S.dramaRun && !S.dramaRun.finished ? S.dramaRun : null;
  const vocabWords = SCRIPT.turns.filter((t) => t.vocab).map((t) => t.vocab.word);
  const mine = vocabWords.filter((w) => matchWord(w, S.words));
  return h('div', { class: 'card' },
    h('h2', null, '会話ショートドラマ'),
    h('p', { class: 'small' }, `「${SCRIPT.title}」約${SCRIPT.minutes}分・選択7回。英語で返事を選び、相手の反応で物語が変わります。`),
    mine.length ? h('p', { class: 'small' }, h('span', { class: 'badge ready' }, 'おすすめ'), ` あなたの単語（${mine.join(', ')}）が別の例文で出ます。`) : null,
    h('button', { class: 'primary big', onclick: () => ctx.go('drama', { dramaMenu: !run }) }, run ? `続きから（ターン ${Math.min(run.turn + 1, 7)}/7）` : '会話ドラマを開く'));
}

export function renderDrama(ctx) {
  const { S } = ctx;
  const script = SCRIPT;
  const run = S.dramaRun && S.dramaRun.scenarioId === script.scenarioId ? S.dramaRun : null;
  if (!run || ctx.view.dramaMenu) return renderMenu(ctx, script, run);
  const set = async (r, hist) => {
    S.dramaRun = r;
    if (hist) S.dramaHistory = hist;
    await ctx.save('dramaRun', 'dramaHistory');
    ctx.view.dramaMenu = false;
    ctx.rerender();
  };
  const header = h('button', { 'aria-label': '会話を中断してホームへ', onclick: () => { ctx.toast('中断しました。ホームの「続きから」で再開できます'); ctx.go('home'); } }, '中断');
  const t = E.turnOf(script, run);
  const body = [];
  const progress = (n) => h('div', { class: 'ptop' }, h('span', { class: 'progress' }, `ターン ${n} / ${script.turns.length}`), h('span', { class: 'ptype' }, '会話ドラマ'), run.replay ? h('span', { class: 'badge' }, '再演') : h('span'));

  if (run.screen === 'intro') {
    body.push(scene(script, 'lobby', 'neutral', script.intro.place),
      h('div', { class: 'card' }, h('h2', null, script.title), h('p', { class: 'small' }, script.intro.heroine), h('p', { class: 'small' }, script.intro.you), h('p', { class: 'small muted' }, script.intro.howto)));
    ctx.layout('会話ドラマ', body, { nav: false, headerRight: header });
    ctx.actions([h('button', { class: 'primary', onclick: () => set(E.start(run)) }, 'はじめる')]);
    return;
  }

  if (run.screen === 'ending' || run.screen === 'review') return renderEnd(ctx, script, run, set, header);

  const { stage, bg } = E.stageFor(run, script, t);
  const showJa = !!(run.assisted[t.id] || run.viewedAfter[t.id]);
  const a = run.answers[t.id];
  const msg = t.mode === 'message';
  let face = t.face;
  if (run.screen === 'reaction') face = E.choiceOf(t, a.choiceId).reaction.face;
  if (run.screen === 'repairReaction') face = t.repair.options.find((o) => o.id === run.repair.optionId).reaction.face;
  body.push(progress(run.turn + 1));
  body.push(h('h3', { class: 'turn-title' }, t.title));
  body.push(scene(script, bg, face, run.screen === 'turn' ? stage : null, { dim: msg }));
  if (msg && t.playerInfo) body.push(h('div', { class: 'notice small' }, t.playerInfo));
  const bubble = (who, en, ja, cls = '') => h('div', { class: 'bubble ' + who + (msg ? ' msg' : '') + ' ' + cls },
    h('div', { class: 'who' }, who === 'maya' ? 'マヤ' : 'あなた'), h('div', { class: 'en', lang: 'en' }, en), ja ? h('div', { class: 'ja' }, ja) : null);
  body.push(h('div', { class: msg ? 'chat' : '' }, bubble('maya', t.line.en, showJa ? t.line.ja : null)));

  const meaningBtn = h('button', { class: 'small', onclick: () => set(E.viewMeaning(run, t.id)), disabled: showJa }, showJa ? (run.assisted[t.id] ? '訳を表示中（補助あり）' : '訳を表示中') : '意味を見る');

  if (run.screen === 'turn') {
    body.push(h('div', { class: 'choices', role: 'group', 'aria-label': '返事を選ぶ' },
      run.orders[t.id].map((id) => {
        const ch = E.choiceOf(t, id);
        return h('button', { class: 'choice', lang: 'en', 'data-choice': id, onclick: async (e) => {
          e.currentTarget.disabled = true;
          let r = E.answer(run, script, id);
          if (r === run) return;
          const rec = E.recordVocab(S.dramaHistory || E.emptyHistory(), r, script);
          await set(rec.run, rec.history);
        } }, ch.en, showJa ? h('span', { class: 'ja' }, ch.ja) : null);
      })));
    body.push(h('div', { class: 'row' }, meaningBtn, h('span', { class: 'small muted grow' }, '訳を見ると、このターンは補助ありとして記録されます。')));
  } else if (run.screen === 'reaction' || run.screen === 'repairReaction') {
    const ch = E.choiceOf(t, a.choiceId);
    body.push(h('div', { class: msg ? 'chat' : '' }, bubble('you', ch.en, showJa ? ch.ja : null)));
    if (ch.reaction.stage) body.push(h('p', { class: 'togaki' }, ch.reaction.stage));
    body.push(h('div', { class: msg ? 'chat' : '' }, bubble('maya', ch.reaction.en, showJa ? ch.reaction.ja : null)));
    if (run.screen === 'repairReaction') {
      const opt = t.repair.options.find((o) => o.id === run.repair.optionId);
      body.push(h('div', { class: msg ? 'chat' : '' }, bubble('you', opt.en, showJa ? opt.ja : null), bubble('maya', opt.reaction.en, showJa ? opt.reaction.ja : null)));
    }
    if (!showJa) body.push(h('div', { class: 'row' }, meaningBtn));
    if (run.screen === 'reaction' && t.after && !E.needsRepair(run, script)) body.push(h('p', { class: 'togaki' }, t.after));
    if (run.screen === 'repairReaction' && t.after) body.push(h('p', { class: 'togaki' }, t.after));
  } else if (run.screen === 'repair') {
    const ch = E.choiceOf(t, a.choiceId);
    body.push(h('div', null, bubble('you', ch.en, showJa ? ch.ja : null), bubble('maya', ch.reaction.en, showJa ? ch.reaction.ja : null)));
    body.push(h('p', { class: 'notice small' }, t.repair.prompt));
    body.push(h('div', { class: 'choices' }, t.repair.options.map((o) => h('button', { class: 'choice', lang: 'en', 'data-repair': o.id, onclick: (e) => { e.currentTarget.disabled = true; set(E.answerRepair(run, script, o.id)); } }, o.en, showJa ? h('span', { class: 'ja' }, o.ja) : null))));
  }
  ctx.layout('会話ドラマ', body, { nav: false, headerRight: header });
  if (run.screen === 'reaction' || run.screen === 'repairReaction') {
    const last = run.turn + 1 >= script.turns.length && !E.needsRepair(run, script);
    ctx.actions([h('button', { class: 'primary', onclick: () => set(E.next(run, script)) }, E.needsRepair(run, script) && run.screen === 'reaction' ? '次へ' : last ? '結末へ' : '次へ')]);
  }
}

function renderEnd(ctx, script, run, set, header) {
  const { S } = ctx;
  const endKey = E.ending(run, script);
  const end = script.endings[endKey];
  if (run.screen === 'ending') {
    const body = [h('div', { class: 'ptop' }, h('span', { class: 'progress' }, '結末'), h('span', { class: 'ptype' }, end.title)),
      scene(script, end.bg, end.face, end.stage),
      h('div', { class: 'bubble maya' }, h('div', { class: 'who' }, 'マヤ'), h('div', { class: 'en', lang: 'en' }, end.en))];
    ctx.layout('会話ドラマ', body, { nav: false, headerRight: header });
    ctx.actions([h('button', { class: 'primary', onclick: async () => {
      const r = E.next(run, script);
      const m = E.markCompleted(S.dramaHistory || E.emptyHistory(), r);
      await set(m.run, m.history);
    } }, '振り返りへ')]);
    return;
  }
  // 振り返り
  const sc = E.score(run, script);
  const hist = S.dramaHistory || E.emptyHistory();
  const runEntries = hist.entries.filter((e) => e.runId === run.runId);
  const body = [
    h('div', { class: 'card' }, h('h2', null, `${end.title}`),
      h('div', { class: 'row' }, h('div', { class: 'portrait-sm-wrap' }, portrait(script, end.face)), h('div', { class: 'grow' }, h('p', { lang: 'en' }, end.en), h('p', { class: 'small muted' }, end.ja))),
      run.replay ? h('p', { class: 'small' }, h('span', { class: 'badge' }, '再演'), ' ゲームとして採点しています。用法の初見記録には加えていません。') : null),
    h('div', { class: 'card' }, h('h2', null, '英語の得点'),
      sc.unassisted === 0 ? h('p', null, '補助なしの回答なし')
        : h('div', { class: 'stats' },
          h('div', { class: 'stat' }, h('span', { class: 'small muted' }, '英語理解 E'), h('b', null, `${sc.E} / ${sc.den}`)),
          h('div', { class: 'stat' }, h('span', { class: 'small muted' }, '文脈適合 C'), h('b', null, `${sc.C} / ${sc.den}`))),
      h('p', { class: 'small' }, `補助なし ${sc.unassisted}/${sc.total}問（訳を見たターンは得点に含めていません）`),
      sc.repairOk ? h('p', { class: 'notice small' }, '会話を立て直せた（ターン3）') : null),
    h('div', { class: 'card' }, h('h2', null, 'ターンごとの振り返り'),
      h('ul', { class: 'plain' }, script.turns.map((t, i) => {
        const a = run.answers[t.id];
        if (!a) return null;
        const ch = E.choiceOf(t, a.choiceId);
        const ve = runEntries.find((e) => e.turnId === t.id);
        const rep = run.repair && run.repair.turnId === t.id ? t.repair.options.find((o) => o.id === run.repair.optionId) : null;
        return h('li', null,
          h('div', { class: 'small muted' }, `${i + 1}. ${t.title}`, a.assisted ? '（補助あり）' : ''),
          h('div', { lang: 'en' }, 'マヤ: ', t.line.en), h('div', { class: 'small muted' }, t.line.ja),
          h('div', { lang: 'en' }, 'あなた: ', h('b', null, ch.en)), h('div', { class: 'small muted' }, ch.ja),
          h('div', { class: 'small' }, a.assisted ? '得点対象外（補助あり）' : `E ${ch.E}/2・C ${ch.C}/2`, '　', ch.note),
          t.vocab ? h('div', { class: 'small' }, h('span', { class: 'badge ' + (ch.vocabResult === 'understood' ? 'ready' : ch.vocabResult === 'misunderstood' ? 'suspended' : 'pending') }, `${t.vocab.word}：${E.VOCAB_LABEL[ch.vocabResult]}`),
            ch.vocabResult === 'understood' ? ` ${t.vocab.understoodMsg}` : '',
            ve && ve.assisted ? '（補助あり）' : '', ve && !ve.firstSeen ? '（初見ではない例文）' : '', run.replay ? '（再演）' : '') : null,
          rep ? h('div', { class: 'small' }, '言い直し: ', h('span', { lang: 'en' }, rep.en), rep.appropriate ? ' → 会話を立て直せた' : '') : null);
      }))),
    vocabCard(ctx, script, hist),
    prepBlock(ctx, script),
  ];
  ctx.layout('振り返り', body, { nav: false, headerRight: h('button', { onclick: () => ctx.go('home') }, 'ホーム') });
  ctx.actions([h('button', { onclick: () => ctx.go('home') }, 'ホームへ'), h('button', { class: 'primary', onclick: () => startNew(ctx, script) }, 'もう一度（再演）')]);
}

function vocabCard(ctx, script, hist) {
  const { S } = ctx;
  const items = script.turns.filter((t) => t.vocab).map((t) => t.vocab);
  const stats = E.firstSeenStats(hist);
  const cands = E.reviewCandidates(hist);
  return h('div', { class: 'card' }, h('h2', null, '語彙のテスト履歴'),
    h('table', { class: 'mini' }, h('tr', null, h('th', null, '語・用法'), h('th', null, '初見・補助なし'), h('th', null, '単語帳')),
      items.map((v) => {
        const st = stats[v.senseId];
        const w = matchWord(v.word, S.words);
        return h('tr', null, h('td', null, h('b', null, v.word), h('div', { class: 'small muted' }, v.gloss)),
          h('td', { class: 'small' }, st ? `${E.VOCAB_LABEL[st.understood ? 'understood' : st.misunderstood ? 'misunderstood' : 'pending']}` : '記録なし'),
          h('td', { class: 'small' }, w ? '登録済み' : '未登録（「ドラマの単語を単語帳に追加」で登録できます）'));
      })),
    cands.length ? h('div', null, h('h3', null, '復習候補'), h('ul', { class: 'small' }, cands.map((e) => h('li', null, `${e.word}（${E.VOCAB_LABEL[e.result]}）`)))) : h('p', { class: 'small muted' }, '復習候補はありません。'),
    h('p', { class: 'small muted' }, '用法の習得は、意味の理解で答えが変わる語彙評価ターン（2・3・4）だけで判定します。会話の好感度や英文全体の得点からは推定しません。この記録はパズルの復習段階には反映しません。'));
}

async function startNew(ctx, script) {
  const { S } = ctx;
  S.dramaRun = E.newRun(script, { seed: newSeed(), history: S.dramaHistory || E.emptyHistory() });
  await ctx.save('dramaRun');
  ctx.view.dramaMenu = false;
  ctx.rerender();
}

function renderMenu(ctx, script, run) {
  const { S } = ctx;
  const hist = S.dramaHistory || E.emptyHistory();
  const unfinished = run && !run.finished;
  const plays = hist.completed[script.scenarioId] || 0;
  const body = [
    h('div', { class: 'card' }, h('h2', null, script.title),
      scene(script, 'lobby', 'neutral', null),
      h('p', { class: 'small' }, script.intro.place), h('p', { class: 'small' }, script.intro.heroine),
      h('p', { class: 'small muted' }, `約${script.minutes}分・選択7回・結末3種類。完走 ${plays} 回。`)),
    prepBlock(ctx, script),
    unfinished ? h('button', { class: 'primary big', onclick: () => { ctx.view.dramaMenu = false; ctx.rerender(); } }, `続きから（ターン ${run.turn + 1}/7）`) : null,
    h('div', { style: { height: '.5rem' } }),
    h('button', { class: unfinished ? 'big' : 'primary big', onclick: () => startNew(ctx, script) }, unfinished ? '最初からやり直す' : plays ? 'もう一度遊ぶ（再演）' : 'はじめる'),
    unfinished ? h('p', { class: 'small muted' }, 'やり直しても、すでに回答した例文は初見に戻りません。') : null,
    vocabCard(ctx, script, hist),
  ];
  ctx.layout('会話ドラマ', body, { headerRight: h('button', { onclick: () => ctx.go('home') }, 'ホーム') });
}
