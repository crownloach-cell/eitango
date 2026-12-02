import { validatePack } from './packs.js';

function boundedText(value, limit) {
  return typeof value === 'string' && value.trim() && value.length <= limit;
}

export function needsGeminiAnswer(text) {
  return text.length > 80 || /[()[\]{}.!?]|(?:^|\s)(?:I|you|he|she|we|they|it)\s/i.test(text);
}

export function suggestedGeminiAnswer(text) {
  if (/^I got the hang\s*\(knack\)\s*of it[.!]?$/i.test(text.trim())) return 'get the hang of';
  if (/^I swear it['’]ll turn up[.!]?$/i.test(text.trim())) return 'turn up';
  return needsGeminiAnswer(text) ? '' : text;
}

function normalizeBlank(text, answer) {
  const marked = text.replace(/[_＿]{2,}|\[(?:blank|空欄)\]|\{blank\}/gi, '___');
  if (marked.includes('___')) return marked;
  if (!text || !answer || /[_＿]/.test(text)) return '';
  const fold = (value) => value.replace(/[‘’]/g, "'");
  const literal = fold(answer).replace(/[.*+?^$(){}|[\]\\]/g, '\\$&');
  const pattern = new RegExp(`(?<![\\p{L}\\p{N}'-])${literal}(?![\\p{L}\\p{N}'-])`, 'giu');
  const matches = [...fold(text).matchAll(pattern)];
  if (matches.length !== 1) return '';
  const { index } = matches[0];
  return text.slice(0, index) + '___' + text.slice(index + matches[0][0].length);
}

export function makeGeminiDraft(word, raw, senses, seed, answer = word.text) {
  function invalid(reason) {
    throw new Error(`「${word.text}」の下書き：${reason}`);
  }
  const clean = (value) => typeof value === 'string' ? value.trim().replace(/\s+/g, ' ') : '';
  const expected = clean(answer);
  const normalizeWord = (value) => clean(value).replace(/[‘’]/g, "'");
  const returned = normalizeWord(raw?.word);
  const comparison = normalizeWord(expected);
  const capitalized = comparison.charAt(0).toUpperCase() + comparison.slice(1);
  if (!expected || returned !== comparison && returned !== capitalized) invalid('Geminiの回答に別の単語が含まれています。');
  if (!boundedText(raw.gloss, 100) || !boundedText(raw.explanation, 600)) invalid('意味または解説が不足しています。');

  const examples = (Array.isArray(raw.examples) ? raw.examples : []).map((example) => ({
    blank: normalizeBlank(clean(example?.blank), expected),
    ja: clean(example?.ja),
  })).filter((example) => boundedText(example.blank, 300)
    && example.blank.split('___').length === 2 && boundedText(example.ja, 300));
  const uniqueExamples = [...new Map(examples.map((e) => [e.blank.toLowerCase(), e])).values()].slice(0, 3);
  if (uniqueExamples.length < 2) invalid('空欄と日本語訳が揃った異なる例文を2つ以上確認できませんでした。もう一度作問してください。');

  const options = [expected];
  const seen = new Set([expected.toLowerCase()]);
  for (const value of Array.isArray(raw.distractors) ? raw.distractors : []) {
    const option = clean(value);
    const key = option.toLowerCase();
    if (!boundedText(option, 80) || seen.has(key)) continue;
    options.push(option);
    seen.add(key);
    if (options.length === 4) break;
  }
  if (options.length !== 4) invalid('重複しない誤答の選択肢が3つありません。');
  const packId = 'gemini-' + seed() + '-' + seed();
  const known = senses.find((s) => s.gloss === raw.gloss);
  const sense = known || { id: packId + '-sense', word: word.text, gloss: raw.gloss };
  const contexts = uniqueExamples.map((e, i) => ({
    id: packId + '-ctx-' + i, senseId: sense.id, en: e.blank.replace('___', () => expected), ja: e.ja,
  }));
  const puzzle = {
    id: packId + '-puzzle', version: 1, type: 'common', status: 'draft', difficulty: 'basic',
    targetWords: [word.text], senseIds: [sense.id], directSenseIds: [sense.id],
    contextIds: contexts.map((c) => c.id), options, answers: [expected],
    explanation: raw.explanation,
    sentences: uniqueExamples.map((e, i) => ({ text: e.blank, contextId: contexts[i].id })),
  };
  const pack = { schemaVersion: 1, packVersion: 1, packId, title: word.text,
    senses: [sense], contexts, puzzles: [puzzle] };
  if (!validatePack(pack).ok) invalid('アプリで使える形式に変換できませんでした。');
  return pack;
}
