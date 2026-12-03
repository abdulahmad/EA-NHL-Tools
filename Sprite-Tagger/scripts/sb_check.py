"""Headless check of the Sub-zones review mode (GEO-45 step 1) + sample 81 (samples/81_subzones_review.png, 1000 px wide).
Needs serve.py on 127.0.0.1:8765 and playwright. Save requests are intercepted, so nothing on disk changes."""
import os,glob,json,hashlib
from playwright.sync_api import sync_playwright
U='http://127.0.0.1:8765/';ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def ok(c,msg):
    print(('PASS ' if c else 'FAIL ')+msg)
    if not c:raise SystemExit(1)
def sha(p):return hashlib.sha256(open(os.path.join(ROOT,p),'rb').read()).hexdigest()
before={p:sha(p) for p in ['data/94g.tags.json','data/95pc.tags.json','frames/94g.frames.json','data/94g.zones.json']}
SCH=json.load(open(os.path.join(ROOT,'data','subzones_schema.json')))
ok(list(SCH['subs'])==['skate_R','skate_L','glove_R','glove_L','stick_tape','eye'],'schema lists the six step-1 sub-zones')
for g in ('94g','93g','94s','95pc'):
    d=json.load(open(os.path.join(ROOT,'data','subzones_%s.auto.json'%g)))
    ok(d['format']=='nhl-sprite-subzones-auto' and len(d['frames'])>20 and d['review_order'][0]==min(d['frames'],key=lambda f:(d['frames'][f]['conf'],int(f))),'%s detections: %d frames, review order starts at the lowest confidence'%(g,len(d['frames'])))
