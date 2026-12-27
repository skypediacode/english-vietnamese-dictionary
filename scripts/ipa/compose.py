"""British readings built from verified ones: regular inflection and derivation, and multiword expressions."""
import re

from notation import C, V, nuclei

UNVOICED, SIBILANT = "(?:p|t|k|f|θ)$", "(?:s|z|ʃ|ʒ)$"
DOUBLED = re.compile("[^aeiou][aeiou][^aeiouwxy]$")
SUFFIXES = [("fulness", "flnəs"), ("lessness", "ləsnəs"), ("ness", "nəs"), ("less", "ləs"), ("ment", "mənt"), ("ful", "fl"), ("like", "laɪk"),
            ("hood", "hʊd"), ("ship", "ʃɪp"), ("ish", "ɪʃ"), ("able", "əbl"), ("ably", "əbli"), ("ly", "li")]
PREFIXES = {"un": "ʌn", "non": "nɒn", "over": "əʊvə", "under": "ʌndə", "out": "aʊt", "mis": "mɪs", "re": "riː", "pre": "priː", "anti": "ænti",
            "semi": "semi", "inter": "ɪntə", "super": "suːpə", "counter": "kaʊntə", "multi": "mʌlti", "micro": "maɪkrəʊ", "sub": "sʌb", "mid": "mɪd", "electro": "ɪˌlektrəʊ", "photo": "fəʊtəʊ", "radio": "reɪdiəʊ", "hydro": "haɪdrəʊ", "macro": "mækrəʊ",
            "neuro": "njʊərəʊ", "thermo": "θɜːməʊ", "psycho": "saɪkəʊ", "bio": "baɪəʊ", "geo": "dʒiːəʊ", "astro": "æstrəʊ", "aero": "eərəʊ",
            "crypto": "krɪptəʊ", "cyto": "saɪtəʊ", "gastro": "ɡæstrəʊ", "chemo": "kiːməʊ", "pseudo": "sjuːdəʊ", "auto": "ɔːtəʊ", "poly": "pɒli",
            "mono": "mɒnəʊ", "ultra": "ʌltrə", "infra": "ɪnfrə", "intra": "ɪntrə", "extra": "ekstrə", "trans": "trænz", "post": "pəʊst",
            "dis": "dɪs", "fore": "fɔː", "tele": "teli", "endo": "endəʊ", "iso": "aɪsəʊ", "meta": "metə", "para": "pærə", "paleo": "pæliəʊ",
            "socio": "səʊsiəʊ", "physio": "fɪziəʊ", "nano": "nænəʊ", "hyper": "haɪpə", "hypo": "haɪpəʊ", "phyto": "faɪtəʊ", "cardio": "kɑːdiəʊ",
            "vaso": "veɪzəʊ", "osteo": "ɒstiəʊ", "sulpho": "sʌlfəʊ", "phospho": "fɒsfəʊ", "ferro": "ferəʊ", "hetero": "hetərəʊ", "immuno": "ɪmjʊnəʊ"}


def plain(ipa):
    return ipa[:-3] if ipa.endswith("(r)") else ipa


def link(ipa):
    return ipa[:-3] + "r" if ipa.endswith("(r)") else ipa


def plural(ipa):
    s = plain(ipa)
    return s + ("ɪz" if re.search(SIBILANT, s) else "s" if re.search(UNVOICED, s) else "z")


def past(ipa):
    s = plain(ipa)
    return s + ("ɪd" if s[-1] in "td" else "t" if re.search("(?:p|k|f|θ|s|ʃ)$", s) else "d")


def stems(word, suffix):
    """Possible base words: hopping -> hop, hoping -> hope, happily -> happy."""
    stem = word[:-len(suffix)]
    if len(stem) < 2:
        return []
    out = [stem[:-1] + "y"] if stem.endswith("i") else []
    if suffix[0] in "aei":
        if stem[-1] == stem[-2] and stem[-1] in "bdgmnprtl":
            out.append(stem[:-1])
        out += [stem + "e"] if DOUBLED.search(stem) and len(re.findall("[aeiouy]+", stem)) == 1 else [stem + "e", stem]
    else:
        out.append(stem)
        if suffix == "ly" and not stem.endswith("i"):
            out += [stem + "e", stem + "l", stem + "le"]
    return out


