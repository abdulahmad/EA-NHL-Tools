"""Sample 93: cropped header shot of the Parts button with its new icon, beside the
other header buttons (Undo, Redo, Save, Colour Zones, Animation Map, Help).
At most 1000 px wide. Read-only."""
import os, glob
from playwright.sync_api import sync_playwright
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'samples', '93_parts_button_icon.png')
U = 'http://127.0.0.1:8765/'

def main():
    ex = os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=ex)
        pg = b.new_page(viewport={'width': 1600, 'height': 400})
        pg.goto(U + '?game=94G')
        pg.wait_for_selector('#sbbtn', timeout=30000)
        pg.wait_for_function("()=>$('#sbbtn').getAttribute('data-ico')==='parts'")
        box = pg.evaluate("""() => {
          const bar = document.querySelector('.bar-acts');
          const r = bar.getBoundingClientRect();
          return {x: r.x, y: r.y, w: r.width, h: r.height, ico: $('#sbbtn').dataset.ico};
        }""")
        assert box['ico'] == 'parts'
        raw = '/tmp/93_header_full.png'
        pg.screenshot(path=raw)
        b.close()
    im = Image.open(raw)
    pad = 8
    x0 = max(0, int(box['x']) - pad)
    y0 = max(0, int(box['y']) - pad)
    x1 = min(im.width, int(box['x'] + box['w']) + pad)
    y1 = min(im.height, int(box['y'] + box['h']) + pad)
    crop = im.crop((x0, y0, x1, y1))
    if crop.width > 1000:
        crop = crop.resize((1000, round(crop.height * 1000 / crop.width)), Image.Resampling.LANCZOS)
    crop.save(OUT)
    print('wrote', OUT, crop.size, 'ico', box['ico'])
    assert crop.size[0] <= 1000

if __name__ == '__main__':
    main()
