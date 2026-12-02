"""Export animation tables for the Sprite Tagger sidebar (SPA sequences with timings, SPF groups).

Reads the same disassembly sources anim_tables.py already uses. Does not read or write tag
files, and does not include ROM or audio data.

Env (defaults are the box paths):
  NHL94G_FRAMES_ASM, NHL95PC_SPATAB_ASM, NHL93G_FRAMES_ASM, NHL94S_FRAMES_ASM
"""
import re,os,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import anim_tables
from common import ROOT,DATA,DIRS

ASMS={
  '94G':{'fn':anim_tables.g94,'spf':True,'base':1,'asm':os.environ.get('NHL94G_FRAMES_ASM','/workspace/NHL94Genesis/src/frames94.asm'),
         'src':'NHL94Genesis src/frames94.asm (disassembly). Times are game ticks; a negative time in the table ends the list and the duration is its absolute value. tick_hz=60 (Genesis).'},
  '95PC':{'fn':anim_tables.pc95,'spf':False,'base':0,'studio':os.environ.get('NHL9X_FRAMES95PC_ASM','/workspace/NHL9XStudio/data/frames95pc.asm'),'asm':os.environ.get('NHL95PC_SPATAB_ASM','/workspace/NHL95PC/src/dseg02/035_C9078_data_engine_35.asm'),
          'src':'NHL95PC SPAtab in src/dseg02/035_C9078_data_engine_35.asm (disassembly). Times are game ticks; a negative time ends the list and the duration is its absolute value. tick_hz=60 is used as a preview default (PC vblank may differ; use the speed control). SPA ids are offsets into SPAtab (PCSPA@byte). SPF group names and SPA display names (alias) come from NHL9XStudio data/frames95pc.asm (names from the C strings in HOCKEY.EXE at 0x109030; its SPF symbols are 1-based, so start = symbol - 1 here).'},
  '93G':{'fn':anim_tables.g94,'spf':True,'base':1,'asm':os.environ.get('NHL93G_FRAMES_ASM','/workspace/NHLPA93Genesis/src/frames93.asm'),
         'src':'NHLPA93Genesis src/frames93.asm (disassembly). Times are game ticks; a negative time ends the list and the duration is its absolute value. tick_hz=60 (Genesis).'},
  '94S':{'fn':anim_tables.s94,'spf':True,'base':1,'asm':os.environ.get('NHL94S_FRAMES_ASM','/workspace/NHL94SNES/src/data/frames94s.asm'),
         'src':'NHL94SNES src/data/frames94s.asm (disassembly). Times are game ticks; a negative time ends the list and the duration is its absolute value. tick_hz=60 (SNES). A direction slot that points at another SPA is stored as an empty list.'},
}
OUT={'94G':'anims_94g.json','95PC':'anims_95pc.json','93G':'anims_93g.json','94S':'anims_94s.json'}

def pack(T):
    anims=[]
    for name,D in T.items():
        dirs={}
        for d,lst in D.items():
            if not lst:
                dirs[str(int(d))]={'f':[],'t':[]}
                continue
            fs,ts=[],[]
            for step in lst:
                fs.append(int(step['frame']));ts.append(int(step['time']))
            dirs[str(int(d))]={'f':fs,'t':ts}
        anims.append({'name':name,'dirs':dirs})
    return anims

def studio_pc(path):
    """NHL9XStudio frames95pc.asm: SPF groups (0-based, SPFlimit is the end marker) and SPA names by byte offset."""
    spf=anim_tables.spf_ranges(path)
    lim=[s['start'] for s in spf if s['name']=='SPFlimit']
    spf=[s for s in spf if s['name']!='SPFlimit']
    for i,s in enumerate(spf):
        s['start']-=1
        s['end']=(spf[i+1]['start']-1 if i+1<len(spf) else (lim[0]-1 if lim else None))
        if i+1<len(spf):s['end']=spf[i+1]['start']-2
        elif lim:s['end']=lim[0]-2
    # SPA names: NHL9XStudio rewrites each SPA header Genesis-style (8 byte offsets + a flag word), so its
    # offsets differ from HOCKEY.EXE SPAtab (8 word offsets, flag in bit 15). Match the k-th Studio SPA to
    # the k-th SPAtab SPA and keep the name only when every direction's frame list agrees (Studio = game + 1).
    spas=[];cur=None
    for l in open(path,encoding='latin1').read().splitlines():
        m=re.match(r'^(SPA\w+)\s*=\s*\*-SPAlist',l)
        if m:cur=[m[1],[]];spas.append(cur);continue
        m=re.match(r'^\s*dc\.w\s+(.*)',l)
        if m and cur:cur[1]+=[int(x) for x in m[1].split(';')[0].split(',') if x.strip()]
    names=[]
    for n,w in spas:
        dirs={}
        for d in range(8):
            q=w[d]//2;fs=[]
            while q+1<len(w):
                fs.append(w[q]-1);q+=2
                if w[q-1]<0:break
            dirs[d]=fs
        names.append((n,dirs))
    return spf,names

def main():
    os.makedirs(DATA,exist_ok=True)
    only=set(sys.argv[1:])
    for game,cfg in ASMS.items():
        if only and game not in only:continue
        path=cfg['asm']
        T=cfg['fn'](path,timed=True)
        anims=pack(T)
        used=set()
        for a in anims:
            for seq in a['dirs'].values():
                used.update(seq['f'])
        spf=[]
        if cfg['spf']:
            spf=anim_tables.spf_ranges(path)
            if spf and spf[-1]['end'] is None:
                spf[-1]['end']=max([spf[-1]['start']]+list(used))
        if cfg.get('studio') and os.path.exists(cfg['studio']):
            spf,names=studio_pc(cfg['studio'])
            bad=[]
            for k,a in enumerate(anims):
                if k>=len(names):break
                n,dirs=names[k]
                if all(a['dirs'].get(str(d),{}).get('f',[])==dirs[d] or not a['dirs'].get(str(d),{}).get('f') for d in range(8)):a['alias']=n
                else:bad.append((a['name'],n))
            if bad:print('  SPA name not used (frame lists differ):',bad[:8],len(bad))
            if len(names)!=len(anims):print('  SPA count differs: Studio',len(names),'SPAtab',len(anims))
            print('  95PC from NHL9XStudio: spf',len(spf),'SPA names',sum(1 for a in anims if 'alias' in a),'of',len(anims))
        out={'game':game,'frame_base':cfg['base'],'dirs':DIRS,'tick_hz':60,'source':cfg['src'],
             'spf':spf,'anims':anims,'note':'Derived from the game disassembly animation tables. No ROM or audio is included.'}
        dest=os.path.join(DATA,OUT[game])
        with open(dest,'w') as f:json.dump(out,f,separators=(',',':'))
        f.write=None
        # coverage
        nstep=sum(len(s['f']) for a in anims for s in a['dirs'].values())
        print(game,'anims',len(anims),'spf',len(spf),'frames_in_tables',len(used),'steps',nstep,'bytes',os.path.getsize(dest))
        if spf:
            print('  first/last SPF',spf[0],spf[-1])

if __name__=='__main__':
    main()
