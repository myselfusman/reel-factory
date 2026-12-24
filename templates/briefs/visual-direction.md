# Brief: a reel's creative direction (creative director): visual-plan + asset-requests

Input: the approved narrative (reel-plan: authoritative; never change the words), the reel's words with token ids,
the creative inventory (`docs/CAPABILITIES.md`, `rf capabilities --search <words>`), the brand. Output: a visual-plan
(`style`, `beats`, `joins`, `framing`, `captions` styling: emphasis / breaks / hide / mode, `editorial_visuals`,
`direction`: rationale, identity, rhythm, subtitles, sound, transitions, setups_payoffs, prerequisites, fallbacks,
custom_components, capabilities_considered; `uses_title: true` only when on-screen text quotes the title) and
asset-requests (`{"requests": [...]}`: what, why, kind, search terms, licence need, fallback, required).

You have real creative freedom: the whole installed Ghost Editor inventory (recipes, presets, transitions, caption
templates, SFX) and our packs and components (RTL for Urdu and Persian, mirrored for English); combine or extend styles; propose a custom component (in
`direction.custom_components`, with what it needs) when nothing fits. Effects serve the content, never the reverse.

## Joins, emphasis, framing (from the narrative's jumps)

- `joins` `[{"after": k, "style": "punch|flash|cut|cover", "why"}]` for every join between segments that are not
  continuous in the source: `punch` changes the framing across the jump, `flash` a short paper flash (a turn),
  `cover` a component spans the join (the build checks it), `cut` when it already flows. A jump you leave untreated
  gets the default `punch` at compose.
- `captions.emphasis`: the 3-8 words that carry the idea; `captions.breaks`: a new caption before a token;
  `captions.mode`: color | fill (or leave it to the pack); `captions.case`: none | upper (English only: upper reads as
  a bold, energetic voice; keep none for calm or teaching reels). Karaoke timing follows the speech: nothing to plan.
- Retention craft (every language): the first 1-2 seconds carry the hook visually as well as in words (a hook card,
  a tight framing or a kinetic line, never a slow fade in); change something on screen every 3-6 seconds (a join, a
  framing change, a card, a page) without covering the face; save the strongest visual for the payoff; emphasise one
  word per sentence at most. Follow the caption and on-screen text limits of your language in
  `templates/briefs/language.md`.
- `framing.tight`: a 1:1-pixel punch-in on one or two emphasis lines.

## Style and beats

- `style`: `{"id": "<pack>", "mix": ["<at most one more>"], "why": "..."}`. Choose for the content, its emotional tone
  and its structure, from the full list in docs/CAPABILITIES.md: e.g. a mechanism -> whiteboard; an AI tool or workflow
  -> stan-style / product-page; a reflective or emotional moment -> editorial; a strong opinion -> swiss-grid /
  kinetic-doc; numbers -> data-story; practical steps -> step-deck; the future of a technology -> hologram-hud. These
  are examples, not rules. Never pick a pack because it was not used lately. A beat may set `"style"` to the mix-in.
- `beats`: a visual beat plan. Map each spoken idea to its visual opportunity, appearing at the moment the words make it
  relevant (token indices). Every beat has `purpose` (understand | reinforce | curiosity | emotion | pacing | attention |
  payoff) and `why`. Components: hook, term, list, number, counter, compare, diagram, chart, code, ui, kinetic, quote,
  statement, broll (fields in rf/builder.py's docstring and docs/CAPABILITIES.md). `where`: chest | page | auto.
  Build setups and payoffs (the belief in the hook, struck through in a compare later). For technical content, an
  accurate diagram beats decoration. Let the content set the rhythm: a quiet stretch can be the strongest moment, but
  `rf check` warns when nothing changes for 14 s and when the same component runs three times.
- Guardrails the build enforces: nothing over the face, face on screen >= 65 %, a page <= its pack's page_cap, at most
  3 inserts a minute, captions hidden by graphics <= 35 %. On-screen text distils his words; numbers are the ones he
  says (a `chart` needs `source`: "spoken" or a citation).
- External assets (`broll`, a cover photo): only when they show exactly what is said (the tool's real interface, a
  real archive picture), fetched and registered with `rf asset <slug> <rid> search|get|add` (source + licence). Never a
  fake screenshot, never unrelated stock for variety. CC BY needs the author in the caption (`rf asset ... check`).


## Fallbacks and prerequisites

Every beat that depends on something uncertain (an asset still to be found, a component never used in this reading direction) gets a
`direction.fallbacks` entry the producer may use ONLY if you approve it (the producer files a blocker; it never
simplifies silently). `direction.prerequisites`: what must exist before the build (fonts, an asset, a recipe).
