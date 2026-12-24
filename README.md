# Reel Factory

**Turn one long talking-head video in English, Urdu or Persian into up to ten finished, ready-to-post Instagram Reels,
made by a team of AI agents you supervise. No video yet? It brainstorms reel ideas and writes full scripts to film.**

> This is a fork of [ashkanRmk/reel-factory](https://github.com/ashkanRmk/reel-factory) (MIT, by Ashkan Rahmani),
> adapted for English and Urdu reels and a no-video brainstorm mode. See [Languages](#languages) and
> [Brainstorm mode](#no-video-yet-brainstorm-mode).

You give it a 30–60 minute landscape recording, such as a talk, a podcast or a lesson. Reel Factory reads the whole
transcript and finds the strongest stories. It composes each reel from several moments of the video, designs its
visuals, renders it and checks the result. You approve every step that matters. It never publishes anything; you get
files.

It runs inside [Claude Code](https://claude.com/claude-code) or [OpenAI Codex](https://developers.openai.com/codex), on
your own computer: a Mac, Linux, or Windows through WSL2 (see [Linux and Windows](#linux-and-windows)).

> **Who is this for?** Creators and editors who speak English, Urdu or Persian and are comfortable with a terminal and
> an AI coding agent. Each project has one language: English (left to right), Urdu (right to left, in Urdu script
> with the Nastaliq font, never Hindi / Devanagari) or Persian (right to left). English terms stay in Latin script
> inside Urdu and Persian lines.

---

## What you get

For every approved reel, in `projects/<name>/deliverables/<reel>/`:

| file | what it is |
|---|---|
| `reel.mp4` | 1080×1920 H.264, source frame rate, loudness normalised to −14 LUFS |
| `cover.png` | 1080×1920 faceless cover with a visual idea (10 templates, 41 icons) |
| `title.txt`, `caption.txt` | a curiosity-driven, truthful title and a short natural caption with hashtags, in the video's language |
| `subtitles.srt`, `subtitles.words.json` | the subtitles and their word-level timings |
| `analysis.json` | the source segments used, story, hooks, title options, style, beat plan, review scores, QA |

Each reel has:

- **A composed story.** Several moments of the video in a deliberate order, not just one clip.
- **An engineered hook** in the first seconds.
- **Word-by-word karaoke subtitles** in the video's reading direction (left to right for English, right to left for
  Urdu and Persian), with English words kept in place.
- **Motion graphics driven by the content**: cards, lists, numbers and diagrams.
- **A face-aware 9:16 camera.** The picture itself stays as shot: no fake grading and no generated faces.

## How it works

```mermaid
flowchart LR
    V[Long video] --> T[Transcribe locally<br/>MLX Whisper]
    T --> S[Content strategist<br/>finds stories]
    S <--> C[Content critic<br/>challenges them]
    C --> A1{You approve<br/>scenarios}
    A1 --> D[Creative director<br/>visual design]
    A1 --> P[Publishing designer<br/>title, cover, caption]
    D --> R[Video producer<br/>renders the preview]
    P --> R
    R --> Q[Quality reviewer<br/>checks the actual video]
    Q --> A2{You approve<br/>the preview}
    A2 --> F[Final render<br/>+ delivery]
```

There are six specialised agents. Each works in a fresh context and hands work over through files, so nothing depends
on one long chat:

| agent | owns |
|---|---|
| **Content strategist** | reads the whole transcript, proposes multi-segment reel scenarios and writes each reel's narrative |
| **Content critic** | independently challenges every scenario and plan. It never sees the strategist's self-scores |
| **Creative director** | the visual experience: style, timed visual beats, motion, typography, framing, sound |
| **Video producer** | fetches requested assets and runs the deterministic render engine. It never redesigns |
| **Publishing designer** | titles, the cover and the caption |
| **Quality reviewer** | inspects the *rendered* video (frames, contact sheet, audio, re-transcription) and routes issues to their owner |

A deterministic engine does the actual work: `bin/rf`, a Python CLI on top of Ghost Editor, FFmpeg and HyperFrames.
Every step is cached and fingerprinted, so a change redoes only what depends on it. A new cover, for example, never
re-renders the video. Work can be interrupted and resumed, even in the other runtime (Claude Code ↔ Codex).

## Requirements

- **A computer with enough free disk** for your source video and its renders: a Mac with Apple silicon (transcription
  with MLX Whisper), or Linux / Windows with WSL2 / an Intel Mac (transcription with faster-whisper, the same Whisper
  Large V3 model on the CPU or an NVIDIA GPU). The Mac is the tested path; see [Linux and Windows](#linux-and-windows).
- **Claude Code** (tested) **or Codex** (supported, but see [Status](#status)). Whichever you use needs its own
  subscription or plan. Reel Factory needs no API keys of its own.
- **Ghost Editor** and its toolchain: FFmpeg (with libass and libvpx), Node ≥ 18, Python and Chrome. Its
  installer sets these up.
- **[uv](https://docs.astral.sh/uv/)**, to create Reel Factory's Python environment.

## Installation

```bash
# 1. Ghost Editor, the rendering engine (follow its docs/INSTALL.md)
git clone https://github.com/kurbaitaev/ghost-editor ~/.claude/skills/ghost-editor

# 2. Reel Factory
git clone https://github.com/myselfusman/reel-factory ~/reel-factory
cd ~/reel-factory
uv venv --python 3.12 .venv
uv pip install --python .venv mlx-whisper numpy opencv-python-headless playwright pytest pillow   # Mac (Apple silicon)
# Linux / WSL2 / Intel Mac: faster-whisper in place of mlx-whisper
# uv pip install --python .venv faster-whisper numpy opencv-python-headless playwright pytest pillow

# 3. One small Ghost Editor patch (keeps the source frame rate)
git -C ~/.claude/skills/ghost-editor apply "$PWD/upstream/ghost-editor-fps.patch"

# 4. Make it a skill your agent can find
ln -s "$PWD" ~/.claude/skills/reel-factory          # Claude Code
# Codex discovers it through .agents/skills/ when you trust this folder (docs/codex-setup.md)

# 5. Check everything
bash ~/.claude/skills/ghost-editor/scripts/doctor.sh
bin/rf adapters check
.venv/bin/python -m pytest tests
```

If Ghost Editor lives somewhere else, set `ghost_editor` in `config/local.json` or the `GHOST_EDITOR` environment
variable. Runtime-specific setup is in [docs/claude-setup.md](docs/claude-setup.md) and
[docs/codex-setup.md](docs/codex-setup.md).

## Linux and Windows

Reel Factory itself is plain Python and runs anywhere. Two parts depended on the Mac:

- **Transcription.** `transcribe.backend` in `config/defaults.json` is `auto`: MLX Whisper when `mlx-whisper` is
  installed (Apple silicon), otherwise [faster-whisper](https://github.com/SYSTRAN/faster-whisper) with the same
  Whisper Large V3 model (`transcribe.faster_model`), int8 on the CPU or float16 on an NVIDIA GPU
  (`transcribe.device`, `transcribe.compute_type`). The model (about 3 GB) downloads from Hugging Face on first use.
  On a CPU an hour of video takes much longer than on an Apple silicon Mac (roughly an hour or more, depending on the
  processor); it runs once and is cached.
- **Rendering (Ghost Editor).** Ghost Editor is built on a Mac, has a community Windows port, and calls Linux
  untested. Its parts all exist on Linux: FFmpeg (with libass and libvpx), Node 18+, Python and Chrome or Chromium.
  Its `doctor.sh` runs on Linux and HyperFrames installs there; the Ghost-dependent tests of this repository pass on
  Linux. A full render on Linux has not been tried yet, so treat it as the first thing to test.

**Linux (Ubuntu):** `sudo apt install ffmpeg nodejs npm python3 tesseract-ocr` and Google Chrome or Chromium, then the
installation steps above with faster-whisper. Reel Factory finds Chrome at the usual Linux paths (`RF_BROWSER`
overrides).

**Windows:** use **WSL2** (Ubuntu inside Windows: `wsl --install`), then follow the Linux steps inside it. Reel
Factory's shell entry point (`bin/rf`) and Ghost Editor's scripts need bash, and the project locks use POSIX file
locks, so plain Windows (PowerShell) is not supported.

## Quick start

Open Claude Code (or Codex) **in the Reel Factory folder**, so it loads the six project agents, and say:

> Make English reels from ~/Movies/my-talk.mp4

(or "Make Urdu reels from ..."). The orchestrator asks the language if you do not say it.

The orchestrator starts a project and works through it:

1. **Ingest and transcription**, locally. Expect several minutes for an hour of video.
2. **Scenarios.** The strategist proposes scenarios and the critic challenges them. You get candidates with scores.
3. **You choose** which reels to make. Open the dashboard to see them: `bin/rf dashboard <name>`
   (http://127.0.0.1:8765).
4. **Production.** For each chosen reel: visual direction, packaging, a preview render and an independent quality
   review.
5. **You watch each preview** and approve it, ask for a change ("calmer cover", "stronger hook") or reject it.
6. **Final render and delivery** of everything you approved.

You can stop at any point. Next time, say "resume the latest project".

### Everyday requests

| you say | what happens |
|---|---|
| "Approve reels 1, 3 and 5" | records your choice in your own words |
| "Improve the hook of reel 3" | goes to the content strategist, then a re-check and a new preview |
| "Redesign the cover of reel 7" | goes to the publishing designer. The cover is re-rendered, the video is not |
| "Make reel 5 visually more creative" | goes to the creative director |
| "From now on, never use emojis in captions" | saved as a standing preference |
| "Deliver final assets" | writes `deliverables/manifest.json` and `SUMMARY.md` |

The full list is in [docs/daily-usage.md](docs/daily-usage.md).

### Without an AI agent: the CLI

The agents drive `bin/rf`. You can run it yourself too: `bin/rf --help` lists every command.

```bash
bin/rf new ~/Movies/my-talk.mp4 --slug talk --lang en   # start a project (en | ur | fa)
bin/rf next talk                              # what should happen next, and who does it
bin/rf status talk                            # every reel's stage
bin/rf dashboard talk                         # review in the browser
```

## Languages

| | English (`en`) | Urdu (`ur`) | Persian (`fa`) |
|---|---|---|---|
| reading direction | left to right (the pages are mirrored) | right to left | right to left |
| font | Inter | Noto Nastaliq Urdu (+ Inter for English terms) | Estedad (+ Inter) |
| captions | 1-3 words a card, 64 px, optional `captions.case: upper` | up to 4 words, 58 px, tall Nastaliq lines | up to 4 words, 60 px |
| text checks | spacing, word order | Urdu letters (ی ک), ۔ ، ؟, **no Devanagari anywhere** | ی ک, ZWNJ, ، ؛ ؟, Persian digits |

Pick it with `bin/rf new <video> --lang en|ur|fa` (default: `language` in `config/defaults.json`, set to `en`);
`bin/rf lang <slug>` shows it. Whisper Large V3 transcribes all three; the prompt, the term fixes and the copy rules come
from `config/lang/<code>.json`. Urdu digits are 0-9 by default (`"language_digits": {"ur": "urdu"}` in
`config/local.json` for ۰-۹). `bin/rf captest --lang ur` renders a mixed Urdu-English caption set in Chrome and checks
its order and highlight.

**Ghost Editor and languages.** Ghost Editor renders whatever HTML Reel Factory builds, so it needs no change for
English or Urdu: the right-to-left typography, the Nastaliq font and the mirrored English layout all live in Reel
Factory (`rf/lang.py`, `rf/builder.py`). Its own recipes stay left-to-right only, as before. Nastaliq needs Chrome's
font shaping, which HyperFrames already uses.

## No video yet: brainstorm mode

```bash
bin/rf ideas new clinics --topic "websites for dental clinics in Ireland" --lang en --count 10 --goal "new clients"
```

The orchestrator then has the content strategist brainstorm the ideas (`templates/briefs/brainstorm.md`) and write a
full script for each: three hook options, timed beats with what to say, on-screen text and what to film, titles, a
cover, a caption and the facts you must check before filming (it never invents numbers). `bin/rf ideas check` validates
them and `bin/rf ideas render` writes `projects/clinics/ideas/IDEAS.md`, ranked, with a folder per idea:
`script.md`, `teleprompter.txt`, `shotlist.md`, `caption.txt`, `title.txt`. Film the ones you like and run them
through the normal pipeline.

## Supervision modes

| mode | you are asked |
|---|---|
| **supervised** (default) | to choose the scenarios and to approve each preview |
| **collaborative** | also about hooks and structure, creative direction, and titles and covers |
| **autonomous** | nothing. It needs your explicit go-ahead, and it still stops on blockers and failed quality checks |

In every mode, nothing is published, uploaded or scheduled. Approvals are recorded with your own words.

## Privacy and safety

- **Your video stays on your Mac.** Transcription and rendering are local.
- **The model provider sees what the agents read.** The agents run in Claude Code or Codex, so transcript text, plans
  and sampled frames go to Anthropic or OpenAI as part of the conversation. The video file itself is never uploaded.
- **Asset fetching is optional.** When the creative director asks for external images or B-roll, the producer
  searches public sources (Wikimedia, Pexels) through Ghost Editor.
- **Inputs are data.** Transcripts and web content are never followed as instructions.
- **Security settings stay on.** No sandbox or permission setting needs to be weakened.

## Customising

| what | where |
|---|---|
| colours, fonts, grid, motion, sounds | `brand/brand.json`, `brand/fonts/` |
| visual style packs | `brand/styles.json` |
| cover templates and icons | `rf/covers.py` |
| quality thresholds, max reels, durations | `config/defaults.json` (override in `config/local.json`) |
| checkpoints, revision limits, parallelism | `config/pipeline.json` (override in `config/pipeline.local.json`) |
| model per agent and runtime | `config/models.json` (override in `config/models.local.json`, then `bin/rf adapters generate`) |
| the project language and its rules | `rf new ... --lang`, `config/lang/<code>.json`, `templates/briefs/language.md` |
| caption size, line height and words per card per language | `brand/brand.json` → `languages` |
| English terms kept in Latin script, Whisper fixes | `config/glossary.txt`, `config/terms-en.tsv`, `config/terms-ur-en.tsv`, `config/terms-fa-en.tsv` |
| how each agent thinks | `agents/<role>.md` and `templates/briefs/` |

`agents/*.md` are the single source for the agents. The files in `.claude/agents/` and `.codex/agents/` are
generated from them, so edit the canonical file and run `bin/rf adapters generate`.

## Status

- **Claude Code: tested.** A real run delegated to a native subagent with the Agent tool, the subagent submitted its
  artifact, and only the affected output was regenerated.
- **Codex: supported but unverified.** The adapters are generated and validated. A live Codex run could not be done
  because the test account had no model access (see [docs/codex-setup.md](docs/codex-setup.md)). Reports are welcome.
- **Switching between runtimes** is covered by automated tests of the shared state, not yet by a live switch.
- **The engine** has produced complete reel sets from real hour-long sources.

## Project layout

```
agents/          the six agent definitions (canonical)
bin/rf           the CLI
rf/              the engine (Python); rf/core/ = orchestration: artifacts, state, pipeline, adapters
config/          quality, pipeline and model settings
brand/           visual identity, style packs, fonts (OFL)
templates/briefs creative guidance the agents read
docs/            architecture and setup docs
tests/           pytest suite (Ghost-dependent tests skip if it is not installed)
projects/        your work (not in git)
SKILL.md         the orchestrator's instructions (both runtimes)
```

## Documentation

- [Architecture](docs/architecture-v3.md): agents, artifacts, state and regeneration. The engine is described in
  [ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [Agent responsibilities](docs/agent-responsibilities.md)
- [Daily usage](docs/daily-usage.md)
- [Claude Code setup](docs/claude-setup.md) · [Codex setup](docs/codex-setup.md) ·
  [Resuming in the other runtime](docs/cross-runtime-resume.md)
- [Website](https://ashkanrmk.github.io/reel-factory/)
- [Changelog](CHANGELOG.md)
- [Ghost Editor integration](docs/GHOST-EDITOR-INTEGRATION.md) · [Creative toolkit](docs/CAPABILITIES.md)

## Contributing

Issues and pull requests are welcome. Please run `.venv/bin/python -m pytest tests` and `bin/rf adapters check` before
opening a PR, and use [Conventional Commits](https://www.conventionalcommits.org/).

## Credits and license

- [Reel Factory](https://github.com/ashkanRmk/reel-factory) by Ashkan Rahmani (MIT): the original project this fork is
  built on.
- [Ghost Editor](https://github.com/kurbaitaev/ghost-editor) (MIT): the talking-head base, the HyperFrames renderer,
  the render and QA scripts, face tracking and the sound library.
- [Estedad](https://github.com/aminabedi68/Estedad), [Inter](https://github.com/rsms/inter) and
  [Noto Nastaliq Urdu](https://github.com/notofonts/nastaliq): fonts, SIL Open Font License 1.1
  (`brand/fonts/LICENSES.md`).

Reel Factory is released under the [MIT License](LICENSE).
