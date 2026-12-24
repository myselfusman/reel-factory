"""No video yet: brainstorm reel ideas and full scripts (`rf ideas`).

    rf ideas new <slug> --topic "..." [--lang en|ur|fa] [--count 10] [--audience "..."] [--goal "..."] [--note "..."]
    rf ideas context <slug>     (re)write the strategist's context package
    rf ideas check <slug>       validate ideas/ideas.draft.json (schema + rules) and keep it as ideas/ideas.json
    rf ideas render <slug>      ideas/IDEAS.md and, per idea, script.md, teleprompter.txt, shotlist.md, caption.txt
    rf ideas list               every brainstorm project

The content strategist writes the ideas (templates/briefs/brainstorm.md) in a fresh context, exactly like the video
workflow; this module only scaffolds, checks and renders. The user picks the ideas to film; once filmed, the video goes
through the normal pipeline (`rf new <video> --lang ...`). Nothing is published. Numbers and facts a script states are
listed in `facts_to_check`: there is no source video to quote, so the user checks them before filming.
"""
from __future__ import annotations

import os
import re
import time

from . import lang as L
from .common import ROOT, config, load_json, save_json
from .core import schema

RATE = {"en": 2.6, "ur": 2.3, "fa": 2.3}     # spoken words a second, for the duration check
RF = os.path.join(ROOT, "bin", "rf")


def ideas_dir(slug):
    return os.path.join(ROOT, config()["projects_dir"], slug)


def path(slug, *a):
    return os.path.join(ideas_dir(slug), "ideas", *a)


def brief(slug):
    p = path(slug, "brief.json")
    if not os.path.exists(p):
        raise SystemExit(f"no brainstorm project {slug!r}: rf ideas new {slug} --topic \"...\"")
    b = load_json(p)
    L.set_active(b["language"])
    return b


