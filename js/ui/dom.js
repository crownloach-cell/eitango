// DOM ヘルパー：利用者入力は必ずテキストノードとして描画する（innerHTML を使わない）
export function h(tag, attrs, ...children) {
  const el = document.createElement(tag);
  if (attrs) {
    for (const [k, v] of Object.entries(attrs)) {
      if (v == null || v === false) continue;
      if (k === 'class') el.className = v;
      else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
      else if (k === 'style' && typeof v === 'object') Object.assign(el.style, v);
      else if (k in el && typeof v !== 'string') el[k] = v;
      else el.setAttribute(k, v === true ? '' : String(v));
    }
  }
  append(el, children);
  return el;
}
function append(el, children) {
  for (const c of children) {
    if (c == null || c === false) continue;
    if (Array.isArray(c)) append(el, c);
    else if (c instanceof Node) el.appendChild(c);
    else el.appendChild(document.createTextNode(String(c)));
  }
}

// 「___」を空欄表示に差し替えた文
export function sentenceWithBlank(text, fill) {
  const parts = text.split('___');
  const out = [];
  parts.forEach((p, i) => {
    out.push(p);
    if (i < parts.length - 1) out.push(fill instanceof Node ? fill : h('span', { class: 'blank' }, fill || ' '));
  });
  return out;
}

export function modal(content, buttons) {
  return new Promise((resolve) => {
    const root = document.getElementById('modal-root');
    const close = (v) => { root.replaceChildren(); resolve(v); };
    const box = h('div', { class: 'modal', role: 'dialog', 'aria-modal': 'true' },
      content,
      h('div', { class: 'row' }, buttons.map((b) => h('button', { class: b.class || '', onclick: () => (b.stay ? b.value() : close(typeof b.value === 'function' ? b.value() : b.value)) }, b.label))));
    root.replaceChildren(h('div', { class: 'modal-back', onclick: (e) => { if (e.target === e.currentTarget) close(null); } }, box));
    const first = box.querySelector('button.primary, button.danger') || box.querySelector('button');
    first && first.focus();
  });
}

export function confirmBox(message, okLabel = 'OK', danger = false) {
  return modal(h('div', null, ...[].concat(message).map((m) => h('p', null, m))), [
    { label: 'キャンセル', value: false },
    { label: okLabel, value: true, class: danger ? 'danger' : 'primary' },
  ]);
}

export function toast(msg) {
  const t = h('div', { class: 'notice', role: 'status', style: { position: 'fixed', left: '50%', transform: 'translateX(-50%)', bottom: '80px', zIndex: 200, maxWidth: '90%' } }, msg);
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 2600);
}

export function readFileText(file) {
  return new Promise((resolve, reject) => {
    const fr = new FileReader();
    fr.onload = () => resolve(String(fr.result));
    fr.onerror = () => reject(fr.error);
    fr.readAsText(file, 'utf-8');
  });
}

// ダウンロード（サンドボックス環境で失敗する場合は呼び出し側でコピー表示に切替）
export function download(name, text) {
  try {
    const blob = new Blob([text], { type: 'application/json' });
    const a = h('a', { href: URL.createObjectURL(blob), download: name });
    document.body.appendChild(a);
    a.click();
    setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
    return true;
  } catch (e) {
    return false;
  }
}

export function fmtDate(t) {
  if (t == null) return '—';
  const d = new Date(t);
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`;
}

// 英語の読み上げ（端末の音声合成。オフラインでも端末に英語音声があれば動く）
export const canSpeak = () => typeof speechSynthesis !== 'undefined' && typeof SpeechSynthesisUtterance !== 'undefined';
export function speak(text) {
  if (!canSpeak() || !text) return false;
  try {
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(String(text).replace(/___/g, ' blank '));
    u.lang = 'en-US'; u.rate = 0.9;
    const voices = speechSynthesis.getVoices();
    const v = voices.find((x) => /^en[-_]US/i.test(x.lang)) || voices.find((x) => /^en/i.test(x.lang));
    if (v) u.voice = v;
    speechSynthesis.speak(u);
    return true;
  } catch (e) { return false; }
}
export function speakButton(text, label = '読み上げ') {
  if (!canSpeak() || !text) return null;
  return h('button', { class: 'speak', type: 'button', title: label, 'aria-label': `${label}：${text}`, onclick: (e) => { e.stopPropagation(); speak(text); } }, '🔊');
}
// 正誤の振動（「動きを減らす」がオンのときは鳴らさない）
export function buzz(pattern) {
  if (document.body.classList.contains('reduce')) return;
  try { navigator.vibrate?.(pattern); } catch (e) {}
}
