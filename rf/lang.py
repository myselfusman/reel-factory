"""Languages: what changes when a project is English, Urdu or Persian.

A project has ONE language (`rf new ... --lang en|ur|fa`, saved in the project's config.json as "language"). Every
module that touches text (transcription, captions, covers, SRT, QA, plan checks) asks this module instead of assuming
Persian, so the rest of the engine stays language-neutral:

  fa  Persian, right to left: rf/persian.py (ی ک, ZWNJ, Persian punctuation and digits, LTR islands for English terms)
  ur  Urdu, right to left, in Urdu script (Nastaliq font). Never Hindi / Devanagari: a Devanagari letter anywhere in a
      transcript, plan or deliverable is reported as a problem. English terms stay in Latin script, as LTR islands.
  en  English, left to right. Any Arabic-script run inside an English line becomes an RTL island.

Everything here is pure and deterministic (tests/test_lang.py). The active language is set when a Project is opened
(common.Project) and defaults to config "language".
"""
from __future__ import annotations

import html
import re
import unicodedata

from . import persian as fa

LANGS = {
    "en": {"name": "English", "dir": "ltr", "whisper": "en", "html": "en", "fonts": ("latin",), "list_sep": ", ", "vs": "or",
           "line_height": 1.22},
    "ur": {"name": "Urdu", "dir": "rtl", "whisper": "ur", "html": "ur", "fonts": ("ur", "latin"), "list_sep": "، ", "vs": "یا",
           "line_height": 2.0},
    "fa": {"name": "Persian", "dir": "rtl", "whisper": "fa", "html": "fa", "fonts": ("fa", "latin"), "list_sep": "، ", "vs": "یا",
           "line_height": 1.42},
}
DEFAULT = "en"

_active = {"code": None}


def set_active(code):
    code = (code or DEFAULT).lower()
    if code not in LANGS:
        raise SystemExit(f"language {code!r} is not supported (one of: {', '.join(LANGS)})")
    _active["code"] = code
    return code


def code():
    if _active["code"] is None:
        from .common import config
        set_active(config().get("language", DEFAULT))
    return _active["code"]


def profile(c=None):
    return LANGS[c or code()]


def name(c=None):
    return profile(c)["name"]


def is_rtl(c=None):
    return profile(c)["dir"] == "rtl"


def dir_(c=None):
    return profile(c)["dir"]


def html_lang(c=None):
    return profile(c)["html"]


def whisper_language(c=None):
    return profile(c)["whisper"]


def list_sep(c=None):
    return profile(c)["list_sep"]


def vs_word(c=None):
    return profile(c)["vs"]


# ------------------------------------------------------------------ scripts
ARABIC_SCRIPT = re.compile("[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")
LATIN_LETTER = fa.LATIN_LETTER
DEVANAGARI = re.compile("[ऀ-ॿ꣠-ꣿ]")
UR_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
TO_LATIN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def has_arabic_script(s):
    return bool(ARABIC_SCRIPT.search(s or ""))


def has_latin(s):
    return bool(LATIN_LETTER.search(s or ""))


def has_devanagari(s):
    return bool(DEVANAGARI.search(s or ""))


def has_native(s, c=None):
    """a letter of the project's own script (Arabic script for ur / fa, Latin for en)"""
    return has_latin(s) if (c or code()) == "en" else has_arabic_script(s)


def is_ltr_word(w, c=None):
    """a word that reads left to right inside a caption (every word in English; Latin words in ur / fa)"""
    if (c or code()) == "en":
        return not has_arabic_script(w)
    return has_latin(w) and not has_arabic_script(w)


# ------------------------------------------------------------------ Urdu
UR_CHAR_MAP = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک", "ـ": None})
UR_FUNCTION_WORDS = {"اور", "کہ", "لیکن", "مگر", "یا", "اگر", "جب", "جو", "یہ", "وہ", "ایک", "کیونکہ", "بلکہ", "تاکہ",
                     "کا", "کی", "کے", "اس", "ان", "تو"}
EN_FUNCTION_WORDS = {"the", "a", "an", "to", "of", "and", "in", "on", "for", "with", "or", "but", "so", "that", "this",
                     "my", "your", "our", "is", "are", "at", "by", "from", "if", "as", "it's", "its", "i"}


def ur_digits_mode():
    """Urdu digits: "latin" (0-9, what most Urdu reels and phones show) or "urdu" (۰-۹); config language_digits"""
    try:
        from .common import config
        return config().get("language_digits", {}).get("ur", "latin")
    except Exception:
        return "latin"