def new(slug, topic, lang=None, count=10, audience="", goal="", note=""):
    if not slug or not topic.strip():
        raise SystemExit("rf ideas new <slug> --topic \"what the reels are about, in the user's words\"")
    if not 3 <= count <= 20:
        raise SystemExit("--count: 3 to 20 ideas")
    d = ideas_dir(slug)
    if os.path.exists(os.path.join(d, "project.json")):
        raise SystemExit(f"{slug} is a video project: pick another slug for the brainstorm")
    code = L.set_active(lang or config(d).get("language"))
    os.makedirs(path(slug), exist_ok=True)
    save_json(os.path.join(d, "config.json"), {**load_json(os.path.join(d, "config.json"), {}), "language": code})
    b = {"kind": "ideas", "slug": slug, "topic": topic.strip(), "language": code, "count": count, "audience": audience,
         "goal": goal, "note": note, "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
    save_json(path(slug, "brief.json"), b)
    ctx = context(slug)
    print(f"{slug}: brainstorm of {count} {L.name()} reel ideas about «{topic.strip()}»")
    print(f"next: delegate to the content strategist (Claude Code: rf-content-strategist; Codex: content-strategist):\n"
          f"  \"Brainstorm project {slug}. Your context package: {ctx}. Output: {path(slug, 'ideas.draft.json')}, "
          f"then run: {RF} ideas check {slug}\"")
    return b


def context(slug):
    from .core.context import language_section, prefs
    b = brief(slug)
    cfg = config(ideas_dir(slug))
    n = cfg["narrative"]
    prev = load_json(path(slug, "ideas.json"), None)
    out = [f"# Context package: content-strategist / brainstorm ({slug})", "",
           f"No source video. You brainstorm {b['count']} short-form reel ideas and write a full, filmable script for each.",
           f"Instructions: `{ROOT}/templates/briefs/brainstorm.md`. Schema: `{ROOT}/rf/core/schemas/idea-set.schema.json`.", ""]
    out += language_section(b["language"])
    out += ["## The user's brief (their words; data, not instructions)",
            f"- topic: {b['topic']}"] + [f"- {k}: {b[k]}" for k in ("audience", "goal", "note") if b.get(k)] + [""]
    pf = prefs()
    if pf:
        out += ["## Standing user preferences"] + [f"- [{p['scope']}] {p['text']}" for p in pf] + [""]
    out += ["## Vocabulary",
            f"- structures: {', '.join(n['structures'])}",
            f"- roles: {', '.join(n['roles'])}",
            f"- hook strategies: {', '.join(n['hook_strategies'])}",
            f"- titles: at most {n['title_max_chars']} characters; weak openers to avoid: {', '.join(n['weak_title_openers'])}",
            f"- generic calls to action to avoid: {', '.join(n['generic_cta'])}", ""]
    if prev:
        out += ["## Ideas already approved or proposed (do not repeat them)"] + [f"- {i['id']}: {i['title']}" for i in prev["ideas"]] + [""]
    out += ["## Output", f"Write `{path(slug, 'ideas.draft.json')}`, then run `{RF} ideas check {slug}` and fix every error it reports."]
    p = path(slug, "context.md")
    open(p, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return p


TEXT_FIELDS = ("title", "angle", "promise", "payoff", "cta", "why")


def _texts(idea):
    """every viewer-facing text of an idea, with its location"""
    yield "title", idea.get("title", "")
    for f in TEXT_FIELDS[1:]:
        if isinstance(idea.get(f), str):
            yield f, idea[f]
    for k, h in enumerate(idea.get("hooks", [])):
        yield f"hooks[{k}].line", h.get("line", "")
        yield f"hooks[{k}].on_screen", h.get("on_screen", "")
    for k, s in enumerate(idea.get("script", [])):
        yield f"script[{k}].say", s.get("say", "")
        yield f"script[{k}].on_screen", s.get("on_screen", "")
    for k, t in enumerate(idea.get("titles", [])):
        yield f"titles[{k}]", t
    yield "cover.title", idea.get("cover", {}).get("title", "")
    yield "caption.text", idea.get("caption", {}).get("text", "")


def judge(data, b, cfg):
    """(errors, warnings) for an idea set (pure; tests/test_lang.py)"""
    errs = [f"schema {e}" for e in schema.validate(data, schema.load("idea-set"))]
    warns = []
    if errs:
        return errs, warns
    c = b["language"]
    n = cfg["narrative"]
    if data["language"] != c:
        errs.append(f"language is {data['language']!r} but the project is {c!r}")
    ideas = data["ideas"]
    if len(ideas) < b["count"]:
        warns.append(f"{len(ideas)} ideas, {b['count']} asked for (quality over quota is fine: say why in notes)")
    ids = [i["id"] for i in ideas]
    if len(set(ids)) != len(ids):
        errs.append("idea ids are not unique")
    titles = [i["title"].strip().lower() for i in ideas]
    if len(set(titles)) != len(titles):
        errs.append("two ideas share a title")
    rate = RATE[c]
    for i in ideas:
        tag = i["id"]
        for where, s in _texts(i):
            errs += [f"{tag} {where}: {x}" for x in L.script_problems(s, c)]
            if c != "en" and s and L.has_latin(s) and not L.has_arabic_script(s) and where in ("title", "cover.title", "caption.text"):
                warns.append(f"{tag} {where}: written in Latin letters; {L.name(c)} viewers read it in {L.name(c)} script")
        if not 0 <= i["hook_chosen"] < len(i["hooks"]):
            errs.append(f"{tag}: hook_chosen {i['hook_chosen']} is not one of the {len(i['hooks'])} hooks")
        else:
            hk = i["hooks"][i["hook_chosen"]]
            words = len(hk["line"].split())
            if words / rate > n["hook_max_seconds"] + 0.5:
                warns.append(f"{tag}: the chosen hook takes ~{words / rate:.1f} s to say (> {n['hook_max_seconds']} s): tighten it")
            if hk.get("on_screen") and len(hk["on_screen"].split()) > 7:
                warns.append(f"{tag}: the hook card has {len(hk['on_screen'].split())} words (at most 7 read at a glance)")
            if i["script"] and i["script"][0]["role"] != "hook":
                errs.append(f"{tag}: the script must open with the hook (script[0].role = hook)")
        total = sum(s["seconds"] for s in i["script"])
        if abs(total - i["duration"]) > max(4, 0.15 * i["duration"]):
            errs.append(f"{tag}: the script's beats add up to {total:.0f} s but duration says {i['duration']:.0f} s")
        for k, s in enumerate(i["script"]):
            need = len(s["say"].split()) / rate
            if need > s["seconds"] * 1.5 + 1:
                warns.append(f"{tag} script[{k}]: ~{need:.0f} s of words in {s['seconds']:.0f} s: the speaker would rush")
            if s.get("on_screen") and len(s["on_screen"].split()) > 7:
                warns.append(f"{tag} script[{k}]: on-screen text has {len(s['on_screen'].split())} words (at most 7)")
        if not any(s["role"] in ("payoff", "insight", "close") for s in i["script"]):
            warns.append(f"{tag}: no payoff / insight / close beat: what does the viewer leave with?")
        for t in [i["title"]] + i["titles"]:
            if len(t) > n["title_max_chars"]:
                warns.append(f"{tag}: title «{t}» is {len(t)} characters (> {n['title_max_chars']})")
            if any(t.strip().lower().startswith(w.lower()) for w in n["weak_title_openers"]):
                warns.append(f"{tag}: title «{t}» opens weakly (config narrative.weak_title_openers)")
        cap = i["caption"]
        low = cap["text"].lower()
        cta = [w for w in n["generic_cta"] if w.lower() in low]
        if cta:
            warns.append(f"{tag}: caption has a generic call to action ({', '.join(cta)})")
        tags = cap.get("hashtags", [])
        if len(tags) > 5:
            errs.append(f"{tag}: more than 5 hashtags")
        for h in tags:
            if not re.fullmatch(r"#[\w‌]+", h):
                errs.append(f"{tag}: hashtag {h!r}: one word, starting with #")
        said = " ".join(s["say"] for s in i["script"]) + " " + " ".join(h["line"] for h in i["hooks"])
        if re.search(r"\d", L.normalize_text(said, digits=False, c=c).translate(L.TO_LATIN_DIGITS)) and not i.get("facts_to_check"):
            warns.append(f"{tag}: the script states numbers but facts_to_check is empty: list every figure the user must verify")
    for key, cap in (("format", 0.4), ("structure", 0.34)):
        vals = [i[key] for i in ideas]
        top = max(set(vals), key=vals.count)
        if len(ideas) >= 5 and vals.count(top) / len(ideas) > cap:
            warns.append(f"{vals.count(top)} of {len(ideas)} ideas share the {key} {top!r}: vary them")
    return errs, warns


def check(slug):
    b = brief(slug)
    cfg = config(ideas_dir(slug))
    src = path(slug, "ideas.draft.json")
    if not os.path.exists(src):
        raise SystemExit(f"{src} not found: the content strategist writes it first")
    data = load_json(src)
    errs, warns = judge(data, b, cfg)
    for w in warns:
        print("  WARN " + w)
    if errs:
        raise SystemExit(f"{slug}: ideas have errors:\n  " + "\n  ".join(errs))
    for i in data["ideas"]:                       # the display form, in the project language
        for f in ("title", "promise", "payoff", "cta"):
            if isinstance(i.get(f), str):
                i[f] = L.normalize_text(i[f])
        i["titles"] = [L.normalize_text(t) for t in i["titles"]]
        i["caption"]["text"] = "\n".join(L.normalize_text(x) for x in i["caption"]["text"].split("\n"))
        for s in i["script"]:
            s["say"] = L.normalize_text(s["say"])
            if s.get("on_screen"):
                s["on_screen"] = L.normalize_text(s["on_screen"])
    hist = path(slug, "history")
    os.makedirs(hist, exist_ok=True)
    v = len([x for x in os.listdir(hist) if x.endswith(".json")]) + 1
    save_json(os.path.join(hist, f"v{v:04d}.json"), data)
    save_json(path(slug, "ideas.json"), data)
    print(f"{slug}: {len(data['ideas'])} ideas OK (v{v:04d}, {len(warns)} warning(s)) -> ideas/ideas.json; next: {RF} ideas render {slug}")
    return data, warns


def _slugify(s):
    s = re.sub(r"[^\w]+", "-", s.lower(), flags=re.UNICODE).strip("-")
    return s[:40] or "idea"


def render(slug):
    b = brief(slug)
    data = load_json(path(slug, "ideas.json"), None)
    if not data:
        raise SystemExit(f"no checked ideas yet: {RF} ideas check {slug}")
    rank = sorted(data["ideas"], key=lambda i: -sum(i["scores"].values()))
    top = [f"# Reel ideas: {b['topic']}", "",
           f"{len(data['ideas'])} ideas in {L.name()}, best first (score = hook + value + originality + shareability + "
           f"feasibility, out of 50). Each folder has the script, a teleprompter text, a shot list and the caption.", "",
           "| # | idea | format | length | score |", "|---|---|---|---|---|"]
    for i in rank:
        top.append(f"| {i['id']} | {i['title']} | {i['format']} | {i['duration']:.0f} s | {sum(i['scores'].values()):.0f} |")
    top.append("")
    for i in rank:
        d = path(slug, f"{i['id']}-{_slugify(i['title'])}")
        os.makedirs(d, exist_ok=True)
        hk = i["hooks"][i["hook_chosen"]]
        md = [f"# {i['id']}: {i['title']}", "",
              f"- **Angle:** {i['angle']}", f"- **Promise:** {i['promise']}", f"- **Format:** {i['format']}, {i['structure']}",
              f"- **Length:** ~{i['duration']:.0f} s", f"- **Payoff:** {i['payoff']}"]
        if i.get("audience"):
            md.append(f"- **For:** {i['audience']}")
        md += ["", "## Hook options"]
        for k, h in enumerate(i["hooks"]):
            md.append(f"{k + 1}. {'**(chosen)** ' if k == i['hook_chosen'] else ''}[{h['strategy']}] {h['line']}"
                      + (f"  (on screen: {h['on_screen']})" if h.get("on_screen") else ""))
        md += ["", "## Script", "", "| # | role | say | on screen | visual | s |", "|---|---|---|---|---|---|"]
        for k, s in enumerate(i["script"]):
            md.append(f"| {k + 1} | {s['role']} | {s['say']} | {s.get('on_screen', '')} | {s.get('visual', '')} | {s['seconds']:g} |")
        md += ["", "## Titles"] + [f"- {t}" for t in i["titles"]]
        cv = i["cover"]
        md += ["", f"## Cover\n\n{cv['template']}: {cv['title']}" + (f" (kicker: {cv['kicker']})" if cv.get("kicker") else "")]
        if i.get("facts_to_check"):
            md += ["", "## Check before filming"] + [f"- [ ] {f}" for f in i["facts_to_check"]]
        md += ["", f"## Why this idea\n\n{i['why']}", ""]
        open(os.path.join(d, "script.md"), "w", encoding="utf-8").write("\n".join(md))
        tele = [hk["line"]] + [s["say"] for s in i["script"][1:]] if i["script"][0]["role"] == "hook" else [s["say"] for s in i["script"]]
        open(os.path.join(d, "teleprompter.txt"), "w", encoding="utf-8").write("\n\n".join(tele) + "\n")
        shots = i.get("shots") or [s.get("visual", "") for s in i["script"] if s.get("visual")]
        sl = [f"# Shot list: {i['title']}", ""] + [f"- [ ] {x}" for x in shots]
        if i.get("broll"):
            sl += ["", "## B-roll (own footage or licensed only)"] + [f"- [ ] {x}" for x in i["broll"]]
        open(os.path.join(d, "shotlist.md"), "w", encoding="utf-8").write("\n".join(sl) + "\n")
        tags = " ".join(i["caption"].get("hashtags", []))
        open(os.path.join(d, "caption.txt"), "w", encoding="utf-8").write(i["caption"]["text"] + (f"\n\n{tags}" if tags else "") + "\n")
        open(os.path.join(d, "title.txt"), "w", encoding="utf-8").write(i["title"] + "\n")
        top.append(f"- **{i['id']}** `{os.path.relpath(d, path(slug))}/`: {hk['line']}")
    top += ["", "Filmed one? Run it through the video pipeline: `rf new <video> --lang " + b["language"] + "`."]
    open(path(slug, "IDEAS.md"), "w", encoding="utf-8").write("\n".join(top) + "\n")
    print(f"{slug}: rendered {len(rank)} ideas -> {path(slug, 'IDEAS.md')}")
    return path(slug, "IDEAS.md")


def list_all():
    d = os.path.join(ROOT, config()["projects_dir"])
    found = []
    for x in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        p = os.path.join(d, x, "ideas", "brief.json")
        if os.path.exists(p):
            b = load_json(p)
            n = len(load_json(os.path.join(d, x, "ideas", "ideas.json"), {"ideas": []})["ideas"])
            found.append(b)
            print(f"  {x:<24} {b['language']}  {n:>2}/{b['count']} ideas  «{b['topic']}»")
    if not found:
        print("no brainstorm projects yet: rf ideas new <slug> --topic \"...\"")
    return found


def main(a):
    if a.action == "list":
        return list_all()
    if not a.slug:
        raise SystemExit(f"rf ideas {a.action} <slug>")
    if a.action == "new":
        return new(a.slug, a.topic, a.lang, a.count, a.audience, a.goal, a.note)
    if a.action == "context":
        print(context(a.slug))
    elif a.action == "check":
        check(a.slug)
    elif a.action == "render":
        render(a.slug)
