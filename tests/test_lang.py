"""Languages (rf/lang.py): English and Urdu next to Persian, the config merge, the LTR mirror, the LTR caption check,
and the no-video brainstorm (rf/ideas.py)."""
import json
import os
import re

import pytest

from rf import ideas as I
from rf import lang as L
from rf.common import Project, config, save_json
from rf.subcheck import judge


# ------------------------------------------------------------------ Urdu
def test_urdu_normalize_letters_punctuation_and_digits():
    out = L.normalize_text("آپ کي website  کتني تیز ہے?", c="ur")
    assert out == "آپ کی website کتنی تیز ہے؟"
    assert L.normalize_text("یہ بہت اچھا ہے.", c="ur").endswith("ہے۔")
    assert L.normalize_text("صرف ۳ دن", c="ur") == "صرف 3 دن"          # Latin digits by default
    assert L.normalize_text("Next.js اور v2.1 استعمال کریں", c="ur").startswith("Next.js")   # a dot inside Latin stays


def test_urdu_tokens_keep_english_in_one_island_and_latin_digits():
    h = L.tokens_html(["ہم", "نے", "Visual", "Studio", "Code", "میں", "3", "دن"], c="ur")
    islands = re.findall(r'<bdi dir="ltr"[^>]*>(.*?)</bdi>', h)
    assert len(islands) == 1 and "Visual" in islands[0] and "Code" in islands[0]
    assert "3" in h and "۳" not in h


def test_urdu_script_problems_catch_hindi_and_arabic_letters():
    assert any("Devanagari" in x for x in L.script_problems("یہ बहुत اچھا", c="ur"))
    assert any("ي/ك" in x for x in L.script_problems("كيا", c="ur"))
    assert L.script_problems("یہ بہت اچھا ہے۔", c="ur") == []
    assert any("Latin ?" in x for x in L.typography_problems("کیا یہ ٹھیک ہے ?", c="ur"))


def test_srt_lines_rtl_marks_only_for_rtl_languages():
    assert L.srt_line("یہ website ہے", c="ur").startswith("‏")
    assert L.srt_line("this is a website", c="en") == "this is a website"


def test_prepare_tokens_per_language():
    toks = [{"w": "كيا", "s": 0, "e": 0.3}, {"w": "website", "s": 0.3, "e": 0.6}]
    ur = L.prepare_tokens(toks, c="ur")
    assert ur[0]["w"] == "کیا" and ur[0]["raw"] == "كيا"
    en = L.prepare_tokens([{"w": " Hello ", "s": 0, "e": 0.3}], c="en")
    assert en[0]["w"] == "Hello"


# ------------------------------------------------------------------ English
def test_english_tokens_are_plain_ltr_karaoke_spans():
    h = L.tokens_html(["Your", "website", "loads", "slowly"], [False, True, False, False], word_ids=["a", "b", "c", "d"], c="en")
    assert "<bdi" not in h
    assert h.count('class="w ltr"') == 4
    assert h.index('id="a"') < h.index('id="d"')
    plain = L.tokens_html(["Your", "website"], [False, True], c="en")
    assert '<span class="em">website</span>' in plain


def test_english_isolates_an_urdu_run():
    h = L.bidi_html("Say شکریہ to clients", c="en")
    assert '<bdi dir="rtl" class="rt">شکریہ</bdi>' in h


def test_english_text_and_function_words():
    assert L.normalize_text("i  think , this works", c="en") == "I think, this works"
    assert "the" in L.function_words("en") and "اور" in L.function_words("ur")
    assert L.is_ltr_word("website", "en") and not L.is_ltr_word("ویب", "ur") and L.is_ltr_word("SEO", "ur")


# ------------------------------------------------------------------ layout
def test_mirror_css_swaps_sides_but_keeps_ltr_islands():
    css = (".hook { position: absolute; right: 90px; left: 150px; direction: rtl; text-align: right; transform-origin: right center; }\n"
           ".term { direction: ltr; text-align: left; }\n"
           ".ar::after { left: -4px; border-right: 20px solid #000; border-left: 0; }\n"
           ".g { background-image: linear-gradient(to left, #000 2px, transparent 2px); background-position: right 90px top 0; }")
    m = L.mirror_css(css)
    assert "left: 90px" in m and "right: 150px" in m and "direction: ltr" in m and "text-align: left" in m
    assert "transform-origin: left center" in m
    assert ".term { direction: ltr; text-align: left; }" in m
    assert "right: -4px" in m and "border-left: 20px solid" in m and "border-right: 0" in m
    assert "to right" in m and "background-position: left 90px" in m
    assert L.layout_css(css, "ur") == css


def test_judge_reads_english_left_to_right():
    safe = {"left": 60, "right": 960, "top": 0, "bottom": 2000}

    def w(i, x0, x1, line=0):
        return {"id": f"w{i}", "text": f"w{i}", "box": [x0, 100 + 90 * line, x1, 170 + 90 * line], "f": None, "island": -1}
    ok = {"id": "c0", "box": [60, 100, 960, 300], "words": [w(0, 100, 200), w(1, 220, 320), w(2, 100, 200, 1)], "moved": 0}
    assert judge(ok, safe, rtl=False) == []
    bad = {"id": "c1", "box": [60, 100, 960, 300], "words": [w(0, 220, 320), w(1, 100, 200)], "moved": 0}
    assert any("left-to-right" in e for e in judge(bad, safe, rtl=False))


