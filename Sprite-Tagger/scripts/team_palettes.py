"""Team jersey palettes for the tool's Colours menu: palettes/teams_94g.json and palettes/teams_95pc.json.

94G: read the way the native C port reads them (NHL94Genesis-C-Port src/rosters.c rosters_read):
  b = TeamList[t] (long at 0x30E + 4t); home = 16 words at b + word(b+2), away = the next 16.
  setplayercolors (src/setup.c) loads home into CRAM line 2 and away into line 3; player and goalie sprites use
  index 0-15 of that line, i.e. 94G frame value 32+k shows colour k. Values outside 33-47 keep the guide colours.
  Genesis words 0BGR -> RGB with the console's levels 0,52,87,116,144,172,206,255.
  Input: NHL94G_ROM (default: the disassembly's own build, NHL94Genesis/output/nhl94.bin).
95 PC: the native C port is 94 Genesis only and has no PC palettes, so these come from the 95 PC game files
  (NHL95_DIR: HOMEPALS.BIN, AWAYPALS.BIN, RINKPAL.QFS), mapped as in NHL-exclusive-sprites-PC-colors/PALETTE95.md:
  each 448-byte team record = 64 colours + a 256-byte map sprite index -> slot; slot >= 128 = the record's colour
  slot-128, slot < 128 = the rink palette. Index 255 = transparent."""
import os,sys,json,struct,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import *
ROM=os.environ.get('NHL94G_ROM','/workspace/NHL94Genesis/output/nhl94.bin')
D95=os.environ.get('NHL95_DIR','/workspace/nhl95iso/iso')
EX=os.path.join(os.path.dirname(ROOT),'NHL-exclusive-sprites-PC-colors','tools')
LV=[0,52,87,116,144,172,206,255]
T94=['ANH','BOS','BUF','CGY','CHI','DAL','DET','EDM','FLA','HFD','LA','MTL','NJ','NYI','NYR','OTW','PHI','PIT','QUE','SJ','STL','TB','TOR','VAN','WSH','WPG','ASE','ASW']
T95=['BOS','BUF','CGY','CHI','DET','EDM','HFD','LA','MIN','MTL','NJ','NYI','NYR','OTT','PHI','PIT','QUE','STL','SJ','TB','TOR','VAN','WSH','WPG','ANA','FLA','ASW','ASE']  # PAL-To-ACT binToAct.js teamName95
def g2rgb(w):return [LV[(w>>1)&7],LV[(w>>5)&7],LV[(w>>9)&7]]
def g94():
    r=open(ROM,'rb').read();be16=lambda a:struct.unpack('>H',r[a:a+2])[0];be32=lambda a:struct.unpack('>I',r[a:a+4])[0]
    out={}
    for t,n in enumerate(T94):
        b=be32(0x30E+4*t);p=b+be16(b+2)
        out[n]={'home':[g2rgb(be16(p+2*k)) for k in range(16)],'away':[g2rgb(be16(p+32+2*k)) for k in range(16)],
                'home_words':['%04X'%be16(p+2*k) for k in range(16)],'away_words':['%04X'%be16(p+32+2*k) for k in range(16)]}
    return {'game':'94G','applies_to':'frame value 32+k gets colour k (CRAM line 2 home, line 3 away); other values keep the guide colours',
            'source':'TeamList records as read by NHL94Genesis-C-Port src/rosters.c (home = colours[0], away = colours[1])','teams':out}
def pc95():
    sys.path.insert(0,EX);import refpack,ppv95
    b=open(os.path.join(D95,'RINKPAL.QFS'),'rb').read()
    if b[:4]!=b'SHPI':b=refpack.unpack(b)
    rink=np.frombuffer(ppv95.parse(b)['pics'][0]['raw'][16:16+768],np.uint8).reshape(256,3).astype(int)*4
    def recs(f):
        d=open(os.path.join(D95,f),'rb').read();return [(np.frombuffer(d[i*448:i*448+192],np.uint8).reshape(64,3).astype(int)*4,np.frombuffer(d[i*448+192:i*448+448],np.uint8).astype(int)) for i in range(len(d)//448)]
    H,A=recs('HOMEPALS.BIN'),recs('AWAYPALS.BIN');out={}
    def full(rec):
        c,m=rec;p=[]
        for i in range(256):
            v=int(m[i]);p.append([int(x) for x in (c[v-128] if v>=128 else rink[v])])
        return p
    for i,n in enumerate(T95):out[n]={'home':full(H[i]),'away':full(A[i])}
    return {'game':'95PC','applies_to':'95 PC sprite index i gets the colour of the game slot its team map sends it to (index 255 transparent)',
            'source':'95 PC game files HOMEPALS.BIN / AWAYPALS.BIN / RINKPAL.QFS (the 94 Genesis C port has no PC palettes)','teams':out}
def pc_to_genesis():
    sys.path.insert(0,os.path.join(os.path.dirname(EX),'pc_to_genesis_backport','code'));import direct_map
    return {'note':'95 PC sprite index -> 94G palette value (-1 = no mapping), from pc_to_genesis_backport/code/direct_map.py (the approved zone -> ramp table). Used to show 95 PC frames in Genesis palettes.',
            'map':[int(x) for x in direct_map.G]}
if __name__=='__main__':
    save_json(os.path.join(ROOT,'palettes','pc_to_genesis_map.json'),pc_to_genesis())
    os.makedirs(os.path.join(ROOT,'palettes'),exist_ok=True)
    a=g94();save_json(os.path.join(ROOT,'palettes','teams_94g.json'),a);print('94G',len(a['teams']),a['teams']['TOR']['home_words'])
    b=pc95();save_json(os.path.join(ROOT,'palettes','teams_95pc.json'),b);print('95PC',len(b['teams']),b['teams']['TOR']['home'][160:168])
