"""Headless check of the Colour Zones view + sample 23 (samples/23_94g_colour_zones.png, 1000 px wide).
Needs serve.py running on 127.0.0.1:8765 and playwright. Save requests are intercepted, so nothing on disk changes."""
import os,glob,json,hashlib
from playwright.sync_api import sync_playwright
U='http://127.0.0.1:8765/';OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'samples')
def ok(c,msg):
    print(('PASS ' if c else 'FAIL ')+msg)
    if not c:raise SystemExit(1)
PIX="""(f)=>{const fr=S.frames[f];let h=0;for(const v of fr.px)h=(h*31+v)>>>0;return h}"""
# screen position (canvas px) of pixel i in frame f
POS="""([f,i])=>{const k=CZ.kof.get(f);const[sx,sy]=czSpriteXY(k,f);const fr=S.frames[f];const x=i%fr.w,y=(i/fr.w)|0;
  return [CZ.ox+(sx+x+.5)*CZ.z, CZ.oy+(sy+y+.5)*CZ.z]}"""
FIND="""([f,v])=>{const fr=S.frames[f];return fr.px.findIndex(x=>x===v)}"""
with sync_playwright() as p:
    ex=os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    b=p.chromium.launch(executable_path=ex)
    pg=b.new_page(viewport={'width':1000,'height':760});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    puts=[]
    def route(r):
        puts.append((r.request.url.split('/save/data/')[1],r.request.post_data));r.fulfill(status=200,body='{}',content_type='application/json')
    pg.route('**/save/data/**',route)
    pg.goto(U+'?game=95PC');pg.wait_for_selector('.cell',timeout=30000)
    layers=pg.eval_on_selector_all('#layer option','o=>o.map(x=>x.value)')
    ok('shoulder_patch' not in layers and 'gloves' not in layers,'95 PC: region layers hidden from Layer list '+str(layers))
    ok(pg.is_disabled('#czbtn'),'95 PC: Colour Zones button disabled (Genesis only)')
    ok(pg.evaluate("()=>Object.values(S.tags.frames).filter(e=>e.regions).length")==802,'95 PC: saved shoulder-patch region data still in memory (802 frames), untouched')
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    tags0=pg.evaluate("()=>JSON.stringify(S.tags,null,1)+'\\n'===S.savedTags");ok(tags0,'94G: tag text baseline equals loaded file serialisation')
    first=pg.evaluate("()=>S.order.slice(0,12)")
    h0=[pg.evaluate(PIX,f) for f in first]
    # select 12 frames in the sheet, then open Colour Zones on the selection
    pg.evaluate("(fs)=>{S.sel=new Set(fs);paintSel()}",first)
    pg.click('#czbtn');pg.wait_for_selector('#czview:not([hidden])')
    ok(pg.evaluate("()=>CZ.open&&CZ.frames.length")==12,'view opens with the 12 selected frames')
    pg.evaluate("()=>{$('#czcols').value=4;$('#czcols').dispatchEvent(new Event('change'))}");pg.wait_for_timeout(100)
    # zoom: select + buttons; plain wheel pans; pinch / Ctrl+wheel zooms around the cursor
    pg.select_option('#czzsel','48');ok(pg.evaluate('()=>CZ.z')==48,'zoom 48x via the zoom list')
    pg.click('#czzout');ok(pg.evaluate('()=>CZ.z')==40,'zoom - button steps down (40x)')
    z0,ox0,oy0=pg.evaluate('()=>[CZ.z,CZ.ox,CZ.oy]')
    box=pg.query_selector('#czcv').bounding_box()
    pg.mouse.move(box['x']+300,box['y']+200)
    pg.mouse.wheel(40,80);pg.wait_for_timeout(50)
    pan=pg.evaluate('()=>[CZ.z,CZ.ox,CZ.oy]')
    ok(pan[0]==z0 and pan[1]==ox0-40 and pan[2]==oy0-80,'plain wheel / two-finger scroll pans (dx,dy) and does not zoom (z %s ox %s oy %s)'%(pan[0],pan[1]-ox0,pan[2]-oy0))
    pg.mouse.wheel(-25,0);pg.wait_for_timeout(30)
    ok(pg.evaluate('()=>CZ.ox')==ox0-15,'horizontal wheel / trackpad deltaX pans the view')
    # Ctrl+wheel (and trackpad pinch, which browsers send as a ctrlKey wheel): one large notch steps the allowed list
    pg.keyboard.down('Control');pg.mouse.wheel(0,300);pg.keyboard.up('Control');pg.wait_for_timeout(50)
    ok(pg.evaluate('()=>CZ.z')==32,'Ctrl+wheel zooms out around the cursor (32x)')
    # small pinch-like ctrlKey deltas accumulate and pass through integer zoom, not a whole list step
    pg.evaluate("()=>czZoomTo(8,200,200)")
    before=pg.evaluate("()=>{const wx=(200-CZ.ox)/CZ.z,wy=(200-CZ.oy)/CZ.z;return {z:CZ.z,wx,wy,ox:CZ.ox,oy:CZ.oy}}")
    pg.evaluate("""()=>{const cv=$('#czcv'),r=cv.getBoundingClientRect();
      for(let i=0;i<3;i++)cv.dispatchEvent(new WheelEvent('wheel',{deltaY:-15,deltaX:0,deltaMode:0,ctrlKey:true,clientX:r.left+200,clientY:r.top+200,cancelable:true,bubbles:true}))}""")
    mid=pg.evaluate('()=>CZ.z')
    ok(mid in (8,9),'small pinch deltas do not jump a whole zoom-list step from 8x (now %dx)'%mid)
    pg.evaluate("""()=>{const cv=$('#czcv'),r=cv.getBoundingClientRect();
      for(let i=0;i<8;i++)cv.dispatchEvent(new WheelEvent('wheel',{deltaY:-15,deltaX:0,deltaMode:0,ctrlKey:true,clientX:r.left+200,clientY:r.top+200,cancelable:true,bubbles:true}))}""")
    after=pg.evaluate("()=>{const wx=(200-CZ.ox)/CZ.z,wy=(200-CZ.oy)/CZ.z;return {z:CZ.z,wx,wy}}")
    ok(9<=after['z']<=14 and after['z']==int(after['z']),'small pinch deltas zoom smoothly through integer steps (8x -> %dx)'%after['z'])
    ok(abs(after['wx']-before['wx'])<0.6 and abs(after['wy']-before['wy'])<0.6,'pinch / Ctrl+wheel zooms around the cursor (world %s,%s stayed near %s,%s)'%(after['wx'],after['wy'],before['wx'],before['wy']))
    pg.click('#czfit');z=pg.evaluate('()=>CZ.z');ok(1<=z<=48,'Fit sets %dx'%z)
    pg.click('#helpbtn');ht=pg.inner_text('#modalbox').lower();ok('pinch' in ht and ('two-finger' in ht or 'scroll' in ht),'Help describes pinch-to-zoom and scroll / two-finger pan');pg.keyboard.press('Escape')
    sm=pg.evaluate("()=>{const c=$('#czcv').getContext('2d');return c.imageSmoothingEnabled}");ok(sm is False,'nearest-neighbour drawing (imageSmoothingEnabled=false)')
    # pan with Hand tool (Space-drag and middle-drag use the same pan path)
    pg.keyboard.press('h');ox=pg.evaluate('()=>CZ.ox');cv=pg.query_selector('#czcv').bounding_box()
    pg.mouse.move(cv['x']+300,cv['y']+300);pg.mouse.down();pg.mouse.move(cv['x']+260,cv['y']+280,steps=4);pg.mouse.up()
    ok(pg.evaluate('()=>CZ.ox')==ox-40,'Hand tool pans the view')
    pg.click('#czfit')
    # highlight zone 43, then ctrl-click 34 for multi-select
    pg.click('#czzones .czrow[data-i="43"]');ok(pg.evaluate('()=>CZ.hl')==[43],'click highlights zone 43')
    pg.click('#czzones .czrow[data-i="34"]',modifiers=['Control']);ok(pg.evaluate('()=>CZ.hl')==[43,34],'Ctrl+click adds zone 34 (multi-select)')
    pg.click('#czzones .czrow[data-i="43"]',modifiers=['Control']);pg.click('#czzones .czrow[data-i="43"]',modifiers=['Control'])
    f=first[0];i43=pg.evaluate(FIND,[f,43]);i34=pg.evaluate(FIND,[f,34]);i38=pg.evaluate(FIND,[f,38])
    pg.mouse.move(500,4);pg.wait_for_timeout(100)
    def px(i,ff=None):
        x,y=pg.evaluate(POS,[ff or f,i]);return pg.evaluate("([x,y])=>{const c=$('#czcv');const d=c.getContext('2d').getImageData(Math.floor(x*devicePixelRatio),Math.floor(y*devicePixelRatio),1,1).data;return [d[0],d[1],d[2]]}",[x,y]),(x,y)
    c34,_=px(i34);c43,_=px(i43);c38,_=px(i38)
    ok(c34==[255,212,0],'zone 34 pixels drawn yellow (first highlight) %s'%c34)
    ok(c43==[0,229,255],'zone 43 pixels drawn cyan (second highlight) %s'%c43)
    ok(max(c38)<90 and c38[0]==c38[1]==c38[2],'other zones dimmed to dark grey %s'%c38)
    # make zone 43 the active zone, name it and add sub-names
    pg.click('#czzones .czrow[data-i="43"]');ok(pg.evaluate('()=>CZ.act')==43 and pg.evaluate('()=>CZ.hl')==[43],'plain click makes 43 the only highlight + active zone')
    pg.fill('#czzname','jersey medium');pg.press('#czzname','Enter');pg.click('#czinfo')
    for nm in ['helmet','socks','jersey body']:
        pg.fill('#cznewsub',nm);pg.press('#cznewsub','Enter');pg.wait_for_timeout(50)
    zs=pg.evaluate('()=>S.cz.zones[43]');ok(zs['name']=='jersey medium' and [s['name'] for s in zs['subs']]==['helmet','socks','jersey body'],'zone 43 name + 3 sub-names stored '+json.dumps(zs))
    # magic select a zone-43 pixel and apply to "helmet"
    pg.click('#czsubs .czsub[data-key="43/s1"]',position={'x':4,'y':8});ok(pg.evaluate('()=>CZ.sub')=='43/s1','sub-name "helmet" is the current label')
    pg.keyboard.press('w');_,(x,y)=px(i43);pg.mouse.click(cv['x']+x,cv['y']+y)
    n=pg.evaluate('()=>czSelCount()');ok(n>0,'Magic select picks %d connected zone-43 px'%n)
    pg.click('#czapply');lab=pg.evaluate("(f)=>S.cz.labels[f]&&S.cz.labels[f]['43/s1']",f)
    ok(lab and lab['state']=='approved' and sum(r[1] for r in lab['runs'])==n,'Apply labels them "helmet" (approved)')
    # rectangle select across sprites (add with Shift), then subtract with Alt
    pg.keyboard.press('m');pg.click('#czdesel')
    pg.mouse.move(cv['x']+5,cv['y']+5);pg.mouse.down();pg.mouse.move(cv['x']+cv['width']-5,cv['y']+cv['height']*0.45,steps=5);pg.mouse.up()
    nr=pg.evaluate('()=>[czSelCount(),CZ.sel.size,[...CZ.sel.keys()].every(f=>{const m=CZ.sel.get(f),fr=S.frames[f];return m.every((x,i)=>!x||fr.px[i]===43)})]')
    ok(nr[0]>0 and nr[1]>1 and nr[2],'Rectangle selects %d px over %d sprites, only highlighted zone 43'%(nr[0],nr[1]))
    pg.keyboard.down('Alt');pg.mouse.move(cv['x']+5,cv['y']+5);pg.mouse.down();pg.mouse.move(cv['x']+cv['width']/2,cv['y']+cv['height']*0.45,steps=5);pg.mouse.up();pg.keyboard.up('Alt')
    n2=pg.evaluate('()=>czSelCount()');ok(0<n2<nr[0],'Alt+drag subtracts (%d -> %d px)'%(nr[0],n2))
    pg.keyboard.press('+');ok(pg.evaluate('()=>CZ.mode')=='add','key + sets Add mode');pg.click('#czmodes button[data-mode="replace"]')
    # polygon: 3 points then click the first point
    pg.keyboard.press('l');pg.click('#czdesel');cx,cy=cv['x'],cv['y']
    for (a,b2) in [(20,20),(300,30),(160,330)]:pg.mouse.click(cx+a,cy+b2);pg.wait_for_timeout(30)
    pg.mouse.click(cx+21,cy+21);npo=pg.evaluate('()=>[czSelCount(),CZ.poly]')
    ok(npo[0]>0 and npo[1] is None,'Polygon closes on the first point and selects %d px'%npo[0])
    pg.keyboard.press('Escape');ok(pg.evaluate('()=>czSelCount()')==0,'Esc deselects')
    # pencil: zone-43 pixel takes label "socks"; a zone-38 pixel is refused
    pg.click('#czsubs .czsub[data-key="43/s2"]',position={'x':4,'y':8});pg.keyboard.press('b')
    i43b=pg.evaluate("([f,a])=>{const fr=S.frames[f];return fr.px.findIndex((x,i)=>x===43&&i!==a)}",[f,i43])
    _,(x,y)=px(i43b);pg.mouse.click(cx+x,cy+y);ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i43b])=='43/s2','Pencil paints one zone-43 pixel as "socks"')
    _,(x,y)=px(i38);pg.mouse.click(cx+x,cy+y);ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i38]) is None,'Pencil refuses a pixel of another zone (38)')
    # undo / redo
    pg.keyboard.press('Control+z');ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i43b])!='43/s2','Ctrl+Z undoes the pencil pixel')
    pg.keyboard.press('Control+y');ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i43b])=='43/s2','Ctrl+Y redoes it')
    pg.keyboard.press('e');pg.mouse.click(cx+x,cy+y);_,(x,y)=px(i43b);pg.mouse.click(cx+x,cy+y);ok(pg.evaluate("([f,i])=>czGetLab(f,i)",[f,i43b]) is None,'Eraser removes the label')
    # suggested vs approved
    f2=first[1]
    pg.evaluate("(f)=>{const fr=S.frames[f];const a=[];fr.px.forEach((v,i)=>{if(v===43)a.push(i)});czSuggest(f,'43/s3',a);afterEdit();CZ.actF=f;czRefresh()}",f2)
    ok(pg.is_visible('#czside .czappr') and 'suggested' in pg.inner_text('#czside'),'suggested label listed with an Approve button')
    pg.click('#czapprall');ok(pg.evaluate("(f)=>S.cz.labels[f]['43/s3'].state",f2)=='approved','Approve all in sprite marks it approved')
    pg.evaluate("(f)=>{const fr=S.frames[f];czSuggest(f,'43/s1',[fr.px.findIndex(v=>v===43)]);afterEdit();czRefresh()}",first[2])
    pg.click('#cznextsug');ok(pg.evaluate('()=>CZ.actF')==first[2],'Next > jumps to the sprite with suggestions')
    pg.click('#czside .czappr');ok(pg.evaluate("(f)=>S.cz.labels[f]['43/s1'].state",first[2])=='approved','per-label Approve')
    # data integrity
    ok([pg.evaluate(PIX,ff) for ff in first]==h0,'frame pixel data unchanged')
    ok(pg.evaluate("()=>JSON.stringify(S.tags,null,1)+'\\n'===S.savedTags"),'tag data unchanged by Colour Zones edits')
    pg.keyboard.press('Control+s');pg.wait_for_timeout(300)
    names=[n for n,_ in puts];ok(names==['94g.zones.json'],'Save writes only data/94g.zones.json (not the tag file): %s'%names)
    j=json.loads(puts[0][1]);ok(j['format']=='nhl-sprite-colour-zones' and '43' in j['zones'] and str(f) in j['labels'],'saved zones file parses, has zone 43 and labels')
    ok('"runs": [[' in puts[0][1],'runs are written on one line per label')
    # --- sample 23: fresh page, illustrative in-memory labels (never saved) ---
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    pg.evaluate("(fs)=>{S.sel=new Set(fs);paintSel()}",first);pg.click('#czbtn');pg.wait_for_selector('#czview:not([hidden])')
    pg.evaluate("()=>{$('#czcols').value=3;czSetFrames()}")
    pg.click('#czzones .czrow[data-i="43"]');pg.fill('#czzname','jersey medium');pg.press('#czzname','Enter')
    for nm in ['helmet','socks','jersey body']:
        pg.fill('#cznewsub',nm);pg.press('#cznewsub','Enter');pg.wait_for_timeout(30)
    # helmet = top third of the zone-43 pixels, socks = bottom third (suggested on odd sprites), jersey body = the rest
    pg.evaluate("""()=>{for(const [k,f] of CZ.frames.entries()){const fr=S.frames[f];const ys=[];fr.px.forEach((v,i)=>{if(v===43)ys.push((i/fr.w)|0)});if(!ys.length)continue;
        const y0=Math.min(...ys),y1=Math.max(...ys),h=y1-y0+1;const H=[],So=[],J=[];
        fr.px.forEach((v,i)=>{if(v!==43)return;const y=(i/fr.w)|0;if(y<y0+h*0.25)H.push(i);else if(y>y0+h*0.7)So.push(i);else J.push(i)});
        czWrite(f,H,'43/s1');czWrite(f,J,'43/s3');if(k%2)czSuggest(f,So,'43/s2');else czWrite(f,So,'43/s2')}
      // (czSuggest takes key then pixels)
    }""".replace("czSuggest(f,So,'43/s2')","czSuggest(f,'43/s2',So)"))
    pg.evaluate("""()=>{afterEdit();CZ.sub='43/s1';CZ.actF=CZ.frames[1];CZ.tool='magic';czTools();CZ.z=6;CZ.ox=8;CZ.oy=8;czZoomUI();CZ.ver++;czPanel();$('#czside').scrollTop=0;czDraw()}""")
    pg.wait_for_timeout(100)
    f1=pg.evaluate('()=>CZ.frames[2]');i1=pg.evaluate("(f)=>{const fr=S.frames[f];return fr.px.findIndex((v,i)=>v===43&&czGetLab(f,i)==='43/s3')}",f1)
    pg.evaluate("()=>{CZ.hl=[43];CZ.ver++;czPanel();$('#czside').scrollTop=0;czDraw()}");pg.wait_for_timeout(100)
    _,(x,y)=px(i1,f1);pg.mouse.click(cx+x,cy+y);pg.mouse.move(cx+x+1,cy+y)
    pg.evaluate("()=>{$('#czside').scrollTop=0}")
    pg.wait_for_timeout(300);pg.screenshot(path=os.path.join(OUT,'23_94g_colour_zones.png'))
    ok(not errs,'no page errors '+str(errs))
    b.close()
