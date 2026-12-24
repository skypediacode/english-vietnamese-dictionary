// Text rules shared by the data builder (Node) and the search client (browser).

/** Case-fold and normalise user input or a headword. */
export function fold(text) {
  return text
    .normalize('NFC')
    .replace(/[‘’]/g, "'")
    .trim()
    .replace(/\s+/g, ' ')
    .toLowerCase();
}

// UTF-16 code units do not sort like code points: surrogates (U+D800–DFFF) stand for code points
// above U+FFFF, so they must sort after U+E000–FFFF.
const rank = (c) => (c >= 0xe000 ? c - 0x800 : c >= 0xd800 ? c + 0x2000 : c);

/** Code point order, the same order as SQLite's BINARY collation. */
export function compare(a, b) {
  const n = Math.min(a.length, b.length);
  for (let i = 0; i < n; i++) {
    const x = a.charCodeAt(i);
    const y = b.charCodeAt(i);
    if (x !== y) return rank(x) - rank(y);
  }
  return a.length - b.length;
}