def ur_normalize_chars(s):
    """Arabic code points -> the Urdu ones (ي ى -> ی, ك -> ک), no tatweel, single spaces. ہ / ھ / ے are kept as written."""
    s = (s or "").translate(UR_CHAR_MAP)
    s = re.sub(r"[ \t ]+", " ", s)
    return s.strip()


def ur_fix_punct(s):
    """Urdu punctuation in Urdu text: ، ؛ ؟ and the Urdu full stop ۔ after an Urdu word; no space before punctuation"""
    if not has_arabic_script(s):
        return s
    s = re.sub(r"(?<![A-Za-z0-9]),(?![0-9])", "،", s)
    s = re.sub(r"(?<![A-Za-z0-9]);", "؛", s)
    s = re.sub(r"(?<![A-Za-z0-9])\?", "؟", s)
    s = re.sub(r"(?<=[؀-ۿ])\.(?=\s|$)", "۔", s)
    s = re.sub(r"\s+([،؛؟۔!:])", r"\1", s)
    s = re.sub(r"([،؛؟۔!])(?=[^\s\d»)])", r"\1 ", s)
    return s


def ur_digits(s):
    if ur_digits_mode() == "urdu" and has_arabic_script(s):
        return "".join(t if has_latin(t) else t.translate(UR_DIGITS) for t in re.split(r"(\s+)", s))
    return s.translate(TO_LATIN_DIGITS)


# ------------------------------------------------------------------ English
def en_normalize_chars(s):
    s = unicodedata.normalize("NFC", s or "")
    s = re.sub(r"[ \t ]+", " ", s)
    return s.strip()


def en_fix_punct(s):
    s = re.sub(r"\s+([,.;:!?…])", r"\1", s)
    return re.sub(r"\bi\b", "I", s)


RTL_RUN = re.compile("[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿][؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿‌ ]*(?<! )")


def en_bidi_html(s, cls="rt"):
    """English line -> HTML; any Arabic-script run is an isolated RTL island"""
    s = s or ""
    out, last = [], 0
    for m in RTL_RUN.finditer(s):
        out.append(html.escape(s[last:m.start()], quote=False))
        out.append(f'<bdi dir="rtl" class="{cls}">{html.escape(m.group(0), quote=False)}</bdi>')
        last = m.end()
    out.append(html.escape(s[last:], quote=False))
    return "".join(out)


# ------------------------------------------------------------------ dispatch (the active language)
def normalize_chars(s, c=None):
    c = c or code()
    if c == "fa":
        return fa.normalize_chars(s)
    if c == "ur":
        return ur_normalize_chars(s)
    return en_normalize_chars(s)


def normalize_text(s, digits=True, c=None):
    """the display form of a line in the project language"""
    c = c or code()
    if c == "fa":
        return fa.normalize_text(s, digits)
    if c == "ur":
        s = ur_fix_punct(ur_normalize_chars(s))
        return ur_digits(s) if digits else s
    return en_fix_punct(en_normalize_chars(s))


def display_digits(s, c=None):
    """numbers shown on screen (an index, a counter) in the project's digits"""
    c = c or code()
    s = str(s)
    if c == "fa":
        return s.translate(fa.FA_DIGITS)
    if c == "ur":
        return s.translate(UR_DIGITS) if ur_digits_mode() == "urdu" else s
    return s


PUNCT = "،؛؟.!?,;:«»\"'()…۔“”‘’"


def strip_punct(s):
    return (s or "").strip(PUNCT)


END_PUNCT = re.compile(r"[.!?؟…۔]$")


def end_punct():
    return END_PUNCT


def function_words(c=None):
    c = c or code()
    if c == "fa":
        return fa.FUNCTION_WORDS
    if c == "ur":
        return UR_FUNCTION_WORDS | EN_FUNCTION_WORDS
    return EN_FUNCTION_WORDS


def bidi_html(s, cls=None, c=None):
    """plan text -> HTML that keeps its word order: in ur / fa every Latin run is an LTR island; in en every Arabic-script
    run is an RTL island"""
    c = c or code()
    if c == "en":
        return en_bidi_html(s, cls or "rt")
    return fa.bidi_html(s, cls=cls or "lt")


