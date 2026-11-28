"""Turn page screenshots into a PDF of flat images, one image per page.

Chrome's PDFs keep shadows and glows as soft-masked images; some viewers (iPhone Files/Quick Look)
draw those as solid squares. A PDF made of flat images looks the same in every viewer.

    python3 marketing/flatten_pdf.py out.pdf WIDTH_PT HEIGHT_PT page1.png [page2.png ...]
"""
import sys
from PIL import Image

out, w_pt, h_pt, *pngs = sys.argv[1:]
w_pt, h_pt = float(w_pt), float(h_pt)
pages = [Image.open(p).convert('RGB') for p in pngs]
dpi = pages[0].width / (w_pt / 72)
pages[0].save(out, 'PDF', resolution=dpi, save_all=True, append_images=pages[1:], quality=92)
print('wrote', out, len(pages), 'page(s) at', round(dpi), 'dpi')
