// 4形式の盤面描画と操作。状態は session に保存され、中断後も同じ盤面から再開できる。
import { h, sentenceWithBlank, speakButton } from './dom.js';
import { mulberry32, shuffle, deriveSeed } from '../core/rng.js';
import { judgeSlots, adjacent, cardAt, slotsOf, solveRoute } from '../core/judge.js';

export const RULES = {
  common: '3つの文の空欄すべてに入る1語を選びます。',
  swap: 'タイルを2つ順にタップすると入れ替わります。全文が自然になったら判定。',
  dialogue: 'セリフを選んでから空欄をタップして置きます。場面に合う会話にしてください。',
  route: 'S から隣のカードへ進み、条件①②③の順に通って G に着いてください。',
};

export function initState(p, seed, settings) {
  const base = { hintsUsed: 0, hintsShown: [], wrongJudges: 0, judgeCount: 0, firstAnswer: null, lastAnswer: null, done: false, outcome: null, feedback: null, moves: 0, startedAt: Date.now() };
  const rnd = mulberry32(deriveSeed(seed, p.id));
  if (p.type === 'common') {
    return { ...base, selected: null, order: shuffle(p.options, rnd), revealed: settings.level === 'advanced' ? 1 : p.sentences.length };
  }
  if (p.type === 'swap') {
    const ids = p.tiles.map((t) => t.id);
    let placement = ids;
    for (let i = 0; i < 60; i++) {
      placement = shuffle(ids, rnd);
      if (!judgeSlots(p, placement).correct) break;
    }
    return { ...base, placement, selected: null, initial: placement.slice() };
  }
  if (p.type === 'dialogue') {
    return { ...base, placement: slotsOf(p).map(() => null), selected: null, trayOrder: shuffle(p.cards.map((c) => c.id), rnd) };
  }
  if (p.type === 'route') {
    return { ...base, path: [], focus: null };
  }
  return base;
}

// 現在の解答の要約（Attempt に保存）
export function answerOf(p, s) {
  if (p.type === 'common') return s.selected;
  if (p.type === 'route') return s.path.map((x) => x.join(','));
  return s.placement.slice();
}

// 最小交換回数（手数ボーナス用）
export function minSwaps(p, initial) {
  const target = slotsOf(p).map((s) => s.accept[0]);
  const a = initial.slice();
  let n = 0;
  for (let i = 0; i < a.length; i++) {
    if (p.slots[i].accept.includes(a[i])) continue;
    const j = a.findIndex((x, k) => k > i && p.slots[i].accept.includes(x));
    if (j > 0) { [a[i], a[j]] = [a[j], a[i]]; n++; }
  }
  return n || (target.length ? 1 : 0);
}

// ヒント：問題データのヒント → 形式別の具体的ヒント
export function nextHint(p, s, settings) {
  const dataHints = p.hints || [];
  if (p.type === 'common' && s.revealed < p.sentences.length) {
    return { text: `${s.revealed + 1}文目を表示しました。`, patch: { revealed: s.revealed + 1 } };
  }
  const used = s.hintsShown.length;
  if (used < dataHints.length) return { text: dataHints[used] };
  if (p.type === 'common') {
    const wrong = s.order.filter((o) => !p.answers.includes(o) && !(s.eliminated || []).includes(o));
    if (wrong.length > 1) return { text: `「${wrong[0]}」は答えではありません。`, patch: { eliminated: [...(s.eliminated || []), wrong[0]] } };
  }
  if (p.type === 'swap') {
    const ok = s.placement.filter((id, i) => p.slots[i].accept.includes(id)).length;
    return { text: `いま正しい位置にあるタイルは ${ok}/${p.slots.length} 個です。` };
  }
  if (p.type === 'dialogue') {
    const i = p.blanks.findIndex((b, k) => !b.accept.includes(s.placement[k]));
    if (i >= 0) {
      const card = p.cards.find((c) => c.id === p.blanks[i].accept[0]);
      return { text: `空欄${i + 1}には「${card.text.slice(0, 24)}…」が入ります。` };
    }
  }
  if (p.type === 'route') {
    const sol = solveRoute(p)[0];
    const k = Math.min(s.path.length, sol.length - 1);
    const card = cardAt(p, sol[k][0], sol[k][1]);
    return { text: `${k + 1}枚目は「${card.text.slice(0, 28)}…」です。` };
  }
  return { text: 'これ以上のヒントはありません。', none: true };
}

