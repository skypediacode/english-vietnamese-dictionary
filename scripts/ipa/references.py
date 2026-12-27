"""Pronunciation references (data/ipa/, see its README) and the optional eSpeak NG evidence."""
import csv
import ctypes
import gzip
import io
import json
import re
from collections import defaultdict
from pathlib import Path

from notation import AMERICAN, C, NUCLEUS, V, american_spelling, defects, house, nuclei, onset, strip, valid

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/ipa"
NARROW = re.compile(f"[jw](?!{V})|ɜː(?=[ˈˌ]?{V})|[aeɔ]ɪ\\(r|ɒː|əə|ɪŋɡ$|[æɒʌ][eæ]|ɪjə|ɜ(?!ː)|o(?!ʊ)|a(?![ɪʊ])|(?<![ˈˌ])(?<![ˈˌ]{C})(?<![ˈˌ]{C}{{2}})(?<=.{{4}})ɜː(?=\\(r\\)$)")  # /ɪj əw oː/ or /əː/ for a weak vowel
CMU = {"AA": "ɑː", "AE": "æ", "AH": "ʌ", "AO": "ɔː", "AW": "aʊ", "AY": "aɪ", "B": "b", "CH": "tʃ", "D": "d", "DH": "ð", "EH": "e", "ER": "ɜːr",
       "EY": "eɪ", "F": "f", "G": "ɡ", "HH": "h", "IH": "ɪ", "IY": "iː", "JH": "dʒ", "K": "k", "L": "l", "M": "m", "N": "n", "NG": "ŋ",
       "OW": "oʊ", "OY": "ɔɪ", "P": "p", "R": "r", "S": "s", "SH": "ʃ", "T": "t", "TH": "θ", "UH": "ʊ", "UW": "uː", "V": "v", "W": "w",
       "Y": "j", "Z": "z", "ZH": "ʒ"}


def table(name):
    path = DATA / name
    text = gzip.decompress(path.read_bytes()).decode("utf8") if name.endswith(".gz") else path.read_text("utf8")
    return [row for row in csv.reader(io.StringIO(text), delimiter="\t", quoting=csv.QUOTE_NONE) if row and not row[0].startswith("#")]


def arpabet(phones):
    """CMUdict entry -> American IPA with the primary stress placed at the start of its syllable."""
    out = []
    for phone in phones.split():
        base, level = (phone[:-1], phone[-1]) if phone[-1].isdigit() else (phone, "")
        symbol = "ə" if phone == "AH0" else "ər" if phone == "ER0" else CMU[base]
        out.append({"1": "ˈ", "2": "ˌ"}.get(level, "") + symbol)
    s = onset("".join(out))
    return re.sub("[ˈˌ]", "", s) if nuclei(s) == 1 else s


class References:
    """British readings per word with their sources; American readings and eSpeak only as supporting evidence."""

    def __init__(self, espeak=True):
        self.readings = defaultdict(list)  # word -> [(house ipa, source)]
        self.american = defaultdict(list)
        self.homographs = {word: [tuple(part.split(":", 1)) for part in rest.split()] for word, rest in table("homographs.tsv")}
        for word, ipa, source in table("readings.tsv"):
            self.add(word, ipa, source)
        for path in sorted((ROOT / "data").glob("*/*_en_vi.jsonl")):
            for line in path.read_text(encoding="utf8").rstrip("\n").split("\n"):
                record = json.loads(line)
                if not re.search("[ -]", record["word"]) and not defects(record["ipa"]) and not american_spelling(record["word"], strip(record["ipa"])):
                    self.add(record["word"], record["ipa"], "reviewed")
        for word, ipa in table("britfone.tsv.gz"):
            ipa = house(word, ipa)
            if not re.match("un|in|im|ir|re|de|pre|dis|mis|non|sub|over|out|up|down", word):
                ipa = re.sub(f"^ˌ({C}*{NUCLEUS.pattern}{C}*ˈ)", r"\1", ipa)  # Britfone marks /ˌtækˈseɪʃn/
            self.add(word, ipa, "britfone")
        for word, accent, ipa in table("wiktionary.tsv.gz"):
            if accent == "american":
                self.american[word].append((ipa, "wiktionary-us"))
            elif not (accent == "unmarked" and unlikely_british(word, ipa)):
                self.add(word, house(word, ipa), "wiktionary-rp" if accent == "british" else "wiktionary")
        for word, phones in table("cmudict.tsv.gz"):
            self.american[word].append((arpabet(phones), "cmudict"))
        self.espeak = Espeak.load() if espeak else None

    def add(self, word, ipa, source):
        ipa = strip(ipa)
        if source.startswith("wiktionary") and NARROW.search(ipa):
            return
        if (valid(ipa) or source in ("reviewed", "hand")) and (ipa, source) not in self.readings[word]:
            self.readings[word].append((ipa, source))

    def get(self, word):
        return self.readings.get(word) or self.readings.get(word.lower()) or []

    def us(self, word):
        return self.american.get(word) or self.american.get(word.lower()) or []

    def say(self, text):
        return self.espeak(text) if self.espeak else None


def unlikely_british(word, ipa):
    """An unlabelled Wiktionary reading that shows American features."""
    w = word.lower()
    return bool(AMERICAN.search(re.sub("ɔ", "ɔː", ipa)) and "oʊ" not in ipa or re.search(r"[ɚɝɾ]|ɑ(?!ː)|[oɔ]ɹ(?!ˈ)", ipa)
                or re.search("(ary|ory|ery|mony)$", w) and re.search("ˌ[^ˈˌ]{1,3}(ɛ|ɔ|oʊ)", ipa) or re.search("ile$", w) and ipa.endswith("əl/")
                or "o" in w and "a" not in w and "ɑː" in ipa or re.search("[tdn](u[b-df-hj-np-tv-z][aeiouy]|ew)", w) and re.search("[tdn]u", ipa))


class Espeak:
    """eSpeak NG through the `espeakng-loader` wheel. Its output is never written into the dictionary."""

    @classmethod
    def load(cls):
        try:
            import espeakng_loader
        except ImportError:
            return None
        return cls(espeakng_loader)

    def __init__(self, loader):
        self.library, self.cache = ctypes.CDLL(str(loader.get_library_path())), {}
        self.library.espeak_Initialize(2, 0, str(loader.get_data_path()).encode(), 0)
        if self.library.espeak_SetVoiceByName(b"gmw/en-GB-x-rp"):
            raise RuntimeError("eSpeak NG has no British English voice")
        self.speak = self.library.espeak_TextToPhonemes
        self.speak.restype, self.speak.argtypes = ctypes.c_char_p, [ctypes.POINTER(ctypes.c_char_p), ctypes.c_int, ctypes.c_int]

    def __call__(self, text):
        if text not in self.cache:
            pointer, parts = ctypes.c_char_p(text.encode()), []
            while pointer.value:
                parts.append(self.speak(ctypes.byref(pointer), 1, 2).decode())
            raw = " ".join(parts).replace("ɐ", "ə").replace("_", "")
            self.cache[text] = " ".join(house(text if " " not in text else "", part) for part in raw.split())
        return self.cache[text]
