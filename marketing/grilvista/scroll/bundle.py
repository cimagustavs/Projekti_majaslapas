"""Inline the fonts and images of scroll/index.html into one file you can open offline on a phone.

    python3 marketing/grilvista/scroll/bundle.py marketing/grilvista/scroll/grilvista-plans.html
"""
import base64
import pathlib
import re
import sys

here = pathlib.Path(__file__).parent
html = (here / 'index.html').read_text()
fonts_dir = here / '../../rooster/deck/fonts'
fonts_css = (fonts_dir / 'fonts.css').read_text()


def data_uri(path, mime):
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode()


# fonts: replace the @import with the font-face rules, files inlined
fonts_css = re.sub(r'url\(([^)]+\.woff2)\)', lambda m: f'url({data_uri(fonts_dir / m.group(1), "font/woff2")})', fonts_css)
html = html.replace('@import url(../../rooster/deck/fonts/fonts.css);', fonts_css)

# images
def img(m):
    p = here / m.group(1)
    mime = 'image/png' if p.suffix == '.png' else 'image/jpeg'
    return f'url({data_uri(p, mime)})'
html = re.sub(r'url\((img/[^)]+)\)', img, html)

out = pathlib.Path(sys.argv[1])
out.write_text(html)
print('wrote', out, round(out.stat().st_size / 1024), 'KB')
