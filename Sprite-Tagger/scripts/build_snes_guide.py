"""Build palettes/snes94_guide.json: a unique guide palette for NHL 94 SNES player/goalie sprites.

Which indices are LOCKED comes from the game, not from guesses:
  * setplayercolors.asm (SetTeamColors) copies one 16-colour uniform palette per team into CGRAM rows 12/13
    (sprite palettes; also rows 2/3), from HomeUniformPalettes / AwayUniformPalettes
    (src/data/gfx/*UniformPalettes.asm -> Extracted/data/gfx/Pals/<team>h.pal / <team>v.pal). No other code writes
    those rows (the only palbuffer+(12*$20)/(13*$20) writers are in setplayercolors.asm).
  * So an index is locked when its colour is the same in all 56 team palettes (28 teams x home/away):
    it is a fixed game colour no team can change. Index 0 is transparent (colour 0 of a sprite palette).
The 94S decoded frames store sprite pixels as 32 + palette index (33..47), like Genesis line 2.

Every changeable index gets a unique colour from a colour-blind-safe set (no pure red or green at all, so red
never sits next to green), assigned to maximise luminance contrast between zones that touch in the 94S frames
(4-neighbour pixel counts over every 94S frame), including the locked neighbours.
Env: NHL94SNES_DIR (default /workspace/NHL94SNES)."""
import os,sys,json,struct,base64,collections,itertools,random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import ROOT
SN=os.environ.get('NHL94SNES_DIR','/workspace/NHL94SNES');PALS=os.path.join(SN,'Extracted/data/gfx/Pals')
def rgb(w):return [(w&31)*255//31,((w>>5)&31)*255//31,((w>>10)&31)*255//31]
def lum(c):
    f=lambda v:(v/255)/12.92 if v/255<=0.03928 else ((v/255+0.055)/1.055)**2.4
    return 0.2126*f(c[0])+0.7152*f(c[1])+0.0722*f(c[2])
def main():
    files=sorted(f for f in os.listdir(PALS) if f.endswith(('h.pal','v.pal')) and len(f)<=8)
    P={f[:-4]:[rgb(w) for w in struct.unpack('<16H',open(os.path.join(PALS,f),'rb').read())] for f in files}
    assert len(P)==56,len(P)
    vals=[{tuple(p[i]) for p in P.values()} for i in range(16)]
    locked={i for i in range(16) if len(vals[i])==1}
    # adjacency over every 94S frame (values 33..47 -> index 1..15)
    fr=json.load(open(os.path.join(ROOT,'frames/94s.anim.frames.json')))
    A=collections.Counter()
    for f in fr['frames'].values():
        w,h,px=f['w'],f['h'],base64.b64decode(f['b64'])
        for y in range(h):
            for x in range(w):
                v=px[y*w+x]
                if not 33<=v<=47:continue
                for xx,yy in((x+1,y),(x,y+1)):
                    if xx<w and yy<h:
                        u=px[yy*w+xx]
                        if 33<=u<=47 and u!=v:A[tuple(sorted((v-32,u-32)))]+=1
    free=[i for i in range(1,16) if i not in locked]
    stock={i:list(next(iter(vals[i]))) for i in locked}
    # colour-blind-safe candidates (no pure red / green): luminance spread from near-white to navy
    CAND=[(255,255,255),(255,230,0),(0,225,255),(255,150,0),(255,120,210),(190,90,255),(0,110,255),(150,150,150),(0,60,140),(110,60,0),(0,150,170)]
    CAND=CAND[:max(len(free),11)] if len(CAND)>=len(free) else CAND
    def score(asg):
        col=dict(stock);col.update(asg);s=0
        for (a,b),n in A.items():
            if a in col and b in col and (a in asg or b in asg):s+=n*abs(lum(col[a])-lum(col[b]))
        return s
    rng=random.Random(94);best=None
    for r in range(40):
        pick=rng.sample(CAND,len(free));asg=dict(zip(free,pick))
        cur=score(asg);improved=True
        while improved:
            improved=False
            for i,j in itertools.combinations(free,2):
                asg[i],asg[j]=asg[j],asg[i];s=score(asg)
                if s>cur+1e-9:cur=s;improved=True
                else:asg[i],asg[j]=asg[j],asg[i]
            for i in free:          # swap in an unused candidate
                for c in CAND:
                    if c in asg.values():continue
                    old=asg[i];asg[i]=c;s=score(asg)
                    if s>cur+1e-9:cur=s;improved=True
                    else:asg[i]=old
        if best is None or cur>best[0]:best=(cur,dict(asg))
    asg=best[1]
    zn={e['index']:e for e in json.load(open(os.path.join(ROOT,'zones/snes94.json')))['entries']}
    team_vals={i:sorted({tuple(p[i]) for p in P.values()}) for i in range(16)}
    entries=[]
    for i in range(16):
        e={'index':32+i,'snes_index':i,'locked':i in locked}
        if i==0:e.update(rgb=stock[0],role='transparent (sprite colour 0, never drawn)',source='colour 0 of an SNES sprite palette is transparent')
        elif i in locked:e.update(rgb=stock[i],source='same colour in all 56 Home/AwayUniformPalettes entries (Extracted/data/gfx/Pals/<team>h.pal, <team>v.pal), copied to CGRAM rows 12/13 by SetTeamColors in src/routines/setup/setplayercolors.asm')
        else:e.update(rgb=list(asg[i]),team_colours=len(team_vals[i]),source='changeable: %d different colours across the 56 team palettes'%len(team_vals[i]))
        entries.append(e)
    roles={34:'black (outline)',39:'skin',46:'stick',47:'ice shadow / spray'}
    for e in entries:
        if e['locked'] and e['index'] in roles:e['role']=roles[e['index']]
    adj=sorted(((a,b,n) for (a,b),n in A.items()),key=lambda x:-x[2])
    worst=min(abs(lum([*(dict(stock)|asg)[a]])-lum([*(dict(stock)|asg)[b]])) for a,b,n in adj[:20])
    out={'format':'nhl-guide-palette','version':1,'game':'94S','name':'NHL 94 SNES guide palette (unique per index)',
         'about':'Unique guide colours for 94S sprite palette indices (tagger values 32+index). Locked indices keep the game colour: the value is identical in every team uniform palette. Changeable indices get unique colour-blind-safe colours (no red or green) placed for maximum luminance contrast between touching zones.',
         'source':'NHL94SNES src/routines/setup/setplayercolors.asm (SetTeamColors), src/data/gfx/HomeUniformPalettes.asm, AwayUniformPalettes.asm, Extracted/data/gfx/Pals/*.pal; adjacency from frames/94s.anim.frames.json',
         'produced_by':'scripts/build_snes_guide.py','locked_snes_indices':sorted(locked),
         'colours':{str(e['index']):e['rgb'] for e in entries},'entries':entries,
         'adjacency_top':[[32+a,32+b,n] for a,b,n in adj[:20]],'min_luminance_gap_top20':round(worst,3)}
    json.dump(out,open(os.path.join(ROOT,'palettes/snes94_guide.json'),'w'),indent=1)
    print('locked',sorted(locked));print({32+i:list(asg[i]) for i in free});print('min lum gap among top-20 adjacent pairs',round(worst,3))
if __name__=='__main__':main()
