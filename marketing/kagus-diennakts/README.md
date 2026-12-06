# kagus.eu: "Diennakts"

`kagus-diennakts.mp4` ir vertikāls rullītis Instagram, TikTok un Shorts formātā: 1080×1920, 60 fps, 20 s, −14 LUFS. Tas ir viens nepārtraukts kadrs bez griezumiem. Viss ir veidots ar kodu (SVG, DOM un GSAP), un skaņa ir sintezēta ar numpy, bez semplu un bez AI ģenerācijas.

Stils atšķiras no "Popkorns" (3D, asi triecieni) un "Atjaunojam" (telefons, skenēšana). Šeit ir **mierīga izometriska diorāma**: maza peldoša sala ar kafejnīcu, pār kuru 20 sekundēs paiet visa diennakts. Kustības ir garas un plūstošas. Visas līknes ir monotoni kubiskas, tāpēc nekas nelec.

## Stāsts

| Laiks | Kas notiek |
|---|---|
| 0–4,5 s | Diena (08:00 → 17:30). Saule iet pa loku, garām iet klienti. "Kas notiek, kad tu aizslēdz durvis?" |
| 4,45–5,25 s | Saulriets. Rullo slēgi nobrauc lejā, iedegas laterna, un logā nodziest gaisma. "Tu ej mājās. Klienti — nē." |
| 5,4–6,6 s | Iestājas nakts: zvaigznes un mēness. |
| 6,6–7,4 s | Virs guļošās kafejnīcas paceļas stikla rezervāciju kartīte. |
| 7,5–12 s | Gaismas punkti no kadra malām pa līknēm atlido uz kartīti. Katrs aizpilda vienu rindu (0/7 → 7/7), un katrs ir viena melodijas nots. "Mājaslapa pieņem rezervācijas naktī." |
| 12,4–13,6 s | Rītausma. Kartīte ieslīd logā, logs iemirdzas, un slēgi paceļas. |
| 13,4–18 s | Nakts viesi viens pēc otra ienāk pa durvīm, un atskan durvju zvaniņš. "No rīta kalendārs jau ir pilns." |
| 16,5 s | kagus.eu, "Mājaslapas, pieraksti un sociālie tīkli." un "We do it better." |

## Faili

| Fails | Saturs |
|---|---|
| `index.html` | Izometriskā projekcija `P(x,y,z)`, sala, kafejnīca, cilvēki, debesis un kartīte. Viss tiek zīmēts no `frame(t)`, un krāsas katrā kadrā pārrēķina pēc saules augstuma. |
| `music.py` | 80 BPM lo-fi: FM elektriskās klavieres, kick/rim/šeikeris, putni, sienāži, vinila sprakšķi, slēgi, durvju zvaniņš. Laiki (`ORB_T`, `SHUT_DN`, `SINK`, `END`) ir tie paši, kas `index.html`. |

## Atkārtot

```bash
python3 music.py assets/mix-raw.wav
ffmpeg -i assets/mix-raw.wav -af "volume=-3.5dB,alimiter=limit=0.7:level=false" assets/mix.wav
npx hyperframes render --quality delivery --fps 60 --workers 4
```

Renderēšana šajā konteinerā aizņēma ≈ 1 min 40 s, jo nav WebGL.

## Ilustratīvs saturs

Kafejnīca "Rīts", rezervāciju vārdi (Anna, Jānis, Līga, Edgars, Marta, Rihards, Elīna), laiki un personu skaits ir izdomāti. Tie nav reāli klientu dati vai kagus rezultāti.