export function renderBoard(p, s, ctx) {
  switch (p.type) {
    case 'common': return renderCommon(p, s, ctx);
    case 'swap': return renderSwap(p, s, ctx);
    case 'dialogue': return renderDialogue(p, s, ctx);
    case 'route': return renderRoute(p, s, ctx);
  }
}

function renderCommon(p, s, ctx) {
  const sents = p.sentences.slice(0, s.done ? p.sentences.length : s.revealed);
  return h('div', null,
    sents.map((st, i) => h('div', { class: 'sent' }, h('span', { class: 'muted small' }, `${i + 1}. `), sentenceWithBlank(st.text, s.done ? p.answers[0] : (s.selected || '')))),
    s.revealed < p.sentences.length && !s.done ? h('p', { class: 'muted small' }, `残り ${p.sentences.length - s.revealed} 文はヒントで表示できます。`) : null,
    h('div', { class: 'options', role: 'group', 'aria-label': '選択肢' },
      s.order.map((o) => {
        const elim = (s.eliminated || []).includes(o);
        return h('button', {
          class: s.selected === o ? 'chosen' : '', disabled: s.done || elim,
          'aria-pressed': String(s.selected === o),
          onclick: () => ctx.update({ selected: o, feedback: null }),
        }, elim ? `✕ ${o}` : o);
      })));
}

function swapSlots(s, a, b) {
  const pl = s.placement.slice();
  [pl[a], pl[b]] = [pl[b], pl[a]];
  return { placement: pl, selected: null, moves: s.moves + 1, feedback: null };
}

function renderSwap(p, s, ctx) {
  const tileText = (id) => p.tiles.find((t) => t.id === id).text;
  const wrap = h('div', null);
  p.slots.forEach((sl, i) => {
    const btn = h('button', {
      class: 'slot' + (s.selected === i ? ' selected' : ''), 'data-slot': i, disabled: s.done,
      'aria-label': `${i + 1}文目の空欄: ${tileText(s.placement[i])}${s.selected === i ? '（選択中）' : ''}`,
      onclick: () => {
        if (btn._dragged) { btn._dragged = false; return; }
        if (s.selected == null) ctx.update({ selected: i });
        else if (s.selected === i) ctx.update({ selected: null });
        else ctx.update(swapSlots(s, s.selected, i));
      },
    }, tileText(s.placement[i]));
    if (!s.done && !ctx.reduceDrag) attachDrag(btn, i, (to) => ctx.update(swapSlots(s, i, to)));
    wrap.appendChild(h('div', { class: 'sent' }, h('span', { class: 'muted small' }, `${i + 1}. `), sentenceWithBlank(sl.text, btn)));
  });
  wrap.appendChild(h('p', { class: 'muted small' }, `入れ替え ${s.moves} 回　（ドラッグでも入れ替えできます）`));
  return wrap;
}

// 補助操作：ポインタでドラッグして別の空欄に重ねると入れ替え
function attachDrag(btn, from, onDrop) {
  let start = null, ghost = null;
  btn.addEventListener('pointerdown', (e) => { start = { x: e.clientX, y: e.clientY, id: e.pointerId }; });
  btn.addEventListener('pointermove', (e) => {
    if (!start || e.pointerId !== start.id) return;
    if (!ghost && Math.hypot(e.clientX - start.x, e.clientY - start.y) > 12) {
      ghost = h('div', { class: 'ghost' }, btn.textContent);
      document.body.appendChild(ghost);
      btn.classList.add('dragging');
      try { btn.setPointerCapture(e.pointerId); } catch (_) {}
    }
    if (ghost) { ghost.style.left = e.clientX - 30 + 'px'; ghost.style.top = e.clientY - 24 + 'px'; }
  });
  const end = (e) => {
    if (ghost) {
      ghost.remove(); ghost = null; btn.classList.remove('dragging'); btn._dragged = true;
      const el = document.elementFromPoint(e.clientX, e.clientY);
      const target = el && el.closest('[data-slot]');
      if (target && Number(target.dataset.slot) !== from) onDrop(Number(target.dataset.slot));
      setTimeout(() => (btn._dragged = false), 50);
    }
    start = null;
  };
  btn.addEventListener('pointerup', end);
  btn.addEventListener('pointercancel', () => { if (ghost) ghost.remove(); ghost = null; start = null; btn.classList.remove('dragging'); });
}

