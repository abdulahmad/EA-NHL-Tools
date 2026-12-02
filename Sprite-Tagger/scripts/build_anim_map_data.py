"""Support data for the Animation Map view (does not read or write tag or zones files).

Writes:
  frames/93g.anim.frames.json  every 93G frame (1..649), so 93G animations preview in full
  frames/94s.anim.frames.json  every 94S frame (1..976), likewise for 94S
     (the tagger's 93g/94s frame files only hold the exclusives; 94G and 95 PC frame
      files already hold every frame)
  data/frame_matches.json      census frame matches between 93G, 94G, 94S and 95 PC,
                               used only to rank candidate animations

Pixels come from the decoded frame cache (all.pkl, from the game disassemblies), the
same cache build_exclusives.py uses. Matches come from the platform census
(frames_matrix.csv; PC numbers 0-based).

Env: NHL_ALL_PKL, NHL_CENSUS_CSV
"""
import os,sys,csv,json,base64,pickle,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import DATA,FRAMES,save_json

ALL=os.environ.get('NHL_ALL_PKL','/workspace/preview_v2/platform_unique/v2/all.pkl')
CENSUS=os.environ.get('NHL_CENSUS_CSV','/workspace/pc-sprite-gaps/tools/sprite-textures/docs/platform-census/frames_matrix.csv')
SETS={'93G':'G93','94G':'G94','94S':'S94','95PC':'PC'}

def frames_file(game,key,zones,out):
    A,_=pickle.load(open(ALL,'rb'))
    F={f:np.asarray(a,np.uint8) for f,a in A[key].items()}
    ff={'game':game,'frame_base':1,'transparent':0,'zones':'../zones/'+zones,
        'note':'Every %s frame, for the Animation Map previews only (the tagger set for %s is the exclusives file). Pixel values from the decoded frame cache (all.pkl), itself from the game disassembly. Row-major, base64 of uint8.'%(game,game),
        'frames':{str(f):{'w':int(a.shape[1]),'h':int(a.shape[0]),'b64':base64.b64encode(a.tobytes()).decode()} for f,a in sorted(F.items())}}
    with open(os.path.join(FRAMES,out),'w') as fh:json.dump(ff,fh,separators=(',',':'))
    print(out,len(F),'frames',os.path.getsize(os.path.join(FRAMES,out)),'bytes')

def matches():
    rows=list(csv.DictReader(open(CENSUS)))
    out={'format':'nhl-frame-matches','version':1,
         'about':"Census frame matches between games: games[A][B][frame of A] = [frame of B, score, mirrored]. Only census class 'match' is kept. Used by the Animation Map to rank candidate animations; it never creates a link by itself.",
         'source':'tools/sprite-textures/docs/platform-census/frames_matrix.csv (95 PC numbers 0-based, console numbers 1-based)',
         'games':{g:{h:{} for h in SETS if h!=g} for g in SETS}}
    inv={v:k for k,v in SETS.items()}
    for r in rows:
        g=inv.get(r['set'])
        if not g:continue
        for h,code in SETS.items():
            if h==g:continue
            if r.get(code+'_class')=='match' and r.get(code+'_best'):
                out['games'][g][h][r['frame']]=[int(r[code+'_best']),round(float(r[code+'_score'] or 0),3),1 if r[code+'_mirror']=='True' else 0]
    p=os.path.join(DATA,'frame_matches.json')
    with open(p,'w') as fh:json.dump(out,fh,separators=(',',':'))
    print('frame_matches.json',{g:{h:len(v) for h,v in d.items()} for g,d in out['games'].items()},os.path.getsize(p),'bytes')

if __name__=='__main__':
    frames_file('93G','G93','genesis94.json','93g.anim.frames.json')
    frames_file('94S','S94','snes94.json','94s.anim.frames.json')
    matches()
