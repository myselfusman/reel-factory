# Language rules (read the section of your project's language)

A project has one language, set with `rf new <video> --lang en|ur|fa` (or `rf lang <slug> <code>`). Your context package
names it. Everything a viewer reads (hook lines, on-screen text, titles, the cover, the caption, hashtags) is written in
that language. Subtitles are always the speaker's own words, verbatim: never translated, never paraphrased.

Rules that hold in every language:
- English technical terms and brand names keep the spelling engineers use (WordPress, Next.js, SEO, CI/CD), in Latin
  script, even inside an Urdu or Persian line.
- Numbers on screen only when the speaker said them.
- One idea per on-screen card. If it needs two lines to say, it is two cards or a spoken sentence, not a graphic.

## en: English (left to right)

Voice: plain, direct, confident, like a person talking to one viewer. Short words beat long ones. No hype words
("insane", "game-changer", "unlock", "revolutionary"), no "In today's video", no "Let's dive in".

- **Hook (first 1-2 seconds):** the first spoken line carries the hook on its own. Open on the tension, the surprising
  claim, the mistake or the result, never on a greeting or context. The hook card restates it in at most 7 words.
- **Captions:** the engine shows 1-3 words a card (brand.json `languages.en`), the word being said lit in the accent.
  Emphasise at most one word per sentence (`captions.emphasis`): the word that carries the meaning, not a filler.
  Break cards at natural phrase ends (`captions.breaks`); never end a card on "the", "a", "to", "of", "and".
- **Pacing:** something on screen changes every 3-6 seconds (a cut, a join, a card, a framing change). Cut every
  pause over 0.4 s inside a thought; keep a breath before the payoff.
- **Title:** at most 40 characters, sentence case, one curiosity gap the reel closes. Specific beats general:
  "Why your clinic site loses calls" beats "Website tips". Avoid the weak openers in `config/lang/en.json`.
- **Caption:** 2-4 short lines; the first line is a new thought, not the title; one concrete takeaway; a real question
  only when it invites an answer; 3-5 specific hashtags (#DentalMarketing, not #marketing #business #success).
- **Cover:** 2-5 words, readable at thumbnail size, one accent word (`*word*`).

## ur: Urdu (right to left, Urdu script)

- **Urdu script only (Nastaliq).** Never Hindi / Devanagari, never Roman Urdu on screen. The engine reports any
  Devanagari letter as an error in plans and deliverables. Use Urdu letters: ی ک ہ ھ ے ں ٹ ڈ ڑ (not Arabic ي ك).
- Urdu punctuation: the full stop is ۔ and the comma ، and the question mark ؟ (the engine fixes these on display).
- Digits: 0-9 by default (config `language_digits.ur`: "urdu" for ۰-۹).
- English terms stay in Latin script as written by engineers (website, SEO, WordPress); the engine keeps them in one
  left-to-right island inside the right-to-left line. Do not transliterate them into Urdu letters on screen.
- Voice: natural spoken Urdu, the way the speaker talks, respectful (آپ), not bookish or heavily Persianised.
- Hook, pacing, title and caption rules are the English ones above; titles at most 34 characters (Nastaliq is wide).
- Nastaliq is tall: keep on-screen text short (at most about 6 words a card) and let the engine's line height work.
- Avoid the weak openers and generic calls to action in `config/lang/ur.json`.

## fa: Persian (right to left)

The original Reel Factory rules: Persian ی / ک, ZWNJ (نیم‌فاصله) in می‌ / ‌ها / ‌تر, Persian punctuation ، ؛ ؟ and
digits outside Latin tokens, English terms as LTR islands, titles at most 34 characters, the weak openers and generic
calls to action in `config/lang/fa.json`.