def derive(word, lookup, depth=0):
    """-> [(ipa, base)] by regular morphology; `lookup(base)` returns the verified readings of a base word."""
    if not re.fullmatch("[a-z]{4,}", word):
        return []
    found = []

    def bases(candidates):
        """Every known base word: `dented` may come from dent or dente."""
        known = [(ipa, base) for base in candidates for ipa in lookup(base) or ()]
        return known or [(ipa, base) for base in candidates if depth == 0 for ipa, _ in derive(base, lookup, 1)]

    def finish(ipa):
        return "ˈ" + ipa if nuclei(ipa) > 1 and "ˈ" not in ipa else ipa

    prefix = next((p for p in PREFIXES if word.startswith(p) and len(word) - len(p) >= 4 and lookup(word[len(p):])), None)
    if prefix:  # superfamily is super + family, not superfamile + ly
        pass
    elif word.endswith("s") and not re.search("(ss|us|is)$", word):
        plurals = [word[:-3] + "y"] if word.endswith("ies") else [word[:-2]] if re.search("(s|x|z|ch|sh|o)es$", word) else []
        found = [(plural(ipa), base) for ipa, base in bases(plurals + [word[:-1]])]
    elif word.endswith("ed"):
        found = [(past(ipa), base) for ipa, base in bases(stems(word, "ed"))]
    for suffix, sound in (("ing", "ɪŋ"), ("er", "ə(r)"), ("est", "ɪst"), ("ist", "ɪst"), ("ism", "ɪzəm")):
        if not found and not prefix and word.endswith(suffix):
            found = [(link(ipa) + sound, base) for ipa, base in bases(stems(word, suffix))]
    for suffix, sound in SUFFIXES:
        if found or prefix or not word.endswith(suffix):
            continue
        if word.endswith("ically"):
            found = [(ipa + "li" if ipa.endswith("ɪk") else ipa + "i", base) for ipa, base in bases([word[:-4], word[:-2]]) if re.search("ɪkl?$", ipa)]
            break
        for ipa, base in bases(stems(word, suffix)):
            if suffix in ("able", "ably", "ish"):
                ipa = link(ipa)
            else:
                ipa = plain(ipa)
                if base.endswith("y") and ipa.endswith("i") and nuclei(ipa) > 1 and suffix != "like":
                    ipa = ipa[:-1] + "ɪ"
                if suffix == "ly" and ipa.endswith("l"):
                    ipa = ipa[:-1]
            found.append((ipa + sound, base))
    for prefix, sound in PREFIXES.items():
        if not found and word.startswith(prefix) and len(word) - len(prefix) >= 4:
            for ipa, base in bases([word[len(prefix):]]):
                ipa = ipa if "ˈ" in ipa else "ˈ" + ipa
                joint = "r" if sound.endswith("ə") and re.match(f"[ˈˌ]?{V}", ipa) else ""
                found.append((("" if "ˌ" in sound else "ˌ") + sound + joint + re.sub("ˌ", "", ipa.split("ˈ")[0]) + "ˈ" + ipa.split("ˈ", 1)[1], base))
    if not found and depth == 0:  # closed compounds: coastland, bookstall
        for at in range(3, len(word) - 2):
            first, second = lookup(word[:at]), lookup(word[at:])
            if first and second:
                left, right = first[0] if "ˈ" in first[0] else "ˈ" + first[0], second[0].replace("ˈ", "ˌ")
                joined = link(left) if re.match(f"ˌ?{V}", right) else plain(left)
                found.append((joined + right, f"{word[:at]}+{word[at:]}"))
    return [(finish(ipa), base) for ipa, base in found]


PARTICLES = set("up down in out on off away back over about around round by through along forward together aside apart ahead behind under forth below after".split())
PREPOSITIONS = set("at for to of from with into upon like against without onto towards".split())
WEAK = {"a": ("ə", "ə", "eɪ"), "an": ("ən", "ən", "æn"), "the": ("ðə", "ði", "ðiː"), "of": ("əv", "əv", "ɒv"), "to": ("tə", "tu", "tuː"),
        "for": ("fə(r)", "fə(r)", "fɔː(r)"), "and": ("ənd", "ənd", "ænd"), "at": ("ət", "ət", "æt"), "from": ("frəm", "frəm", "frɒm")}
LETTERS = dict(zip("abcdefghijklmnopqrstuvwxyz", "eɪ biː siː diː iː ef dʒiː eɪtʃ aɪ dʒeɪ keɪ el em en əʊ piː kjuː ɑː(r) es tiː juː viː ˈdʌbljuː eks waɪ zed".split()))
PREFIX_WORDS = {"de": "diː", "re": "riː", "co": "kəʊ", "pre": "priː", "ex": "eks", "un": "ʌn", "non": "nɒn"}
BOUND = set("self non re co ex semi pre post half all well ill quasi anti multi un de mid vice pan".split())
ADJECTIVE = re.compile("(al|ic|ive|ous|ar|ary|ory|ed|able|ible|less|ful|ent|ant|ese|ian)$")
FIRST_STRESSED = re.compile("^(like|proof|worthy|wise|tight|\\w+ing)$")


