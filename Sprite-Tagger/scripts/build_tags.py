"""Build (or refresh) the auto tags: data/94g.tags.json and data/95pc.tags.json, plus frames/*.frames.json.

Inputs (set the env vars to your own copies; defaults are the box paths):
  NHL_ALL_PKL      decoded frame cache all.pkl {'G94':{frame:2D}, 'PC':{key:2D}} (PC key = PC frame + 1)
  NHL_CENSUS_CSV   frames_matrix.csv from the platform census (category per frame, PC->94G matches)
  NHL94G_FRAMES_ASM  NHL94Genesis src/frames94.asm
  NHL95PC_SPA_ASM    NHL95PC src/dseg02/035_C9078_data_engine_35.asm

Re-running keeps every tag a person set (src 'human' or reviewed true) and only refreshes auto tags.
Class values marked reviewed are never overwritten. 93G/94S exclusives are built by scripts/build_exclusives.py."""
import os,sys,json,csv,base64,pickle,collections,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
import anim_tables
import spf_class
from scipy.ndimage import zoom,label
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_predict

ALL=os.environ.get('NHL_ALL_PKL','/workspace/preview_v2/platform_unique/v2/all.pkl')
CENSUS=os.environ.get('NHL_CENSUS_CSV','/workspace/preview_v2/platform_unique/v2/frames_matrix.csv')
G94ASM=os.environ.get('NHL94G_FRAMES_ASM','/workspace/NHL94Genesis/src/frames94.asm')
PCASM=os.environ.get('NHL95PC_SPA_ASM','/workspace/NHL95PC/src/dseg02/035_C9078_data_engine_35.asm')

# feature groups (palette values) used by the facing model
FG={'94G':{'black':[34],'skin':[38,39],'jersey':[43,44,45],'pants':[35,36,37],'trim':[40,41,42],'stick':[46]},
    '95PC':{'black':[0],'skin':[133,134,140],'jersey':list(range(144,177)),'pants':list(range(177,181)),
            'helmet':[190,191],'socks':list(range(181,190)),'stick':[136]}}

# 94G class from the SPF groups in frames94.asm (frames numbered from 1)
def g94_class(f,cen):
    if f==353 or 384<=f<=406 or 563<=f<=576 or 653<=f<=657:return 'exclude',0.95,'SPF group: gloves / arrow / pads / replay / puck / goal / siren / glass'
    if 407<=f<=562:return 'goalie',0.95,'SPF group SPFGoalie..SPFgready (407-562)'
    if 658<=f<=713:return 'goalie',0.8,'after SPFghighr (658); goalie saves and stick slams (census: goalie)'
    if f<=383 or 577<=f<=652:return 'player',0.95,'SPF player group (%s)'%cen.get(f,{}).get('category','')
    c=cen.get(f,{}).get('category','');return CLS.get(c.rstrip('?'),'exclude'),0.6,'census category %s'%c
CLS={'player':'player','celebration':'player','fight':'player','injury':'player','goalie':'goalie','nonplayer':'exclude'}

# orientation hints from animation names (94G). step index in the per-direction list -> orientation
OHINT={'SPAfallfwd':['in_between','in_between','face_down','face_down','in_between'],
       'SPAfallback':['in_between','in_between','face_up','face_up','in_between'],
       'SPAflip':['in_between']*8,'SPAflail':['in_between']*8}

def feat(a,game,tr):
    m=a!=tr;ys,xs=np.nonzero(m)
    if len(ys)==0:return None
    a=a[ys.min():ys.max()+1,xs.min():xs.max()+1];h,w=a.shape
    def rs(x):return zoom(x.astype(float),(12/h,10/w),order=1).ravel()
    v=[rs(a!=tr)]+[rs(np.isin(a,g)) for g in FG[game].values()]
    return np.concatenate(v+[[w/h,h/40,w/40]])

