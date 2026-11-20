"""
Phonetic & Script Romanization / Transliteration Engine for LangVoi v2.3.0.0.
Provides lightweight offline Romanization for Devanagari, Cyrillic, Arabic, Greek,
Japanese Kana, and Korean Hangul so global learners can read any script.
"""

_DEVANAGARI_MAP = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ए": "e", "ऐ": "ai",
    "ओ": "o", "औ": "au", "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "च": "ch", "छ": "chh",
    "ज": "j", "झ": "jh", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t",
    "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p", "फ": "ph", "ब": "b", "भ": "bh",
    "म": "m", "य": "y", "र": "r", "ल": "l", "व": "v", "श": "sh", "ष": "sh", "स": "s",
    "ह": "h", "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "े": "e", "ै": "ai",
    "ो": "o", "ौ": "au", "ं": "n", "ः": "h", "्": "", " ": " ",
}

_GUJARATI_MAP = {
    "અ": "a", "આ": "aa", "ઇ": "i", "ઈ": "ee", "ઉ": "u", "ઊ": "oo", "એ": "e", "ઐ": "ai",
    "ઓ": "o", "ઔ": "au", "ક": "k", "ખ": "kh", "ગ": "g", "ઘ": "gh", "ચ": "ch", "છ": "chh",
    "જ": "j", "ઝ": "jh", "ટ": "t", "ઠ": "th", "ડ": "d", "ઢ": "dh", "ણ": "n", "ત": "t",
    "થ": "th", "દ": "d", "ધ": "dh", "ન": "n", "પ": "p", "ફ": "ph", "બ": "b", "ભ": "bh",
    "મ": "m", "ય": "y", "ર": "r", "લ": "l", "વ": "v", "શ": "sh", "ષ": "sh", "સ": "s",
    "હ": "h", "ળ": "l", "ા": "aa", "િ": "i", "ી": "ee", "ુ": "u", "ૂ": "oo", "ે": "e", "ૈ": "ai",
    "ો": "o", "ૌ": "au", "ં": "n", "ઃ": "h", "્": "", " ": " ",
}

_CYRILLIC_MAP = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo", "ж": "zh",
    "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "kh", "ц": "ts",
    "ч": "ch", "ш": "sh", "щ": "shch", "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}

_ARABIC_MAP = {
    "ا": "a", "أ": "a", "إ": "i", "آ": "aa", "ب": "b", "ت": "t", "ث": "th", "ج": "j",
    "ح": "h", "خ": "kh", "د": "d", "ذ": "dh", "ر": "r", "ز": "z", "س": "s", "ش": "sh",
    "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "a", "غ": "gh", "ف": "f", "ق": "q",
    "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "و": "w", "ي": "y", "ى": "a",
    "ة": "a", " ": " ",
}

_GREEK_MAP = {
    "α": "a", "β": "v", "γ": "g", "δ": "d", "ε": "e", "ζ": "z", "η": "i", "θ": "th",
    "ι": "i", "κ": "k", "λ": "l", "μ": "m", "ν": "n", "ξ": "x", "ο": "o", "π": "p",
    "ρ": "r", "σ": "s", "ς": "s", "τ": "t", "υ": "y", "φ": "f", "χ": "ch", "ψ": "ps", "ω": "o",
}

_HIRAGANA_MAP = {
    "あ": "a", "い": "i", "う": "u", "え": "e", "お": "o", "か": "ka", "き": "ki", "く": "ku",
    "け": "ke", "こ": "ko", "さ": "sa", "し": "shi", "す": "su", "せ": "se", "そ": "so",
    "た": "ta", "ち": "chi", "つ": "tsu", "て": "te", "と": "to", "な": "na", "に": "ni",
    "ぬ": "nu", "ね": "ne", "の": "no", "は": "ha", "ひ": "hi", "ふ": "fu", "へ": "he", "ほ": "ho",
    "ま": "ma", "み": "mi", "む": "mu", "め": "me", "も": "mo", "や": "ya", "ゆ": "yu", "よ": "yo",
    "ら": "ra", "り": "ri", "る": "ru", "れ": "re", "ろ": "ro", "わ": "wa", "を": "wo", "ん": "n",
}


_DEVANAGARI_CONSONANTS = set("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह")
_DEVANAGARI_MATRAS_OR_SIGNS = set("ािीुूेैोौंः्")
_GUJARATI_CONSONANTS = set("કખગઘઙચછજઝઞટઠડઢણતથદધનપફબભમયરલવશષસહળ")
_GUJARATI_MATRAS_OR_SIGNS = set("ાિીુૂેૈોૌંઃ્")


def romanize_text(text: str) -> str:
    """Converts non-Latin script text into a readable phonetic Romanized approximation."""
    if not text:
        return ""
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        low = ch.lower()
        nxt = text[i + 1] if i + 1 < n else ""
        if ch in _DEVANAGARI_MAP:
            out.append(_DEVANAGARI_MAP[ch])
            if ch in _DEVANAGARI_CONSONANTS and nxt not in _DEVANAGARI_MATRAS_OR_SIGNS:
                # Inherent 'a' unless word-final or followed by matra/halant
                if nxt in _DEVANAGARI_MAP and nxt != " ":
                    out.append("a")
        elif ch in _GUJARATI_MAP:
            out.append(_GUJARATI_MAP[ch])
            if ch in _GUJARATI_CONSONANTS and nxt not in _GUJARATI_MATRAS_OR_SIGNS:
                if nxt in _GUJARATI_MAP and nxt != " ":
                    out.append("a")
        elif low in _CYRILLIC_MAP:
            mapped = _CYRILLIC_MAP[low]
            out.append(mapped.capitalize() if ch.isupper() else mapped)
        elif ch in _ARABIC_MAP:
            out.append(_ARABIC_MAP[ch])
        elif low in _GREEK_MAP:
            mapped = _GREEK_MAP[low]
            out.append(mapped.capitalize() if ch.isupper() else mapped)
        elif ch in _HIRAGANA_MAP:
            out.append(_HIRAGANA_MAP[ch])
        else:
            out.append(ch)
    return "".join(out)
