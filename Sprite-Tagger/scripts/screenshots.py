"""Headless check of the tool + sample screenshots (samples/*.png, 1000 px wide). Needs serve.py running and playwright."""
import sys,os,json
from playwright.sync_api import sync_playwright
U='http://127.0.0.1:8765/';OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'samples')
def shot(p,name,url,act=None,wait='.cell'):
    pg=p.new_page(viewport={'width':1000,'height':760});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    pg.goto(U+url);pg.wait_for_selector(wait,timeout=20000)
    if act:act(pg)
    pg.wait_for_timeout(300);pg.screenshot(path=os.path.join(OUT,name));n=pg.eval_on_selector_all('.cell','e=>e.length')
    st=pg.inner_text('#status');print(name,'cells',n,'|',st[:150].replace('\n',' '),'| errors',errs);pg.close()
with sync_playwright() as p:
    import glob;ex=os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    b=p.chromium.launch(executable_path=ex);p=b
    shot(p,'01_94g_direction_N.png','?game=94G&layer=direction&filter=v:N')
    def sel(pg):
        cs=pg.query_selector_all('.cell');cs[0].click();cs[5].click(modifiers=['Shift'])
    shot(p,'02_94g_ambiguous_selected.png','?game=94G&layer=direction&filter=amb',sel)
    shot(p,'03_94g_goalies_orientation.png','?game=94G&layer=orientation&goalies=1')
    shot(p,'04_95pc_shoulder_patch.png','?game=95PC&layer=shoulder_patch&filter=all',lambda pg:(pg.fill('#zoom','4'),pg.dispatch_event('#zoom','input')))
    shot(p,'05_95pc_zoom_frame.png','?game=95PC&layer=shoulder_patch&zoomframe=2',lambda pg:pg.click('.szrow'),wait='#zvcanvas')
    def adj(pg):pg.click('#adjbtn')
    shot(p,'06_94g_adjacency.png','?game=94G',adj)
    shot(p,'10_94g_team_CHI_home.png','?game=94G&layer=direction&pal=gteam&team=CHI&side=home')
    shot(p,'11_95pc_team_BOS_away.png','?game=95PC&layer=direction&pal=pcteam&team=BOS&side=away')
    shot(p,'12_95pc_genesis_team_CHI_home.png','?game=95PC&layer=direction&pal=gteam&team=CHI&side=home')
    shot(p,'14_94g_abdul_genesis_psd.png','?game=94G&layer=direction&pal=abdulgen')
    shot(p,'15_94g_pc_guide_backported.png','?game=94G&layer=direction&pal=gpcguide')
    def cls(pg):
        cs=pg.query_selector_all('.cell');cs[0].click()
    shot(p,'16_94g_set_class.png','?game=94G&layer=direction',cls)
    def allcls(pg):
        pg.evaluate("""() => document.querySelectorAll('input.cls').forEach(c => c.checked = true)""")
        pg.evaluate("""() => document.querySelector('#groupby').checked = true""")
        pg.dispatch_event('#groupby','change')
    shot(p,'17_93g_exclusives.png','?game=93G&layer=class',allcls)
    shot(p,'18_94s_exclusives.png','?game=94S&layer=class',allcls)
    # retag check: set N on 2 frames, verify state
    pg=p.new_page(viewport={'width':1000,'height':760});pg.goto(U+'?game=94G&layer=direction&filter=amb');pg.wait_for_selector('.cell')
    cs=pg.query_selector_all('.cell');f=[c.get_attribute('data-f') for c in cs[:2]];cs[0].click();cs[1].click(modifiers=['Control']);pg.keyboard.press('5')
    v=pg.evaluate('f=>[S.tags.frames[f[0]].direction,S.tags.frames[f[1]].direction,S.dirty]',f);print('retag',f,v)
    b.close()
