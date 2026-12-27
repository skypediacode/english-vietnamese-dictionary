"""House notation for English pronunciations: symbols, structure checks and comparison. No I/O, no dependencies.

House style (British, non-rhotic): /ɪ iː i e æ ɑː ɒ ɔː ʊ uː u ʌ ɜː ə eɪ aɪ ɔɪ əʊ aʊ ɪə eə ʊə/, `ɡ r tʃ dʒ ʃ ʒ θ ð ŋ`, final (r)
only where it is spelt, ˈ ˌ before the syllable, none on a lone monosyllable, one space between the words of a phrase.
"""
import re
import unicodedata
from functools import lru_cache

VOWELS = "ɪiːeæɑɒɔʊuʌɜəaoɛ"
AMERICAN_REGIONS = {"US", "NAmE", "General-American"}
V, C = f"[{VOWELS}]", f"[^ˈˌ{VOWELS}() /-]"
NUCLEUS = re.compile(f"(?:[aeɔɑ]ɪ|[aɑ]ʊ|[əo]ʊ|[ɪeʊɛ]ə|{V})ː?")
ONSETS = ("str|skr|spr|skw|spl|stj|skj|spj|pr|br|tr|dr|kr|ɡr|fr|θr|ʃr|pl|bl|kl|ɡl|fl|sl|tw|dw|kw|ɡw|sw|sp|st|sk|sm|sn|"
          "pj|bj|tj|dj|kj|fj|vj|mj|nj|hj|lj|sj|tʃ|dʒ|[pbtdkɡfvθðszʃʒhmnlrwj]")
PREFIX_STRESS = re.compile("[ˈˌ]?(?:ʌn|ɪn|dɪs|mɪs|nɒn|sʌb|(?:əʊv|ɪnt|haɪp|suːp|ʌnd|kaʊnt)ər|æn|en|ɪm)[ˈˌ]")
PREFIXED = re.compile("un|dis|mis|non|sub|over|inter|hyper|super|under|counter|in(?:a[cdprtu]|e[dflqx]|o[pr])", re.I)
SYLLABIC = re.compile("(?<=[ptkbdɡfvszʃʒθðmn])[ln](?![ɪiːeæɑɒɔʊuʌɜəaoɛjwr])")
# Symbols that mean the same thing whatever the accent.
ALIASES = [("ʧ", "tʃ"), ("ʤ", "dʒ"), ("ʦ", "ts"), ("g", "ɡ"), ("ɹ", "r"), ("ɻ", "r"), ("ɫ", "l"), ("'", "ˈ"), ("’", "ˈ"), (":", "ː"),
           ("ᵻ", "ɪ"), ("ɨ", "ɪ"), ("ʍ", "w"), ("ɛə", "eə"), ("ɛː", "eə"), ("ɑɪ", "aɪ"), ("ɑʊ", "aʊ"), ("ʌɪ", "aɪ"), ("ɪː", "iː"),
           ("ɛɪ", "eɪ"), ("əː", "ɜː"), ("ɜːː", "ɜː"), ("ʉː", "uː"), ("ʉ", "uː"), ("ɐ", "ʌ"), ("ɵ", "ʊ"), ("ʃən", "ʃn"), ("ʒən", "ʒn")]
AMERICAN = re.compile("oʊ|[ɚɝɾ]|ɑ(?![ːɪʊ̃])|ɔ(?![ːɪ̃])|ɜr")
RHOTIC = re.compile(f"r(?!\\))(?![ˈˌ]?{V})(?! [ˈˌ]?{V})")
FOREIGN = re.compile(f"[^ˈˌ{VOWELS}pbtdkɡfvθðszʃʒhmnŋlrwjx() /\\-̃]")


def strip(ipa):
    return ipa.strip().strip("/").strip()


@lru_cache(1 << 17)
def nuclei(ipa):
    """Number of syllables, syllabic l and n included."""
    return len(NUCLEUS.findall(ipa)) + len(SYLLABIC.findall(ipa.replace("(r)", "")))


def stress(ipa):
    """Index of the syllable with the primary stress; None if there is no mark."""
    if "ˈ" not in ipa:
        return 0 if nuclei(ipa) < 2 else None
    return nuclei(ipa.split("ˈ")[0])


