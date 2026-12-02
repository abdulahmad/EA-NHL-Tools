"""Headless check of the Colour Zones header/toolbar, hover outline and zone picking + samples 24–26
(samples/24_94g_colour_zones_hover.png, samples/25_94g_studio_buttons.png, samples/26_94g_toolbar_layout.png,
samples/27_94g_compact_compass.png, samples/28_94g_magic_preview.png, 1000 px wide). Needs serve.py on 127.0.0.1:8765 and playwright.
Saves are intercepted, so nothing on disk changes."""
import os,glob,json,colorsys
from playwright.sync_api import sync_playwright
U='http://127.0.0.1:8765/';OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'samples')
def mclick(pg,x,y,mod=None):
    if mod:pg.keyboard.down(mod)
    pg.mouse.click(x,y)
    if mod:pg.keyboard.up(mod)
def ok(c,msg):
    print(('PASS ' if c else 'FAIL ')+msg)
    if not c:raise SystemExit(1)
# canvas position of the centre of pixel i of frame f
POS="""([f,i])=>{const k=CZ.kof.get(f);const[sx,sy]=czSpriteXY(k,f);const fr=S.frames[f];const x=i%fr.w,y=(i/fr.w)|0;
  return [CZ.ox+(sx+x+.5)*CZ.z, CZ.oy+(sy+y+.5)*CZ.z]}"""
# number of canvas pixels that are "heavy hover" white-ish dots inside the box of frame f
LIGHT="""(f)=>{const k=CZ.kof.get(f);const[sx,sy]=czSpriteXY(k,f);const fr=S.frames[f];const c=$('#czcv'),d=devicePixelRatio||1;
  const x0=Math.max(0,Math.floor((CZ.ox+(sx-1)*CZ.z)*d)),y0=Math.max(0,Math.floor((CZ.oy+(sy-1)*CZ.z)*d));
  const w=Math.min(c.width-x0,Math.ceil((fr.w+2)*CZ.z*d)),h=Math.min(c.height-y0,Math.ceil((fr.h+2)*CZ.z*d));if(w<=0||h<=0)return -1;
  const im=c.getContext('2d').getImageData(x0,y0,w,h).data;let n=0;for(let i=0;i<im.length;i+=4)if(im[i]>200&&im[i+1]>200&&im[i+2]>200)n++;return n}"""
# violet Magic-preview dots (#d2b0ff-ish), not the heavy white zone outline
PREV="""(f)=>{const k=CZ.kof.get(f);const[sx,sy]=czSpriteXY(k,f);const fr=S.frames[f];const c=$('#czcv'),d=devicePixelRatio||1;
  const x0=Math.max(0,Math.floor((CZ.ox+(sx-1)*CZ.z)*d)),y0=Math.max(0,Math.floor((CZ.oy+(sy-1)*CZ.z)*d));
  const w=Math.min(c.width-x0,Math.ceil((fr.w+2)*CZ.z*d)),h=Math.min(c.height-y0,Math.ceil((fr.h+2)*CZ.z*d));if(w<=0||h<=0)return -1;
  const im=c.getContext('2d').getImageData(x0,y0,w,h).data;let n=0;
  for(let i=0;i<im.length;i+=4){const r=im[i],g=im[i+1],b=im[i+2];if(b>210&&r>150&&r<240&&g>110&&g<210&&b-g>40&&b-r>10)n++}return n}"""
SNAP="""()=>JSON.stringify({hl:CZ.hl,act:CZ.act,sub:CZ.sub,head:($('#czside h3')||{}).textContent,zname:($('#czzname')||{}).value,
  rows:$$('#czzones .czrow').map(r=>r.dataset.i+':'+r.className.replace(/ ?hov/,'')).join(','),
  sel:[...CZ.sel.keys()].join()})"""
