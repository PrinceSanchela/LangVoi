"""
Translation Engine for LangVoi Voice Studio Pro.
Translates detected speech transcripts into any world language using Google Translate API.
Supports 100+ target languages with high accuracy.
"""

import urllib.request
import urllib.parse
import json
import threading
from concurrent.futures import ThreadPoolExecutor

try:
    import httpx
except Exception:
    httpx = None


# Comprehensive world language codes for translation targets
TRANSLATION_LANGUAGES = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "es": "Spanish (Español)",
    "fr": "French (Français)",
    "de": "German (Deutsch)",
    "zh-CN": "Chinese Simplified (简体中文)",
    "zh-TW": "Chinese Traditional (繁體中文)",
    "ja": "Japanese (日本語)",
    "ko": "Korean (한국어)",
    "ar": "Arabic (العربية)",
    "ru": "Russian (Русский)",
    "pt": "Portuguese (Português)",
    "it": "Italian (Italiano)",
    "th": "Thai (ไทย)",
    "vi": "Vietnamese (Tiếng Việt)",
    "id": "Indonesian (Bahasa)",
    "ms": "Malay (Bahasa Melayu)",
    "tr": "Turkish (Türkçe)",
    "nl": "Dutch (Nederlands)",
    "pl": "Polish (Polski)",
    "uk": "Ukrainian (Українська)",
    "cs": "Czech (Čeština)",
    "ro": "Romanian (Română)",
    "hu": "Hungarian (Magyar)",
    "sv": "Swedish (Svenska)",
    "da": "Danish (Dansk)",
    "no": "Norwegian (Norsk)",
    "fi": "Finnish (Suomi)",
    "el": "Greek (Ελληνικά)",
    "he": "Hebrew (עברית)",
    "bn": "Bengali (বাংলা)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "ur": "Urdu (اردو)",
    "fa": "Persian (فارسی)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "gu": "Gujarati (ગુજરાતી)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ml": "Malayalam (മലയാളം)",
    "mr": "Marathi (मराठी)",
    "or": "Odia (ଓଡ଼ିଆ)",
    "as": "Assamese (অসমীয়া)",
    "sa": "Sanskrit (संस्कृतम्)",
    "sd": "Sindhi (سنڌي / सिंधी)",
    "ks": "Kashmiri (कॉशुर / کٲشُر)",
    "kok": "Konkani (कोंकणी)",
    "mai": "Maithili (मैथिली)",
    "doi": "Dogri (डोगरी)",
    "brx": "Bodo (बड़ो)",
    "sat": "Santali (ᱥᱟᱱᱛᱟᱲᱤ)",
    "mni": "Manipuri (ꯃꯤꯇꯩꯂꯣꯟ)",
    "ne": "Nepali (नेपाली)",
    "si": "Sinhala (සිංහල)",
    "km": "Khmer (ភាសាខ្មែរ)",
    "my": "Myanmar (မြန်မာ)",
    "lo": "Lao (ລາວ)",
    "sw": "Swahili (Kiswahili)",
    "am": "Amharic (አማርኛ)",
    "bg": "Bulgarian (Български)",
    "hr": "Croatian (Hrvatski)",
    "sk": "Slovak (Slovenčina)",
    "sl": "Slovenian (Slovenščina)",
    "sr": "Serbian (Српски)",
    "ca": "Catalan (Català)",
    "fil": "Filipino (Tagalog)",
    "af": "Afrikaans",
    "sq": "Albanian (Shqip)",
    "et": "Estonian (Eesti)",
    "lv": "Latvian (Latviešu)",
    "lt": "Lithuanian (Lietuvių)",
    "mk": "Macedonian (Македонски)",
    "ga": "Irish (Gaeilge)",
    "cy": "Welsh (Cymraeg)",
    "is": "Icelandic (Íslenska)",
    "mt": "Maltese (Malti)",
    "ka": "Georgian (ქართული)",
    "hy": "Armenian (Հայերեն)",
    "az": "Azerbaijani (Azərbaycan)",
    "uz": "Uzbek (Oʻzbek)",
    "kk": "Kazakh (Қазақ)",
    "mn": "Mongolian (Монгол)",
    "zu": "Zulu (isiZulu)",
    "yo": "Yoruba (Èdè Yorùbá)",
    "ig": "Igbo (Asụsụ Igbo)",
    "ha": "Hausa",
    "la": "Latin (Latina)",
}

try:
    from .languages_db import LANGUAGES
    for _code, _meta in LANGUAGES.items():
        if _code not in TRANSLATION_LANGUAGES:
            _name = _meta.get("name", _code.upper())
            _native = _meta.get("native_name", "")
            _disp = f"{_name} ({_native})" if _native and _native != _name else _name
            TRANSLATION_LANGUAGES[_code] = _disp
