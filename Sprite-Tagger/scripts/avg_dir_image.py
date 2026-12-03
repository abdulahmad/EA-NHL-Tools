"""Sample 99: average vs per-direction skeleton on real frames: a hand-drawn example and a 'maybe detection error' example (read-only, headless tagger)."""
import os, sys, json, glob
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); U = 'http://127.0.0.1:8765/'
AD = json.load(open(os.path.join(ROOT, 'data/skeleton_avgdir.json')))['games']['94G']
au = json.load(open(os.path.join(ROOT, 'data/subzones_94g.auto.json')))['frames']
def pick(cls, need):
    best = None
    for f, parts in AD.items():
        n = sum(1 for r in parts.values() if r['c'] == cls)
        if n >= 1 and f in au and 6 <= len(parts) and all(r.get('d') for r in parts.values() if r['c'] in ('ok', cls)) and (best is None or n > best[0]): best = (n, f)
    return best[1]
hf, df = pick('hand_drawn_dir', 1), pick('detection_error_weak', 1)
def shot(pg, f, mode):
    return pg.evaluate("""([f,m])=>{const qs=skSeqs();for(let i=0;i<qs.length;i++)for(let s=0;s<qs[i].steps.length;s++)for(const d in qs[i].steps[s].frames)if(qs[i].steps[s].frames[d]===f){SK.seq=i;SK.step=s;SK.dir=+d;SK.mode=m;$('#skseq').value=i;skDraw();return qs[i].spa+' facing '+SK_DIRS[+d]}return null}""", [f, mode])
def main():
    ex = os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=ex); pg = b.new_page(viewport={'width': 1300, 'height': 1000})
        pg.goto(U + '?game=94G'); pg.wait_for_selector('.cell', timeout=30000); pg.click('#skbtn'); pg.wait_for_selector('#skcv')
        tiles = []
        for f, title in ((hf, 'hand-drawn: fits its own facing'), (df, 'maybe a detection error: off its facing, near the average')):
            for mode in ('avg', 'dir'):
                lab = shot(pg, f, mode); pg.wait_for_timeout(150); pg.locator('#skcv').screenshot(path='/tmp/99_%s_%s.png' % (f, mode)); tiles.append((f, title, mode, lab))
        b.close()
    F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
    out = Image.new('RGB', (1000, 1160), (24, 28, 36)); d = ImageDraw.Draw(out)
    d.text((12, 8), 'Average vs per-direction skeleton', font=F(26), fill='white')
    d.text((12, 46), 'Diamonds + white dashed = average (trimmed). Triangles + yellow = per direction. Sky blue = right, orange = left.', font=F(15), fill=(240, 228, 66))
    y = 80
    for k in range(0, 4, 2):
        f, title, _, lab = tiles[k]
        d.text((12, y), '94G #%s  %s  (%s)' % (f, title, lab), font=F(19), fill='white'); y += 30
        for i, (m, nm) in enumerate((('avg', 'AVERAGE skeleton'), ('dir', 'PER-DIRECTION skeleton'))):
            im = Image.open('/tmp/99_%s_%s.png' % (f, m)).convert('RGB').resize((480, 480), Image.NEAREST); out.paste(im, (12 + i * 495, y)); d.text((20 + i * 495, y + 6), nm, font=F(20), fill='white')
        y += 500
    out.crop((0, 0, 1000, y)).save(os.path.join(ROOT, 'samples/99_avg_vs_direction_skeleton.png')); print(hf, df, y)
main()
