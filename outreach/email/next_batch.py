"""Print the outreach e-mails for the next businesses in outreach/baltic-1000.xlsx.

Usage: python3 -I next_batch.py LIST.xlsx [--skip a@x.lv,b@y.lt] [--limit 40]
       python3 -I next_batch.py --followup lv|en   (prints the 4-day reminder text)
Prints JSON: [{nr, to, subject, body}], skipping the given addresses and rows that
already have a website. Free-mail addresses (inbox.lv, gmail.com...) come first, then row order.
Latvian rows get the Latvian text, Estonian and Lithuanian rows the English text.
"""
import json, re, sys
from openpyxl import load_workbook

LV = """Labdien!

Rakstu uzņēmuma "{name}" komandai.

Esmu Kārlis no kagus.eu. Mēs esam komanda Latvijā, kas veido mājaslapas, online pieraksta sistēmas un AI rīkus uzņēmumiem. Mūsu veidotās sistēmas jau strādā ikdienā: ar maksājumiem, vairākās valodās un ar AI, sākot no līgumu analīzes līdz tirdzniecības asistentiem.

Mēs paši esam uzņēmēji un esam saskārušies ar pakalpojumu sniedzējiem, kuriem svarīgāks ir savs labums, nevis klienta problēmas atrisināšana. Mums ir svarīgi, lai mūsu darbs klientam reāli atvieglo dzīvi.

Lai to pierādītu, pirmo vienkāršo mājaslapu taisām bez maksas, un Jūs redzat mūsu darbu, pirms vispār kaut ko maksājat. Ja vēlāk gribas kaut ko vairāk, cenas ir fiksētas un zināmas iepriekš.

Ja ir interese, atbildiet uz šo e-pastu, un atsūtīšu dažus projektus, pie kuriem esam strādājuši.

Ar cieņu,
Kārlis Anmanis
kagus.eu | +371 20 152 277

Ja nevēlaties saņemt šādas ziņas, atbildiet "Nē", un vairs nerakstīšu."""

EN = """Hello,

I'm writing to the team at {name}.

I'm Kārlis from kagus.eu. We're a team in Latvia building websites, online booking systems and AI tools for businesses. Our systems are already running every day: with payments, in several languages and with AI, from contract analysis to trading assistants.

We're business owners ourselves, and we've dealt with service providers who cared more about their own gain than about solving the client's problem. For us, what matters is that our work actually makes our clients' lives easier.

To prove it, we build your first simple website for free, so you can see our work before you pay anything. If you want more later, prices are fixed and agreed upfront.

If you're interested, reply to this e-mail and I'll send over a few projects we've worked on.

Best regards,
Kārlis Anmanis
kagus.eu | +371 20 152 277

If you'd rather not receive messages like this, reply "No" and I won't write again."""

FREEMAIL = {"inbox.lv","gmail.com","mail.ru","one.lv","apollo.lv","hotmail.com","yahoo.com","outlook.com","mail.ee","hot.ee","online.ee","gmail.lt","takas.lt","yandex.ru","icloud.com","balticom.lv","delfi.lv","mail.com","zoho.com","live.com"}

FOLLOWUP_LV = """Labdien!

Gribēju pārliecināties, ka mans iepriekšējais e-pasts nav pazudis. Piedāvājums par bezmaksas mājaslapu joprojām ir spēkā.

Ja ir interese, atbildiet ar vienu vārdu, un atsūtīšu dažus mūsu projektus.

Ar cieņu,
Kārlis Anmanis
kagus.eu | +371 20 152 277"""

FOLLOWUP_EN = """Hello,

I wanted to make sure my previous e-mail didn't get lost. The offer of a free website still stands.

If you're interested, just reply with one word and I'll send over a few of our projects.

Best regards,
Kārlis Anmanis
kagus.eu | +371 20 152 277"""

EMAIL = re.compile(r"^[^@\s,;]+@[^@\s,;]+\.[a-z]{2,}$", re.I)

def main():
    a = sys.argv[1:]
    if a and a[0] == "--followup":
        print(FOLLOWUP_LV if a[1] == "lv" else FOLLOWUP_EN)
        return
    path = a[0]
    skip = set()
    limit = 40
    if "--skip" in a:
        skip = {s.strip().lower() for s in a[a.index("--skip") + 1].split(",") if s.strip()}
    if "--limit" in a:
        limit = int(a[a.index("--limit") + 1])
    ws = load_workbook(path, read_only=True)["Saraksts"]
    rows = ws.iter_rows(min_row=1, values_only=True)
    hdr = list(next(rows))
    col = {h: i for i, h in enumerate(hdr)}
    out, seen = [], set()
    for r in rows:
        if not r or not isinstance(r[col["Nr"]], int):
            continue
        email = (r[col["E-pasts"]] or "").strip().lower()
        if not EMAIL.match(email) or email in skip or email in seen:
            continue
        if r[col["Ir mājaslapa"]] == "Jā":  # already has a website, skip
            continue
        seen.add(email)
        name = str(r[col["Nosaukums"]]).strip()
        latvian = r[col["Valsts"]] == "Latvija"
        out.append({
            "_free": email.split("@")[1] in FREEMAIL,
            "nr": r[col["Nr"]],
            "to": email,
            "subject": (f"Bezmaksas mājaslapa uzņēmumam {name}" if latvian else f"A free website for {name}"),
            "body": (LV if latvian else EN).format(name=name),
        })
    # free-mail addresses first: a company domain usually means a website already exists
    out.sort(key=lambda x: (not x.pop("_free"), x["nr"]))
    out = out[:limit]
    print(json.dumps(out, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
