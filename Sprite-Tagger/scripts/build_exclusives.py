"""Build 93G and 94S exclusive frame sets for the Sprite Tagger (frames not in 94G).

A frame is included if the census marks it exclusive, or G94_class is 'none'. For 93G,
the fight/blood range 353-376 is also included (94G blanked those slots). Pixels come
from the decoded frame cache (same all.pkl build_tags.py uses, produced from the
93G / 94S disassemblies). Direction comes from the game's animation tables where a
frame appears. Re-running keeps every tag a person set (src 'human' or reviewed true).

Env (defaults are the box paths):
  NHL_ALL_PKL, NHL_CENSUS_CSV, NHL93G_FRAMES_ASM, NHL94S_FRAMES_ASM
"""
import os,sys,csv,json,base64,pickle,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
import anim_tables
import spf_class

ALL=os.environ.get('NHL_ALL_PKL','/workspace/preview_v2/platform_unique/v2/all.pkl')
CENSUS=os.environ.get('NHL_CENSUS_CSV','/workspace/pc-sprite-gaps/tools/sprite-textures/docs/platform-census/frames_matrix.csv')
G93ASM=os.environ.get('NHL93G_FRAMES_ASM','/workspace/NHLPA93Genesis/src/frames93.asm')
S94ASM=os.environ.get('NHL94S_FRAMES_ASM','/workspace/NHL94SNES/src/data/frames94s.asm')

# census category -> class
CLS={'player':'player','celebration':'player','fight':'player','injury':'player','goalie':'goalie','nonplayer':'exclude'}
FIGHT=set(range(353,377))  # 93 fight + blood; 94G these slots are empty
# 93G SPAgready / SPAgready2 unique frames: no exact 94G pixel match (census is fuzzy).
# Add them so all 8 directions show in the exclusives catalog. Pixels come from all.pkl,
# identical to frames/93g.anim.frames.json.
GREADY_93_EXACT={407,410,413,416,419,422,425,428,539,540,541,542,543,544,545,546,547,548,549,550,551,552,553,554}

def select_ids(rows,s,use_fight=False):
    ids=[]
    for r in rows:
        if r['set']!=s:continue
        f=int(r['frame'])
        if r['exclusive']=='True' or r['G94_class']=='none' or (use_fight and f in FIGHT) or (use_fight and f in GREADY_93_EXACT):
            ids.append(f)
    return sorted(set(ids))

def auto_class(r, f=None, anims=None, opaque=None):
    if anims is not None and f is not None:
        got = spf_class.class_from_spf(anims, f, opaque=opaque)
        if got:
            return got
    # gloves on the ice are not a player/goalie sprite
    if (r.get('label') or '').startswith('gloves') or r.get('spf_group')=='gloves':
        return 'exclude',0.9,'SPF gloves (on the ice)'
    c=r.get('category') or ''
    return CLS.get(c.rstrip('?'),'exclude'),0.85 if c else 0.5,'census category %s'%(c or 'none')

def auto_dir(f,strong,weak):
    S,W=strong[f],weak[f]
    if len(S)==1 and not W:
        d=next(iter(S))
        return {'value':DIRS[d],'src':'table','conf':0.95,
                'why':'faces %s: '%DIRS[d]+'; '.join('%s slot %d'%(a,d) for a in S[d])[:200]}
    cand=sorted(set(S)|set(W))
    if not cand:
        return None
    # no shape model on this small exclusive set: leave value unset when several table slots apply
    return {'value':None if len(cand)>1 else DIRS[cand[0]],
            'src':'ambiguous' if len(cand)>1 else 'table',
            'conf':0.4 if len(cand)>1 else 0.8,
            'candidates':[DIRS[d] for d in cand],
            'why':('table slots '+', '.join('%s:%s'%(DIRS[d],'/'.join(sorted(set((S.get(d) or [])+(W.get(d) or [])))[:3])) for d in cand))[:240]}

def auto_orient(a,tr,steps,f):
    OHINT={'SPAfallfwd':['in_between','in_between','face_down','face_down','in_between'],
           'SPAfallback':['in_between','in_between','face_up','face_up','in_between'],
           'SPAffall':['in_between','in_between','face_down'],
           'SPAfinjury':['in_between','face_down','face_down']}
    hint=None
    for an,s in steps.get(f,[]):
        if an in OHINT and s<len(OHINT[an]):hint=(OHINT[an][s],an);break
    m=a!=tr;ys,xs=np.nonzero(m)
    if len(ys)==0:return {'value':None,'src':'shape','conf':0,'why':'empty'}
    h=ys.max()-ys.min()+1;w=xs.max()-xs.min()+1
    if hint:return {'value':hint[0],'src':'table-name','conf':0.7,'why':hint[1]}
    if h>=1.25*w:return {'value':'upright','src':'shape','conf':0.6,'why':'bbox %dx%d (tall)'%(w,h)}
    if w>=1.4*h:return {'value':None,'src':'shape','conf':0.0,'candidates':['face_down','face_up'],'why':'bbox %dx%d (wide: lying, front/back unknown)'%(w,h)}
    return {'value':'in_between','src':'shape','conf':0.3,'why':'bbox %dx%d'%(w,h)}

