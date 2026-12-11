# kagus.eu: "A vai B"

`kagus-ab.mp4` ir vertikāls rullītis Instagram, TikTok un Shorts formātā: 1080×1920, 60 fps, 22 s, −14 LUFS. Tas ir veidots tikai ar kodu (HTML, CSS un GSAP), un skaņa ir sintezēta ar numpy, bez semplu.

Formāts ir "dopamīna cilpa": likmes, jautājums, viltus virziens, jauns āķis. Beigās ir aicinājums komentēt ar atslēgvārdu. Izskats atgādina sporta tiešraidi: divi telefoni kā divi celiņi, taimeri, finišs.

## Stāsts (beat sheet)

| Laiks | Bīts | Kas notiek |
|---|---|---|
| 0–1,5 s | Likmes | 22:47. "Laurai rīt kāzas. Mati — nav nogriezti." Pulkstenis un meklēšanas rezultāti ir redzami jau pirmajā kadrā. |
| 1,5–3 s | Jautājums | Telefons sadalās divos celiņos. "Kur viņa pierakstīsies? A vai B?" |
| 3–6,5 s | Viltus virziens | A izskatās kā žurnālā, un tai parādās atzīmes "Skaists dizains ✓", "4,9 ★ ✓" un "Kā žurnālā ✓". B ir "vienkārša…". "Skaidrs, ka A." |
| 6,5 s | Pagrieziens | Kadrs sastingst pelēks, un parādās "Nē." |
| 7,2–12,5 s | Sacensības | A: ielāde, izvēlne, "zvaniet darba laikā", zvans, "slēgts". B: brīvie laiki ir pirmajā ekrānā, viens pieskāriens, vārds, ✓ 00:11. |
| 12,5–14 s | Jauns āķis | "B uzvarēja ar 1 lietu. Ne ar dizainu. Ar ko?" |
| 14–17 s | Atbilde | "Brīvie laiki — uzreiz. Bez zvana. Arī 23:00." Brīvie laiki iedegas viens pēc otra. |
| 17–19,5 s | Jautājums skatītājam | "Un tava lapa — A vai B?" Burti A un B iedegas pārmaiņus kā ruletē. |
| 19,5–22 s | CTA | "Komentē PĀRBAUDE — pateiksim, vai tava lapa ir A vai B. Bez maksas." Pēc tam kagus.eu un "We do it better." |

Kāpēc skatās ilgāk par 3. sekundi: līdz tam skatītājs klusībā jau ir izvēlējies A vai B, un viņš paliek, lai uzzinātu, vai ir uzminējis.

## Svarīgi pirms publicēšanas

"Komentē PĀRBAUDE" ir solījums. Uz katru komentāru kādam DM jāatbild ar īstu vērtējumu (A vai B, un kāpēc). Bez tā aicinājums strādās pret jums.

## Faili

| Fails | Saturs |
|---|---|
| `index.html` | Telefoni un to ekrāni (A: Aurum Atelier, B: Frizētava Ozols), celiņi, taimeri, uzraksti un CTA. Notikumi ir GSAP laika joslā, un taimeri, ielāde, rakstīšana, konfeti un rulete tiek zīmēti no `frame(t)`. |
| `music.py` | 120 BPM. Katram bītam ir sava skaņa, un tie paši laiki ir `index.html`. |

## Atkārtot

```bash
python3 music.py assets/mix-raw.wav
ffmpeg -i assets/mix-raw.wav -af "volume=-2.5dB,alimiter=limit=0.7:level=false" assets/mix.wav
npx hyperframes render --quality delivery --fps 60 --workers 4
```

## Ilustratīvs saturs

"Aurum Atelier", "Frizētava Ozols", Laura, vērtējumi, atsauksmju skaits, cenas un laiki ir izdomāti. Tie nav reāli uzņēmumi vai klientu dati.