# ------------------------------------------------------------------ config
def test_project_language_merges_its_config(tmp_path):
    d = tmp_path / "p"
    d.mkdir()
    save_json(str(d / "config.json"), {"language": "ur"})
    P = Project(str(d))
    assert L.code() == "ur" and L.is_rtl()
    assert P.cfg["transcribe"]["language"] == "ur" and "اردو" in P.cfg["transcribe"]["initial_prompt"]
    assert P.cfg["transcribe"]["model"].endswith("whisper-large-v3-mlx")
    assert "Devanagari" in P.cfg["quality"]["gates"]["typography_ok"]
    save_json(str(d / "config.json"), {"language": "en"})
    P = Project(str(d))
    assert L.code() == "en" and P.cfg["narrative"]["title_max_chars"] == 40
    assert config()["language"] in L.LANGS


# ------------------------------------------------------------------ brainstorm (rf ideas)
def idea(k, fmt="story", structure="problem>insight>solution", say_extra=""):
    return {"id": f"i{k:02d}", "title": f"Why clinic sites lose calls {k}", "angle": "speed costs bookings", "format": fmt,
            "promise": "you will know the one fix that brings calls back", "audience": "dental clinic owners",
            "hooks": [{"strategy": "specific-consequence", "line": "Your website is losing you patients.", "on_screen": "Slow site, lost patients"},
                      {"strategy": "surprising-question", "line": "Would you wait for a slow site?"},
                      {"strategy": "bold-claim", "line": "Speed beats design."}],
            "hook_chosen": 0, "structure": structure,
            "script": [{"role": "hook", "say": "Your website is losing you patients.", "seconds": 3},
                       {"role": "problem", "say": "Most people book from their phone, and a slow page makes them call someone else." + say_extra, "seconds": 6},
                       {"role": "insight", "say": "Speed matters more than a fancy design.", "on_screen": "Speed beats design", "seconds": 4},
                       {"role": "close", "say": "Check your site on your phone today.", "seconds": 3}],
            "duration": 16, "payoff": "speed first", "cta": "Send me your site and I'll check it.",
            "titles": ["Your site is costing you calls", "Speed beats design", "The phone test"],
            "cover": {"template": "poster", "title": "Slow site, *lost* calls"},
            "caption": {"text": "A slow site sends patients to the clinic next door.\nTry it on your phone.", "hashtags": ["#DentalMarketing", "#WebDesign"]},
            "shots": ["talking head, phone in hand"], "facts_to_check": [],
            "scores": {"hook": 8, "value": 7, "originality": 6, "shareability": 7, "feasibility": 9}, "why": "a clear, fixable pain"}


@pytest.fixture
def ideas_root(tmp_path, monkeypatch):
    monkeypatch.setattr(I, "ideas_dir", lambda slug: str(tmp_path / slug))
    return tmp_path


def test_ideas_new_check_render(ideas_root):
    b = I.new("clinics", "websites for dental clinics", lang="en", count=3, goal="clients")
    assert b["language"] == "en" and os.path.exists(I.path("clinics", "context.md"))
    assert "Language: English" in open(I.path("clinics", "context.md"), encoding="utf-8").read()
    data = {"language": "en", "topic": b["topic"], "ideas": [idea(1), idea(2, "myth-vs-fact"), idea(3, "listicle", "myth>reality")]}
    save_json(I.path("clinics", "ideas.draft.json"), data)
    out, warns = I.check("clinics")
    assert len(out["ideas"]) == 3
    md = I.render("clinics")
    txt = open(md, encoding="utf-8").read()
    assert "Why clinic sites lose calls 1" in txt
    folder = [x for x in os.listdir(I.path("clinics")) if x.startswith("i01-")][0]
    tele = open(I.path("clinics", folder, "teleprompter.txt"), encoding="utf-8").read()
    assert tele.startswith("Your website is losing you patients.")
    assert os.path.exists(I.path("clinics", folder, "shotlist.md"))


def test_ideas_rules(ideas_root):
    I.new("u", "ویب سائٹ", lang="ur", count=3)
    b, cfg = I.brief("u"), config(str(ideas_root / "u"))
    bad = idea(1)
    bad["title"] = "یہ बहुत अच्छा"
    bad["script"][0]["role"] = "context"
    errs, _ = I.judge({"language": "ur", "topic": "x", "ideas": [bad]}, b, cfg)
    assert any("Devanagari" in e for e in errs)
    assert any("open with the hook" in e for e in errs)
    long_ = idea(2)
    long_["duration"] = 60
    errs, _ = I.judge({"language": "ur", "topic": "x", "ideas": [long_]}, b, cfg)
    assert any("add up to" in e for e in errs)
    num = idea(3, say_extra=" 53% leave after 3 seconds.")
    _, warns = I.judge({"language": "ur", "topic": "x", "ideas": [num]}, b, cfg)
    assert any("facts_to_check" in w for w in warns)
    errs, _ = I.judge({"language": "en", "topic": "x", "ideas": [idea(4)]}, b, cfg)
    assert any("project is 'ur'" in e for e in errs)


def test_idea_schema_in_the_contract_list():
    from rf.core import schema
    assert "idea-set" in schema.names()
    assert schema.check("idea-set", {"language": "en", "topic": "t", "ideas": [idea(1)]}) == []
    assert json.dumps(schema.load("idea-set"))
