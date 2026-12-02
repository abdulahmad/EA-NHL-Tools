"""Build palettes/snes94_guide.json in the style of Abdul's Genesis guide palette.

Locked SNES indices 0, 2, 7, 14 and 15 keep the game colour (identical in all 56 team palettes;
source: setplayercolors.asm SetTeamColors copies Home/AwayUniformPalettes into CGRAM rows 12/13).

Every other index is coloured from Abdul's Genesis guide (palettes/abdul_genesis_fight_psd.json),
not invented: zone_map.json where the SNES -> Genesis mapping is strong or corroborated, and
team-palette / spatial role analysis to group light, medium and dark of the same part (jersey,
pants, socks, helmet, armband/stripes, …). One hue per part; shade steps are brightness of that
hue, so the sprite still looks normally shaded and each zone stays distinct enough to tell apart.

Ambiguous zone_map indices (33, 36, 40, 42, 45) get the closest-role colour from his palettes and
are marked guess. Env: NHL94SNES_DIR (default /workspace/NHL94SNES)."""
import os,sys,json,struct
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import ROOT
SN=os.environ.get('NHL94SNES_DIR','/workspace/NHL94SNES');PALS=os.path.join(SN,'Extracted/data/gfx/Pals')
LOCKED_SRC=('same colour in all 56 Home/AwayUniformPalettes entries '
            '(Extracted/data/gfx/Pals/<team>h.pal, <team>v.pal), copied to CGRAM rows 12/13 by '
            'SetTeamColors in src/routines/setup/setplayercolors.asm')
