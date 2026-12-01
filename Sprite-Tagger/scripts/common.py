"""Shared helpers: paths, the tag-file and frame-file formats, run-length pixel regions."""
import os,json,base64,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE)
DATA=os.path.join(ROOT,'data');FRAMES=os.path.join(ROOT,'frames');ZONES=os.path.join(ROOT,'zones')
GAMES={'94G':{'tags':'94g.tags.json','frames':'94g.frames.json','zones':'genesis94.json','base':1,'transparent':0},
       '95PC':{'tags':'95pc.tags.json','frames':'95pc.frames.json','zones':'pc95.json','base':0,'transparent':255},
       '93G':{'tags':'93g.tags.json','frames':'93g.frames.json','zones':'genesis94.json','base':1,'transparent':0},
       '94S':{'tags':'94s.tags.json','frames':'94s.frames.json','zones':'snes94.json','base':1,'transparent':0}}
DIRS=['N','NE','E','SE','S','SW','W','NW']
ORIENT=['upright','face_down','face_up','in_between']
CLASSES=['player','goalie','exclude']

def load_tags(game):
    p=os.path.join(DATA,GAMES[game]['tags'])
    return json.load(open(p)) if os.path.exists(p) else None
def _norm(x):
    if isinstance(x,float) and x.is_integer():return int(x)          # match the browser's JSON output (1.0 -> 1)
    if isinstance(x,dict):return {k:_norm(v) for k,v in x.items()}
    if isinstance(x,list):return [_norm(v) for v in x]
    return x
def save_json(path,d):
    s=json.dumps(_norm(d),indent=1,sort_keys=False,ensure_ascii=False)
    open(path,'w',newline='\n',encoding='utf-8').write(s+'\n')
def load_frames(game):
    d=json.load(open(os.path.join(FRAMES,GAMES[game]['frames'])))
    out={}
    for k,v in d['frames'].items():
        out[int(k)]=np.frombuffer(base64.b64decode(v['b64']),np.uint8).reshape(v['h'],v['w'])
    return out
def runs_encode(mask):
    """mask (h,w) bool -> [[start,length],...] over row-major pixel order (y*w+x)."""
    f=mask.ravel().astype(np.int8);d=np.diff(np.concatenate([[0],f,[0]]))
    s=np.nonzero(d==1)[0];e=np.nonzero(d==-1)[0]
    return [[int(a),int(b-a)] for a,b in zip(s,e)]
def runs_decode(runs,h,w):
    m=np.zeros(h*w,bool)
    for a,n in runs:m[a:a+n]=True
    return m.reshape(h,w)
def is_human(t):
    return isinstance(t,dict) and (t.get('src')=='human' or t.get('reviewed'))