function renderDialogue(p, s, ctx) {
  const cardText = (id) => p.cards.find((c) => c.id === id).text;
  const place = (blankIdx, cardId) => {
    const pl = s.placement.map((x) => (x === cardId ? null : x));
    pl[blankIdx] = cardId;
    ctx.update({ placement: pl, selected: null, moves: s.moves + 1, feedback: null });
  };
  const lines = p.lines.map((ln) => {
    if (ln.blank == null) return h('div', { class: 'line' }, h('div', { class: 'who' }, ln.speaker), h('div', { class: 'say' }, ln.text));
    const i = ln.blank;
    const filled = s.placement[i];
    const selectedHere = s.selected && s.selected.blank === i;
    return h('div', { class: 'line' }, h('div', { class: 'who' }, ln.speaker),
      h('button', {
        class: 'say' + (filled ? ' filled' : '') + (selectedHere ? ' selected' : ''), disabled: s.done,
        'aria-label': `空欄${i + 1}: ${filled ? cardText(filled) : '未配置'}`,
        onclick: () => {
          if (s.selected && s.selected.card) return place(i, s.selected.card);
          if (filled) {
            const pl = s.placement.slice(); pl[i] = null;
            return ctx.update({ placement: pl, selected: null, feedback: null });
          }
          ctx.update({ selected: selectedHere ? null : { blank: i } });
        },
      }, filled ? cardText(filled) : `（空欄${i + 1}をタップ）`));
  });
  const tray = s.trayOrder.filter((id) => !s.placement.includes(id));
  return h('div', null,
    h('div', { class: 'scene' }, '場面：', p.scene),
    lines,
    s.done ? null : h('div', null,
      h('h3', null, 'セリフカード'),
      tray.length ? null : h('p', { class: 'muted small' }, '置いたカードをタップするとここに戻ります。'),
      h('div', { class: 'tray' }, tray.map((id) => h('button', {
        class: s.selected && s.selected.card === id ? 'chosen' : '',
        'aria-pressed': String(!!(s.selected && s.selected.card === id)),
        onclick: () => {
          if (s.selected && s.selected.blank != null) return place(s.selected.blank, id);
          ctx.update({ selected: s.selected && s.selected.card === id ? null : { card: id } });
        },
      }, cardText(id))))));
}

function renderRoute(p, s, ctx) {
  const { rows, cols, start, goal } = p.board;
  const adv = ctx.settings.level === 'advanced';
  const last = s.path.length ? s.path[s.path.length - 1] : start;
  const onPath = (r, c) => s.path.findIndex((x) => x[0] === r && x[1] === c);
  const full = s.path.length >= p.conditions.length;
  const condList = h('ol', { class: 'conds', 'aria-label': '条件' }, p.conditions.map((c, i) => h('li', { class: i < s.path.length ? 'done' : '' }, adv ? c.en : c.ja)));
  const grid = h('div', { class: 'board', style: { gridTemplateColumns: `repeat(${cols}, 1fr)` } });
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    if (r === start[0] && c === start[1]) { grid.appendChild(h('div', { class: 'cell sg', 'aria-label': '始点' }, 'S')); continue; }
    if (r === goal[0] && c === goal[1]) { grid.appendChild(h('div', { class: 'cell sg', 'aria-label': '終点' }, 'G')); continue; }
    const card = cardAt(p, r, c);
    if (!card) { grid.appendChild(h('div', { class: 'cell' })); continue; }
    const idx = onPath(r, c);
    const canAdd = idx < 0 && !full && adjacent(last, [r, c]);
    grid.appendChild(h('button', {
      class: 'cell' + (idx >= 0 ? ' onpath' : '') + (canAdd && !s.done ? ' next' : ''), disabled: s.done && idx < 0 ? false : false,
      'aria-label': `${card.text}${idx >= 0 ? `（${idx + 1}番目に選択）` : ''}`,
      onclick: () => {
        if (s.done) return ctx.update({ focus: card.id });
        if (idx >= 0 && idx === s.path.length - 1) return ctx.update({ path: s.path.slice(0, -1), focus: card.id, feedback: null });
        if (canAdd) return ctx.update({ path: [...s.path, [r, c]], focus: card.id, moves: s.moves + 1, feedback: null });
        ctx.update({ focus: card.id });
      },
    }, idx >= 0 ? h('span', { class: 'step' }, String(idx + 1)) : null, card.text));
  }
  const fc = s.focus && p.cards.find((k) => k.id === s.focus);
  const reach = full && adjacent(last, goal);
  return h('div', null, condList, grid,
    h('div', { class: 'preview', 'aria-live': 'polite' },
      fc ? [h('div', null, fc.text), s.done ? h('div', { class: 'muted small' }, fc.ja, '（', fc.word, '）') : null]
        : h('span', { class: 'muted small' }, 'カードをタップすると全文がここに出ます。点線のカードへ進めます。最後に選んだカードをもう一度タップすると1つ戻ります。')),
    !s.done && full ? h('p', { class: 'muted small' }, reach ? '3枚選びました。G に隣接しています。判定できます。' : '最後のカードが G に隣接していません。') : null);
}