def onset(ipa, word=""):
    """Move a stress mark written before the vowel (tˈeɪbl) to the start of its syllable (ˈteɪbl)."""
    if PREFIX_STRESS.match(ipa) and (not word or PREFIXED.match(word)) and len(re.findall(f"{C}[ˈˌ]{V}", ipa)) == 1:
        return ipa
    return re.sub(f"(?<![ˈˌ])({ONSETS})([ˈˌ])(?={V})", r"\2\1", ipa)


@lru_cache(1 << 17)
def respell(ipa, word=""):
    """Equivalent notation only: the same sounds and stress in house symbols."""
    s = unicodedata.normalize("NFC", re.sub(r"\s+", " ", strip(ipa)))
    for old, new in ALIASES:
        s = s.replace(old, new)
    s = re.sub("ɛ(?!̃)", "e", s)
    s = " ".join(onset(part, word) for part in s.split(" "))
    if " " not in s and "-" not in s and nuclei(s) == 1 and not SYLLABIC.search(s):
        s = re.sub("[ˈˌ]", "", s)
    return s


def house(word, ipa):
    """A reading from a British reference in house style. Assumes a non-American source."""
    s = unicodedata.normalize("NFD", strip(ipa)).replace(" ", "")
    for mark in ".‿̯͡ʰʔ̥̬":
        s = s.replace(mark, "")
    for old, new in (("ɹ̩", "ə(r)"), ("l̩", "l"), ("n̩", "ən"), ("m̩", "əm"), ("ɚ", "ə(r)"), ("ɝː", "ɜː(r)"), ("ɝ", "ɜː(r)"),
                     ("oʊ", "əʊ"), ("əʉ", "əʊ"), ("ɾ", "t"), (",", "ˌ"), ("(ɹ)", "(r)")):
        s = s.replace(old, new)
    s = re.sub("ɔ(?![ːɪ̃])", "ɒ", s)
    s = re.sub(r"a(?![ɪʊː])", "æ", s)
    s = re.sub(r"\(ə\)(?=[ln]$)", "", s)
    s = re.sub(r"\(([^r)])\)", r"\1", s)
    s = respell(s, word)
    if re.search("nce|ncy|ns", word) and "nts" not in word:
        s = s.replace("nts", "ns")
    if nuclei(s) > 2:
        s = re.sub(f"(?<![ˈˌ])(?<![ˈˌ]{C})(?<![ˈˌ]{C}{{2}})(?<![ˈˌ]{C}{{3}})ɪə(?!r|\\(r|$)", "iə", s)
    s = re.sub("([ptkbdɡsfvzʃʒ])əl(?=$|[z])", r"\1l", s)
    s = re.sub(r"(dʒ|l)n(?=[ts]|$)", r"\1ən", s)
    s = re.sub(r"\(r\)(?!$)", "", s)
    s = re.sub(f"r(?=$)", "(r)", s) if re.search("[əːɪʊe]r$", s) else s
    s = RHOTIC.sub("", s)
    s = re.sub("(?<=[aeɔ])i(?!ː)", "ɪ", s)
    s = re.sub(f"(?<![ˈˌ])(?<![ˈˌ]{C})(?<![ˈˌ]{C}{{2}})(?<![ˈˌ]{C}{{3}})iːə", "iə", s)
    s = re.sub(f"(ˈ.*)ˌ({C}*{NUCLEUS.pattern}(?:{C}|r(?=[)])|[()])*)$", r"\1\2", s)  # no secondary stress on the last syllable
    w = word.lower()
    if re.search("(y|ie|ey|ee|i)$", w) and nuclei(s) > 1:
        s = re.sub(f"(?<![ˈˌeaɔ])(?<![ˈˌ]{C})(?<![ˈˌ]{C}{{2}})(ɪ|iː)$", "i", s)
    s = re.sub(f"([ˈˌ]{C}*)i(?={C}|$)", r"\1iː", s)
    if re.search(r"(r|re)$", w) and re.search("(ə|ɜː|ɑː|ɔː)$", s):
        s += "(r)"
    return re.sub("[ˈˌ]", "", s) if nuclei(s) == 1 else s