def tokens_html(tokens, emph=None, cls="lt", em_cls="em", word_ids=None, c=None):
    """display tokens of one caption -> HTML in reading order (karaoke spans when word_ids is given). Persian and Urdu go
    through the RTL builder (consecutive Latin tokens share ONE island); English is a plain left-to-right line."""
    c = c or code()
    if c == "fa":
        return fa.tokens_html(tokens, emph, cls, em_cls, word_ids)
    if c == "ur":
        h = fa.tokens_html(tokens, emph, cls, em_cls, word_ids)
        if ur_digits_mode() != "urdu":                 # persian.tokens_html writes Persian digits: Urdu keeps 0-9
            h = h.translate(TO_LATIN_DIGITS)
        return h
    emph = emph or [False] * len(tokens)
    out = []
    for k, (t, e) in enumerate(zip(tokens, emph)):
        h = en_bidi_html(t)
        if word_ids is None:
            out.append(f'<span class="{em_cls}">{h}</span>' if e else h)
        else:
            i = word_ids[k]
            ltr = " ltr" if not has_arabic_script(t) else ""
            out.append(f'<span class="w{ltr}" id="{i}">{h}<span class="f" id="{i}f" aria-hidden="true"><span>{h}</span></span></span>')
    return " ".join(out)


def srt_line(s, c=None):
    c = c or code()
    if c in ("fa", "ur"):
        return fa.srt_line(s)
    return (s or "").strip()


def prepare_tokens(toks, c=None):
    """Whisper tokens -> display tokens in the project language (character forms, and for Persian ZWNJ + split affixes)"""
    c = c or code()
    out = []
    for t in toks:
        t = dict(t, raw=t.get("raw", t["w"]))
        t["w"] = fa.fix_zwnj(fa.normalize_chars(t["w"])) if c == "fa" else normalize_chars(t["w"], c)
        out.append(t)
    return fa.join_split_affixes(out) if c == "fa" else out


def script_problems(s, c=None):
    """text problems that are about the script, not the style: Hindi (Devanagari) anywhere, Arabic ي / ك in Persian or
    Urdu, Arabic-script letters in an English deliverable line"""
    c = c or code()
    issues = []
    if has_devanagari(s):
        issues.append("Devanagari (Hindi) letters: Urdu must be written in Urdu script" if c == "ur"
                      else "Devanagari (Hindi) letters")
    if c in ("fa", "ur") and re.search("[يك]", s or ""):
        issues.append("Arabic ي/ك (use ی/ک)")
    return issues


def typography_problems(line, c=None):
    """deliverable-text typography (qa.check_text): the script problems plus the language's punctuation rules"""
    c = c or code()
    issues = script_problems(line, c)
    if c in ("fa", "ur") and has_arabic_script(line) and re.search(r"(?<![A-Za-z0-9])[?;](?![A-Za-z0-9])", line):
        issues.append(f"Latin ? or ; in a {name(c)} line")
    if c == "fa" and re.search(r"(^|\s)ن?می\s", line):
        issues.append("space after می")
    if c == "en" and re.search(r"\s{2,}", line.strip()):
        issues.append("double space")
    return issues


# ------------------------------------------------------------------ layout
_SWAP = {"left": "right", "right": "left"}


def _swap_words(s):
    return re.sub(r"\b(left|right)\b", lambda m: _SWAP[m.group(1)], s)


def mirror_css(css):
    """the RTL stylesheet -> its left-to-right mirror: direction rtl -> ltr, left <-> right in positions, text-align,
    transform-origin, background-position, gradients and
    border-left / border-right (arrowheads). A block marked /*keep*/ (the centred captions, which own their
    reading direction) is left as written; inside a block that is explicitly `direction: ltr` (code, terms, numbers)
    text-align stays as written."""
    out = []
    for block in re.split(r"(?<=\})", css):
        if "/*keep*/" in block:
            out.append(block)
            continue
        ltr_block = "direction: ltr" in block

        def decl(m):
            sep, p, val = m.group(1), m.group(2), m.group(3)
            if p in ("left", "right"):
                return f"{sep}{_SWAP[p]}:{val}"
            if p in ("border-left", "border-right"):        # arrowheads drawn with borders point the other way
                return f"{sep}border-{_SWAP[p[7:]]}:{val}"
            if p == "text-align" and not ltr_block:
                return f"{sep}{p}:{_swap_words(val)}"
            if p in ("transform-origin", "background-position") or "gradient" in val:
                return f"{sep}{p}:{_swap_words(val)}"
            return m.group(0)
        b = re.sub(r"([\s{;])([a-z-]+)\s*:([^;{}]*)", decl, block)
        b = b.replace("direction: rtl", "direction: ltr")
        out.append(b)
    return "".join(out)


def layout_css(css, c=None):
    """the stylesheet for the project's reading direction (RTL as written; LTR mirrored)"""
    return css if is_rtl(c) else mirror_css(css)
