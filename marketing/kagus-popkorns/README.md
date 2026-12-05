# kagus.eu: "Popkorns"

`kagus-popkorns.mp4` ir vertikāls rullītis Instagram, TikTok un Shorts formātā (1080×1920, 60 fps, 15 s, −14 LUFS). Tas ir veidots tikai ar kodu: three.js ainu un numpy sintezētu skaņu, bez kameras, bez AI ģenerācijas un bez semplu.

## Stāsts

| Laiks | Kas notiek |
|---|---|
| 0–5 s | Mikroviļņu krāsns skaita no 0:05. Maiss briest un raustās, iekšā sāk sprakšķēt graudi, sākumā reti, tad arvien biežāk. Kamera lēnām tuvojas un sāk trīcēt. Uzraksts: "Kas notiks pēc 5 sekundēm?", tad "Viss ir gatavs. Trūkst karstuma." |
| 4,72 s | Krāsns dūkoņa apklust, un ir 0,28 s pilnīga klusuma. Kamera sastingst. |
| 5,0 s | Displejs rāda 0:00, tad "End". Durvis atsprāgst vaļā, un popkorns lido kamerā. Mūzikā ieslēdzas bīts. |
| 5,3–9,6 s | Laiks palēninās. Starp graudiem, kas karājas gaisā, uznirst 5 paziņojumi: pieprasījums no mājaslapas, divi pieraksti, jauni sekotāji, komentārs. Katrs uznirst kā "pop", sinhroni ar skaņu. |
| 9,6–12 s | Graudi slāni pa slānim lido augšā un saliekas kagus logo. Pārējie nokrīt. |
| 12,0 s | Mikroviļņu krāsns "ding!" (sintezēts zvans). Pa logo izskrien vilnis, parādās kagus.eu, "Mājaslapas, pieraksti un sociālie tīkli." un apakšā "We do it better." (tāpat kā kagus.eu mājaslapā). |

Ideja: tavs bizness ir kā popkorns krāsnī. Viss ir gatavs, trūkst tikai karstuma, un kagus to karstumu ieslēdz.

## Faili

| Fails | Saturs |
|---|---|
| `index.html` | three.js aina (krāsns, maiss, 900 popkorna graudi kā InstancedMesh, laika palēnināšana), uzraksti un paziņojumi |
| `music.py` | Visa skaņa. Tie paši laiki (`PRE_POPS`, `CARDS`, `POP`, `DING`) ir arī `index.html`, tāpēc bilde un skaņa sakrīt līdz kadram. |
| `logo_points.py` | 775 mērķa punkti kagus logo formā (no `../brand/kagus-logo-tumss-fons.png`) |

## Atkārtot

```bash
python3 logo_points.py
python3 music.py assets/mix-raw.wav
ffmpeg -i assets/mix-raw.wav -af "volume=5.8dB,alimiter=limit=0.7:level=false" assets/mix.wav
npx hyperframes render --quality delivery --fps 60
```

## Ilustratīvs saturs

Paziņojumi ("+38 jauni sekotāji", "Piektdien 14:30", "«Cik maksā?»") ir piemēri, nevis reāli klientu dati.

## Iterācijas

1. **Pirmais variants.**
   - Maiss caur logu bija tik tikko redzams.
   - Displejs bija nogriezts.
   - Uzraksts pazuda aiz popkorna.
   - Tuvie graudi kļuva par milzīgiem plankumiem.
   - Zibsnis bija par garu.
2. **Labojumi.**
   - Atvērtāks logs un gaišāka krāsns iekšpuse.
   - Maisam viena plata zila josla.
   - Displejs visu laiku ir kadrā.
   - Graudi lido lēnāk.
   - Uzraksts uz tumšas plāksnes, paziņojumi lielāki.
   - Zibsnis 0,2 s.
3. **Pēdējie labojumi.**
   - Maiss ir apaļš spilvens, nevis "telts".
   - Graudi pie objektīva saraujas.
   - Krāsns iekšpuse beigās nodziest, lai logo dominē.
4. **Noslēguma kartīte.**
   - Noņemts "Jelgavā un Rīgā".
   - Pievienots "We do it better.", tas pats teikums, kas kagus.eu galvenajā virsrakstā.
   - Pārrenderēta tikai aste no 11,75 s (`--start 11.75 --end 15`), un tā salīmēta ar pirmajiem 705 kadriem no iepriekšējā rendera. Visu 33 minūšu renderi atkārtot nevajadzēja.

## Renderēšana šajā konteinerā

Konteinerā nav GPU, tāpēc WebGL darbojas programmatūrā (SwiftShader), un viens kadrs aizņem ~2,8 s. Pirmais mēģinājums pārsniedza 20 minūšu limitu. Lai renderis pabeigtos, samazināju slodzi:
- popkornam nav ēnu;
- ēnu karte ir 1024 px;
- graudu ģeometrija ir vienkāršāka (20×14 segmenti).

Pēc tam renderēju ar 4 paralēliem procesiem un segmentētu uzņemšanu (`HF_SEGMENTED_CAPTURE=true … --workers 4 --resume`). Tas aizņēma 32 min 46 s. Datorā ar GPU tas būtu daudzkārt ātrāk.

Kopējais laiks: 2026-12-05, no 19:14 līdz 20:26 UTC, ≈ 72 min, no tiem ≈ 53 min renderēšana (ieskaitot pārtraukto mēģinājumu).