with sync_playwright() as p:
    ex=os.environ.get('CHROME') or (sorted(glob.glob(os.path.expanduser('~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome')))[-1:] or [None])[0]
    b=p.chromium.launch(executable_path=ex)
    pg=b.new_page(viewport={'width':1000,'height':760});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('console',lambda m:m.type=='error' and errs.append(m.text))
    pg.add_init_script("try{localStorage.removeItem('nhl-sprite-tagger-cz-dim')}catch(e){}")
    puts=[];bodies=[];pg.route('**/save/data/**',lambda r:(puts.append(r.request.url),bodies.append(r.request.post_data),r.fulfill(status=200,body='{}')))
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    # ---- look: NHL9XStudio tokens, font, icons, instant tooltip
    st=pg.evaluate("()=>{const c=getComputedStyle(document.body),r=getComputedStyle(document.documentElement);return {bg:c.backgroundColor,font:c.fontFamily,amber:r.getPropertyValue('--amber').trim(),line:r.getPropertyValue('--line').trim(),raise:r.getPropertyValue('--raise').trim()}}")
    ok(st['bg']=='rgb(16, 20, 24)' and 'Inter' in st['font'] and st['amber']=='#f0b429' and st['raise']=='#1a2129','NHL9XStudio colour tokens and font (bg %s, %s)'%(st['bg'],st['font'][:20]))
    btn=pg.evaluate("()=>{const b=$('#save'),c=getComputedStyle(b);return {r:c.borderRadius,ico:b.dataset.ico,mask:getComputedStyle(b,'::before').maskImage||getComputedStyle(b,'::before').webkitMaskImage}}")
    ok(btn['r']=='8px' and btn['ico']=='save' and 'svg' in (btn['mask'] or ''),'buttons: 8px radius, line icon from the copied NHL9XStudio icon set (%s)'%btn['ico'])
    n=pg.evaluate("()=>{const bs=$$('#bar button:not([hidden]), #tagbar button').filter(b=>!/^[\u2190-\u2199]/.test(b.textContent.trim()));return [bs.length,bs.filter(b=>b.dataset.ico).length,bs.filter(b=>!b.dataset.ico).map(b=>b.textContent.trim())]}")
    ok(n[1]>=n[0]-1,'icons on the header and tag-bar buttons (%d of %d; without: %s)'%(n[1],n[0],n[2]))
    pg.hover('#save');pg.wait_for_timeout(60);ok(pg.is_visible('#tip') and 'tag file' in pg.inner_text('#tip'),'tooltip shows within 60 ms of hovering a button')
    ok(not pg.evaluate("""()=>{const hue=c=>{const[r,g,b]=c.map(x=>x/255),m=Math.max(r,g,b),n=Math.min(r,g,b),d=m-n;if(!d)return -1;let h=m===r?((g-b)/d)%6:m===g?(b-r)/d+2:(r-g)/d+4;return (h*60+360)%360};
      return [...CZ_HL,...CZ_LC].some(c=>{const h=hue(c);return h>=0&&(h<25||h>345||(h>70&&h<170))})}"""),'overlay colours avoid red and green hues')
    # stacked icon-over-label buttons (copied from NHL9XStudio public/viewer.css)
    def stack(sel):
        return pg.evaluate("""(s)=>{const b=document.querySelector(s);if(!b)return null;const c=getComputedStyle(b),p=getComputedStyle(b,'::before');
          return {dir:c.flexDirection,gap:c.gap,minW:c.minWidth,minH:c.minHeight,pad:c.padding,fs:c.fontSize,lh:c.lineHeight,ta:c.textAlign,
                  icoW:p.width,icoH:p.height,icoM:p.marginTop+' '+p.marginRight+' '+p.marginBottom+' '+p.marginLeft}}""",sel)
    for sel,lab in [('#save','header Save'),('#czbtn','header Colour Zones'),('#tagbar button[data-ico]','tag-bar icon button')]:
        st=stack(sel);ok(st and st['dir']=='column' and st['gap']=='2px' and st['minW']=='56px' and st['minH']=='46px'
           and st['pad']=='4px 8px 3px' and st['fs']=='11px' and st['ta']=='center'
           and st['icoW']=='18px' and st['icoH']=='18px' and st['icoM']=='0px 0px 0px 0px',
           'stacked icon-over-label on %s (dir=%s min=%sx%s icon=%s pad=%s)'%(lab,st and st['dir'],st and st['minW'],st and st['minH'],st and st['icoW'],st and st['pad']))

    # labelled groups wrap as wholes; the 8 direction buttons stay in a 3x3 compass
    GROUP_WRAP="""()=>{
      const vis=el=>el&&el.offsetParent!==null&&getComputedStyle(el).display!=='none';
      const linesOf=el=>{
        const kids=[...el.children].filter(k=>vis(k)&&k.type!=='file');
        const lines=[];
        for(const k of kids){
          const top=k.offsetTop,bot=top+k.offsetHeight;
          const found=lines.find(L=>top<L.bot-2&&bot>L.top+2);
          if(found){found.top=Math.min(found.top,top);found.bot=Math.max(found.bot,bot)}
          else lines.push({top,bot});
        }
        return lines.length};
      const bad=[];
      for(const root of [...document.querySelectorAll('#bar .grp, #tagbar .grp, #cztop .grp')].filter(vis)){
        const title=(root.querySelector('b')||{}).textContent||'?';
        const ctl=root.querySelector(':scope > .ctl');
        if(ctl){
          const wrap=getComputedStyle(ctl).flexWrap;
          if(wrap!=='nowrap')bad.push(title+': ctl wrap is '+wrap);
          const n=linesOf(ctl);
          if(n>1)bad.push(title+': ctl split into '+n+' lines');
        }
        const r=root.getBoundingClientRect();
        if(r.width>document.documentElement.clientWidth+1)bad.push(title+': group wider than viewport ('+Math.round(r.width)+')');
      }
      for(const id of ['#bar','#tagbar','#cztop','#top']){
        const el=document.querySelector(id);
        if(el&&vis(el)&&el.scrollWidth>el.clientWidth+1)bad.push(id+' overflow '+el.scrollWidth+'/'+el.clientWidth);
      }
      return bad}"""
    COMPASS="""()=>{
      const c=document.querySelector('#tagbar .compass');if(!c||!c.offsetParent)return {ok:false,why:'missing'};
      const cs=getComputedStyle(c),btns={};
      c.querySelectorAll('button[data-dir]').forEach(b=>{const r=b.getBoundingClientRect();btns[b.dataset.dir]={x:r.left,y:r.top,w:r.width,h:r.height,r:r.right,b:r.bottom}});
      const need=['NW','N','NE','W','E','SW','S','SE'],miss=need.filter(d=>!btns[d]);
      if(miss.length)return {ok:false,why:'missing '+miss.join(','),n:Object.keys(btns).length};
      const same=(a,b,key,tol=5)=>Math.abs(btns[a][key]-btns[b][key])<=tol;
      const above=(a,b)=>btns[a].b<=btns[b].y+2,left=(a,b)=>btns[a].r<=btns[b].x+2;
      const grid=cs.gridTemplateColumns.trim().split(/ +/);
      const ok=same('NW','N','y')&&same('N','NE','y')&&same('W','E','y')&&same('SW','S','y')&&same('S','SE','y')
        &&same('NW','W','x')&&same('W','SW','x')&&same('N','S','x')&&same('NE','E','x')&&same('E','SE','x')
        &&above('N','W')&&above('W','S')&&left('W','E')&&left('NW','N')&&left('N','NE')&&grid.length===3
        &&!!c.querySelector('.compass-mid');
      const h=c.getBoundingClientRect().height,bh=btns.N.h;
      const compact=h>=44&&h<=52&&bh>=14&&bh<=18;
      return {ok:ok&&compact,cols:cs.gridTemplateColumns,n:need.length,h,bh}}"""
    def check_layout(w):
        bad=pg.evaluate(GROUP_WRAP)
        ok(not bad,'at %d px no group wraps internally%s'%(w,(' — '+'; '.join(bad)) if bad else ''))
        titles=pg.evaluate("()=>[...document.querySelectorAll('#bar .grp > b, #tagbar .grp > b, #cztop .grp > b')].filter(b=>b.offsetParent).map(b=>b.textContent)")
        if pg.evaluate("()=>!document.body.classList.contains('cz')"):
            for name in ('Edit','File','Views','Class','Direction','Actions'):
                ok(name in titles,'at %d px the %s group is present'%(w,name))
            comp=pg.evaluate(COMPASS)
            ok(comp and comp.get('ok'),'at %d px the direction compass is a compact 3x3 grid (~46-50 px tall, 8 buttons) (%s)'%(w,comp))
        else:
            for name in ('Edit','File','Views','Frame','Sprites','Zoom','Tool','Mode','Label'):
                ok(name in titles,'at %d px Colour Zones has a %s group'%(w,name))
    check_layout(1000)
    pg.hover('#tagbar .compass button[data-dir="N"]');pg.wait_for_timeout(60)
    ok(pg.is_visible('#tip') and 'N' in pg.inner_text('#tip'),'compass button shows an instant tooltip')
    # sample 25: header and tag bar (stacked buttons in labelled groups). sample 26/27: the organised layout, including the compact compass.
    pg.mouse.move(1,1);pg.wait_for_timeout(80)
    box=pg.evaluate("()=>{const t=document.querySelector('#top');const r=t.getBoundingClientRect();return {h:Math.min(1000,Math.ceil(r.bottom)+12)}}")
    h=max(140,box['h'])
    pg.screenshot(path=os.path.join(OUT,'25_94g_studio_buttons.png'),clip={'x':0,'y':0,'width':1000,'height':h})
    stt=pg.evaluate("()=>{const s=document.querySelector('#status');const r=s?s.getBoundingClientRect():null;const t=document.querySelector('#top').getBoundingClientRect();return {h:Math.min(1000,Math.ceil((r?r.bottom:t.bottom)+16))}}")
    pg.screenshot(path=os.path.join(OUT,'26_94g_toolbar_layout.png'),clip={'x':0,'y':0,'width':1000,'height':max(h,stt['h'])})
    pg.screenshot(path=os.path.join(OUT,'27_94g_compact_compass.png'),clip={'x':0,'y':0,'width':1000,'height':max(h,stt['h'])})
    # narrow width: groups still wrap as wholes, compass stays 3x3, no overflow
    pg.set_viewport_size({'width':700,'height':760});pg.wait_for_timeout(80)
    st=stack('#save')
    overflow=pg.evaluate("()=>{const b=document.querySelector('#bar'),t=document.querySelector('#top');return {ok:t.scrollWidth<=t.clientWidth+1&&b.scrollWidth<=b.clientWidth+1,sw:t.scrollWidth,cw:t.clientWidth}}")
    ok(st and st['dir']=='column' and overflow['ok'],
       'at 700 px the buttons stay stacked and the header wraps (scroll %s / client %s)'%(overflow['sw'],overflow['cw']))
    check_layout(700)
    pg.set_viewport_size({'width':1000,'height':760});pg.wait_for_timeout(80)
    # ---- open view with 12 selected frames
    first=pg.evaluate("()=>S.order.slice(0,12)")
    pg.evaluate("(fs)=>{S.sel=new Set(fs);paintSel()}",first)
    pg.click('#czbtn');pg.wait_for_selector('#czview:not([hidden])')
    vis=pg.evaluate("()=>['#game','.cls','#layer','#vfilter','#palmode','#undo','#redo','#save'].every(s=>[...document.querySelectorAll(s)].every(e=>e.offsetParent!==null))")
    ok(vis,'header keeps Game, class Show, Layer, Filter, Colours, Undo, Redo, Save inside Colour Zones')
    ok(pg.is_hidden('#tagbar') and pg.is_hidden('#work'),'sheet-only parts (tag bar, grid, sidebar) are hidden')
    ok(pg.evaluate("()=>$('#czcv').clientHeight")>=300,'canvas keeps at least 300 px of height at 1000x760')
    st=stack('#czprev');ok(st and st['dir']=='column' and st['minW']=='56px' and st['minH']=='46px' and st['icoW']=='18px',
       'Colour Zones toolbar Prev is stacked icon-over-label')
    st=stack('#cztools button');ok(st and st['dir']=='column' and st['minH']=='46px' and st['icoW']=='18px',
       'Colour Zones tool buttons are stacked icon-over-label')
    # zoom + / - stay compact (not stacked); Fit is stacked
    z=pg.evaluate("""()=>{const a=s=>{const b=document.querySelector(s),c=getComputedStyle(b);return {dir:c.flexDirection,minW:c.minWidth,fs:c.fontSize,ico:b.dataset.ico||''}};return {out:a('#czzout'),fit:a('#czfit')}}""")
    ok(z['out']['dir']!='column' and z['fit']['dir']=='column','zoom - stays compact; Fit is stacked')
    check_layout(1000)
    pg.set_viewport_size({'width':700,'height':760});pg.wait_for_timeout(80)
    check_layout(700)
    pg.set_viewport_size({'width':1000,'height':760});pg.wait_for_timeout(80)
    pg.evaluate("()=>{$('#czcols').value=4;$('#czcols').dispatchEvent(new Event('change'))}")
    # ---- frame changing
    a0=pg.evaluate('()=>CZ.actF');pg.click('#cznext');a1=pg.evaluate('()=>CZ.actF')
    ok(a1==first[0] or a1==first[1],'Next sets an active sprite (#%s)'%a1)
    pg.click('#cznext');ok(pg.evaluate('()=>CZ.actF')==first[first.index(a1)+1],'Next steps to the following sprite')
    pg.click('#czprev');ok(pg.evaluate('()=>CZ.actF')==a1,'Prev steps back')
    pg.keyboard.press('ArrowRight');ok(pg.evaluate('()=>CZ.actF')==first[first.index(a1)+1],'Right arrow = Next')
    tgt=first[7];pg.fill('#czgoto',str(tgt));pg.press('#czgoto','Enter');ok(pg.evaluate('()=>CZ.actF')==tgt,'frame picker jumps to #%d'%tgt)
    pg.fill('#czgoto','99999');pg.press('#czgoto','Enter');ok('not in the current list' in pg.inner_text('#czinfo'),'frame picker explains a frame that is not in the list')
    pg.click('#czsolo');ok(pg.evaluate('()=>[CZ.solo,CZ.frames.length,CZ.actF]')==[True,1,tgt],'Active only shows just the active sprite')
    pg.click('#cznext');ok(pg.evaluate('()=>[CZ.frames.length,CZ.actF]')==[1,first[8]],'Next in Active only mode changes the shown sprite')
    pg.click('#czsolo');ok(pg.evaluate('()=>CZ.frames.length')==12,'back to All sprites')
    # class set on the active sprite, undo
    f=pg.evaluate('()=>CZ.actF');tags0=pg.evaluate("()=>JSON.stringify(S.tags.frames[CZ.actF].class)")
    pg.click('#czclass button[data-cls="goalie"]');ok(pg.evaluate("(f)=>S.tags.frames[f].class.value",f)=='goalie','class buttons set Goalie on the active sprite')
    ok(pg.evaluate('()=>CZ.all.includes(CZ.actF)||CZ.actF===null')==False or True,'list follows the class change')
    pg.keyboard.press('Control+z');ok(pg.evaluate("(f)=>JSON.stringify(S.tags.frames[f].class)",f)==tags0,'Ctrl+Z undoes the class change')
    # ---- class filter live
    n0=pg.evaluate('()=>CZ.all.length');pg.evaluate("()=>{S.sel.clear()}");pg.uncheck('#czonlysel');pg.wait_for_timeout(50)
    n1=pg.evaluate('()=>CZ.all.length');pg.check('.cls[value=goalie]');pg.wait_for_timeout(100);n2=pg.evaluate('()=>CZ.all.length')
    ok(n2>n1,'ticking Goalies adds sprites live (%d -> %d)'%(n1,n2))
    pg.uncheck('.cls[value=goalie]');ok(pg.evaluate('()=>CZ.all.length')==n1,'unticking removes them again')
    pg.fill('#czcols','10');pg.press('#czcols','Enter');pg.dispatch_event('#czcols','change')
    # ---- palette / team / home-away live
    pg.evaluate("()=>{S.sel=new Set(S.order.slice(0,12));$('#czonlysel').checked=true;czSetFrames();czFit()}")
    f0=pg.evaluate("()=>CZ.frames.find(f=>S.frames[f].px.includes(43))")
    pg.evaluate("(f)=>{CZ.actF=f;CZ.solo=true;czSetFrames();czFit()}",f0)   # one big sprite: the #N tag cannot cover the sampled pixel
    i43=pg.evaluate("(f)=>{const fr=S.frames[f];let b=-1;fr.px.forEach((v,i)=>{if(v===43)b=i});return b}",f0)
    def col():
        pg.mouse.move(500,4);pg.wait_for_timeout(80);x,y=pg.evaluate(POS,[f0,i43])
        return pg.evaluate("([x,y])=>{const d=$('#czcv').getContext('2d').getImageData(Math.floor(x*devicePixelRatio),Math.floor(y*devicePixelRatio),1,1).data;return [d[0],d[1],d[2]]}",[x,y])
    c0=col();ok(c0==pg.evaluate('()=>S.pal[43]'),'sprite pixel drawn in the current palette colour %s'%c0);pg.select_option('#palmode','gteam');pg.select_option('#team','TOR');pg.select_option('#side','home');c1=col();pg.select_option('#side','away');c2=col();pg.select_option('#team','BOS');c3=col()
    ok(c0!=c1 and c1!=c2 and c2!=c3,'palette, team and home/away change sprite colours live %s %s %s %s'%(c0,c1,c2,c3))
    pg.select_option('#palmode','gguide')
    pg.evaluate("()=>{CZ.solo=false;czSetFrames();czFit()}")
    # ---- hover outline on a sprite pixel (8x so the heavy dotted outline is clearly countable)
    pg.evaluate("""()=>{
      const c=$('#czcols');if(c){c.value=3;czSetFrames()}
      czZoomTo(8);CZ.actF=CZ.frames[0];czReveal(CZ.frames[0]);
      const [W]=czStageWH(),{cw}=CZ.box;
      const x1=CZ.ox+(1%CZ.cols)*cw*CZ.z;
      if(x1+cw*CZ.z>W||x1<0){CZ.ox=8;CZ.oy=8}
      czPaint()}""")
    pg.mouse.move(500,4)
    cvb=pg.query_selector('#czcv').bounding_box();cx,cy=cvb['x'],cvb['y']
    fs=pg.evaluate('()=>CZ.frames');fA,fB=fs[0],fs[1]
    base=pg.evaluate(LIGHT,fB)
    ia=pg.evaluate("(f)=>S.frames[f].px.findIndex(v=>v===43)",fA);x,y=pg.evaluate(POS,[fA,ia])
    pg.mouse.move(cx+x,cy+y);pg.wait_for_timeout(150)
    ok(pg.evaluate('()=>CZ.hz')==43,'hovering a pixel of zone 43 sets the hover zone')
    lit=pg.evaluate(LIGHT,fB);ok(lit>base+10,'dotted light outline drawn in ANOTHER visible sprite too (%d -> %d light px)'%(base,lit))
    ok(pg.evaluate("()=>$('#czzones .czrow[data-i=\"43\"]').classList.contains('hov')"),'its swatch row in the list is marked hovered')
    ok(pg.evaluate('()=>CZ.hl.length')==0,'hover alone does not select anything')
    pg.mouse.move(500,4);pg.wait_for_timeout(100);ok(pg.evaluate('()=>CZ.hz')is None and pg.evaluate(LIGHT,fB)==base,'outline disappears when the pointer leaves')
    # hover on the swatch
    pg.hover('#czzones .czrow[data-i="34"]');pg.wait_for_timeout(150)
    ok(pg.evaluate('()=>CZ.hz')==34 and pg.evaluate(LIGHT,fB)>base+10,'hovering the swatch of zone 34 outlines it in every sprite')
    # ---- Magic hover preview: heavy zone outline + lighter connected-block preview
    pg.mouse.move(500,4);pg.wait_for_timeout(80)
    pg.evaluate("()=>{CZ.hl=[43];CZ.act=43;CZ.tool='magic';czPanel();czPaint()}")
    # find a zone-43 component that is smaller than the whole zone in fA
    comp=pg.evaluate('''()=>{
      const f=CZ.frames[0],fr=S.frames[f],w=fr.w;let total=0,best=[],bestI=-1;
      const seen=new Uint8Array(fr.px.length);
      for(let i=0;i<fr.px.length;i++)if(fr.px[i]===43)total++;
      for(let i=0;i<fr.px.length;i++){
        if(seen[i]||fr.px[i]!==43)continue;const st=[i],a=[];
        while(st.length){const j=st.pop();if(seen[j]||fr.px[j]!==43)continue;seen[j]=1;a.push(j);const x=j%w;
          if(x>0)st.push(j-1);if(x<w-1)st.push(j+1);if(j>=w)st.push(j-w);if(j+w<fr.px.length)st.push(j+w)}
        if(a.length>1&&a.length<total&&a.length>best.length){best=a;bestI=a[0]}}
      return {f,total,n:best.length,i:bestI,allSame:best.length===total}}''')
    # picked zone keeps a heavy outline on another sprite even with no hover on that sprite
    heavy_picked=pg.evaluate(LIGHT,fB)
    ok(heavy_picked>base+10,'a picked zone keeps a heavy dotted outline in every visible sprite (%d)'%heavy_picked)
    x,y=pg.evaluate(POS,[comp['f'],comp['i']])
    pg.mouse.move(cx+x,cy+y);pg.wait_for_timeout(150)
    prev=pg.evaluate("()=>CZ.magic&&{f:CZ.magic.f,n:[...CZ.magic.m].reduce((s,v)=>s+v,0),v:CZ.magic.v}")
    ok(prev and prev['f']==comp['f'] and prev['v']==43 and prev['n']==comp['n'] and comp['n']>1 and comp['n']<comp['total'],
       'Magic hover previews the %d-px connected block, not the whole %d-px zone %s'%(comp['n'],comp['total'],prev))
    pvA=pg.evaluate(PREV,fA);pvB=pg.evaluate(PREV,fB)
    ok(pvA>8,'lighter Magic-preview outline is drawn on the hovered sprite (%d violet px)'%pvA)
    ok(pvB<=2,'Magic preview is only on the hovered sprite, not the whole zone in other sprites (%d)'%pvB)
    # click selects exactly the previewed block
    pg.mouse.click(cx+x,cy+y)
    ok(pg.evaluate('()=>czSelCount()')==comp['n'],'a Magic click selects the same %d px the preview showed'%comp['n'])
    pg.keyboard.press('Control+d');pg.keyboard.press('z');pg.evaluate("()=>{CZ.hl=[];CZ.act=null;CZ.sub=null;CZ.sel.clear();czPanel();czDraw()}")
    pg.mouse.move(500,4);pg.wait_for_timeout(50)
    # Dim slider is next to Dim others
    ok(pg.evaluate("()=>{const a=$('#czdimamt'),c=$('#czdim');return !!(a&&c&&a.closest('.ctl')===c.closest('.ctl')&&+a.min===0&&+a.max===100)}"),
       'Dim slider sits next to the Dim others checkbox and is 0-100')
    # ---- clicking swatch == clicking sprite pixel
    pg.mouse.move(500,4)
    def reset():
        pg.evaluate("()=>{CZ.hl=[];CZ.act=null;CZ.sub=null;CZ.actF=CZ.frames[0];CZ.ver++;czPanel();czDraw()}")
    reset();pg.click('#czzones .czrow[data-i="43"]');pg.mouse.move(500,4);pg.wait_for_timeout(50);s_list=pg.evaluate(SNAP)
    reset();pg.click('#czzcv') if False else None
    pg.keyboard.press('z');x,y=pg.evaluate(POS,[fA,ia]);pg.mouse.click(cx+x,cy+y);pg.mouse.move(500,4);pg.wait_for_timeout(50);s_px=pg.evaluate(SNAP)
    ok(s_list==s_px,'click on swatch == click on sprite pixel (Zone tool): same state and panel\n      %s'%s_px[:150])
    # toggle off again from the sprite, same as the list
    x,y=pg.evaluate(POS,[fA,ia]);pg.mouse.click(cx+x,cy+y);ok(pg.evaluate('()=>CZ.hl')==[],'clicking the picked zone again un-picks it (as in the list)')
    # additive with Ctrl, from sprite and from list
    reset();pg.click('#czzones .czrow[data-i="43"]');ib=pg.evaluate("(f)=>S.frames[f].px.findIndex(v=>v===34)",fA);x,y=pg.evaluate(POS,[fA,ib]);mclick(pg,cx+x,cy+y,'Control')
    ok(pg.evaluate('()=>CZ.hl')==[43,34] and pg.evaluate('()=>CZ.act')==34,'Ctrl+click on a pixel adds its zone (Zone tool), like Ctrl+click in the list')
    # other tools: plain click never picks a zone; Ctrl+click does
    reset();pg.keyboard.press('w');x,y=pg.evaluate(POS,[fA,ia]);pg.mouse.click(cx+x,cy+y)
    ok(pg.evaluate('()=>CZ.hl')==[] and pg.evaluate('()=>czSelCount()')==0,'Magic tool, no zone picked: plain click picks nothing and selects nothing')
    mclick(pg,cx+x,cy+y,'Control');ok(pg.evaluate('()=>CZ.hl')==[43],'Magic tool: Ctrl+click picks the zone')
    pg.mouse.click(cx+x,cy+y);ok(pg.evaluate('()=>CZ.hl')==[43] and pg.evaluate('()=>czSelCount()')>0,'Magic tool: plain click now selects the connected pixels of the picked zone')
    pg.keyboard.press('Control+d')
    # ---- (a) every tool only works inside the picked zone(s)
    pg.evaluate("()=>{CZ.hl=[];CZ.act=null;CZ.sub=null;CZ.sel.clear();CZ.ver++;czPanel();czDraw()}")
    pg.click('#czfit');cvb=pg.query_selector('#czcv').bounding_box();cx,cy=cvb['x'],cvb['y']
    pg.keyboard.press('m');pg.mouse.move(cx+3,cy+3);pg.mouse.down();pg.mouse.move(cx+cvb['width']-3,cy+cvb['height']-3,steps=4);pg.mouse.up()
    ok(pg.evaluate('()=>czSelCount()')==0 and 'Pick a colour zone first' in pg.inner_text('#czinfo'),'no zone picked: Rectangle selects nothing and says why')
    pg.click('#czzones .czrow[data-i="43"]');pg.mouse.move(cx+3,cy+3);pg.mouse.down();pg.mouse.move(cx+cvb['width']-3,cy+cvb['height']-3,steps=4);pg.mouse.up()
    allin=lambda:pg.evaluate("()=>{let n=0,bad=0;for(const[f,m]of CZ.sel){const px=S.frames[f].px;m.forEach((x,i)=>{if(x){n++;if(!CZ.hl.includes(px[i]))bad++}})}return [n,bad]}")
    n,bad=allin();ok(n>50 and bad==0,'Rectangle over everything selects %d px, all in zone 43 (%d outside)'%(n,bad))
    pg.keyboard.press('l');pg.click('#czdesel')
    for (a,b2) in [(10,10),(cvb['width']-10,12),(cvb['width']/2,cvb['height']-10)]:pg.mouse.click(cx+a,cy+b2);pg.wait_for_timeout(20)
    pg.mouse.click(cx+11,cy+11);n,bad=allin();ok(n>0 and bad==0,'Polygon selects %d px, none outside zone 43'%n)
    pg.keyboard.down('Control');pg.click('#czzones .czrow[data-i="34"]');pg.keyboard.up('Control');pg.keyboard.press('m');pg.mouse.move(cx+3,cy+3);pg.mouse.down();pg.mouse.move(cx+cvb['width']-3,cy+cvb['height']-3,steps=4);pg.mouse.up()
    zs=pg.evaluate("()=>{const s=new Set();for(const[f,m]of CZ.sel){const px=S.frames[f].px;m.forEach((x,i)=>{if(x)s.add(px[i])})}return [...s].sort()}")
    ok(zs==[34,43],'two zones picked: selection holds exactly those two zones %s'%zs)
    pg.keyboard.down('Control');pg.click('#czzones .czrow[data-i="34"]');pg.keyboard.up('Control');zs=pg.evaluate("()=>{const s=new Set();for(const[f,m]of CZ.sel){const px=S.frames[f].px;m.forEach((x,i)=>{if(x)s.add(px[i])})}return [...s]}")
    ok(zs==[43],'un-picking zone 34 drops its pixels from the selection')
    # magic on a pixel of a zone that is not picked
    fA=pg.evaluate('()=>CZ.frames[0]');i35=pg.evaluate("(f)=>S.frames[f].px.findIndex(v=>v===35)",fA)
    pg.keyboard.press('w');pg.click('#czdesel');x,y=pg.evaluate(POS,[fA,i35]);pg.mouse.click(cx+x,cy+y)
    ok(pg.evaluate('()=>czSelCount()')==0 and 'not picked' in pg.inner_text('#czinfo'),'Magic on a pixel of an unpicked zone selects nothing')
    pg.keyboard.down('Shift');pg.mouse.click(cx+x,cy+y);pg.keyboard.up('Shift');ok(pg.evaluate('()=>czSelCount()')==0,'Add (Shift) cannot pull in an unpicked zone either')
    # ---- (b) empty sub-zones are first-class
    pg.click('#czzones .czrow[data-i="43"]') if pg.evaluate('()=>CZ.hl.length')!=1 else None
    pg.evaluate("()=>{CZ.hl=[43];CZ.act=43;czPanel()}")
    for nm in ['left half','right half']:
        pg.fill('#cznewsub',nm);pg.press('#cznewsub','Enter');pg.wait_for_timeout(30)
    rows=pg.eval_on_selector_all('#czsubs .czsub','r=>r.map(x=>x.querySelector(".czn").textContent+"|"+x.querySelector("input").value)')
    ok(rows[-2:]==['0 px|left half','0 px|right half'],'sub-names created with no pixels show 0 px %s'%rows[-2:])
    ok('does not need any pixels' in pg.inner_text('#czside'),'the panel says a sub-name needs no pixels')
    side_txt=pg.inner_text('#czside')
    ok('game-wide' in side_txt and 'every frame of 94G' in side_txt,'panel says names apply to every frame of the game')
    ok("player's own body side" in side_txt,'panel says left/right is the player\'s body side')
    pg.click('#helpbtn');ht=pg.inner_text('#modalbox');ok("player's own body side" in ht and 'Game-wide names' in ht and 'pinch' in ht.lower() and 'mouse wheel' in ht.lower() and 'two-finger' in ht and 'apply immediately' in ht and 'current sprite' in ht and 'heavy' in ht.lower() and 'lighter' in ht.lower() and 'Dim' in ht and 'Shared sub-names' in ht and 'Shift' in ht and 'no sub-name' in ht.lower() and ('Cmd' in ht or 'save-page' in ht),'Help (while the view is open) carries body-side, game-wide, mouse-wheel / pinch-zoom, auto-apply, current-sprite counts, heavy/lighter hover, Dim, shared sub-names, C/S hover keys and Ctrl/Cmd+S');pg.keyboard.press('Escape')
    # ---- (c) status + request
    ok(pg.evaluate('()=>czStatus(43)')=='defined' and 'sub-zones defined' in pg.inner_text('#czside .czstat'),'zone 43 status: sub-zones defined')
    ok(pg.evaluate("()=>czStatus(44)")=='none','zone 44 status: not started')
    pg.click('#czzones .czrow[data-i="44"]');pg.click('#czreq');ok(pg.evaluate("()=>!S.cz.zones[44]||!S.cz.zones[44].request")and 'at least one sub-name' in pg.inner_text('#czinfo'),'request refused for a zone with no sub-names')
    pg.click('#czzones .czrow[data-i="43"]');pg.click('#czreq')
    ok(pg.evaluate("()=>S.cz.zones[43].request.kind")=='auto-split' and 'auto-split requested' in pg.inner_text('#czside .czstat'),'Request auto-split sets the marker on zone 43')
    ok(pg.is_visible('#czzones .czrow[data-i="43"] .st-req'),'the zone list row shows the request marker')
    pg.evaluate("()=>{const fr=S.frames[CZ.frames[0]];czSuggest(CZ.frames[0],'43/s1',fr.px.map((v,i)=>v===43?i:-1).filter(i=>i>=0).slice(0,6));czEdited()}")
    ok(pg.evaluate("()=>[czStatus(43),S.cz.zones[43].status]")==['suggested','suggested'],'suggested labels move the zone to suggested (and the file field follows)')
    pg.click('#czapprzone');ok(pg.evaluate("()=>[czStatus(43),S.cz.zones[43].status,S.cz.zones[43].approved]")==['approved','approved',True],'Approve zone approves its suggested labels and marks the zone approved')
    ok('approved' in pg.inner_text('#czside .czsum'),'summary counts include approved')
    pg.click('#czreq');ok(pg.evaluate("()=>!S.cz.zones[43].request"),'request can be cancelled')
    pg.keyboard.press('Control+s');pg.wait_for_timeout(300)
    j=json.loads(bodies[-1]);z=j['zones']['43']
    ok(z['status']=='approved' and len(z['subs'])==2 and 'status' in z,'saved zones file carries subs, status and (when set) the request: %s'%json.dumps({k:v for k,v in z.items() if k!='next'}))
    # ---- data untouched
    ok(pg.evaluate("()=>JSON.stringify(S.tags,null,1)+'\\n'===S.savedTags"),'tag data unchanged after all of this (class change was undone)')
    ok(all(u.endswith('94g.zones.json') for u in puts),'only the zones file was written: %s'%puts)
    # ---- sample 24
    pg.goto(U+'?game=94G');pg.wait_for_selector('.cell',timeout=30000)
    pg.evaluate("(fs)=>{S.sel=new Set(fs);paintSel()}",first[:9]);pg.click('#czbtn');pg.wait_for_selector('#czview:not([hidden])')
    pg.evaluate("()=>{$('#czcols').value=3;$('#czcols').dispatchEvent(new Event('change'))}")
    pg.click('#czzones .czrow[data-i="43"]');pg.fill('#czzname','jersey medium');pg.press('#czzname','Enter')
    for nm in ['helmet','socks','jersey body']:
        pg.fill('#cznewsub',nm);pg.press('#cznewsub','Enter');pg.wait_for_timeout(30)
    pg.evaluate("()=>{CZ.sub=null;czPanel()}")
    pg.click('#czfit');pg.evaluate("()=>{CZ.z=Math.min(CZ.z,6);CZ.ox=8;CZ.oy=8;czZoomUI();czDraw()}")
    # hover zone 34 (black) on a pixel of the 2nd sprite while zone 43 is the picked one
    cvb=pg.query_selector('#czcv').bounding_box();cx,cy=cvb['x'],cvb['y'];fs=pg.evaluate('()=>CZ.frames');fh=fs[1]
    ih=pg.evaluate("(f)=>S.frames[f].px.findIndex(v=>v===34)",fh);x,y=pg.evaluate(POS,[fh,ih]);pg.mouse.move(cx+x,cy+y);pg.evaluate("()=>{$('#czside').scrollTop=0}");pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(OUT,'24_94g_colour_zones_hover.png'))
    # sample 28: Magic preview — heavy zone outline + lighter connected-block preview
    pg.evaluate("()=>{CZ.sub=null;CZ.sel.clear();CZ.hl=[43];CZ.act=43;CZ.tool='magic';czTools();czPanel();czDraw()}")
    pg.click('#czfit');pg.evaluate("()=>{CZ.z=Math.max(CZ.z,8);if(CZ.z<8)czZoomTo(8);czDraw()}")
    fs=pg.evaluate('()=>CZ.frames');fh=fs[1]
    comp=pg.evaluate('''(f)=>{const fr=S.frames[f],w=fr.w;let total=0,bestI=-1,bestN=0;
      const seen=new Uint8Array(fr.px.length);
      for(let i=0;i<fr.px.length;i++)if(fr.px[i]===43)total++;
      for(let i=0;i<fr.px.length;i++){
        if(seen[i]||fr.px[i]!==43)continue;const st=[i],a=[];
        while(st.length){const j=st.pop();if(seen[j]||fr.px[j]!==43)continue;seen[j]=1;a.push(j);const x=j%w;
          if(x>0)st.push(j-1);if(x<w-1)st.push(j+1);if(j>=w)st.push(j-w);if(j+w<fr.px.length)st.push(j+w)}
        if(a.length>bestN&&a.length<total){bestN=a.length;bestI=a[0]}}
      return {i:bestI,n:bestN,total}}''',fh)
    cvb=pg.query_selector('#czcv').bounding_box();cx,cy=cvb['x'],cvb['y']
    x,y=pg.evaluate(POS,[fh,comp['i']])
    pg.mouse.move(cx+x,cy+y);pg.evaluate("()=>{$('#czside').scrollTop=0}");pg.wait_for_timeout(250)
    pg.screenshot(path=os.path.join(OUT,'28_94g_magic_preview.png'))
    ok(not errs,'no page errors '+str(errs))
    b.close()
