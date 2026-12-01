"""Build data/origins_*.json — sprite origin (0,0) in each cropped frame bitmap.

The origin is the sprite's own frame origin (piece/SPIT offsets relative to 0,0),
NOT the puck/stick GetHot hotspot. The preview uses this to keep a fixed box
while an animation plays.

Does not read or write tag files, and does not include ROM or audio data.
The committed JSON can be used as-is; this script regenerates it when the
source trees are present.

Env (defaults are the box paths used to produce the committed files):
  NHL94G_EXTRACTED_JSON  directory of per-frame extracted sprite JSON (94G)
  NHL93G_SPRITES_ANIM    NHLPA 93 Genesis Extracted/Graphics/Sprites.anim
  NHL94S_PKL             snes94.pkl (list of (y,x,color) points in frame-origin space)
  NHL95PC_FRAMES_JSON    sprite-textures out/data/frames.json [n,w,h,offset,anchorX,anchorY]
"""
import os,sys,json,struct,glob
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import DATA

NOTES={
  '94G':'ox,oy is the sprite origin (0,0) in the cropped frame bitmap. Computed from sprite-piece xpos/ypos, which are signed offsets relative to the frame origin (the player position / skates). (ox,oy)=(-min(xpos),-min(ypos)). This is NOT the GetHot puck/stick hotspot (ANIM header 0x18/0x1A).',
  '93G':'ox,oy is the sprite origin (0,0) in the cropped frame bitmap. Computed from sprite-piece xpos/ypos in NHLPA93Genesis Extracted/Graphics/Sprites.anim (same signed piece coordinates relative to the frame origin). (ox,oy)=(-min(xpos),-min(ypos)). This is NOT the GetHot puck/stick hotspot.',
  '94S':'ox,oy is the sprite origin (0,0) in the cropped frame bitmap. SNES piece x,y as DrawSprite/DrawFrame read them, in frame-origin space; the stored pixels were cropped to the opaque bbox, so (ox,oy)=(-min(x),-min(y)) of those pixels. This is the piece origin, NOT a puck/stick hotspot.',
  '95PC':'ox,oy is the sprite origin (0,0) in the cropped frame bitmap: SPIT bytes 8 and 10 (xOffset, yOffset), the console 0,0 point DrawSprite subtracts from the world position. Taken from sprite-textures out/data/frames.json fields anchorX,anchorY (dump.js: -minX,-minY, with minX=-xOffset). Tagger frame numbers are 0-based (PC frame n is key n-1). This is NOT the GetHot/HotList puck/stick hotspot.',
}
OUT={'94G':'origins_94g.json','95PC':'origins_95pc.json','93G':'origins_93g.json','94S':'origins_94s.json'}
BASE={'94G':1,'93G':1,'94S':1,'95PC':0}

def write_out(game,origin,extra=None):
    os.makedirs(DATA,exist_ok=True)
    out={'game':game,'frame_base':BASE[game],'note':NOTES[game],'origin':{str(k):[int(v[0]),int(v[1])] for k,v in sorted(origin.items(),key=lambda kv:int(kv[0]))}}
    if extra:out.update(extra)
    dest=os.path.join(DATA,OUT[game])
    with open(dest,'w') as f:json.dump(out,f,separators=(',',':'))
    print(game,'frames',len(origin),'bytes',os.path.getsize(dest))
    return dest

def g94():
    d=os.environ.get('NHL94G_EXTRACTED_JSON','/workspace/preview_v2/platform_unique/g94/Extracted/NHL94')
    if not os.path.isdir(d):
        print('skip 94G: no extracted JSON at',d);return
    origin={}
    for path in glob.glob(os.path.join(d,'*.json')):
        j=json.load(open(path))
        n=j.get('frameIndex')
        sp=j.get('sprites') or []
        if n is None or not sp:continue
        xs=[int(s['xpos']) for s in sp];ys=[int(s['ypos']) for s in sp]
        origin[int(n)]=[-min(xs),-min(ys)]
    write_out('94G',origin)

def g93():
    path=os.environ.get('NHL93G_SPRITES_ANIM','/workspace/NHLPA93Genesis/Extracted/Graphics/Sprites.anim')
    if not os.path.isfile(path):
        print('skip 93G: no Sprites.anim at',path);return
    b=open(path,'rb').read()
    B=0
    L=struct.unpack('>I',b[B+4:B+8])[0]
    ft=B+L
    if struct.unpack('>H',b[ft:ft+2])[0]==0:ft+=2
    rel=B+L
    n=struct.unpack('>H',b[ft:ft+2])[0]//2-1
    origin={}
    for i in range(n):
        o=struct.unpack('>H',b[ft+2*i:ft+2*i+2])[0]+rel
        o2=struct.unpack('>H',b[ft+2*i+2:ft+2*i+4])[0]+rel
        xs,ys=[],[]
        for k in range((o2-o)//8):
            x,y,t,p,s=struct.unpack('>hhHBB',b[o+8*k:o+8*k+8])
            xs.append(x);ys.append(y)
        if not xs:continue
        origin[i+1]=[-min(xs),-min(ys)]
    write_out('93G',origin)

def s94():
    path=os.environ.get('NHL94S_PKL','/workspace/preview_v2/platform_unique/snes94.pkl')
    if not os.path.isfile(path):
        print('skip 94S: no snes94.pkl at',path);return
    import pickle
    frames=pickle.load(open(path,'rb'))
    origin={}
    for i,pts in enumerate(frames,1):
        if not pts:continue
        xs=[p[1] for p in pts];ys=[p[0] for p in pts]
        origin[i]=[-min(xs),-min(ys)]
    write_out('94S',origin)

def pc95():
    path=os.environ.get('NHL95PC_FRAMES_JSON',os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),'sprite-textures/out/data/frames.json'))
    if not os.path.isfile(path):
        print('skip 95PC: no frames.json at',path);return
    recs=json.load(open(path))
    origin={}
    for rec in recs:
        n,w,h,off,ax,ay=rec[:6]
        origin[int(n)-1]=[int(ax),int(ay)]
    write_out('95PC',origin)

def check_sizes():
    """Confirm origin falls inside each tagger frame's w/h (0 mismatches expected)."""
    root=os.path.dirname(DATA)
    fmap={'94G':('origins_94g.json','94g.frames.json'),
          '93G':('origins_93g.json','93g.frames.json'),
          '94S':('origins_94s.json','94s.frames.json'),
          '95PC':('origins_95pc.json','95pc.frames.json')}
    for game,(oj,fj) in fmap.items():
        op=os.path.join(DATA,oj);fp=os.path.join(root,'frames',fj)
        if not (os.path.isfile(op) and os.path.isfile(fp)):continue
        o=json.load(open(op))['origin'];fr=json.load(open(fp))['frames']
        miss=out=0
        for k,wh in fr.items():
            if k not in o:
                miss+=1;continue
            ox,oy=o[k];w,h=wh['w'],wh['h']
            if ox<0 or oy<0 or ox>w or oy>h:out+=1
        print(game,'tagger frames',len(fr),'origins',len(o),'missing',miss,'outside',out)

def main():
    g94();g93();s94();pc95();check_sizes()

if __name__=='__main__':
    main()