def defects(ipa, region=None):
    """Structural problems visible without knowing the word."""
    found, s = [], ipa.strip("/")
    if not re.fullmatch("/[^/]+/", ipa) or s != s.strip() or "  " in s or FOREIGN.search(s) or re.search("ːː|[ˈˌ]{2}|[ˈˌ](?=[ /-]|$)", s):
        found.append("malformed")
    if ipa != unicodedata.normalize("NFC", ipa):
        found.append("unicode")
    if re.search(f"{C}[ˈˌ]{V}", s) and any(onset(part) != part for part in s.split(" ")):
        found.append("stress-position")
    if region in AMERICAN_REGIONS:
        return found
    if re.search(f"ɛ(?!̃)|ɑɪ|ɑʊ|a(?![ɪʊ])|o(?!ʊ)|ɒː|[jw](?!{V})", s):
        found.append("notation")
    if AMERICAN.search(s) or RHOTIC.search(s):
        found.append("american")
    for part in re.split("[ -]", s):
        if nuclei(part) > 1 and "ˈ" not in part and "ˌ" not in part and " " not in s:
            found.append("no-stress")
        if re.search(f"[ˈˌ]{C}*ə(?!ʊ)", part):
            found.append("stressed-schwa")
        if re.search(f"[ˈˌ]{C}*[iu](?![ːəɑɒ])", part):
            found.append("vowel-length")
    return list(dict.fromkeys(found))


def valid(ipa, word=""):
    """Fit to be written into the dictionary."""
    ipa = f"/{strip(ipa)}/"
    return not defects(ipa) and nuclei(ipa) > 0 and not re.search(r"[()](?<!\(r\))(?!r\))", ipa.replace("(r)", ""))


TOKEN = re.compile(f"tʃ|dʒ|{NUCLEUS.pattern}|[a-zŋʃʒθðɡ]|ɛ̃")
WEAK = {"ə": 0, "ɪ": 0, "i": 0, "ʊ": 0, "u": 0}
NEAR = [{"ɒ", "ɔː", "ɑː"}, {"æ", "ɑː"}, {"ɪə", "ɪ", "iː"}, {"ʊə", "ɔː", "ʊ", "uː"}, {"eə", "e"}, {"ʌ", "ə"}, {"ɜː", "ə"}, {"iː", "ɪ", "i"},
        {"uː", "ʊ", "u"}, {"e", "ɪ"}, {"əʊ", "ə"}, {"əʊ", "ɒ"}, {"e", "ə"}, {"æ", "ə"}, {"ɒ", "ə"}, {"aɪ", "ɪ"}, {"eɪ", "ə"},
        {"s", "z"}, {"θ", "ð"}, {"ʃ", "ʒ"}, {"n", "ŋ"}, {"t", "d"}, {"tʃ", "t"}, {"dʒ", "d"}, {"ʃ", "s"}, {"ʒ", "z"}, {"dʒ", "ʒ"}]


@lru_cache(1 << 17)
def tokens(ipa):
    s = strip(ipa).replace("(r)", "").replace("-", "")
    s = re.sub("jʊ(?!ə)", "juː", s).replace("iə", "ɪə").replace("iːə", "ɪə").replace("uːə", "ʊə").replace("uə", "ʊə")
    s = SYLLABIC.sub(lambda m: "ə" + m[0], re.sub("[ˈˌ ]", "", s))
    return TOKEN.findall(s)


@lru_cache(1 << 17)
def cost(a, b):
    if a == b or a in WEAK and b in WEAK:
        return 0
    if NUCLEUS.fullmatch(a) is None or NUCLEUS.fullmatch(b) is None:
        return .5 if any(a in pair and b in pair for pair in NEAR) else 1 if (NUCLEUS.fullmatch(a) is None) == (NUCLEUS.fullmatch(b) is None) else 2
    return .4 if any(a in pair and b in pair for pair in NEAR) else .8


@lru_cache(1 << 17)
def distance(a, b):
    """Weighted phoneme edit distance. Weak vowels, syllabic consonants and stress marks cost nothing."""
    a, b = tokens(a), tokens(b)
    gap = lambda x: .3 if x in ("ə", "r", "j") else 1
    row = [0]
    for y in b:
        row.append(row[-1] + gap(y))
    for x in a:
        new = [row[0] + gap(x)]
        for j, y in enumerate(b, 1):
            new.append(min(row[j] + gap(x), new[-1] + gap(y), row[j - 1] + cost(x, y)))
        row = new
    return round(row[-1], 2)


