# "Poga, kas neeksistē" in HyperFrames

A test: the same hook reel (`../poga/`) rebuilt with HyperFrames by HeyGen (open-source HTML→video, v0.10.15, installed as a Claude Code plugin), to compare it with our hand-made pipeline (`render(t)` + Playwright + ffmpeg).

- `kagus-poga-hyperframes.mp4` is the result: 1080×1920, 30 fps, 15 s, -13.6 LUFS.
- `salidzinajums-poga.mp4` puts the two side by side: left is the original, right is HyperFrames.
- `poga/` is the project:
  - `index.html` is the root, with the background, grain and sound;
  - `compositions/site.html` holds the card, cursor and countdown;
  - `compositions/lines.html` holds the payoff text;
  - `compositions/outro.html` holds the outro.
  - Animation is a GSAP timeline, not `render(t)`.

**Building** (from `poga/`, with telemetry off: `DO_NOT_TRACK=1 HYPERFRAMES_NO_TELEMETRY=1`):
- `node <plugin>/skills/hyperframes/scripts/plugin-cli.mjs check --safe-zone reels`: lint, layout, safe zone and readability.
- `… snapshot --at 0,4,8.6`: stills.
- `… render --quality delivery -o renders/x.mp4`: takes about 75–100 s. Then re-encode with `-crf 22`; the raw file is 58 MB.
- `… preview --background`: a browser editor (Studio).

**What changed compared with the original** (changes `check` asked for):
- Frame 0 is no longer empty. The card and countdown are visible from the start, because frame 0 is the thumbnail.
- All text sits in the Reels safe zone (288–1248 px from the top). In the original, the countdown and the text lines were at about 1350–1560 px, where the caption and buttons cover them. To fit, the card is smaller.
- Text is at least 28 px (the countdown label and @KAGUS.EU were 22–24 px).
- The outro lines arrive sooner, so they stay on screen for 2 s or more.

The sound is the same `../sound.py poga`, normalised in advance. HyperFrames' own music and sound effects need a HeyGen account.

# "Balons" (new hook reel, 16 s)

- **0–7 s:** a glossy blue 3D balloon inflates in eight breaths while a pin creeps to about 7 px from it. A countdown reads "SEKUNDES LĪDZ SPRĀDZIENAM" 7.00 → 0.00.
- **At 0.00 nothing happens:** silence.
- **Lines:** "Tu tikko skatījies uz balonu 7 sekundes. / Tik ilgi klients izlemj: palikt vai skrollēt. / Mēs taisām saturu, no kura neaiziet."
- **13.3 s:** the pin jabs, the balloon bursts with a flash and a shake, and the cut goes to the outro: the KG logo, kagus.eu, "Saturs, kas notur. Lapa, kas pieraksta.", "Raksti mums →".

The hook is deliberately not about our niche, so that any viewer stops. The lines make the bridge to kagus.

**Files:**
- `kagus-balons.mp4` is the result.
- `balons/` is the project. `index.html` holds the three.js balloon, pin and burst, drawn from timeline time. `compositions/text.html` holds the countdown and lines; `compositions/outro.html` holds the outro.
- `balons/sound.py` writes the soundtrack. It is normalised linearly (volume + alimiter rather than loudnorm), so that the pop stays the loudest moment; that gives about -15 LUFS.
