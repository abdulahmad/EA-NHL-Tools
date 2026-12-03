#!/usr/bin/env python3
"""Apply the hard crest rule to the final3m sister-set 94G exclusives and write a before/after sheet.
Existing classifier npy is kept (the model was not retrained); only crest pixels on frames Abdul tagged as
facing away (and not lying face_up) are replaced with the surrounding jersey zone. Before copies are saved
so the sheet can show the change. BOS home, Abdul's 95 PC index palette via teamact('bos','h')."""
import os,sys,json,csv,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path[:0]=[HERE,'/workspace/g94-to-pc-zones/v5/final3m/work','/workspace/g94-to-pc-zones/v5/final3j/work','/workspace/g94-to-pc-zones/v5/final3c/work','/workspace/g94-to-pc-zones/v4/work','/workspace/g94-to-pc-zones/v5/final3j/exclusive/fight']
import crest_rule as CR
from tags_final_loader import TF
from teams import teamact
from percolor import A,SH
from build_fight import paint
from eval_and_build import spit_rt,png_rt,init_valid,VALID

BOS=teamact('bos','h')
ICE=(168,196,214)
COL_B=(0,114,178)     # Wong blue — before
COL_A=(230,159,0)     # Wong orange — after
ROOT='/workspace/g94-to-pc-zones/v5/final3m/'
SETS={'G':ROOT+'exclusive_genesis_locs/','P':ROOT+'exclusive_pc_locs/'}
REPO=os.path.join(os.path.dirname(HERE),'samples_tags_final')
os.makedirs(REPO,exist_ok=True)
FB=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
FR=lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',s)
FONTB,FONT,FONTS,FONTA=FB(18),FB(15),FR(12),FB(22)

def big(rgb,z):
    return Image.fromarray(rgb,'RGB').resize((rgb.shape[1]*z,rgb.shape[0]*z),Image.NEAREST)

def apply_set(loc,dest):
    recs=[]
    before_dir=os.path.join(dest,'94g','npy_before_crest')
    os.makedirs(before_dir,exist_ok=True)
    man=list(csv.DictReader(open(dest+'manifest.csv')))
    for r in man:
        if r['game']!='94G': continue
        n=int(r['frame']); path=dest+f'94g/npy/g94_{n}_pcidx.npy'
        out=np.load(path).astype(np.int16)
        if not CR.applies('94G',n): continue
        new,npx=CR.strip_crest(out,'94G',n,famof=__import__('percolor').famof)
        rec=dict(loc=loc,frame=n,kind=r['kind'],dir=TF.direction('94G',n),orient=TF.orientation('94G',n),crest_px=npx)
        if npx:
            np.save(os.path.join(before_dir,f'g94_{n}_pcidx.npy'),out)
            np.save(path,new.astype(np.int16))
            okp,oks,bad=True,spit_rt(new),sorted(set(int(v) for v in np.unique(new) if v!=255 and v not in VALID))
            png_rt(new,dest+f'94g/idx/g94_{n}_idx.png')
            rgb=paint(new,BOS)
            os.makedirs(os.path.dirname(dest+f'94g/preview_bos_h/g94_{n}_bos_h.png'),exist_ok=True)
            Image.fromarray(rgb,'RGB').save(dest+f'94g/preview_bos_h/g94_{n}_bos_h.png')
            rec.update(spit=bool(oks),invalid=bad)
        recs.append(rec)
        print(loc,n,npx,'px')
    return recs

