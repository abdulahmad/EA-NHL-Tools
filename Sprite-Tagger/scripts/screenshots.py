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
    def side(pg):
        pg.evaluate("() => { try { localStorage.removeItem('sprite-tagger-show-cls'); localStorage.setItem('sprite-tagger-side','open'); } catch(e) {} }")
        pg.reload();pg.wait_for_selector('.cell',timeout=20000)
        cell=pg.query_selector('.cell[data-f="3"]') or pg.query_selector('.cell')
        cell.click();pg.wait_for_timeout(200)
        pg.evaluate("() => { const rows=[...document.querySelectorAll('.animrow')]; const row=rows.find(r=>r.innerText.includes('SPAskatewp'))||rows.find(r=>r.querySelector('.mark'))||rows[0]; if(row) row.click(); }")
        pg.wait_for_timeout(400)
        pg.evaluate("() => { if (S.play && S.play.playing) { const b=document.querySelector('#playbtn'); if(b) b.click(); } }")
        pg.wait_for_timeout(150)
    shot(p,'19_94g_anim_sidebar.png','?game=94G&layer=direction',side)
    def sidewide(pg):
        pg.evaluate("() => { try { localStorage.removeItem('sprite-tagger-show-cls'); localStorage.setItem('sprite-tagger-side','open'); localStorage.setItem('sprite-tagger-side-w','480'); } catch(e) {} }")
        pg.reload();pg.wait_for_selector('.cell',timeout=20000)
        pg.evaluate("() => { if (window.applySideW) applySideW(480); }")
        cell=pg.query_selector('.cell[data-f="3"]') or pg.query_selector('.cell')
        cell.click();pg.wait_for_timeout(250)
        pg.evaluate("() => { const rows=[...document.querySelectorAll('.animrow')]; const row=rows.find(r=>r.innerText.includes('SPAskatewp'))||rows.find(r=>r.querySelector('.mark'))||rows[0]; if(row) row.click(); }")
        pg.wait_for_timeout(300)
        # pause at a later step so the shot is still, on a frame that is not the first
        pg.evaluate("""() => {
          if (S.play) { S.play.playing=false; S.play.i=2; }
          const b=document.querySelector('#playbtn'); if(b) b.textContent='Play';
          if (typeof drawPlay==='function') drawPlay();
          const w=document.querySelector('#playwrap'); if(w) w.scrollIntoView({block:'nearest'});
        }""")
        pg.mouse.move(5,5)
        pg.wait_for_timeout(200)
        st=pg.evaluate("""() => {
          const cv=document.querySelector('#playcv'); const sb=document.querySelector('#sidebar');
          return {cw:cv&&cv.width, ch:cv&&cv.height, cssW:cv&&cv.clientWidth, sideW:sb&&sb.offsetWidth,
                  anim:S.play&&S.play.anim, dir:S.play&&S.play.dir, i:S.play&&S.play.i, box:S.play&&S.play.box,
                  origin:S.origins&&S.origins[3]};
        }""")
        print('sample20-state',st)
    shot(p,'20_94g_anim_wider.png','?game=94G&layer=direction',sidewide)
    def adj21(pg):
        pg.click('#adjbtn')
        pg.wait_for_selector('table.adj',timeout=10000)
        pg.wait_for_timeout(200)
        st=pg.evaluate("""() => {
          const box=document.querySelector('#modalbox');
          const tbl=document.querySelector('table.adj');
          const heads=[...tbl.querySelectorAll('thead th')].slice(1).map(th=>th.textContent.trim());
          const first=[...tbl.querySelectorAll('tbody th')].map(th=>th.textContent.trim());
          const cell=tbl.querySelector('tbody td');
          const mode=(document.querySelector('input[name="adjmode"]:checked')||{}).value;
          const leg=[...document.querySelectorAll('#adjleg .item')].map(x=>x.textContent.trim());
          const note=(document.querySelector('#adjnote')||{}).innerText||'';
          return {heads, first, mode, leg:leg.slice(0,4), note,
                  cell:cell&&cell.innerText, tw:tbl.scrollWidth, mw:box.clientWidth,
                  overflow:tbl.scrollWidth>box.clientWidth+1};
        }""")
        print('sample21-state',st)
        assert st['mode']=='4', st
        assert 'BLD' in st['heads'] and 'T' in st['heads'] and 'PNTD' in st['heads'], st
        assert 'BLD' in st['first'] and 'T' in st['first'], st
        assert st['overflow'] is False, st
        assert '%' in (st['cell'] or '') or '·' in (st['cell'] or ''), st
        assert 'percent of the row' in st['note'].lower() or 'row zone' in st['note'].lower(), st['note']
        # toggle 8 changes at least one count
        before=pg.evaluate("() => [...document.querySelectorAll('table.adj tbody td')].map(td=>td.innerText).join('|')")
        pg.check('input[name="adjmode"][value="8"]')
        pg.wait_for_timeout(150)
        after=pg.evaluate("() => ({mode:(document.querySelector('input[name=adjmode]:checked')||{}).value, text:[...document.querySelectorAll('table.adj tbody td')].map(td=>td.innerText).join('|')})")
        print('mode8', after['mode'], 'changed', after['text']!=before)
        assert after['mode']=='8', after
        assert after['text']!=before, '8-neighbour cells should differ'
        # back to 4 for the screenshot (default)
        pg.check('input[name="adjmode"][value="4"]')
        pg.wait_for_timeout(150)
        pg.mouse.move(5,5)
    shot(p,'21_94g_adjacency_pct.png','?game=94G&layer=direction',adj21)
    def turnr(pg):
        pg.evaluate("() => { try { localStorage.setItem('sprite-tagger-side','open'); localStorage.setItem('sprite-tagger-side-w','380'); } catch(e) {} }")
        pg.reload();pg.wait_for_selector('.cell',timeout=20000)
        pg.evaluate("() => { if (window.applySideW) applySideW(380); }")
        cell=pg.query_selector('.cell[data-f="93"]') or pg.query_selector('.cell')
        cell.click();pg.wait_for_timeout(250)
        pg.evaluate("""() => {
          const all=document.querySelector('#sideall');
          if(all&&!all.checked){all.checked=true;all.dispatchEvent(new Event('change'))}
          const rows=[...document.querySelectorAll('.animrow')];
          const row=rows.find(r=>r.innerText.includes('SPAturnr'))||rows[0];
          if(row) row.click();
          if (typeof setPlayDir==='function') setPlayDir(4);
          if (S.play) { S.play.playing=false; S.play.i=0; }
          const b=document.querySelector('#playbtn'); if(b) b.textContent='Play';
          if (typeof drawPlay==='function') drawPlay();
          const w=document.querySelector('#playwrap'); if(w) w.scrollIntoView({block:'nearest'});
        }""")
        pg.mouse.move(5,5)
        pg.wait_for_timeout(200)
        st=pg.evaluate("""() => {
          const cv=document.querySelector('#playcv'), sb=document.querySelector('#sidebar'), info=document.querySelector('#playinfo');
          return {sideW:sb&&sb.offsetWidth, anim:S.play&&S.play.anim, dir:S.play&&S.play.dir, i:S.play&&S.play.i,
                  cw:cv&&cv.width, ch:cv&&cv.height, cssW:cv&&cv.clientWidth, cssH:cv&&cv.clientHeight,
                  info:info&&info.textContent, wrapH:document.querySelector('#playwrap')&&document.querySelector('#playwrap').offsetHeight};
        }""")
        print('sample22-state',st)
    shot(p,'22_94g_preview_stable.png','?game=94G&layer=direction',turnr)
    # retag check: set N on 2 frames, verify state
    pg=p.new_page(viewport={'width':1000,'height':760});pg.goto(U+'?game=94G&layer=direction&filter=amb');pg.wait_for_selector('.cell')
    cs=pg.query_selector_all('.cell');f=[c.get_attribute('data-f') for c in cs[:2]];cs[0].click();cs[1].click(modifiers=['Control']);pg.keyboard.press('5')
    v=pg.evaluate('f=>[S.tags.frames[f[0]].direction,S.tags.frames[f[1]].direction,S.dirty]',f);print('retag',f,v)
    pg.close()

    # --- excluded default off, set-class must not auto-enable, questionable, undo ---
    pg=p.new_page(viewport={'width':1000,'height':760})
    pg.add_init_script("try{localStorage.removeItem('sprite-tagger-show-cls');localStorage.setItem('sprite-tagger-side','open')}catch(e){}")
    def check_exclude_off(game):
        pg.goto(U+'?game='+game+'&layer=class');pg.wait_for_selector('.cell',timeout=20000)
        st=pg.evaluate("""() => {
          const box=[...document.querySelectorAll('input.cls')].find(c=>c.value==='exclude');
          return {game:S.game, excludeOn:!!(box&&box.checked), n:document.querySelectorAll('.cell').length,
                  excludedShown:[...document.querySelectorAll('.cell')].some(c=>{const e=S.tags.frames[c.dataset.f];return e&&e.class&&e.class.value==='exclude'})}
        }""")
        print('exclude-default',st)
        assert st['excludeOn'] is False, st
        assert st['excludedShown'] is False, st
        return st
    for g in ('94G','95PC','93G','94S'):
        check_exclude_off(g)

    pg.goto(U+'?game=94G&layer=class');pg.wait_for_selector('.cell',timeout=20000)
    cell=pg.query_selector('.cell');fid=int(cell.get_attribute('data-f'));cell.click();pg.wait_for_timeout(80)
    pg.locator('#tagbar button', has_text='Excluded').click()
    pg.wait_for_timeout(200)
    st=pg.evaluate("""(f) => {
      const box=[...document.querySelectorAll('input.cls')].find(c=>c.value==='exclude');
      const cells=[...document.querySelectorAll('.cell')].map(c=>+c.dataset.f);
      return {excludeOn:!!(box&&box.checked), gone:!cells.includes(f), sel:[...S.sel], last:S.last,
              classVal:S.tags.frames[f].class.value, reviewed:!!S.tags.frames[f].class.reviewed,
              n:cells.length};
    }""",fid)
    print('set-excluded',fid,st)
    assert st['excludeOn'] is False, st
    assert st['gone'] is True, st
    assert fid not in st['sel'], st
    assert st['classVal']=='exclude' and st['reviewed'] is True, st

    pg.evaluate('() => undo()');pg.wait_for_timeout(150)
    st2=pg.evaluate("""(f) => ({classVal:S.tags.frames[f].class.value, shown:[...document.querySelectorAll('.cell')].some(c=>+c.dataset.f===f), canUndo:S.histI>0, canRedo:S.histI<S.hist.length-1})""",fid)
    print('undo-class',st2)
    assert st2['classVal']!='exclude' and st2['shown'] is True, st2
    pg.evaluate('() => redo()');pg.wait_for_timeout(150)
    st3=pg.evaluate("""(f) => ({classVal:S.tags.frames[f].class.value, shown:[...document.querySelectorAll('.cell')].some(c=>+c.dataset.f===f)})""",fid)
    print('redo-class',st3)
    assert st3['classVal']=='exclude' and st3['shown'] is False, st3
    pg.evaluate('() => undo()');pg.wait_for_timeout(100)

    pg.goto(U+'?game=94G&layer=direction');pg.wait_for_selector('.cell',timeout=20000)
    cell=pg.query_selector('.cell');cell.click();pg.wait_for_timeout(80)
    qst=pg.evaluate("""() => {
      const f=S.last;
      const before=JSON.parse(JSON.stringify(S.tags.frames[f].direction));
      const wasRev=!!(before && (before.src==='human'||before.reviewed));
      document.querySelector('#qbtn').click();
      const e=S.tags.frames[f];
      const qbadge=[...document.querySelectorAll('.badge.q')].map(x=>x.textContent);
      return {f, q:!!e.dir_questionable, dir:e.direction, before, sameVal:e.direction && e.direction.value===before.value,
              sameRev:(!!(e.direction && (e.direction.src==='human'||e.direction.reviewed)))===wasRev,
              badge:qbadge};
    }""")
    print('questionable',qst)
    assert qst['q'] is True and qst['sameVal'] is True, qst
    pg.select_option('#vfilter','dirq');pg.wait_for_timeout(150)
    listed=pg.evaluate('() => [...document.querySelectorAll(".cell")].map(c=>+c.dataset.f)')
    print('filter-dirq',listed[:8],'count',len(listed))
    assert qst['f'] in listed, listed
    pg.evaluate('() => undo()');pg.wait_for_timeout(100)
    q2=pg.evaluate('(f)=>!!S.tags.frames[f].dir_questionable',qst['f'])
    print('undo-q',q2)
    assert q2 is False

    # --- stable origin-anchored preview box, auto-play, sidebar resize ---
    pg.goto(U+'?game=94G&layer=direction');pg.wait_for_selector('.cell',timeout=20000)
    pg.evaluate("() => { try { localStorage.setItem('sprite-tagger-side','open'); } catch(e) {} }")
    cell=pg.query_selector('.cell[data-f="3"]') or pg.query_selector('.cell')
    cell.click();pg.wait_for_timeout(200)
    pg.evaluate("() => { const rows=[...document.querySelectorAll('.animrow')]; const row=rows.find(r=>r.innerText.includes('SPAskatewp'))||rows[0]; if(row) row.click(); }")
    pg.wait_for_timeout(200)
    auto=pg.evaluate("() => ({playing:!!(S.play&&S.play.playing), anim:S.play&&S.play.anim, btn:document.querySelector('#playbtn')&&document.querySelector('#playbtn').textContent, hasOrigin:!!(S.origins&&S.origins[3])})")
    print('autoplay',auto)
    assert auto['playing'] is True, auto
    assert auto['btn']=='Pause', auto
    assert auto['hasOrigin'] is True, auto
    # walk every step; canvas bitmap size must stay constant
    sizes=pg.evaluate("""() => {
      const seq=(function(){const a=(S.anims.anims||[]).find(x=>x.name===S.play.anim);return a&&a.dirs[S.play.dir]})();
      const out=[];
      const was=S.play.playing; S.play.playing=false;
      for(let i=0;i<seq.f.length;i++){
        S.play.i=i; drawPlay();
        const cv=document.querySelector('#playcv');
        const frn=seq.f[i], fr=S.frames[frn], o=S.origins[frn];
        out.push({i,f:frn,cw:cv.width,ch:cv.height,fw:fr&&fr.w,fh:fr&&fr.h,ox:o&&o[0],oy:o&&o[1],box:S.play.box});
      }
      S.play.playing=was; return out;
    }""")
    print('box-steps',[(s['i'],s['f'],s['cw'],s['ch'],s['fw'],s['fh']) for s in sizes])
    assert sizes, 'no steps'
    ws={s['cw'] for s in sizes}; hs={s['ch'] for s in sizes}
    assert len(ws)==1 and len(hs)==1, (ws,hs,sizes)
    # at least one step has a different raw frame size than the box (the original jump)
    assert any(s['fw']!=s['cw'] or s['fh']!=s['ch'] for s in sizes if s['fw']), sizes
    # pause works
    pg.locator('#playbtn').click();pg.wait_for_timeout(80)
    paused=pg.evaluate("() => ({playing:!!(S.play&&S.play.playing), btn:document.querySelector('#playbtn').textContent})")
    print('pause',paused)
    assert paused['playing'] is False and paused['btn']=='Play', paused
    # widen sidebar; preview CSS width should grow; persist
    before=pg.evaluate("() => ({side:document.querySelector('#sidebar').offsetWidth, css:document.querySelector('#playcv').clientWidth})")
    pg.evaluate("() => applySideW(480)")
    after=pg.evaluate("() => ({side:document.querySelector('#sidebar').offsetWidth, css:document.querySelector('#playcv').clientWidth, stored:localStorage.getItem('sprite-tagger-side-w'), cw:document.querySelector('#playcv').width, ch:document.querySelector('#playcv').height})")
    print('resize',before,after)
    assert after['side']==480, after
    assert after['stored']=='480', after
    # CSS display size may be height-capped, so it need not grow with width; the bitmap box must stay fixed.
    assert after['cw']==sizes[0]['cw'] and after['ch']==sizes[0]['ch'], after

    # --- preview / controls / rose must not move across steps at 280, 380, 480 ---
    def layoutRects():
        return pg.evaluate("""() => {
          const ids=['playwrap','playcv','playctl','playinfo','rose','dirbtns'];
          const o={};
          for(const id of ids){
            const el=document.getElementById(id); if(!el){o[id]=null;continue}
            const r=el.getBoundingClientRect();
            o[id]={x:r.x,y:r.y,w:r.width,h:r.height,t:r.top,b:r.bottom,l:r.left,right:r.right};
          }
          return o;
        }""")
    def sameRect(a,b):
        if a is None and b is None: return True
        if a is None or b is None: return False
        return all(abs(a[k]-b[k])<0.5 for k in a)
    for width in (280,380,480):
        for anim,diri in (('SPAturnr',4),('SPAfake',4),('SPAskatewp',0)):
            pg.evaluate("""({w,anim,d}) => {
              applySideW(w);
              const all=document.querySelector('#sideall');
              if(all&&!all.checked){all.checked=true;all.dispatchEvent(new Event('change'))}
              if (typeof selectAnim==='function') selectAnim(anim);
              if (typeof setPlayDir==='function') setPlayDir(d);
              if (S.play) S.play.playing=false;
              const b=document.querySelector('#playbtn'); if(b) b.textContent='Play';
              if (typeof drawPlay==='function') drawPlay();
            }""",{'w':width,'anim':anim,'d':diri})
            pg.wait_for_timeout(50)
            nsteps=pg.evaluate("() => { const seq=(function(){const a=(S.anims.anims||[]).find(x=>x.name===S.play.anim);return a&&a.dirs[S.play.dir]})(); return (seq&&seq.f&&seq.f.length)||0; }")
            samples=max(20, nsteps*3)
            first=None; bad=None
            for i in range(samples):
                pg.evaluate("(i) => { const seq=(function(){const a=(S.anims.anims||[]).find(x=>x.name===S.play.anim);return a&&a.dirs[S.play.dir]})(); if(S.play){S.play.playing=false;S.play.i=i%seq.f.length;} drawPlay(); }",i)
                rec=layoutRects()
                if first is None: first=rec
                else:
                    for k in first:
                        if not sameRect(first[k],rec[k]):
                            bad=(i,k,first[k],rec[k]); break
                if bad: break
            print('layout-stable',width,anim,'dir',diri,'steps',nsteps,'samples',samples,'ok' if not bad else bad)
            assert bad is None, (width,anim,bad)

    # --- no-SPA frame must not play a leftover / first-table anim (e.g. SPAgready) ---
    pg.evaluate("() => { try { localStorage.setItem('sprite-tagger-side','open'); } catch(e) {} }")
    pg.goto(U+'?game=94G&layer=direction')
    pg.wait_for_selector('.cell',timeout=20000)
    # first a normal SPA frame (so a leftover anim would be possible)
    cell=pg.query_selector('.cell[data-f="3"]') or pg.query_selector('.cell')
    cell.click();pg.wait_for_timeout(150)
    # then a slambot-range frame with no SPA
    pg.evaluate("""() => {
      const cell=document.querySelector('.cell[data-f="714"]');
      if(cell){cell.dispatchEvent(new MouseEvent('mousedown',{bubbles:true}));cell.dispatchEvent(new MouseEvent('mouseup',{bubbles:true}));cell.click()}
    }""")
    # Playwright click is more reliable
    c714=pg.query_selector('.cell[data-f="714"]')
    if c714:
        c714.click();pg.wait_for_timeout(200)
    st=pg.evaluate("""() => {
      const all=document.querySelector('#sideall');
      const hint=(document.querySelector('#animlist')||{}).innerText||'';
      const info=(document.querySelector('#playinfo')||{}).innerText||'';
      const use=(document.querySelector('#sideuse')||{}).innerText||'';
      return {f:S.sideF, anim:S.play&&S.play.anim, solo:S.play&&S.play.solo, playing:!!(S.play&&S.play.playing),
              allOn:!!(all&&all.checked), hint, info, use,
              cvw:document.querySelector('#playcv')&&document.querySelector('#playcv').width,
              fw:S.frames[714]&&S.frames[714].w};
    }""")
    print('no-spa-714',st)
    assert st['f']==714, st
    assert st['anim'] in (None,'',False) and st['solo']==714, st
    assert st['playing'] is False, st
    assert 'not in any SPA' in st['hint'] or 'not in any SPA' in st['info'], st
    assert '714' in st['use'] and '737' in st['use'] and 'SPAgslambot' in st['use'], st
    assert st['cvw']==st['fw'] and st['fw']>0, st

    print('VERIFY_OK')
    b.close()
