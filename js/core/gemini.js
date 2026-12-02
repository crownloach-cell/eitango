import { validatePack } from './packs.js';

function boundedText(value, limit) {
  return typeof value === 'string' && value.trim() && value.length <= limit;
}

export function makeGeminiDraft(word, raw, senses, seed) {
  const options = [word.text, ...(Array.isArray(raw?.distractors) ? raw.distractors : [])];
  if (raw?.word !== word.text || !boundedText(raw.gloss, 100) || !boundedText(raw.explanation, 600)
    || !Array.isArray(raw.examples) || raw.examples.length !== 3
    || options.length !== 4 || !options.every((s) => boundedText(s, 80))
    || new Set(options.map((s) => s.trim().toLowerCase())).size !== 4
    || !raw.examples.every((e) => boundedText(e?.blank, 300) && e.blank.split('___').length === 2 && boundedText(e.ja, 300))
    || new Set(raw.examples.map((e) => e.blank.trim().toLowerCase())).size !== 3) {
    throw new Error('Invalid Gemini draft: ' + word.text);
  }
  const packId = 'gemini-' + seed() + '-' + seed();
  const known = senses.find((s) => s.gloss === raw.gloss);
  const sense = known || { id: packId + '-sense', word: word.text, gloss: raw.gloss };
  const contexts = raw.examples.map((e, i) => ({
    id: packId + '-ctx-' + i, senseId: sense.id, en: e.blank.replace('___', () => word.text), ja: e.ja,
  }));
  const puzzle = {
    id: packId + '-puzzle', version: 1, type: 'common', status: 'draft', difficulty: 'basic',
    targetWords: [word.text], senseIds: [sense.id], directSenseIds: [sense.id],
    contextIds: contexts.map((c) => c.id), options, answers: [word.text],
    explanation: raw.explanation,
    sentences: raw.examples.map((e, i) => ({ text: e.blank, contextId: contexts[i].id })),
  };
  const pack = { schemaVersion: 1, packVersion: 1, packId, title: word.text, 
    senses: [sense], contexts, puzzles: [puzzle] };
  if (!validatePack(pack).ok) throw new Error('Invalid problem pack: ' + word.text);
  return pack;
}