def sheet(recs):
    # one row per frame; columns: A genesis | Before G | After G | Before P | After P
    frames=sorted({r['frame'] for r in recs if r['crest_px']>0})
    # always include 770
    if 770 not in frames: frames.append(770); frames.sort()
    by={(r['loc'],r['frame']):r for r in recs}
    z=5
    tiles=[]
    for n in frames:
        g=A['G94'][n].astype(int)
        gi=big(paint(g, {i:tuple(int(x) for x in SH[i]) for i in range(len(SH))} if False else None),z) if False else None
        # genesis original in its own colours: SH is 95 PC; use a simple ice-backed paint of genesis via GP? Use A as indices on genesis palette if we have it.
        # Contact sheets use paint on genesis with a genesis palette through GP/decode. Simpler: show genesis as grayscale? Better: use teams or the contact-sheet path.
        # build_fight.paint expects PC indices. For genesis original the contact sheet uses a different path.
        # We'll load the already-rendered preview if any, else paint genesis with a placeholder.
        from build_fight import GP
        try:
            gi=big(paint_genesis(g),z)
        except Exception:
            gi=big(np.dstack([np.clip(g*3,0,255).astype(np.uint8)]*3),z)
        cols=[]
        for loc in ('G','P'):
            dest=SETS[loc]
            after=np.load(dest+f'94g/npy/g94_{n}_pcidx.npy')
            bp=os.path.join(dest,'94g','npy_before_crest',f'g94_{n}_pcidx.npy')
            before=np.load(bp) if os.path.exists(bp) else after
            cols.append((loc,big(paint(before,BOS),z),big(paint(after,BOS),z),int((before!=after).sum())))
        tiles.append((n,gi,cols,TF.direction('94G',n),TF.orientation('94G',n)))
    # layout
    tw=max(t[1].width for t in tiles)
    th=max(t[1].height for t in tiles)
    for n,gi,cols,d,o in tiles:
        tw=max(tw,max(c[1].width for c in cols),max(c[2].width for c in cols))
        th=max(th,max(c[1].height for c in cols),max(c[2].height for c in cols))
    # 5 columns: A BeforeG AfterG BeforeP AfterP  — may exceed 1000. Try z=4 or stack G/P as two rows.
    # Two-row layout per frame: G before|after and P before|after, plus A. Width = 3 tiles + labels.
    z=4
    # rebuild at z=4 if needed
    return tiles,tw,th

def paint_genesis(g):
    """Genesis original: Abdul's fight-PSD colours where he has them, GP (retail) for any other index."""
    import json
    from build_fight import GP
    h,w=g.shape
    out=np.zeros((h,w,3),np.uint8); out[:]=ICE
    m=g>0
    out[m]=GP[np.clip(g[m],0,255)]
    pal=json.load(open('/workspace/geo54/Sprite-Tagger/palettes/abdul_genesis_fight_psd.json'))['colours']
    for k,rgb in pal.items():
        out[g==int(k)]=tuple(rgb[:3])
    return out

def build_sheet(recs):
    frames=sorted({r['frame'] for r in recs if r['crest_px']>0} | {770})
    z=5
    rows=[]
    for n in frames:
        g=A['G94'][n].astype(int)
        gi=Image.fromarray(paint_genesis(g),'RGB').resize((g.shape[1]*z,g.shape[0]*z),Image.NEAREST)
        pair=[]
        for loc in ('G','P'):
            dest=SETS[loc]
            after=np.load(dest+f'94g/npy/g94_{n}_pcidx.npy')
            bp=os.path.join(dest,'94g','npy_before_crest',f'g94_{n}_pcidx.npy')
            before=np.load(bp) if os.path.exists(bp) else after
            pair.append((loc,
                         Image.fromarray(paint(before,BOS),'RGB').resize((before.shape[1]*z,before.shape[0]*z),Image.NEAREST),
                         Image.fromarray(paint(after,BOS),'RGB').resize((after.shape[1]*z,after.shape[0]*z),Image.NEAREST),
                         int((before!=after).sum())))
        rows.append((n,gi,pair,TF.direction('94G',n),TF.orientation('94G',n)))
    # measure
    def dim(im): return im.width,im.height
    # layout: header + per frame a block: label, then A | Before | After  (use P as the after, and if G differs show a second line)
    # Max 1000 wide. 3 tiles * ~24*5=120 + gaps + palette key ~180
    pal_w=160
    gap=8
    tile_w=max(max(r[1].width,*[c[1].width for c in r[2]],*[c[2].width for c in r[2]]) for r in rows)
    tile_h=max(max(r[1].height,*[c[1].height for c in r[2]],*[c[2].height for c in r[2]]) for r in rows)
    # if 3*tile + pal > 1000, drop z
    while 8+3*(tile_w+gap)+pal_w+8>1000 and z>2:
        z-=1
        return build_sheet_z(recs,frames,z)
    return finish_sheet(rows,tile_w,tile_h,pal_w,gap,z)

