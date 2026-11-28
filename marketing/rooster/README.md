# The Rooster: pitch material (private, not published)

The Rooster is a restaurant in Riga Old Town, near Dome Square. It has a new stand at the Christmas market. The owner is Sandis, who also owns The Crust (@the.crust.riga). His wife runs The Crust's Instagram. The Rooster has no Instagram or TikTok yet. Shaun, our agent, introduced him on 25 Nov 2026.

The plan is the same idea as Grilvista's, adjusted for tourists: English first, Old Town and Christmas-market formats, and Google and TripAdvisor reviews. The Crust is left out of the plan on purpose: ask Sandis at the meeting whether joint posts with The Crust are welcome, because his wife runs that account. There is no price and no fixed term in it (no "90 days"); both are discussed at the meeting.

## Files

- `plan/plan.html` (variant A) and `plan/plan-b.html` (variant B: photo cards, a timeline, a numbers band): one-page A4 plans with the same content. LV by default, `?lang=en` for English. `node marketing/rooster/plan/export.mjs` writes `rooster-plans-lv.pdf`, `rooster-plans-en.pdf` and previews. The fonts are shared with `marketing/grilvista/assets/fonts`.
- `plan/frame-1..3.jpg`: stills from Shaun's video (the storefront, the Christmas window, the market stand).

- `deck/deck.html`: the kagus.eu-style deck (7 slides, 16:9), built around the "One Bite of Riga" series. LV by default, `?lang=en` for English. `node marketing/rooster/deck/export.mjs` writes `rooster-deck-lv.pdf`, `rooster-deck-en.pdf` and slide previews. This replaces the one-page plans as the main pitch.

- `deck/onepager.html` (A: dark), `deck/onepager-b.html` (B: light magazine), `deck/onepager-c.html` (C: split): the same content on one A4 page, for sending before the meeting. `node marketing/rooster/deck/export-onepager.mjs` writes `rooster-1lapa-{a,b,c}-{lv,en}.pdf`.

## Open

- [ ] Is The Rooster the same place as Pētergailis, or separate? Web search finds only Pētergailis ("rooster" in Latvian) in Old Town.
- [ ] Their logo file, the exact address and the booking system (for the booking link).
- [ ] Ask at the meeting: joint posts with The Crust, yes or no?
- [ ] Mention TripAdvisor at the meeting (left out of the documents on purpose; Google only).