// 解説用：正解表示
export function solutionView(p) {
  if (p.type === 'common') {
    return h('div', null,
      h('p', null, '正解：', h('b', null, p.answers.join(' / '))),
      h('table', { class: 'mini' }, p.sentences.map((st, i) => h('tr', null,
        h('td', null, `${i + 1}`), h('td', null, st.text.replace('___', p.answers[0]), ' ', speakButton(st.text.replace('___', p.answers[0])), h('div', { class: 'muted small' }, st.ja)), h('td', null, h('b', null, st.meaning)))))
    );
  }
  if (p.type === 'swap') {
    return h('table', { class: 'mini' }, p.slots.map((sl, i) => h('tr', null,
      h('td', null, `${i + 1}`),
      h('td', null, sl.text.replace('___', sl.accept[0]), ' ', speakButton(sl.text.replace('___', sl.accept[0])), h('div', { class: 'muted small' }, sl.ja), h('div', { class: 'small' }, sl.why)),
      h('td', null, h('b', null, sl.accept.join(' / '))))));
  }
  if (p.type === 'dialogue') {
    return h('div', null, p.lines.map((ln) => {
      const card = ln.blank != null ? p.cards.find((c) => c.id === p.blanks[ln.blank].accept[0]) : null;
      return h('div', { class: 'line' }, h('div', { class: 'who' }, ln.speaker),
        h('div', { class: 'say' }, card ? h('b', null, card.text) : ln.text, ' ', speakButton(card ? card.text : ln.text), card ? h('div', { class: 'muted small' }, card.ja) : null));
    }), h('p', { class: 'small' }, h('b', null, '判断の手がかり：'), p.clue),
      (() => {
        const unused = p.cards.filter((c) => !p.blanks.some((b) => b.accept.includes(c.id)));
        return unused.length ? h('p', { class: 'small' }, '使わないカード：', unused.map((c) => `「${c.text}」（${c.ja}）`).join(' ')) : null;
      })());
  }
  if (p.type === 'route') {
    const sol = solveRoute(p);
    return h('div', null,
      h('p', { class: 'small' }, `正解ルート（${sol.length}通り。条件を満たせばどれも正解）：`),
      h('ol', null, sol[0].map((pos, i) => {
        const c = cardAt(p, pos[0], pos[1]);
        return h('li', null, c.text, ' ', speakButton(c.text), h('div', { class: 'muted small' }, `${p.conditions[i].ja} ／ ${c.ja}`));
      })),
      h('details', null, h('summary', null, 'ほかのカードの意味'), h('ul', null, p.cards.map((c) => h('li', { class: 'small' }, c.text, ' — ', c.ja, `（${c.word}）`)))));
  }
}

// 誤答との差（最後の誤答に対して）
export function wrongDiffView(p, s) {
  if (!s.wrongJudges || !s.lastWrong) return null;
  if (p.type === 'common') {
    const why = p.distractorNotes && p.distractorNotes[s.lastWrong];
    return h('p', { class: 'small' }, h('b', null, `選んだ「${s.lastWrong}」との差：`), why || '3文すべてには入りません。');
  }
  if (p.type === 'swap' || p.type === 'dialogue') {
    const slots = slotsOf(p);
    const items = s.lastWrong.map((id, i) => (slots[i].accept.includes(id) ? null : i)).filter((x) => x != null);
    return h('p', { class: 'small' }, h('b', null, '前回の判定で合わなかった位置：'), items.map((i) => `${i + 1}番目`).join('、'));
  }
  if (p.type === 'route') {
    return h('p', { class: 'small' }, h('b', null, '前回のルート：'), s.lastWrongReason || '');
  }
  return null;
}