with sync_playwright() as p:
    ex=os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    b=p.chromium.launch(executable_path=ex)
    pg=b.new_page(viewport={'width':1000,'height':760});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and 'Failed to load resource' not in m.text and errs.append(m.text))
    puts=[];pg.route('**/save/data/**',lambda r:(puts.append((r.request.url.split('/save/data/')[1],r.request.post_data)),r.fulfill(status=200,body='{}',content_type='application/json')))
    for game in ('94G','95PC','94S','93G'):
        pg.goto(U+'?game='+game);pg.wait_for_selector('.cell',timeout=30000)
        pg.evaluate("()=>{$$('.cls').forEach(c=>c.checked=true);$('#layer').value='class';$('#layer').onchange({target:$('#layer')})}")
        pg.click('#sbbtn');pg.wait_for_function("()=>SB.open&&SB.list.length>0",timeout=15000)
        r=pg.evaluate("()=>({n:SB.list.length,c:SB.list.slice(0,6).map(f=>sbConf(f)),vis:!$('#sbview').hidden,w:$('#sbclean').width,w2:$('#sbover').width})")
        ok(r['vis'] and r['n']>0 and r['c']==sorted(r['c']) and r['w']==r['w2']>10,'%s: review list of %d frames, lowest confidence first %s, clean frame and overlay drawn'%(game,r['n'],r['c']))
        pg.click('#sbbtn');ok(pg.evaluate("()=>!SB.open&&$('#sbview').hidden"),'%s: Back to sheet'%game)
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    pg.evaluate("()=>{$$('.cls').forEach(c=>c.checked=true);$('#layer').value='class';$('#layer').onchange({target:$('#layer')})}")
    pg.click('#sbbtn');pg.wait_for_function("()=>SB.open&&SB.list.length>0")
    f0=pg.evaluate("()=>SB.list.find(f=>Object.keys(SB.auto.frames[f].px).length>=3)");st0=pg.evaluate("()=>sbStatus(%s)"%f0)
    ok(st0=='auto' and not pg.evaluate('()=>workDirty()'),'first frame is automatic and nothing is unsaved')
    # brush: paint one black pixel as the other glove side, check only black pixels change
    pg.evaluate("()=>{SB.show='all';$('#sbshow').value='all';sbSetList(%s)}"%f0)
    px=pg.evaluate("""()=>{const f=SB.list[SB.i],fr=S.frames[f],bl=new Set(sbBlack()),m=sbMask(f);let b=-1,o=-1;for(let i=0;i<m.length;i++){if(bl.has(fr.px[i])&&b<0&&m[i]!==3)b=i;if(!bl.has(fr.px[i])&&fr.px[i]!==S.tr&&o<0)o=i}return {f,b,o,w:fr.w,sc:SB.sc,before:Array.from(fr.px)}}""")
    pg.locator('#sbover').scroll_into_view_if_needed()
    box=pg.evaluate("()=>{const r=$('#sbover').getBoundingClientRect();return [r.left,r.top,r.height,innerHeight]}");print('canvas box',box,px['sc'],px['b'])
    def cell(i):return (box[0]+(i%px['w']+.5)*px['sc'],box[1]+(i//px['w']+.5)*px['sc'])
    pg.keyboard.press('3')
    x,y=cell(px['b']);pg.mouse.move(x,y);pg.mouse.down();pg.mouse.up()
    e=pg.evaluate("()=>({st:sbStatus(SB.list[SB.i]),k:sbMask(SB.list[SB.i])[%d]})"%px['b'])
    ok(e['st']=='edited' and e['k']==3 and pg.evaluate('()=>workDirty()'),'brush on a black pixel makes the frame edited (pixel now glove_R) and unsaved')
    x,y=cell(px['o']);pg.mouse.move(x,y);pg.mouse.down();pg.mouse.up()
    ok(pg.evaluate("()=>sbMask(SB.list[SB.i])[%d]"%px['o'])==0,'brush ignores a non-black pixel')
    ok(pg.evaluate("()=>Array.from(S.frames[%s].px)"%px['f'])==px['before'],'frame pixels unchanged by the brush')
    pg.keyboard.press('Control+z');ok(pg.evaluate("()=>sbStatus(SB.list[SB.i])")==st0 and pg.evaluate("()=>sbMask(SB.list[SB.i])[%d]"%px['b'])!=3,'Ctrl+Z undoes the stroke')
    pg.keyboard.press('Control+y');ok(pg.evaluate("()=>sbStatus(SB.list[SB.i])")=='edited','Ctrl+Y redoes it')
    pg.click('#sbreset');ok(pg.evaluate("()=>sbStatus(SB.list[SB.i])")==st0,'Reset to auto')
    # approve frame
    pg.evaluate("()=>{SB.show='review';$('#sbshow').value='review';SB.i=0;sbSetList()}")
    n0=pg.evaluate("()=>SB.list.length");f1=pg.evaluate("()=>SB.list[0]")
    pg.click('#sbappr');ok(pg.evaluate("()=>sbStatus(%s)"%f1)=='approved' and pg.evaluate("()=>SB.list.length")==n0-1 and pg.evaluate("()=>SB.list[0]")!=f1,'Approve frame marks it approved and moves on')
    # approve all in animation
    pg.evaluate("()=>{SB.show='all';$('#sbshow').value='all';sbSetList()}")
    f2=pg.evaluate("()=>SB.list.find(f=>sbAnimsOf(f).length&&sbStatus(f)==='auto')");pg.evaluate("()=>{SB.i=SB.list.indexOf(%s);sbRedraw()}"%f2)
    an=pg.evaluate("()=>$('#sbanim').value");pg.click('#sbapprall')
    cnt=pg.evaluate("""()=>{const n=$('#sbanim').value,a=S.anims.anims.find(x=>x.name===n),s=new Set();for(const q of Object.values(a.dirs))for(const x of q.f)s.add(String(x));return [...s].filter(x=>SB.auto.frames[x]).map(x=>sbStatus(x))}""")
    ok(len(cnt)>0 and all(c!='auto' for c in cnt),'Approve all in animation %s approves its %d detected frames'%(an,len(cnt)))
    # save
    pg.keyboard.press('Control+s');pg.wait_for_timeout(300)
    names=[n for n,_ in puts]
    ok(names==['subzones_94g.json'],'Save writes only data/subzones_94g.json %s'%names)
    doc=json.loads(puts[-1][1]);ok(doc['format']=='nhl-sprite-subzones' and all(v['status'] in('approved','edited') for v in doc['frames'].values()) and str(f1) in doc['frames'],'saved file: %d frames, status approved or edited'%len(doc['frames']))
    ok(not pg.evaluate('()=>workDirty()'),'saved: nothing unsaved')
    pg.keyboard.press('Escape');ok(pg.evaluate('()=>!SB.open'),'Esc returns to the sheet')
    # screenshot: a low-confidence frame
    pg.goto(U+'?game=95PC');pg.wait_for_selector('.cell',timeout=30000)
    pg.evaluate("()=>{$$('.cls').forEach(c=>c.checked=true);$('#layer').value='class';$('#layer').onchange({target:$('#layer')});$('#palmode').value='pcguide';$('#palmode').onchange()}")
    pg.click('#sbbtn');pg.wait_for_function("()=>SB.open&&SB.list.length>0")
    pg.evaluate("()=>{SB.order='conf';const f=SB.list.find(f=>sbConf(f)>0.3&&sbConf(f)<0.5&&SB.auto.frames[f].dir&&Object.keys(SB.auto.frames[f].px).length>=4);SB.i=Math.max(0,SB.list.indexOf(f));sbRedraw()}")
    pg.keyboard.press('1');pg.wait_for_timeout(200)
    pg.screenshot(path=os.path.join(ROOT,'samples','81_subzones_review.png'))
    ok(not errs,'no page errors %s'%errs)
    b.close()
for p_,h in before.items():ok(sha(p_)==h,'%s unchanged'%p_)
