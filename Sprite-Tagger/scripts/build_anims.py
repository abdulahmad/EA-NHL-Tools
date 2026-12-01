"""Export animation tables for the Sprite Tagger sidebar (SPA sequences with timings, SPF groups).

Reads the same disassembly sources anim_tables.py already uses. Does not read or write tag
files, and does not include ROM or audio data.

Env (defaults are the box paths):
  NHL94G_FRAMES_ASM, NHL95PC_SPATAB_ASM, NHL93G_FRAMES_ASM, NHL94S_FRAMES_ASM
"""
import os,sys,json
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import anim_tables
from common import ROOT,DATA,DIRS

ASMS={
  '94G':{'fn':anim_tables.g94,'spf':True,'base':1,'asm':os.environ.get('NHL94G_FRAMES_ASM','/workspace/NHL94Genesis/src/frames94.asm'),
         'src':'NHL94Genesis src/frames94.asm (disassembly). Times are game ticks; a negative time in the table ends the list and the duration is its absolute value. tick_hz=60 (Genesis).'},
  '95PC':{'fn':anim_tables.pc95,'spf':False,'base':0,'asm':os.environ.get('NHL95PC_SPATAB_ASM','/workspace/NHL95PC/src/dseg02/035_C9078_data_engine_35.asm'),
          'src':'NHL95PC SPAtab in src/dseg02/035_C9078_data_engine_35.asm (disassembly). Times are game ticks; a negative time ends the list and the duration is its absolute value. tick_hz=60 is used as a preview default (PC vblank may differ; use the speed control). No named SPF groups in this table. SPA names are offsets into SPAtab (PCSPA@byte).'},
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

def main():
    os.makedirs(DATA,exist_ok=True)
    for game,cfg in ASMS.items():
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
