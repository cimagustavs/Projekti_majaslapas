# DECISIONES — Claude Motion Reel 2026

**Fails:** `claude-showreel.mp4`. Tehniskie dati:

| Parametrs | Vērtība |
|---|---|
| Izšķirtspēja un kadri | 1920×1080, 60 fps, 900 kadri, 15,0 s |
| Video | H.264 crf 18 |
| Audio | AAC 192 kbps |
| Skaļums | −14,2 LUFS, true peak −3,3 dBFS |

**Noteikums, ko ievēroju:** tikai kods. Nav attēlu, video vai audio ģenerēšanas modeļu un nav semplu. Katrs pikselis ir HTML/CSS/SVG/WebGL, katrs skaņas paraugs ir aprēķināts ar numpy.

**Kopējais laiks:**

| Brīdis | Laiks (UTC) |
|---|---|
| Sākums | 2026-12-04 20:14:11 |
| Pirmais renderis gatavs | ≈ 20:26 |
| Gala fails, dokuments un push | 20:30:06 |

Kopā **15 min 55 s** no uzdevuma līdz piegādei.

---

## 1. Galvenā ideja

Pasūtījums bija "pierādi, ka esi izcils motion dizainers". Klasisks showreel to dara ar daudzām atšķirīgām tehnikām ļoti īsā laikā, turklāt **visu sinhronizējot ar mūziku**. Tāpēc es vispirms uzrakstīju mūziku un tikai tad animāciju. Visa rullīša laika ass ir izteikta taktīs, nevis sekundēs:

- 128 BPM → 1 sitiens = 0,46875 s, 1 takts = 1,875 s;
- 15 s = tieši **8 takti**;
- 8 takti = 8 sadaļas, un katra demonstrē citu disciplīnu.

| # | Takts | Sadaļa | Ko tas pierāda |
|---|---|---|---|
| 01 | 0–1,875 s | INTRO | Spriedze, ģeometrija, kinētiskais vārds "MOTION." |
| 02 | 1,875–3,75 s | KINETIC TYPE | 4 vārdi pa 4 sitieniem, katram cita ievades fizika |
| 03 | 3,75–5,625 s | SHAPE SYSTEMS | 98 elementu režģis, viļņi, morfs, kolapss |
| 04 | 5,625–7,5 s | 3D | three.js torus knot, fiziskais materiāls, kubu gredzens pa sitieniem |
| 05 | 7,5–9,375 s | PARTICLES | 24 000 daļiņu: mezgls → sprādziens → sfēra → vārds "CODE" |
| 06 | 9,375–11,25 s | DATA & UI | Skaitītājs, stabiņi ar atsperi, līnijas zīmēšana, donut, slēdži |
| 07 | 11,25–13,125 s | MONTAGE | 12 kartītes ar paātrinātu griezumu ritmu (8. → 16. → 32. daļas) |
| 08 | 13,125–15 s | OUTRO | Triecienvilnis, zīme, "CLAUDE", titri |

Virs visa ir **HUD**:

- timecode, kas skaita īstus kadrus (`00:00:SS:FF`);
- sadaļas numurs un nosaukums;
- 4 kvadrātiņi, kas iedegas uz katru sitienu;
- progresa līnija.

HUD skatītājam bez vārdiem pasaka "šis ir rullītis, un tas ir precīzs līdz kadram".

## 2. Vizuālā valoda

- **Krāsas:** tikai trīs pamatkrāsas plus viens akcents.

  | Loma | Krāsa |
  |---|---|
  | Tinte | `#0b0b0d` |
  | Papīrs | `#f1ece2` |
  | Signāla sarkanā | `#ff4a1c` |
  | Kobalts (tikai 3D un montāžā) | `#2e4bff` |

  Ierobežota palete padara 8 dažādas tehnikas par vienu darbu, nevis kolāžu.
- **Fonti:** Archivo Black (smagi, grafiski virsraksti), JetBrains Mono (HUD, "inženierijas" balss) un Inter.
- **Ritma kontrasts:** tumšās sadaļas mijas ar papīra sadaļām (Type, Data). Katra pāreja uz papīru ir "zibsnis" uz takts sākumu, un tas uz ekrāna atkārto bungu akcentu.
- **Motion blur:** ieslēgts globāli (HyperFrames to aprēķina 145 kustīgiem elementiem). Bez tā 60 fps ātrās kustības izskatās "digitāli asas" un lētas.

## 3. Mūzika (`music.py`)

Mūzika ir pilnībā sintezēta ar numpy/scipy:

- **Tonalitāte un akordi:** F minors. Progresija Fm9 – Fm9 – D♭ – A♭ – E♭ – Fm9 – D♭ – Fm9, viens akords taktī, tātad 8 takti = 8 sadaļas.
- **Instrumenti:**

  | Instruments | Kā uzbūvēts |
  |---|---|
  | Kick | Sinusa pitch-envelope |
  | Clap, hats, snare | Filtrēts troksnis |
  | Pluck arpeggio | 16. daļas, polyBLEP zāģis |
  | Pads un stabs | Supersaw |
  | Bass | Offbeat 8. daļas |
  | Efekti | Riser, impact, reverse crash |

- **Apstrāde:**
  - sidechain "pumpēšana" no kick;
  - ping-pong dotted-8th delay;
  - reverbs no ģenerēta trokšņa impulsa (fftconvolve).