def main():
    A,_=pickle.load(open(ALL,'rb'))
    rows=list(csv.DictReader(open(CENSUS)))
    cen={'94G':{int(r['frame']):r for r in rows if r['set']=='G94'},
         '95PC':{int(r['frame'])-1:r for r in rows if r['set']=='PC'}}
    T={'94G':anim_tables.g94(G94ASM),'95PC':anim_tables.pc95(PCASM)}
    frames={'94G':{f:np.asarray(a,np.uint8) for f,a in A['G94'].items()},
            '95PC':{f-1:np.asarray(a,np.uint8) for f,a in A['PC'].items()}}
    # PC table name hints through the 94G match (PC frame n <-> 94G frame)
    stats={}
    for game in('94G','95PC'):
        g=GAMES[game];tr=g['transparent'];F=frames[game]
        # frame file
        ff={'game':game,'frame_base':g['base'],'transparent':tr,'zones':'../zones/'+g['zones'],
            'note':'Pixel values per frame, row-major, base64 of uint8; decoded from the game files by build_tags.py.',
            'frames':{str(f):{'w':int(a.shape[1]),'h':int(a.shape[0]),'b64':base64.b64encode(a.tobytes()).decode()} for f,a in sorted(F.items())}}
        os.makedirs(FRAMES,exist_ok=True);save_json(os.path.join(FRAMES,g['frames']),ff)
        old=load_tags(game) or {'frames':{}}
        # ---- class (from the SPF group; never used to overwrite a human tag later)
        anims = spf_class.load_anims(game)
        cls={}
        for f in F:
            opaque = bool((F[f]!=tr).any())
            got = spf_class.class_from_spf(anims, f, opaque=opaque)
            if got:
                cls[f]=got
            elif game=='94G':
                cls[f]=g94_class(f,cen[game])
            else:
                c=cen[game].get(f,{}).get('category','');q=c.endswith('?')
                cls[f]=(CLS.get(c.rstrip('?'),'exclude'),0.5 if q else 0.85,'census category %s'%(c or 'none'))
                if not opaque:cls[f]=('exclude',0.99,'empty frame')
        # ---- direction votes from the tables
        FD=anim_tables.frame_dirs(T[game])
        strong=collections.defaultdict(lambda:collections.defaultdict(list));weak=collections.defaultdict(lambda:collections.defaultdict(list))
        steps={}
        for a,D in T[game].items():
            per=collections.defaultdict(set)
            for d,lst in D.items():
                for st,f in enumerate(lst):per[f].add(d);steps.setdefault(f,[]).append((a,st))
            for f,ds in per.items():
                for d in ds:(strong if len(ds)==1 else weak)[f][d].append(a)
        def cur_cls(f):
            o=old['frames'].get(str(f),{}).get('class')
            return o['value'] if is_human(o) else cls[f][0]
        # ---- facing model per class, trained on frames whose table direction is unique and agreed
        model={};cv={}
        for c in('player','goalie'):
            X,Y,K=[],[],[]
            for f in F:
                if cur_cls(f)!=c:continue
                o=old['frames'].get(str(f),{}).get('direction')
                if is_human(o) and o.get('value') in DIRS:d=DIRS.index(o['value'])
                elif len(strong[f])==1 and not weak[f]:d=next(iter(strong[f]))
                else:continue
                v=feat(F[f],game,tr)
                if v is not None:X.append(v);Y.append(d);K.append(f)
            X=np.array(X);Y=np.array(Y)
            rf=RandomForestClassifier(300,random_state=0,min_samples_leaf=1)
            p=cross_val_predict(rf,X,Y,cv=5);dd=np.minimum((p-Y)%8,(Y-p)%8);cv[c]={'exact':int((dd==0).sum()),'within_one_step':int((dd<=1).sum()),'n':len(Y)}
            model[c]=rf.fit(X,Y)
        # ---- per frame tags
        out={'format':'nhl-sprite-tags','version':1,'game':game,'frame_base':g['base'],
             'zones':'../zones/'+g['zones'],'frames_file':'../frames/'+g['frames'],
             'layers':{
              'class':{'kind':'frame','values':CLASSES,'help':'player, goalie, or exclude (not a player/goalie sprite; hidden by default)'},
              'direction':{'kind':'frame','values':DIRS,'help':'the way the sprite FACES (not the way it moves), on screen: N = slot 0 = up the screen, then clockwise. The game picks the table slot from facedir (logic94.asm), so a table slot is a facing; frames are stored unflipped (right-handed players are drawn mirrored, slot (8-d)&7)'},
              'orientation':{'kind':'frame','values':ORIENT,'help':'upright; face_down = lying on the front; face_up = lying on the back; in_between = falling / getting up / crouched'},
              'shoulder_patch':{'kind':'region','subzones':['shoulder_patch_L','shoulder_patch_R'],'help':"player's own left/right"},
              'gloves':{'kind':'region','status':'planned'}},
             'subzones':old.get('subzones') or {},
             'frames':{}}
        if game=='95PC':
            out['subzones'].setdefault('shoulder_patch_L',{'parent':[160],'label':"shoulder patch, player's left",'rgb':[160,64,255],'src':'auto'})
            out['subzones'].setdefault('shoulder_patch_R',{'parent':[160],'label':"shoulder patch, player's right",'rgb':[0,255,255],'src':'auto'})
        st=collections.Counter();amb=[]
        for f in sorted(F):
            o=old['frames'].get(str(f),{});e={}
            c,cc,cn=cls[f];e['class']=o['class'] if is_human(o.get('class')) else {'value':c,'src':'auto','conf':cc,'why':cn}
            C=e['class']['value']
            if C!='exclude':
                S=strong[f];W=weak[f];v=feat(F[f],game,tr)
                pr=model[C].predict_proba([v])[0];cl=list(model[C].classes_)
                P={DIRS[d]:round(float(pr[cl.index(d)]),2) for d in cl}
                if len(S)==1 and not W:
                    d=next(iter(S));D={'value':DIRS[d],'src':'table','conf':0.95,'why':'faces %s: '%DIRS[d]+'; '.join('%s slot %d'%(a,d) for a in S[d])[:200]}
                    if P.get(DIRS[d],0)<0.2:D['conf']=0.7;D['why']+=' (shape model disagrees: %s)'%max(P,key=P.get)
                    st['table']+=1
                else:
                    cand=sorted(set(S)|set(W)) or list(range(8))
                    best=max(cand,key=lambda d:P.get(DIRS[d],0));pb=P.get(DIRS[best],0)
                    tot=sum(P.get(DIRS[d],0) for d in cand) or 1
                    src='ambiguous' if (S or W) else 'model'
                    D={'value':DIRS[best],'src':src,'conf':round(min(0.9,pb/tot)*(0.8 if src=='ambiguous' else 0.6),2),
                       'candidates':[DIRS[d] for d in cand],
                       'why':('table slots '+', '.join('%s:%s'%(DIRS[d],'/'.join(sorted(set((S.get(d) or [])+(W.get(d) or [])))[:3])) for d in cand))[:240] if (S or W) else 'not in any animation table; shape model'}
                    st[src]+=1
                    if src=='ambiguous':amb.append(f)
                D['model']=P
                e['direction']=o['direction'] if is_human(o.get('direction')) else D
                # orientation
                hint=None
                for a,s in steps.get(f,[]):
                    if a in OHINT and s<len(OHINT[a]):hint=(OHINT[a][s],a);break
                if hint is None and game=='95PC':
                    r=cen[game].get(f,{})
                    if r.get('G94_class')=='match':
                        for a,s in steps_g94.get(int(r['G94_best']),[]):
                            if a in OHINT and s<len(OHINT[a]):hint=(OHINT[a][s],'94G '+a+' via census match');break
                m=F[f]!=tr;ys,xs=np.nonzero(m);h=ys.max()-ys.min()+1;w=xs.max()-xs.min()+1
                if hint:Ov={'value':hint[0],'src':'table-name','conf':0.7,'why':hint[1]}
                elif h>=1.25*w:Ov={'value':'upright','src':'shape','conf':0.6,'why':'bbox %dx%d (tall)'%(w,h)}
                elif w>=1.4*h:Ov={'value':None,'src':'shape','conf':0.0,'candidates':['face_down','face_up'],'why':'bbox %dx%d (wide: lying, front/back unknown)'%(w,h)}
                else:Ov={'value':'in_between','src':'shape','conf':0.3,'why':'bbox %dx%d'%(w,h)}
                e['orientation']=o['orientation'] if is_human(o.get('orientation')) else Ov
            # keep human regions; auto regions are rewritten by subdivide.py
            if o.get('regions'):e['regions']=o['regions']
            if o.get('dir_questionable'):e['dir_questionable']=True
            out['frames'][str(f)]=e
        if game=='94G':steps_g94=steps
        save_json(os.path.join(DATA,g['tags']),out)
        n=collections.Counter(e['class']['value'] for e in out['frames'].values())
        dc=collections.Counter((e['class']['value'],e['direction']['value']) for e in out['frames'].values() if 'direction' in e)
        stats[game]={'classes':dict(n),'direction_src':dict(st),'cv':cv,'ambiguous':amb,
                     'per_dir':{c:{d:dc[(c,d)] for d in DIRS} for c in('player','goalie')}}
        print(game,json.dumps({k:v for k,v in stats[game].items() if k!='ambiguous'}),'\n ambiguous',len(amb),amb)
    json.dump(stats,open(os.path.join(DATA,'build_stats.json'),'w'),indent=1)
steps_g94={}
if __name__=='__main__':main()
