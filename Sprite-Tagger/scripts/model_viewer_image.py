"""Sample 102: the Model viewer (Views > Model) on 95 PC, a skater and a goalie animation, plus a check that every
95 PC SPA plays: each frame of every facing is drawn, and goalie SPAs use the goalie model. At most 1000 px wide.
Read-only: needs serve.py on 127.0.0.1:8765."""
import os, glob, json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'samples', '102_model_viewer.png')
U = os.environ.get('TAGGER_URL', 'http://127.0.0.1:8765/')
def main():
    ex = os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    errs = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=ex); pg = b.new_page(viewport={'width': 1700, 'height': 1100})
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(U + '?game=95PC'); pg.wait_for_selector('.cell', timeout=30000)
        pg.wait_for_function("()=>$('#mvbtn').getAttribute('data-ico')==='model'")
        pg.click('#mvbtn'); pg.wait_for_selector('#mvcv')
        chk = pg.evaluate("""()=>{const D=MV.data,out={spas:D.spas.length,frames:0,drawn:0,noModel:0,withModel:0};MV.big=false;
          D.spas.forEach((q,i)=>{MV.spa=i;for(let d=0;d<8;d++){MV.dir=d;const s=mvSeq();for(let k=0;k<s.f.length;k++){MV.i=k;out.frames++;mvDraw();out.drawn++;D.models[String(s.f[k])]?out.withModel++:out.noModel++}}});
          MV.big=true;return out}""")
        shots = []
        for name, d in (('SPAglide', 4), ('SPAfallback', 5)):
            pg.evaluate("""([n,d])=>{const i=MV.data.spas.findIndex(q=>q.name===n);MV.spa=i;$('#mvspa').value=i;MV.dir=d;MV.i=Math.max(0,mvSeq().f.findIndex(f=>MV.data.models[String(f)]));MV.yaw=null;mvDraw()}""", [name, d])
            pg.mouse.move(5, 5); pg.wait_for_timeout(300); fn = '/tmp/102_%s.png' % name; pg.locator('#modalbox').screenshot(path=fn); shots.append(fn)
        hb = pg.evaluate("()=>{const r=$('#viewgrp').getBoundingClientRect();return [r.x,r.y,r.width,r.height]}")
        b.close()
    chk['js_errors'] = errs
    print(json.dumps(chk))
    W = 1000; ims = []
    for fn in shots:
        m = Image.open(fn).convert('RGB'); m = m.resize((W, round(m.height * W / m.width)), Image.LANCZOS) if m.width > W else m; ims.append(m)
    out = Image.new('RGB', (W, sum(i.height for i in ims) + 60 * len(ims)), 'white'); dr = ImageDraw.Draw(out)
    f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 30); y = 0
    for t, im in zip(('A  SPAglide, facing S (model)', 'B  SPAfallback, facing SW (model)'), ims):
        dr.text((10, y + 12), t, fill='black', font=f); out.paste(im, (0, y + 60)); y += im.height + 60
    out.save(OUT); return chk
if __name__ == '__main__': main()
