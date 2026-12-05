# kagus.eu: "Viens kadrs"

`kagus-viens-kadrs.mp4` ir vertikāls rullītis Instagram, TikTok un Shorts formātā:

| Parametrs | Vērtība |
|---|---|
| Izšķirtspēja | 1080×1920 |
| Kadri | 60 fps, 15 s |
| Skaņa | −14 LUFS |

Viss ir kods: nav ne kameras, ne AI ģenerācijas, ne semplu.

## Eksperiments: četri virzieni vienā darbā

1. **Viens kadrs.** Rullītī nav neviena griezuma. Viens šķidra hroma piliens nepārtraukti pārvēršas šādā secībā:
   1. piliens ietriecas stiklā;
   2. kļūst par telefonu;
   3. telefonā parādās mājaslapa;
   4. mājaslapa pārvēršas pierakstu kalendārā;
   5. ap telefonu riņķo sekotāju gredzens;
   6. viss sagriežas virpulī;
   7. virpulis kļūst par kagus logo.
2. **Šeideris.** Visu zīmē viens WebGL2 fragmentu šeideris (`index.html`):
   - **forma:** metaballs, kas apvienoti ar smooth-min, plus noapaļota taisnstūra un logo attāluma lauki;
   - **gaisma:** apgaismojums kā hromam, no augstuma profila, ar atstarotu studijas vidi un Frenela malu.
3. **Audio-reaktīvs.** Mūzika (`music.py`) tiek sintezēta 7 atsevišķos celiņos. `features.py` katrā no 900 kadriem izmēra katra celiņa līmeni un saglabā to `assets/features.js`. Šķidrums no šiem datiem reaģē uz skaņu:

   | Celiņš | Ko vada |
   |---|---|
   | Kick | Atstarojumi pagriežas, halo pulsē, gredzens elpo |
   | Hats | Kalendāra punkti trīc |
   | Bass | Virsma viļņojas |
   | Bells | Zilie elementi iespīdas |

   Kustību secība (morfi) ir uzrakstīta ar roku. Reakcija uz skaņu nāk tikai no analīzes datiem.
4. **9:16 ar āķi.**
   - "Bez kameras." ir uz ekrāna jau 0. kadrā.
   - Piliens lido no pirmā kadra.
   - Viss teksts ir platformu drošajā zonā (288–1248 px). HyperFrames `check` to pārbauda.

## Atkārtot

```bash
python3 logo_sdf.py                 # logo attāluma lauks (16 biti) no ../brand/kagus-logo-tumss-fons.png
python3 music.py assets/mix-raw.wav # mūzika + stems/
ffmpeg -i assets/mix-raw.wav -af "volume=1.9dB,alimiter=limit=0.79:level=false" assets/mix.wav
python3 features.py                 # audio dati katram kadram
npx hyperframes render --quality delivery --fps 60
```

## Iterācijas

1. **Pirmais variants.**
   - Fons bija pārāk gaišs un zils.
   - Lielām formām bija plakana, pelēka virsma.
   - Pāreja lode → telefons sabruka divās šķautnēs.
   - Uz logo bija skrāpējumi no 8 bitu SDF.
2. **Labojumi.**
   - Fonu padarīju tumšāku.
   - Liekuma platums tagad seko formas izmēram.
   - Telefons veidojas pakāpeniski: vispirms plāksne, tad ekrāns "notek" no centra.
   - Logo SDF ir 16 bitu, aprēķināts pilnā izšķirtspējā un nogludināts.
   - Logo gradients tiek mērīts ar platāku soli.
3. **Drošā zona un āķis.**
   - Teksts un kamera (zoom un pan) pārvietoti drošajā joslā.
   - Āķa pirmā rinda ir redzama jau 0. kadrā.
   - Noslēgums ir ekrānā vairāk nekā 2 s.

Kopējais laiks: 2026-12-05, no 18:14 līdz 18:47 UTC, ≈ 33 minūtes (renderēšana ≈ 2 × 7 min).
