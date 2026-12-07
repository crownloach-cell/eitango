import { matchWord, PLAYABLE_STATUS } from './packs.js';
import { mulberry32, shuffle } from './rng.js';

export const MEANING_QUIZ_SIZE = 5;

export function buildMeaningQuiz(index, words, reports, seed) {
  const rnd = mulberry32(seed);
  const normalize = (word) => word.normalize('NFKC').trim().toLowerCase();
  const knownMeanings = new Map();
  for (const { word, gloss } of Object.values(index.senses)) {
    const key = normalize(word);
    if (!knownMeanings.has(key)) knownMeanings.set(key, new Set());
    knownMeanings.get(key).add(normalize(gloss));
  }

  const candidates = new Map();
  for (const puzzle of index.puzzles) {
    if (!PLAYABLE_STATUS.includes(puzzle.status) || reports[puzzle.id]?.suspended) continue;
    for (const id of new Set([...(puzzle.senseIds || []), ...(puzzle.directSenseIds || [])])) {
      const sense = index.senses[id];
      if (!sense || sense.helper || !sense.gloss.trim() || !puzzle.targetWords.includes(sense.word)) continue;
      if (matchWord(sense.word, words, !!index.caseSensitive[sense.word])?.suspended) continue;
      const key = normalize(sense.word);
      if (!candidates.has(key)) candidates.set(key, new Set());
      candidates.get(key).add(sense);
    }
  }

  const glosses = new Map();
  for (const senses of candidates.values()) {
    for (const { gloss } of senses) glosses.set(normalize(gloss), gloss.trim());
  }

  const questions = [];
  for (const [key, senses] of shuffle([...candidates], rnd)) {
    // 同じ単語の別の意味が誤答に混ざらないようにする。
    const wrong = [...glosses].filter(([gloss]) => !knownMeanings.get(key).has(gloss));
    if (wrong.length < 3) continue;
    const { word, gloss } = shuffle([...senses], rnd)[0];
    const answer = gloss.trim();
    const options = shuffle([answer, ...shuffle(wrong, rnd).slice(0, 3).map(([, label]) => label)], rnd);
    questions.push({ word, answer, options });
    if (questions.length === MEANING_QUIZ_SIZE) break;
  }
  return questions;
}
