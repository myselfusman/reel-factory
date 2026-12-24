"""Paths, config, the project layout, subprocess helpers, the stage cache and the render semaphore."""
from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import shlex
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PY = sys.executable


_MISSING = object()


def load_json(p, default=_MISSING):
    """a JSON file; a missing file raises unless a default (None included) is given"""
    if not os.path.exists(p):
        if default is not _MISSING:
            return default
        raise FileNotFoundError(p)
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def save_json(p, data):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def deep_merge(a, b):
    out = dict(a)
    for k, v in (b or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def config(project_dir=None):
    """defaults.json, then config/lang/<language>.json, then config/local.json, then the project's config.json.
    The language comes from the project (rf new --lang), else local.json, else defaults.json."""
    c = load_json(os.path.join(ROOT, "config", "defaults.json"))
    local_p = os.path.join(ROOT, "config", "local.json")
    local = load_json(local_p) if os.path.exists(local_p) else {}
    proj_p = os.path.join(project_dir, "config.json") if project_dir else None
    proj = load_json(proj_p) if proj_p and os.path.exists(proj_p) else {}
    code = proj.get("language") or local.get("language") or c.get("language") or "en"
    lang_p = os.path.join(ROOT, "config", "lang", f"{code}.json")
    if os.path.exists(lang_p):
        c = deep_merge(c, {k: v for k, v in load_json(lang_p).items() if not k.startswith("_")})
    c = deep_merge(deep_merge(c, local), proj)
    c["language"] = code
    return c


def brand(code=None):
    """brand/brand.json, with its "languages"[<code>] section (caption tuning, type) merged in for the active language"""
    b = load_json(os.path.join(ROOT, "brand", "brand.json"))
    from . import lang
    over = b.get("languages", {}).get(code or lang.code(), {})
    return deep_merge(b, over)


def ghost(cfg=None):
    """the Ghost Editor skill dir (config ghost_editor, env GHOST_EDITOR overrides)"""
    p = os.environ.get("GHOST_EDITOR") or (cfg or config())["ghost_editor"]
    p = os.path.abspath(os.path.expanduser(p))
    if not os.path.exists(os.path.join(p, "scripts", "lib", "facereel.py")):
        raise SystemExit(f"Ghost Editor not found at {p} (set ghost_editor in config/local.json or GHOST_EDITOR)")
    return p


CHROME_PATHS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",           # macOS
                "/usr/bin/google-chrome", "/usr/bin/google-chrome-stable", "/opt/google/chrome/chrome",  # Linux / WSL2
                "/usr/bin/chromium", "/usr/bin/chromium-browser", "/snap/bin/chromium"]


def system_chrome():
    """the installed Google Chrome (or Chromium) on macOS, Linux or WSL2; RF_BROWSER overrides; None when there is none"""
    import shutil
    if os.environ.get("RF_BROWSER"):
        return os.environ["RF_BROWSER"]
    for p in CHROME_PATHS:
        if os.path.exists(p):
            return p
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        if shutil.which(n):
            return shutil.which(n)
    return None


def media_env():
    """the PATH Ghost Editor expects on this Mac (its SKILL.md): the media venv and ffmpeg-full first"""
    env = dict(os.environ)
    extra = [os.path.expanduser("~/.venvs/media/bin"), "/opt/homebrew/opt/ffmpeg-full/bin"]
    env["PATH"] = ":".join([p for p in extra if os.path.isdir(p)] + [env.get("PATH", "")])
    # HyperFrames' bundled chrome-headless-shell hangs at launch on this macOS (renderer + GPU process die, CDP
    # Network.enable times out); its own env hooks take the installed Chrome instead. RF_BROWSER overrides.
    chrome = env.get("RF_BROWSER") or system_chrome()
    if chrome and os.path.exists(chrome):
        env.setdefault("HYPERFRAMES_BROWSER_PATH", chrome)
        env.setdefault("PRODUCER_HEADLESS_SHELL_PATH", chrome)
    return env


def run(cmd, cwd=None, env=None, check=True, quiet=False, log=None):
    if not quiet:
        print("  $ " + " ".join(shlex.quote(str(c)) for c in cmd), flush=True)
    if log:
        with open(log, "a", encoding="utf-8") as lf:
            r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env or media_env(), stdout=lf, stderr=subprocess.STDOUT)
    else:
        r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env or media_env())
    if check and r.returncode != 0:
        raise SystemExit(f"command failed ({r.returncode}): {' '.join(map(str, cmd))}" + (f" (log: {log})" if log else ""))
    return r.returncode


def out(cmd, cwd=None):
    return subprocess.run([str(c) for c in cmd], cwd=cwd, env=media_env(), capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout


def file_sig(p):
    """a cheap content signature for a large media file: size, mtime and a hash of its first and last MiB"""
    st = os.stat(p)
    h = hashlib.sha1(f"{st.st_size}|{int(st.st_mtime)}".encode())
    with open(p, "rb") as f:
        h.update(f.read(1 << 20))
        if st.st_size > 2 << 20:
            f.seek(-(1 << 20), 2)
            h.update(f.read(1 << 20))
    return h.hexdigest()[:16]


def sig(*parts):
    return hashlib.sha1(json.dumps(parts, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]


def fmt_t(t):
    t = max(0.0, float(t))
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


class Project:
    """projects/<slug>/: one long-form source video and every reel cut from it"""

    def __init__(self, slug_or_path):
        p = slug_or_path
        if not os.path.isabs(p) and not os.path.exists(p):
            p = os.path.join(ROOT, config()["projects_dir"], p)
        self.dir = os.path.abspath(p)
        self.slug = os.path.basename(self.dir)
        self.cfg = config(self.dir)
        from . import lang
        lang.set_active(self.cfg.get("language"))

    def path(self, *a):
        return os.path.join(self.dir, *a)

    @property
    def meta(self):
        return load_json(self.path("project.json"))

    @property
    def source(self):
        return self.meta["source"]

    def stage_ok(self, name, s, outputs):
        st = load_json(self.path("cache", "stamps.json"), {})
        return st.get(name) == s and all(os.path.exists(self.path(o)) for o in outputs)

    def stamp(self, name, s):
        p = self.path("cache", "stamps.json")
        st = load_json(p, {})
        st[name] = s
        save_json(p, st)

    def reel_dir(self, rid, *a):
        return self.path("reels", rid, *a)

    def reel_ids(self):
        d = self.path("reels")
        return sorted(x for x in os.listdir(d) if os.path.exists(os.path.join(d, x, "plan.json"))) if os.path.isdir(d) else []


@contextlib.contextmanager
def slot(name, n):
    """a cross-process semaphore with n slots (file locks under /tmp-free ROOT/.locks): renders across terminals and
    subagents wait here, so a 24 GB Mac never runs more than n heavy jobs at once"""
    d = os.path.join(ROOT, ".locks")
    os.makedirs(d, exist_ok=True)
    t0, shown = time.time(), False
    while True:
        for i in range(max(1, n)):
            f = open(os.path.join(d, f"{name}.{i}.lock"), "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                f.close()
                continue
            try:
                if shown:
                    print(f"  ({name} slot {i} free after {time.time() - t0:.0f} s)", flush=True)
                yield i
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)
                f.close()
            return
        if not shown:
            print(f"  waiting for a free {name} slot ({n} max)...", flush=True)
            shown = True
        time.sleep(3)