def same(a, b):
    """The same British pronunciation: only weak vowels, optional sounds of syllabic consonants and secondary stress may differ."""
    return distance(a, b) == 0 and (stress(a) == stress(b) or " " in a)


DIAPHONES = [("oʊ", "əʊ"), ("ɑɪ", "aɪ"), ("ɑʊ", "aʊ"), ("ɝː?|ɜːr?|ɚ|ər", "ə"), ("[ɪi]ːr|[ɪi]r|ɪə", "ɪ"), ("[eɛ]r|eə|er", "e"), ("ʊr|ʊə", "ʊ"),
             ("ɑː|ɔː|ɒ|ɑ|ɔ(?!ɪ)|æ", "ɒ"), ("ʌ", "ə"), ("iː|i", "ɪ"), ("uː|u", "ʊ"), ("(?<=[tdnlszθ])j", ""), ("ɛ", "e"), ("ɾ", "t"), ("nts", "ns")]


@lru_cache(1 << 17)
def diaphone(ipa):
    """One key for the British and the American reading of the same word (goat, lot, bath, thought, strut, nurse, yod, r)."""
    s = respell(ipa).replace("(r)", "")
    s = re.sub("[ˈˌ -]", "", s)
    for old, new in DIAPHONES:
        s = re.sub(old, new, s)
    s = re.sub("r(?!" + V + ")", "", s)
    s = re.sub("(?<=[ptkbdɡfvszʃʒθðmn])ə(?=[ln](?!" + V + "))", "", s)
    s = re.sub("(?<![əae])[ɪʊə](?!ə)", "ə", s)
    return re.sub(r"(.)\1", r"\1", s)


def cognate(a, b):
    """The same word in two accents: equal once the regular British-American correspondences are removed."""
    x, y = stress(respell(a)), stress(respell(b))
    return diaphone(a) == diaphone(b) and (x == y or x is None or y is None or " " in strip(a) + strip(b))


def american_spelling(word, ipa):
    """American vowels that only the spelling gives away: /ˈskɑːpɪk/ for -scopic, /ˈfetɜː/ for -fetter; also /əlli/ for -ally."""
    w, s = word.lower(), strip(ipa)
    unstressed = f"(?<![ˈˌ])(?<![ˈˌ]{C})(?<![ˈˌ]{C}{{2}})(?<![ˈˌ]{C}{{3}})"
    return bool("ɑː" in s and "o" in w and "a" not in w and not re.search("oir|oi", w)
                or nuclei(s) > 1 and re.search("(er|or|ar|re)s?$", w) and re.search(unstressed + "ɜː(\\(r\\))?z?$", s)
                or re.search("eə[nm]", s) and not re.search("ar|air|ear|ere", w)
                or re.search("ar[aeiouy]|air", w) and re.search(f"er{V}", s) and not re.search("er|ear", w)
                or re.search("ings?$", w) and re.search("[iɪə]nz?$", s) and nuclei(s) > 1 or "lli" in s and not re.search("lless|l-l|llike", w) or nuclei(s) > 1 and re.search("[^ɪ]ɜːɪ|ɜː(li|nəs)$", s) and re.search("er(y|ly|ness)|ar(ly|y)", w)
                or re.match("[ˈˌ]?(un[ˈˌ]?[^iaɪ]|ən)", s) and w.startswith("un") and not re.match("uni|una", w))


def borrow_secondary(ipa, old):
    """Keep the secondary stress of the old row when a reference leaves it out: /kɑːbəˈneɪʃəs/ -> /ˌkɑːbəˈneɪʃəs/."""
    head, marked, tail = ipa.partition("ˈ")
    before = old.partition("ˈ")[0]
    if not marked or " " in ipa or "ˌ" in head or "ˌ" not in before or nuclei(before) != nuclei(head) or nuclei(head) < 2:
        return ipa
    at = [m.start() for m in NUCLEUS.finditer(head)][nuclei(before.split("ˌ")[0])]
    start = re.search(f"(?:{ONSETS})?$", head[:at]).start()
    return head[:start] + "ˌ" + head[start:] + "ˈ" + tail