def build_sheet_z(recs,frames,z):
    rows=[]
    for n in frames:
        g=A['G94'][n].astype(int)
        gi=Image.fromarray(paint_genesis(g),'RGB').resize((g.shape[1]*z,g.shape[0]*z),Image.NEAREST)
        pair=[]
        for loc in ('G','P'):
            dest=SETS[loc]
            after=np.load(dest+f'94g/npy/g94_{n}_pcidx.npy')
            bp=os.path.join(dest,'94g','npy_before_crest',f'g94_{n}_pcidx.npy')
            before=np.load(bp) if os.path.exists(bp) else after
            pair.append((loc,
                         Image.fromarray(paint(before,BOS),'RGB').resize((before.shape[1]*z,before.shape[0]*z),Image.NEAREST),
                         Image.fromarray(paint(after,BOS),'RGB').resize((after.shape[1]*z,after.shape[0]*z),Image.NEAREST),
                         int((before!=after).sum())))
        rows.append((n,gi,pair,TF.direction('94G',n),TF.orientation('94G',n)))
    tile_w=max(max(r[1].width,*[c[1].width for c in r[2]],*[c[2].width for c in r[2]]) for r in rows)
    tile_h=max(max(r[1].height,*[c[1].height for c in r[2]],*[c[2].height for c in r[2]]) for r in rows)
    return finish_sheet(rows,tile_w,tile_h,160,8,z)

def finish_sheet(rows,tile_w,tile_h,pal_w,gap,z):
    # each frame: two lines (G and P) of A | Before | After, shared A on the first line
    header=92
    line_h=tile_h+52
    H=header+sum((2 if any(c[3] or c[0]=='P' for c in r[2]) else 1)*line_h for r in rows)+36
    # actually always 2 lines (G and P)
    H=header+len(rows)*2*line_h+40
    W=min(1000,8+3*(tile_w+gap)+pal_w+8)
    im=Image.new('RGB',(W,H),(245,245,248))
    d=ImageDraw.Draw(im)
    def T(x,y,s,f=FONT,c=(20,20,30)):
        d.text((x,y),s,fill=c,font=f)
    T(8,8,'Crest rule before / after  —  94G exclusives, BOS home',FONTB)
    T(8,32,'A = Genesis original (Abdul Genesis palette)   Before = final3m   After = crest filled with jersey',FONTS)
    T(8,50,'Only frames Abdul tagged as facing away (N, NE, NW) and not lying face_up.  Numbers from 1.',FONTS)
    y=header
    labels=('A','Before','After')
    cols_c=( (80,80,90), COL_B, COL_A )
    for n,gi,pair,dire,orient in rows:
        for li,col in enumerate(pair):
            loc,bef,aft,npx=col
            T(8,y,f'94G {n}   {dire}  {orient}   {loc}  {npx} px',FONT)
            tiles=(gi,bef,aft)
            x=8
            for i,tile in enumerate(tiles):
                T(x,y+20,labels[i],FONTA,cols_c[i])
                tx=x+(tile_w-tile.width)//2
                ty=y+44+(tile_h-tile.height)//2
                im.paste(tile,(tx,ty))
                x+=tile_w+gap
            y+=line_h
    # palette key
    key_x=W-pal_w+4
    T(key_x,header-4,'BOS home',FONT)
    # a few jersey / crest swatches
    from percolor import SH as PSH
    sw=[('jersey', [165,166,167]),('crest',[192,193,194,195]),('pants',[177,180]),('helmet',[190,191])]
    ky=header+22
    for name,ixs in sw:
        T(key_x,ky,name,FONTS)
        ky+=16
        for i,ix in enumerate(ixs):
            col=tuple(int(v) for v in BOS[ix])
            d.rectangle([key_x+i*22,ky,key_x+i*22+20,ky+16],fill=col,outline=(30,30,30))
        ky+=22
    T(8,H-28,'final3m + tags-final crest rule.  G = arm/sock at Genesis places, P = at 95 PC places.',FONTS)
    if im.width>1000: raise SystemExit(f'too wide {im.size}')
    paths=[os.path.join(REPO,'crest_rule_before_after_bos.png'),
           ROOT+'exclusive/contact_sheets/crest_rule_before_after_bos.png']
    os.makedirs(os.path.dirname(paths[1]),exist_ok=True)
    for p in paths:
        os.makedirs(os.path.dirname(p),exist_ok=True)
        im.save(p)
        print('wrote',p,im.size)
    return paths[0],im.size,[{'frame':n,'dir':dire,'orient':orient,'G':pair[0][3],'P':pair[1][3]} for n,gi,pair,dire,orient in rows]

def main():
    init_valid()
    recs=[]
    for loc,dest in SETS.items():
        recs.extend(apply_set(loc,dest))
    json.dump(recs,open(os.path.join(REPO,'crest_rule_changed.json'),'w'),indent=1)
    path,sz,rows=build_sheet(recs)
    print('changed',rows,'sheet',path,sz)

if __name__=='__main__':
    main()
