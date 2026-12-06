# kagus.eu: "Atjaunojam"

`kagus-atjauno.mp4` ir vertikāls rullītis Instagram, TikTok un Shorts formātā:

| Parametrs | Vērtība |
|---|---|
| Izšķirtspēja | 1080×1920 |
| Kadri | 60 fps, 18,5 s |
| Skaņa | −14 LUFS |

Viss ir kods: HTML, CSS, SVG un GSAP, bet skaņa ir sintezēta ar numpy. Nav ne kameras, ne AI ģenerācijas, ne semplu.

## Stāsts

| Laiks | Kas notiek |
|---|---|
| 0–2,5 s | Izdomātas frizētavas 2011. gada mājaslapa telefonā: Comic Sans, skrejošais teksts, apmeklētāju skaitītājs, "LAPA TIEK BUVETA". Foto ielādējas pa gabaliem un salūzt. Skan lēts MIDI. "Vai tava mājaslapa vēl izskatās šādi?" |
| 2,5–3,2 s | Apmeklētājs lapu aizvelk prom, un mūzika apstājas kā lente. "Klients aiziet pēc 3 sekundēm." |
| 3,2–7 s | "Atjaunojam." Pa lapu iet zila skenēšanas līnija, un katrs bloks tiek pārbūvēts savā veidā (skat. tabulu zemāk). Bīts zem līnijas skan arvien skaidrāk. |
| 7–8 s | Gatavajai lapai pāri pārskrien atspīdums, telefons attālinās ar 3D pagriezienu, ieslēdzas bīts. "Tagad tā strādā." |
| 9–12,6 s | Pieraksts 3 pieskārienos: (1) poga, (2) laiks 14:30, (3) apstiprināt. Poga pārvēršas par spinneri un tad par ķeksīti, Dynamic Island izplešas ar "Pieraksts apstiprināts". |
| 12,6–15 s | "Ielādes laiks telefonā": 7,4 → 0,8 s uz rullīšiem, "bija 7,4 s" pārsvītrots. |
| 15–18,5 s | kagus.eu, "Mājaslapas, pieraksti un sociālie tīkli.", "We do it better." |

## Atbilde uz "visi paziņojumi ir vienādi"

Popkorna rullītī 6 vienādas baltas kartītes ar vienu kustību un vienu skaņu lasījās kā saraksts. Šeit noteikums ir: **katram ritma punktam sava forma, sava kustība un sava skaņa.**

| Bloks | Animācija | Skaņa |
|---|---|---|
| Navigācija | burti apgāžas (3D flip), poga uzlec | 7 klikšķi pēc kārtas |
| Virsraksts | rindas izslīd ar slīpumu, vecais teksts sabirst | whoosh + tom |
| Foto | pikseļu režģis izšķīst pa diagonāli, šķēres uzzīmējas un nogriež | digitāla krakšķa → tīrs zvans |
| Atsauksmes | cipari rullējas (odometrs), zvaigznes piepildās | odometra klikšķi, kas palēninās |
| Brīvie laiki | čipi ieslīd no labās puses ar atsperi | 4 pluki uz augšu |
| Poga | izaug no punkta par pilnu pogu | "bloop" |
| Cenas | līnijas novelkas, rindas uzpeld | marimba uz leju |

## Faili

| Fails | Saturs |
|---|---|
| `index.html` | Telefons, abas lapas (2011 un jaunā), skenēšana, pieraksts, skaitlis un beigas |
| `music.py` | Visa skaņa. Laiki (`UP`, `TAP`, `CHECK`, `LAND` …) ir tie paši, kas `index.html`. |
| `assets/fonts/comic-neue-700.woff2` | Comic Neue (OFL licence, Google Fonts) vecajai lapai. Tajā nav latviešu burtu, tāpēc vecā lapa ir rakstīta bez garumzīmēm, tāpat kā daudzas 2011. gada lapas. |

## Atkārtot

```bash
python3 music.py assets/mix-raw.wav
ffmpeg -i assets/mix-raw.wav -af "volume=3.8dB,alimiter=limit=0.7:level=false" assets/mix.wav
npx hyperframes render --quality delivery --fps 60
```

## Ilustratīvs saturs

- **Frizētava:** "Ķemme" un tās vecā lapa ir izdomāta.
- **Skaitļi un teksti:** 4,9 ★, 126 atsauksmes, 7,4 → 0,8 s, cenas un laiki ir piemēri, nevis reāli dati.
- **Tālrunis:** numurs ir aizstāts ar "2X XXX XXX".

## Renderēšana

Šajā rullītī nav WebGL. Viss ir DOM, tāpēc 1110 kadri renderējas ~2 minūtēs, nevis 45 kā popkorna 3D aina.

Iterācijas:
1. **Skenēšanas laikā telefons aizbrauca augšā.** Kadra apakša palika tukša. Tagad telefons paliek kadra centrā, un līnija iet pa to uz leju.
2. **Līnijas etiķete.** Tā bija nogriezta ekrāna noapaļotajā stūrī. Tagad augšā tā iet zem līnijas.
3. **Uzraksts "Atjaunojam.".** Tas pārklājās ar telefonu, kad tas pietuvinājās. Tagad uzraksts aiziet 0,2 s agrāk.