def split(headword):
    """The words of an expression, hyphenated parts included; None if a part cannot be read."""
    groups = []
    for group in headword.replace("’", "'").split():
        parts = [part.strip(",.!?;:…\"()“”").lower() for part in group.split("-")]
        if any(not re.fullmatch("[^\\W\\d_]+(?:'[a-z]*)?", part) for part in parts):
            return None
        groups.append(parts)
    return groups


def compose(headword, tags, lookup, region=None):
    """-> (ipa, components) for a phrase or hyphenated compound, or (None, missing word).

    `tags(word)` returns the set of its parts of speech in the dictionary; `lookup(word, verb)` one verified reading.
    """
    groups = split(headword)
    if not groups or sum(map(len, groups)) < 2 or any(len(part) > 1 and part.isupper() for part in re.split("[ -]", headword)):
        return None, "tokens"
    words = [part for group in groups for part in group]
    own, last = tags(headword), len(words) - 1
    phrasal = len(groups) > 1 and (words[0] not in PARTICLES | PREPOSITIONS | set(WEAK) or words[0] == "back" and "V" in own) and all(w in PARTICLES | PREPOSITIONS for w in words[1:]) and "V" in tags(words[0])
    parts = []
    for i, word in enumerate(words):
        if word in WEAK and not (len(groups[0]) > 1 and i == 0) and not (word == "a" and (i == last or last == 1 and "V" not in own)):
            parts.append(WEAK[word][2 if i == last else 0])
        elif i == 0 and len(groups[0]) > 1 and word in PREFIX_WORDS:
            parts.append(PREFIX_WORDS[word])
        elif len(word) == 1 and word in LETTERS:
            parts.append(LETTERS[word])
        else:
            ipa = lookup(word, i == 0 and "V" in own and "N" not in own)
            if not ipa:
                return None, word
            parts.append(ipa)
    level = lambda s: s.replace("ˈ", "ˌ")
    mark = lambda s, sign: s if re.search("[ˈˌ]", s) else sign + s
    main = lambda s: s if "ˈ" in s else s.replace("ˌ", "ˈ", 1) if "ˌ" in s else "ˈ" + s
    second = lambda s: level(s) if nuclei(s) > 1 else re.sub("[ˈˌ]", "", s)
    if phrasal:
        at = next((i for i, w in enumerate(words) if w in PARTICLES), None)
        if at is None:
            parts = [main(parts[0])] + [WEAK[w][2] if w in WEAK else second(s) for w, s in zip(words[1:], parts[1:])]
        else:
            parts = [main(s) if i == at else level(mark(s, "ˌ")) if i == 0 else second(s) for i, s in enumerate(parts)]
    elif last == 1 and not set(words) & (set(WEAK) | PREPOSITIONS) and headword == headword.lower():
        compound = len(groups) == 1
        if words[0] in BOUND:
            early = False
        elif words[1] in PARTICLES or len(words[0]) == 1:
            early = True if compound else None
        elif compound and words[0] in PARTICLES | PREPOSITIONS:
            early = "N" in own
        elif "N" in own:
            early = not ("A" in tags(words[0]) and (ADJECTIVE.search(words[0]) or "N" not in tags(words[0])) or compound and words[0].endswith("ed"))
            early = early if "N" in tags(words[0]) or not early else True if compound else None
        else:
            early = ("A" not in own or bool(FIRST_STRESSED.match(words[1]))) if compound else None
        if early is not None:
            parts = [main(parts[0]), second(parts[1])] if early else [level(mark(parts[0], "ˌ")), main(parts[1])]
    for i in range(last):  # linking r and /ði/, /tu/ before a vowel
        vowel = re.match(f"[ˈˌ]?{V}", parts[i + 1])
        if parts[i].endswith("(r)") and not vowel:
            parts[i] = parts[i][:-3]
        elif words[i] in WEAK and parts[i] == WEAK[words[i]][0] and vowel:
            parts[i] = WEAK[words[i]][1]
    out, i = [], 0
    for group in groups:
        out.append(" ".join(parts[i:i + len(group)]))
        i += len(group)
    return " ".join(out), words
