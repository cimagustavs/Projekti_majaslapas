# kagus.eu: "Popkorns"

`kagus-popkorns.mp4` ir vertikāls rullītis Instagram, TikTok un Shorts formātā (1080×1920, 60 fps, 20 s, −14 LUFS). Tas ir veidots tikai ar kodu: three.js ainu un numpy sintezētu skaņu, bez kameras, bez AI ģenerācijas un bez semplu.

## Stāsts (v2)

| Laiks | Kas notiek |
|---|---|
| 0–4,5 s | Virtuves taimeris priekšplānā skaita 0:05 → 0:00. Krāsns aiz tā ir tumša, tās displejs nedeg (vads nav iesprausts), un maiss stāv plakans. Dzirdami tikai klikšķi un tukša telpa. Uzraksti: "Viss ir gatavs. Laiks skrien." un "Bet nekas nenotiek." |
| 4,5 s | 0:00, trīs pīkstieni (pēdējais noslīd), un nekas nenotiek. |
| 4,8–6 s | Kamera nolaižas pie letes. Vads nav iesprausts, blakus stāv balts kagus pagarinātājs. "Trūkst tikai karstuma." |
| 6–7,1 s | "Pieslēdz kagus." Tikai tagad pamostas krāsns displejs ("On"). Kontaktdakša paceļas un ieklikšķas. Kontakta gredzens iedegas zils, un pa vadu uz krāsni aizskrien gaismas impulss. Kamera tam seko. |
| 7,1–10 s | Krāsns ieslēdzas (gaisma no aukstas kļūst silta, sāk dūkt), un displejs skaita 3-2-1. Maiss briest, graudi sprakšķ arvien biežāk. "Mēs ieslēdzam karstumu." |
| 9,72 s | Dūkoņa apklust, 0,28 s klusuma. |
| 10,0 s | Durvis atsprāgst, popkorns lido kamerā, ieslēdzas bīts. |
| 10,6–14,6 s | Palēnināts laiks. Paziņojumi nāk trīs viļņos: 01 Mājaslapa, 02 Pieraksti, 03 Sociālie tīkli. Pa diviem katrā, un tie sakrājas pilnā iesūtnē. |
| 14,6–17 s | Graudi saliekas kagus logo, pārējie nokrīt. |
| 17,0 s | "Ding!", kagus.eu, "Mājaslapas, pieraksti un sociālie tīkli." un "We do it better." |

Ideja: tavs bizness ir kā popkorns krāsnī. Viss ir gatavs, laiks skrien, bet bez karstuma nekas nenotiek. kagus ir tas, ko pieslēdz, lai sāktos.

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
ffmpeg -i assets/mix-raw.wav -af "volume=7.6dB,alimiter=limit=0.7:level=false" assets/mix.wav
npx hyperframes render --quality delivery --fps 60
```

## Ilustratīvs saturs

Paziņojumi ("+38 jauni sekotāji", "Piektdien 14:30", "«Cik maksā? Vajag šonedēļ.»", "Zvans no mājaslapas") ir piemēri, nevis reāli klientu dati.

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

5. **v2: skaidrāks stāsts (20 s).** Atsauksme bija: "nav saprotams, ka mēs ieslēdzam karstumu". Pirmajā versijā krāsns sprāga pati no sevis, un kagus parādījās tikai beigās. Tagad:
   - taimeris skrien un nekas nenotiek;
   - redzams iemesls (vads nav iesprausts);
   - kagus to pieslēdz, un tikai tad notiek sprādziens;
   - paziņojumi vairs nav 5 vienādas kartītes, bet trīs nosaukti viļņi (mājaslapa, pieraksti, sociālie tīkli), kas piepilda iesūtni.

## Renderēšana šajā konteinerā

Konteinerā nav GPU, tāpēc WebGL darbojas programmatūrā (SwiftShader), un viens kadrs aizņem ~2,8 s. Pirmais mēģinājums pārsniedza 20 minūšu limitu. Lai renderis pabeigtos, samazināju slodzi:
- popkornam nav ēnu;
- ēnu karte ir 1024 px;
- graudu ģeometrija ir vienkāršāka (20×14 segmenti).

Pēc tam renderēju ar 4 paralēliem procesiem un segmentētu uzņemšanu (`HF_SEGMENTED_CAPTURE=true … --workers 4 --resume`). v1 (15 s) aizņēma 32 min 46 s, v2 (20 s, 1200 kadri) ≈ 45 min. Datorā ar GPU tas būtu daudzkārt ātrāk.

Kopējais laiks: 2026-12-05, no 19:14 līdz 20:26 UTC, ≈ 72 min, no tiem ≈ 53 min renderēšana (ieskaitot pārtraukto mēģinājumu).
