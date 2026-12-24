// How an entry is presented: part-of-speech names, pronunciation and sense grouping, headword emphasis
// and base forms. Pure functions, no DOM.

// The database uses single-letter codes inherited from the upstream data plus a few spelled-out labels
// added by later enrichments. [English, Vietnamese]
const POS = {
  N: ['noun', 'danh từ'], noun: ['noun', 'danh từ'], n: ['noun', 'danh từ'],
  V: ['verb', 'động từ'], verb: ['verb', 'động từ'],
  A: ['adjective', 'tính từ'], adj: ['adjective', 'tính từ'],
  D: ['adverb', 'phó từ'], adv: ['adverb', 'phó từ'],
  E: ['preposition', 'giới từ'],
  C: ['conjunction', 'liên từ'],
  P: ['pronoun', 'đại từ'], pron: ['pronoun', 'đại từ'],
  O: ['interjection', 'thán từ'],
  M: ['numeral', 'số từ'],
  Z: ['affix', 'phụ tố'], prefix: ['prefix', 'tiền tố'],
  S: ['phrase', 'cụm từ'], phrase: ['phrase', 'cụm từ'],
  idiom: ['idiom', 'thành ngữ'],
  name: ['proper noun', 'danh từ riêng'],
  abbrev: ['abbreviation', 'từ viết tắt'],
  X: ['other', 'khác'],
};

const REGION = { uk: 'UK', UK: 'UK', BrE: 'UK', 'Received-Pronunciation': 'UK', US: 'US', NAmE: 'US', 'General-American': 'US' };

export const posLabel = (code) => POS[code] || (code ? [code, ''] : ['other', 'khác']);

/** `[{ ipa, region, label }]`, each (IPA, shown region) pair once: the source data repeats some. */
export function pronunciations(entry) {
  const seen = new Set();
  const out = [];
  for (const [ipa, region] of entry.i || []) {
    const label = region ? REGION[region] || region.replace(/-/g, ' ') : '';
    const key = `${ipa}|${label}`;
    if (seen.has(key)) continue;
    seen.add(key);
    out.push({ ipa, region: region || '', label });
  }
  return out;
}

/** Senses grouped by part of speech in order of first appearance, source order kept within a group. */
export function groupSenses(entry) {
  const groups = new Map();
  for (const sense of entry.s) {
    const [en, vi] = posLabel(sense.p);
    if (!groups.has(en)) groups.set(en, { en, vi, senses: [] });
    groups.get(en).senses.push(sense);
  }
  return [...groups.values()];
}

/** The example split into `[{ text, hit }]`, `hit` marking whole-word occurrences of the headword. */
export function markHeadword(text, word) {
  let re;
  try {
    re = new RegExp(`(?<![\\p{L}])(${word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')})(?![\\p{L}])`, 'giu');
  } catch {
    return [{ text, hit: false }]; // lookbehind unsupported: plain text
  }
  const parts = [];
  let last = 0;
  let match;
  while ((match = re.exec(text))) {
    if (match.index > last) parts.push({ text: text.slice(last, match.index), hit: false });
    parts.push({ text: match[0], hit: true });
    last = match.index + match[0].length;
  }
  if (last < text.length) parts.push({ text: text.slice(last), hit: false });
  return parts;
}

/** Possible base forms of an inflected word, by simple suffix rules. Callers keep only existing words. */
export function baseForms(w) {
  const out = [];
  const add = (x) => x && x.length > 1 && x !== w && out.push(x);
  const cut = (n, tail = '') => w.slice(0, -n) + tail;
  if (/ies$/.test(w)) add(cut(3, 'y'));
  if (/es$/.test(w)) add(cut(2));
  if (/[^s]s$/.test(w)) add(cut(1));
  if (/ied$/.test(w)) add(cut(3, 'y'));
  if (/ed$/.test(w)) { add(cut(2)); add(cut(1)); if (/(.)\1ed$/.test(w)) add(cut(3)); }
  if (/ing$/.test(w)) { add(cut(3)); add(cut(3, 'e')); if (/(.)\1ing$/.test(w)) add(cut(4)); }
  if (/ier$/.test(w)) add(cut(3, 'y'));
  if (/(.)er$/.test(w)) add(cut(3));
  if (/(.)est$/.test(w)) add(cut(4));
  if (/iest$/.test(w)) add(cut(4, 'y'));
  if (/er$/.test(w)) { add(cut(2)); add(cut(1)); }
  if (/est$/.test(w)) { add(cut(3)); add(cut(2)); }
  if (/ly$/.test(w)) add(cut(2));
  return out;
}
