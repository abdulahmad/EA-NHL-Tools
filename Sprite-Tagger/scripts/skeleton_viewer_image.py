"""Sample 97: the Skeleton viewer (Views > Skeleton) on a 94G frame with flagged parts, plus the header button.
At most 1000 px wide. Read-only: needs serve.py on 127.0.0.1:8765."""
import os, glob
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'samples', '97_skeleton_viewer.png')
U = 'http://127.0.0.1:8765/'
FRAME, DIR = os.environ.get('SKF', '604'), int(os.environ.get('SKD', '5'))

def main():
    ex = os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=ex)
        pg = b.new_page(viewport={'width': 1700, 'height': 1100})
        pg.goto(U + '?game=94G'); pg.wait_for_selector('.cell', timeout=30000)
        pg.wait_for_function("()=>$('#skbtn').getAttribute('data-ico')==='skeleton'")
        hb = pg.evaluate("()=>{const r=$('#viewgrp').getBoundingClientRect();return [r.x,r.y,r.width,r.height]}")
        pg.screenshot(path='/tmp/97_head.png', clip=dict(x=hb[0] - 6, y=hb[1] - 6, width=hb[2] + 12, height=hb[3] + 12))
        pg.click('#skbtn'); pg.wait_for_selector('#skcv')
        ok = pg.evaluate("""([f,d])=>{const qs=skSeqs();for(let i=0;i<qs.length;i++)for(let s=0;s<qs[i].steps.length;s++)if(qs[i].steps[s].frames[d]===f){
            SK.seq=i;SK.step=s;SK.dir=d;$('#skseq').value=i;SK.yaw=d*45+35;SK.pitch=25;skDraw();return qs[i].spa}return null}""", [FRAME, DIR])
        assert ok, 'frame not in any sequence'
        pg.mouse.move(5, 5); pg.wait_for_timeout(300)
        pg.locator('#modalbox').screenshot(path='/tmp/97_modal.png')
        b.close()
    m = Image.open('/tmp/97_modal.png').convert('RGB'); h = Image.open('/tmp/97_head.png').convert('RGB')
    W = 1000
    if m.width > W: m = m.resize((W, round(m.height * W / m.width)), Image.LANCZOS)
    if h.width > W: h = h.resize((W, round(h.height * W / h.width)), Image.LANCZOS)
    F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s)
    top = 44
    out = Image.new('RGB', (W, top + h.height + 34 + m.height), (24, 28, 36)); d = ImageDraw.Draw(out)
    d.text((12, 8), 'Skeleton viewer: header button (Views group) and the viewer on 94G #%s' % FRAME, font=F(20), fill='white')
    out.paste(h, (12, top)); y = top + h.height + 6
    d.text((12, y), 'Animation %s, facing %s; 3D panel dragged to a three-quarter view.' % (ok, 'N NE E SE S SW W NW'.split()[DIR]), font=F(16), fill=(240, 228, 66))
    out.paste(m, (0, y + 28)); out.save(OUT); print('wrote', OUT, out.size, ok)

if __name__ == '__main__': main()