except Exception:
    pass



class Translator:
    """High-accuracy, cached & chunked translator using Google Translate API."""

    ENDPOINT = "https://translate.googleapis.com/translate_a/single"
    _CACHE_MAX = 512
    _cache: dict = {}
    _cache_lock = threading.Lock()
    _client_lock = threading.Lock()
    _http_client = None
    _MAX_CHUNK_CHARS = 1800

    @classmethod
    def _get_http_client(cls):
        """Returns a shared thread-safe httpx.Client with pooled TLS connections."""
        if httpx is None:
            return None
        with cls._client_lock:
            if cls._http_client is None:
                cls._http_client = httpx.Client(
                    timeout=httpx.Timeout(connect=6.0, read=12.0, write=10.0, pool=10.0),
                    limits=httpx.Limits(max_connections=16, max_keepalive_connections=8),
                )
            return cls._http_client

    @classmethod
    def _split_chunks(cls, text: str) -> list:
        """Split long text on sentence/newline boundaries to avoid URL length limits."""
        text = text.strip()
        if len(text) <= cls._MAX_CHUNK_CHARS:
            return [text]
        chunks = []
        current = []
        cur_len = 0
        # Split by sentences or newlines
        import re
        parts = re.split(r'(?<=[.!?。\n])\s+', text)
        for part in parts:
            if not part:
                continue
            if cur_len + len(part) + 1 > cls._MAX_CHUNK_CHARS and current:
                chunks.append(" ".join(current))
                current = [part]
                cur_len = len(part)
            else:
                current.append(part)
                cur_len += len(part) + 1
        if current:
            chunks.append(" ".join(current))
        return chunks or [text]

    @classmethod
    def _parse_google_response(cls, data, source_lang: str) -> tuple:
        """Parses translate_a/single or clients5/translate_a/t JSON responses."""
        if isinstance(data, list) and data:
            # clients5 dict-chrome-ex format: ["translated"] or [["translated", "src"]]
            if isinstance(data[0], str):
                return data[0], source_lang
            if isinstance(data[0], list) and data[0] and isinstance(data[0][0], str):
                det = data[0][1] if len(data[0]) > 1 and isinstance(data[0][1], str) else source_lang
                return data[0][0], det
            # Standard translate_a/single format: [[[seg, orig, ...], ...], None, "src"]
            if isinstance(data[0], list):
                translated_segments = [seg[0] for seg in data[0] if isinstance(seg, list) and seg and seg[0]]
                detected_src = data[2] if len(data) > 2 and isinstance(data[2], str) and data[2] else source_lang
                return "".join(translated_segments), detected_src
        raise ValueError("Unexpected translation response format")

    @classmethod
    def _http_get_json(cls, url: str, params: dict, headers: dict):
        client = cls._get_http_client()
        if client is not None:
            resp = client.get(url, params=params, headers=headers)
            resp.raise_for_status()
            return resp.json()
        full_url = url + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(full_url, headers=headers)
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode("utf-8"))

    @classmethod
    def _translate_chunk(cls, chunk: str, source_lang: str, target_lang: str) -> tuple:
        """Translates a single chunk with multi-endpoint 429 fallback + retry/backoff."""
        import time
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        }

        providers = [
            (cls.ENDPOINT, {"client": "gtx", "sl": source_lang, "tl": target_lang, "dt": "t", "q": chunk}),
            ("https://clients5.google.com/translate_a/t", {"client": "dict-chrome-ex", "sl": source_lang, "tl": target_lang, "q": chunk}),
            (cls.ENDPOINT, {"client": "at", "sl": source_lang, "tl": target_lang, "dt": "t", "q": chunk}),
        ]

        last_err = None
        for endpoint, params in providers:
            for attempt in range(2):
                try:
                    data = cls._http_get_json(endpoint, params, headers)
                    tx, det = cls._parse_google_response(data, source_lang)
                    if tx:
                        return tx, det
                except Exception as e:
                    last_err = e
                    err_str = str(e)
                    # On 429 rate-limit, immediately switch to next provider instead of hammering the same one
                    if "429" in err_str:
                        break
                    if attempt == 0:
                        time.sleep(0.25)

        # Final independent fallback: MyMemory API (when source_lang is known)
        if source_lang and source_lang != "auto":
            try:
                mm_src = source_lang.split("-")[0]
                mm_tgt = target_lang if target_lang in ("zh-CN", "zh-TW") else target_lang.split("-")[0]
                mm_data = cls._http_get_json(
                    "https://api.mymemory.translated.net/get",
                    {"q": chunk[:500], "langpair": f"{mm_src}|{mm_tgt}"},
                    headers,
                )
                tx_text = (mm_data.get("responseData") or {}).get("translatedText", "")
                if tx_text and mm_data.get("responseStatus") == 200:
                    return tx_text, source_lang
            except Exception as e:
                last_err = e

        raise last_err

    @classmethod
    def translate(cls, text: str, source_lang: str = "auto", target_lang: str = "en") -> dict:
        """
        Translates text from source language to target language with LRU caching & chunking.
        """
        if not text or not text.strip():
            return {
                "translated_text": "",
                "source_lang": source_lang,
                "target_lang": target_lang,
                "success": False,
                "error": "No text to translate."
            }

        clean_text = text.strip()
        if source_lang == "multilingual":
            source_lang = "auto"
        if target_lang == "zh":
            target_lang = "zh-CN"

        cache_key = (clean_text, source_lang, target_lang)
        with cls._cache_lock:
            if cache_key in cls._cache:
                cached = cls._cache[cache_key].copy()
                cached["cached"] = True
                return cached

        try:
            # If text contains multiple lines (e.g., multilingual timeline), translate lines in parallel
            # with auto-detection per line when source_lang == 'auto' so mixed languages translate fast & cleanly.
            if "\n" in clean_text and source_lang == "auto":
                lines = clean_text.splitlines()
                work_indices = []
                work_texts = []
                for idx_ln, ln in enumerate(lines):
                    s_ln = ln.strip()
                    if not s_ln or s_ln.startswith("━") or s_ln.startswith("TIMELINE (") or s_ln.startswith("🌐 MULTILINGUAL") or s_ln == "CHRONOLOGICAL LANGUAGE TIMELINE:":
                        continue
                    work_indices.append(idx_ln)
                    work_texts.append(s_ln)

                translated_lines = list(lines)
                detected_langs = []
                if work_texts:
                    def _tx_line(txt_item):
                        return cls._translate_chunk(txt_item, "auto", target_lang)

                    workers = min(2, len(work_texts))
                    with ThreadPoolExecutor(max_workers=workers) as ex:
                        results_list = list(ex.map(_tx_line, work_texts))

                    for pos, (tx_ln, det_ln) in zip(work_indices, results_list):
                        translated_lines[pos] = tx_ln
                        if det_ln and det_ln != "auto":
                            detected_langs.append(det_ln)

                result = {
                    "translated_text": "\n".join(translated_lines),
                    "source_lang": detected_langs[0] if detected_langs else "auto",
                    "detected_languages": list(dict.fromkeys(detected_langs)),
                    "target_lang": target_lang,
                    "success": True,
                    "error": None
                }
            else:
                chunks = cls._split_chunks(clean_text)
                if len(chunks) > 1:
                    workers = min(2, len(chunks))
                    with ThreadPoolExecutor(max_workers=workers) as ex:
                        chunk_res = list(ex.map(lambda c: cls._translate_chunk(c, source_lang, target_lang), chunks))
                else:
                    chunk_res = [cls._translate_chunk(chunks[0], source_lang, target_lang)]

                out_parts = [p for p, _ in chunk_res if p]
                detected_src = source_lang
                if source_lang == "auto":
                    for _, det in chunk_res:
                        if det and det != "auto":
                            detected_src = det
                            break

                result = {
                    "translated_text": " ".join(out_parts).strip(),
                    "source_lang": detected_src,
                    "target_lang": target_lang,
                    "success": True,
                    "error": None
                }
            with cls._cache_lock:
                if len(cls._cache) >= cls._CACHE_MAX:
                    cls._cache.pop(next(iter(cls._cache)))
                cls._cache[cache_key] = result.copy()
            return result

        except Exception as e:
            return {
                "translated_text": "",
                "source_lang": source_lang,
                "target_lang": target_lang,
                "success": False,
                "error": str(e)
            }

    @classmethod
    def translate_async(cls, text: str, source_lang: str, target_lang: str, callback):
        """Non-blocking translation. Calls callback(result_dict) when done."""
        def _worker():
            result = cls.translate(text, source_lang, target_lang)
            callback(result)
        threading.Thread(target=_worker, daemon=True).start()

    @classmethod
    def get_language_name(cls, code: str) -> str:
        """Returns the display name for a language code."""
        return TRANSLATION_LANGUAGES.get(code, code.upper())

    @classmethod
    def get_all_targets(cls) -> dict:
        """Returns all available translation target languages."""
        return TRANSLATION_LANGUAGES.copy()
