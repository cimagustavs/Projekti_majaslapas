# Grilvista: pitch material (private, not published)

Grilvista is a grilled-chicken place in Riga, on Krišjāņa Valdemāra iela, in the old Ze Donats spot. It opened in November 2026.

What the agent already promised them:
- work with their food photographer: we edit the photos and video and promote them;
- Instagram and TikTok;
- voice-overs in English and Latvian, Russian if they want;
- we run the accounts so the owner stays hands-off;
- a filming visit at lunch and in the evening.

**Note:** we have no past social media client with results, so we send a sample made for them and a plan. We do not send a "case study" with invented numbers.

## Files

- `grilvista-paraugs.mp4`: a 15 s sample reel, 1080×1920, with sound.
- `reel.html`: the reel as a page, with `render(t)`. Text is Latvian. Render it with `node marketing/grilvista/render.mjs <frames-dir> <out.mp4>`.
- `sound.py`: the soundtrack, synthesised in code: groove, sizzle, crunch, whooshes and the end-card hit.
- `plan/plan.html`: a one-page A4 plan. Latvian by default, `?lang=en` for English. `node marketing/grilvista/plan/export.mjs` writes the LV and EN PDFs and PNG previews.
- `assets/`:
  - `logo.png`, cut from a screenshot of their Instagram story. It is low resolution; ask them for the real file.
  - four AI illustrations of food and the room. They are not their food.
  - Anton and Figtree fonts (OFL).

- `deck/onepager.html`: the improved one-pager in the same layout as The Rooster's (dark, Fraunces + Manrope, ideas as examples, "only 5 min"), for walking Rainis through at the meeting. `node marketing/grilvista/deck/export.mjs` writes `grilvista-1lapa-lv.pdf` and `grilvista-1lapa-en.pdf` (flat images, safe on iPhone). It replaces `plan/` as the version to show.

- `scroll/index.html`: the plan as a scroll page for walking Rainis through it on a phone or laptop. A sticky phone plays each idea as a small reel while the list scrolls. LV/EN toggle. `python3 marketing/grilvista/scroll/bundle.py marketing/grilvista/scroll/grilvista-plans.html` builds one offline file (fonts and images inlined). `grilvista-plans-telefons.mp4` is a 30 s phone recording. Private: open it as a local file, do not publish.

## Open before sending

- [x] No price in the PDF. Price is discussed in person at the meeting, to judge his response.
- [ ] Volume not decided yet; the plan shows ranges: 15–30 videos, 30–60 posts, 2–4 filming sessions, 12–30 stories a month.
- [ ] Ad boost budget: separate from our fee, agree at the meeting.
- [ ] How the voice-overs get made: our own voices, ElevenLabs (about €20–25 a month), or a Russian native speaker.
- [ ] Rights to the photographer's material.
- [x] The owner is Rainis. He is Latvian, so send the LV version.
