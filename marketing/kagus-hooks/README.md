# kagus.eu hook reels

Two 15-second reels for the kagus.eu account, built on the "countdown that never pays off" mechanic: a countdown builds tension, the expected moment never comes, and the text then names what the viewer just did. The idea comes from a reference reel by fyd.studios_ ("We made you watch a balloon for 7 seconds"). Only the mechanic is reused, not the look or the words.

| Reel | What happens | Payoff |
|---|---|---|
| `poga/kagus-poga.mp4` | A cursor creeps to a salon site's "Pieteikties" button, counting down "kadri līdz klikšķim". The click never happens, and the site turns into a wireframe. | "Tu tikko skatījies uz pogu 7 sekundes. Pogu, kas neeksistē. Un tieši tāpat gaida tavi klienti." → kagus.eu, "Online pieraksts tavā lapā." |
| `pazinojums/kagus-pazinojums.mp4` | A phone lock screen waits for a booking notification, counting down "sekundes līdz pierakstam". The phone buzzes, then nothing arrives. | "Tu tikko gaidīji paziņojumu 7 sekundes. Pierakstu, kas nepienāca. Tā katru dienu jūtas salons bez online pieraksta." → kagus.eu, "Mēs to salabojam." |

**Sound:** `sound.py`, synthesised. Ticks speed up and a drone rises. Everything cuts to silence at 6.8 s, and that silence is the joke. Soft hits follow on the lines, and a small resolve on the outro. Add a trending sound in the app on top if you like, quietly.

**Building:**
- Each `reel.html` draws one frame for a time `t`.
- `node marketing/kagus-hooks/<reel>/render.mjs <frames-dir> <out.mp4>` renders 1080×1920 at 30 fps, with motion blur.
- `python3 marketing/kagus-hooks/sound.py <reel> out.wav` writes the soundtrack.
- Combine the two with ffmpeg, as in `marketing/kagus-reel/README.md`, using `loudnorm=I=-14`.
- `hook.css` and `hook.js` hold the shared look and helpers.