- **Aranžējums seko attēlam:**
  - 1. takts: filtrēts pads, arpeggio atveras, snare roll un riser;
  - 1,875 s: drop un impact sakrīt ar zibsni un "MOVE";
  - 6. takts 4. sitiens: kick pauze, pirms 3D pārvēršas daļiņās;
  - 7. takts: 16. daļu hats un beat-repeat stutter (8. → 16. → 32. daļas), kas ir tieši tas pats ritms, ko griež montāža;
  - 13,125 s: gala impact un liels Fm9 akords ar izzušanu.

## 4. Ko izmetu un kāpēc

| Ideja | Kāpēc izmetu |
|---|---|
| Teksts latviešu valodā uz ekrāna | CV rullītis ir starptautisks dokuments. Angļu vārdi (MOVE, SHAPE, TIME, RHYTHM) ir īsi un grafiski. Latviešu valoda paliek šajā dokumentā. |
| HUD ar `mix-blend-mode: difference` | Uz sarkanā fona deva ciānu, kas grauj paleti. Tā vietā HUD krāsa tiek mainīta katrā sadaļā (tinte uz papīra, papīrs uz tumšā). |
| Sarkans fons 3D sadaļai | Kobalta mezgls uz sarkanā "vibrēja" un bija nogurdinošs. Atstāju tumšu fonu ar sarkanu "sauli" aiz mezgla. |
| 3D teksts three.js | Vajag fonta JSON failu, kas būtu ārējs aktīvs. Vārdu "CODE" uztaisīju gudrāk: daļiņas nolasa pozīcijas no canvas, kurā uzrakstīts Archivo Black. Rezultāts ir efektīgāks un bez papildu failiem. |
| `loudnorm` normalizācija | Dinamiskajā režīmā tas saplacina kontrastu starp intro un drop. Izmantoju lineāru skaļuma korekciju un `alimiter`. |
| Garas wipe pārejas montāžā bez pārklāšanās | Starp kartītēm parādījās melni kadri. Tagad katra kartīte "dzīvo" 0,16 s ilgāk, lai nākamā uzbrauc tai virsū. |
| `letterSpacing` animācija | Pārlūks to noapaļo līdz veseliem pikseļiem, tāpēc teksts raustās. Visas burtu izplešanās ir uz `x` transformācijām. |
| 16×9 režģis Shape sadaļā | Pārklāja HUD. Samazināju uz 14×7 ar malām. |

## 5. Iterācijas

1. **Mūzika v0.** Spektrogrammā ~1,25–1,5 kHz bija pastāvīga līnija. Sākumā domāju, ka tas ir laikā mainīga filtra artefakts. Analīze parādīja, ka tā ir E♭5 harmonika (E♭ ir kopīgs tonis visos akordos, un arpeggio ar delay to tur skanošu). Filtru tomēr pārrakstīju uz fiksētu filtru banku ar 1/6 oktāvas soli un crossfade. Rezultāts ir tīrāks un 8× ātrāks (26 s → 3 s).
2. **Lint kārta.** Izlaboju:
   - `letterSpacing` tweenus (→ transformācijas);
   - pārklājošos gredzena tweenus;
   - trūkstošo sākuma stāvokli Shape režģim (`tl.set`);
   - pārāk mazu tekstu: intro paraksts 28 px, datu etiķete 28 px, titri 24 px.
3. **Snapshot kārta 1 (28 kadri).**
   - Režģis pārklāja HUD, tāpēc 16×9 → 14×7.
   - Daļiņas bija par vājām, tāpēc lielākas un ar 20 % sarkano.
   - Sprādziens bija pārāk izplūdis, tāpēc vēlāk un mazāks.
4. **Snapshot kārta 2.** Montāžā bija melni kadri starp kartītēm, tāpēc kartītes tagad pārklājas.
5. **Renderis v1.** 900 kadri, 2 min 34 s renderēšanas laiks. Pārbaudīju kontaktlapu (katrs 6. kadrs) un montāžu (katrs 2. kadrs). Tukšu kadru, lēcienu vai sinhronizācijas kļūdu nav.
6. **Gala kodējums.** H.264 crf 18 ar `+faststart`, 60 fps. Gala skaļums ir −14,2 LUFS un true peak −3,3 dBFS (rezerve AAC un sociālo tīklu pārkodēšanai).

## 6. Godīgs vērtējums

- **Vājākā vieta ir pirmās ~0,9 sekundes.** Tur ir tikai punkts, līnija un pelēks paraksts uz melna fona. Tā ir apzināta spriedzes uzkrāšana pirms drop, un tā sakrīt ar riser. Tomēr skatītājs, kurš ritina, var aiziet pirms "MOTION." Ja rullīti lieto sociālajos tīklos, nevis CV, es intro saspiestu uz pusi un pirmo kadru sāktu jau ar kustību.
- **Montāža ir apzināti haotiska.** 32. daļas kartītes (4-3-2-1) ir redzamas tikai ~14 kadrus katra. Tā ir ritma demonstrācija, nevis informācija.
- **Ko darītu ar vairāk laika:**
  - 3D sadaļā pievienotu īstu gaismas/ēnu pass (shadow map);
  - mūzikā pievienotu otro melodisko balsi drop daļai, kas pašlaik balstās tikai uz arpeggio un stabs.

## 7. Faili

| Fails | Saturs |
|---|---|
| `index.html` | Galvenā kompozīcija, HUD, three.js 3D un daļiņas |
| `compositions/*.html` | intro, type, shapes, data, montage, outro |
| `music.py` | Visa mūzika (`python3 music.py out.wav`) |
| `assets/music.wav` | Normalizēts mikss |
| `claude-showreel.mp4` | Gala video |