def rgb(w):return [(w&31)*255//31,((w>>5)&31)*255//31,((w>>10)&31)*255//31]
def main():
    files=sorted(f for f in os.listdir(PALS) if f.endswith(('h.pal','v.pal')) and len(f)<=8)
    P={f[:-4]:[rgb(w) for w in struct.unpack('<16H',open(os.path.join(PALS,f),'rb').read())] for f in files}
    assert len(P)==56,len(P)
    vals=[{tuple(p[i]) for p in P.values()} for i in range(16)]
    locked={i for i in range(16) if len(vals[i])==1}
    assert locked=={0,2,7,14,15},locked
    stock={i:list(next(iter(vals[i]))) for i in locked}
    abdul={int(k):list(v) for k,v in json.load(open(os.path.join(ROOT,'palettes/abdul_genesis_fight_psd.json')))['colours'].items()}
    zm=json.load(open(os.path.join(ROOT,'palettes/zone_map.json')))
    s2g=zm['snes_to_genesis'];amb=set(zm['ambiguous_snes'])
    # Role + shade assignments. Colours are always an RGB from Abdul's Genesis guide, except locked
    # indices which keep the SNES game colour. guess=True only for zone_map-ambiguous indices.
    #   Abdul Genesis: 33 skate (36,36,36); 34 black; 35/36/37 pants dark/med/light greys 72/108/144;
    #   38/39 skin; 40/41 ramp B dark/light greys 180/216; 42 colour C (36,36,252);
    #   43/44/45 jersey med/light/dark blues 108/144/72; 46 stick; 47 shadow.
    asg={
        1: dict(rgb=abdul[33], role='skate blade', shade='dark', part='skate',
                guess=True, genesis_colour=33,
                source='guess: zone_map lists 33 as ambiguous (overlap 0.20 with Genesis 33). Closest role is skate blade: the index is a near-locked light grey in 55/56 team palettes (BOSh is the one darker grey), sits on the skates, and is the most frequent neighbour of the black outline (34). Colour is Abdul Genesis 33 (36,36,36), not the in-game light grey.'),
        3: dict(rgb=abdul[43], role='jersey / sleeves medium', shade='medium', part='jersey / helmet / socks',
                guess=False, genesis_colour=43,
                source='zone_map 35 -> Genesis 43 (jersey medium, overlap corroborated by team colours). Spatially the sleeves and sides of the torso. Same blue as 43; in team palettes 35 equals jersey light (44) in 55/56 cases, so the guide uses the mapped medium step so this zone stays a distinct shade of the jersey hue.'),
        4: dict(rgb=abdul[35], role='pants dark', shade='dark', part='pants',
                guess=True, genesis_colour=35,
                source='guess: zone_map lists 36 as ambiguous (overlap 0.32/0.23/0.21 with Genesis pants 36/37/35; team colours closest to 35 and 34). Role is pants: pixels sit on the hips and legs (median relative y 0.57), and the colour is very dark (equal to black in 27/56 palettes, median luminance 0.004). Closest role colour is Abdul Genesis 35, pants dark (72,72,72). SNES has only this one pants index.'),
        5: dict(rgb=abdul[43], role='socks (jersey hue, medium)', shade='medium', part='jersey / helmet / socks',
                guess=False, genesis_colour=43,
                source='zone_map 37 -> Genesis 43 (jersey medium, overlap corroborated by team colours). Spatially the socks (median relative y 0.70). Genesis paints socks with the jersey indices, so the guide uses that same blue at the medium step; team palettes usually give 37 the jersey-light colour.'),
        6: dict(rgb=abdul[42], role='helmet stripe (colour C)', shade='dark', part='colour C (trim)',
                guess=False, genesis_colour=42,
                source='zone_map 38 -> Genesis 42 (colour C / stripes, strong overlap 0.62). Spatially a stripe on top of the helmet (median relative y 0.22). Colour is Abdul Genesis 42 (36,36,252), a darker step of the jersey blue, so the stripe reads as shading on the helmet.'),
        8: dict(rgb=abdul[40], role='armband / stripes dark (ramp B)', shade='dark', part='armband / stripes (ramp B)',
                guess=True, genesis_colour=40,
                source='guess: zone_map lists 40 as ambiguous (overlap 0.22/0.21/0.16 with Genesis 43/40/44; team colours closest to 40 and 41, ramp B). With 41 and 42 it forms the light/medium/dark bands of the armband and waist stripe (visible as three stacked bands on the back and arm). Closest role colour is Abdul Genesis 40, ramp B dark (180,180,180).'),
        9: dict(rgb=abdul[41], role='armband / stripes light (ramp B)', shade='light', part='armband / stripes (ramp B)',
                guess=False, genesis_colour=41,
                source='zone_map 41 -> Genesis 41 (ramp B light, overlap corroborated by team colours). Spatially the light band of the armband and waist stripe. Colour is Abdul Genesis 41 (216,216,216).'),
        10: dict(rgb=abdul[37], role='armband / stripes medium-dark (ramp B)', shade='medium-dark', part='armband / stripes (ramp B)',
                 guess=True, genesis_colour=37,
                 source='guess: zone_map lists 42 as ambiguous (overlap 0.23/0.17/0.15 with Genesis 42/41/40). Role analysis puts it in the same part as 40 and 41: it is the lowest of the three stacked waist/arm stripe bands. Abdul\'s ramp B only has two greys (180 and 216); the next darker grey in his palette is Genesis 37, pants light (144,144,144), used here as the dark step of the armband so the three bands stay one hue, differentiated by brightness.'),
        11: dict(rgb=abdul[43], role='jersey / helmet medium', shade='medium', part='jersey / helmet / socks',
                 guess=False, genesis_colour=43,
                 source='zone_map 43 -> Genesis 43 (jersey medium, overlap corroborated by team colours). Always the same hue as 44 and darker than 44 in all 56 team palettes (the darker jersey/helmet shade). Colour is Abdul Genesis 43 (108,108,252).'),
        12: dict(rgb=abdul[44], role='jersey / helmet light', shade='light', part='jersey / helmet / socks',
                 guess=False, genesis_colour=44,
                 source='zone_map 44 -> Genesis 44 (jersey light, strong overlap 0.57). Highlights on the helmet and jersey, and the back panel. Colour is Abdul Genesis 44 (144,144,252).'),
        13: dict(rgb=abdul[45], role='jersey / helmet dark', shade='dark', part='jersey / helmet / socks',
                 guess=True, genesis_colour=45,
                 source='guess: zone_map lists 45 as ambiguous (overlap 0.35/0.22/0.12 with Genesis 41/42/43; team colours closest to 44 and 43, the jersey pair). Spatially on the helmet (median relative y 0.26) and a frequent neighbour of the helmet stripe (38). Closest role colour is Abdul Genesis 45, jersey / helmet dark (72,72,252), the dark step of the jersey blue.'),
    }
    roles={0:'transparent (sprite colour 0, never drawn)',2:'black (outline, gloves, boots, eyes on some frames)',
           7:'skin',14:'stick',15:'ice shadow / spray'}
    entries=[]
    for i in range(16):
        e={'index':32+i,'snes_index':i,'locked':i in locked}
        if i==0:
            e.update(rgb=stock[0],role=roles[0],part='transparent',guess=False,source='colour 0 of an SNES sprite palette is transparent')
        elif i in locked:
            e.update(rgb=stock[i],role=roles[i],part=roles[i].split(' ')[0],guess=False,source=LOCKED_SRC)
        else:
            a=asg[i];e.update(rgb=list(a['rgb']),role=a['role'],shade=a['shade'],part=a['part'],
                              guess=a['guess'],genesis_colour=a['genesis_colour'],source=a['source'])
            e['team_colours']=len(vals[i])
            e['zone_map']=s2g[str(32+i)]
        entries.append(e)
    groups=[
        {'part':'jersey / helmet / socks','hue':'blue (Abdul Genesis 45 / 43 / 44)','indices':[45,35,43,37,44],
         'shades':{'45':'dark (guess)','35':'medium','43':'medium','37':'medium (socks)','44':'light'}},
        {'part':'armband / stripes (ramp B)','hue':'grey (Abdul Genesis 37 / 40 / 41)','indices':[42,40,41],
         'shades':{'42':'medium-dark (guess)','40':'dark (guess)','41':'light'}},
        {'part':'colour C (helmet stripe)','hue':'dark blue (Abdul Genesis 42)','indices':[38],
         'shades':{'38':'dark'}},
        {'part':'pants','hue':'grey (Abdul Genesis 35)','indices':[36],'shades':{'36':'dark (guess); only pants index on SNES'}},
        {'part':'skate','hue':'grey (Abdul Genesis 33)','indices':[33],'shades':{'33':'dark (guess)'}},
        {'part':'locked (game colours kept)','hue':'SNES stock','indices':[32,34,39,46,47],
         'shades':{'32':'transparent','34':'black','39':'skin','46':'stick','47':'ice shadow'}},
    ]
    guesses=[e['index'] for e in entries if e.get('guess')]
    out={'format':'nhl-guide-palette','version':2,'game':'94S',
         'name':'NHL 94 SNES guide palette (shaded parts, Abdul Genesis hues)',
         'about':('Guide colours for 94S sprite palette indices (tagger values 32+index), in the style of '
                  "Abdul's Genesis guide: each part (jersey, pants, socks, helmet, armband/stripes) uses one "
                  'hue, with light / medium / dark indices as brightness steps of that hue, so a sprite still '
                  'looks normally shaded and each zone stays distinct enough to tell apart. Locked indices keep '
                  "the SNES game colour. Mapped indices use Abdul's Genesis guide colour via zone_map.json. "
                  'Ambiguous indices use the closest-role colour from his palettes and are marked guess. '
                  'The previous unique-per-index "corrupted" palette is not kept in the picker.'),
         'source':('Abdul Genesis colours: palettes/abdul_genesis_fight_psd.json (from NHL-exclusive-sprites-PC-colors/'
                   'abdul/abdul_expanded.psd). Mapping: palettes/zone_map.json. Locked colours: NHL94SNES '
                   'src/routines/setup/setplayercolors.asm (SetTeamColors), Extracted/data/gfx/Pals/*.pal. '
                   'Roles: team-palette ramps across the 56 uniforms, plus where each index sits on 94S frames '
                   '(frames/94s.anim.frames.json).'),
         'produced_by':'scripts/build_snes_guide.py',
         'locked_snes_indices':sorted(locked),
         'guesses':guesses,
         'shade_groups':groups,
         'colours':{str(e['index']):e['rgb'] for e in entries},
         'entries':entries}
    json.dump(out,open(os.path.join(ROOT,'palettes/snes94_guide.json'),'w'),indent=1)
    print('locked',sorted(locked))
    print('guesses',guesses)
    for e in entries:
        print(e['index'],e['rgb'],e.get('role'),'GUESS' if e.get('guess') else '')
if __name__=='__main__':main()