def build_one(game,key,asm,parse,rows,A,use_fight=False):
    g=GAMES[game];tr=g['transparent']
    ids=select_ids(rows,key,use_fight=use_fight)
    cen={int(r['frame']):r for r in rows if r['set']==key}
    F={f:np.asarray(A[key][f],np.uint8) for f in ids if f in A[key]}
    missing=[f for f in ids if f not in A[key]]
    if missing:print(game,'missing from all.pkl',missing)
    ff={'game':game,'frame_base':g['base'],'transparent':tr,'zones':'../zones/'+g['zones'],
        'note':'Exclusives: frames that do not exist in 94G (census exclusive or G94_class none; 93G also includes fight/blood 353-376, which 94G blanked). Pixel values from the decoded frame cache (all.pkl), itself from the game disassembly. Row-major, base64 of uint8.',
        'frames':{str(f):{'w':int(a.shape[1]),'h':int(a.shape[0]),'b64':base64.b64encode(a.tobytes()).decode()} for f,a in sorted(F.items())}}
    os.makedirs(FRAMES,exist_ok=True);save_json(os.path.join(FRAMES,g['frames']),ff)
    T=parse(asm)
    strong=collections.defaultdict(lambda:collections.defaultdict(list))
    weak=collections.defaultdict(lambda:collections.defaultdict(list))
    steps=collections.defaultdict(list)
    for a,D in T.items():
        per=collections.defaultdict(set)
        for d,lst in D.items():
            for st,f in enumerate(lst):per[f].add(d);steps[f].append((a,st))
        for f,ds in per.items():
            for d in ds:(strong if len(ds)==1 else weak)[f][d].append(a)
    old=load_tags(game) or {'frames':{}}
    anims=spf_class.load_anims(game)
    out={'format':'nhl-sprite-tags','version':1,'game':game,'frame_base':g['base'],
         'zones':'../zones/'+g['zones'],'frames_file':'../frames/'+g['frames'],
         'layers':{
          'class':{'kind':'frame','values':CLASSES,'help':'player, goalie, or exclude (not a player/goalie sprite; hidden by default)'},
          'direction':{'kind':'frame','values':DIRS,'help':'the way the sprite FACES (not the way it moves), on screen: N = slot 0 = up the screen, then clockwise. Table slots from the game animation tables. Frames are stored unflipped.'},
          'orientation':{'kind':'frame','values':ORIENT,'help':'upright; face_down = lying on the front; face_up = lying on the back; in_between = falling / getting up / crouched'},
          'shoulder_patch':{'kind':'region','subzones':['shoulder_patch_L','shoulder_patch_R'],'help':"player's own left/right"},
          'gloves':{'kind':'region','status':'planned'}},
         'subzones':old.get('subzones') or {},
         'frames':{}}
    n=collections.Counter();nd=collections.Counter()
    for f in sorted(F):
        o=old['frames'].get(str(f),{});e={}
        c,cc,cn=auto_class(cen.get(f,{}), f=f, anims=anims, opaque=bool((F[f]!=tr).any()))
        e['class']=o['class'] if is_human(o.get('class')) else {'value':c,'src':'auto','conf':cc,'why':cn}
        C=e['class']['value']
        if C!='exclude':
            D=auto_dir(f,strong,weak)
            if D is None:
                D={'value':None,'src':'none','conf':0,'why':'not in any animation table'}
            e['direction']=o['direction'] if is_human(o.get('direction')) else D
            Ov=auto_orient(F[f],tr,steps,f)
            e['orientation']=o['orientation'] if is_human(o.get('orientation')) else Ov
            nd[e['direction'].get('src')]+=1
        if o.get('regions'):e['regions']=o['regions']
        if o.get('dir_questionable'):e['dir_questionable']=True
        out['frames'][str(f)]=e
        n[e['class']['value']]+=1
    save_json(os.path.join(DATA,g['tags']),out)
    print(game,'frames',len(F),'classes',dict(n),'direction src',dict(nd),'ids',sorted(F))
    return F,out

def main():
    A,_=pickle.load(open(ALL,'rb'))
    rows=list(csv.DictReader(open(CENSUS)))
    build_one('93G','G93',G93ASM,anim_tables.g94,rows,A,use_fight=True)
    build_one('94S','S94',S94ASM,anim_tables.s94,rows,A)

if __name__=='__main__':
    main()
