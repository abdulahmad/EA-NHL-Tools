"""Write zones/genesis94.json, zones/pc95.json and the zones/snes94.json stub.

Genesis: one entry per palette value a 94G sprite pixel can hold. Player and goalie sprites use palette line 2
(values 32-47 = index 0-15 of line 2); a few frames also use line 0/1 colours (ice chips, blood, objects).
PC: one entry per 95 PC sprite index 0-255 (names from NHL-exclusive-sprites-PC-colors/status/abdul_palette_indices.csv,
roles from status/palette95_indices.csv). Display colours are Abdul's guide palettes (Genesis: tools/zones.py,
PC: abdul/act/abdul_palette_complete.act)."""
import os,sys,json,csv
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.path.dirname(HERE);REPO=os.path.dirname(ROOT)
EX=os.path.join(REPO,'NHL-exclusive-sprites-PC-colors')
sys.path.insert(0,os.path.join(EX,'tools'))
import zones as Zp
OUT=os.path.join(ROOT,'zones')

def genesis():
    names={33:('blade','skate blade'),34:('black','black: outline, gloves, boots, eyes on some frames'),
      35:('pants_dark','pants dark (team colour A ramp)'),36:('pants_med','pants medium (team colour A ramp)'),
      37:('pants_light','pants light (team colour A ramp)'),38:('skin_light','skin light'),39:('skin_dark','skin dark'),
      40:('ramp_b_dark','ramp B dark (stripes, trim)'),41:('ramp_b_light','ramp B light (stripes, trim)'),
      42:('colour_c','colour C (stripes, trim)'),43:('jersey_med','jersey / helmet / socks medium'),
      44:('jersey_light','jersey / helmet / socks light'),45:('jersey_dark','jersey / helmet / socks dark (also the eyes)'),
      46:('stick','stick'),47:('shadow','ice shadow / spray')}
    groups={'blade':'equipment','black':'outline','pants_dark':'pants','pants_med':'pants','pants_light':'pants',
      'skin_light':'skin','skin_dark':'skin','ramp_b_dark':'trim','ramp_b_light':'trim','colour_c':'trim',
      'jersey_med':'jersey','jersey_light':'jersey','jersey_dark':'jersey','stick':'equipment','shadow':'shadow'}
    E=[{'index':0,'id':'transparent','name':'transparent (not drawn)','group':'transparent','rgb':[128,128,128]}]
    for v in range(33,48):
        i,n=names[v];E.append({'index':v,'id':i,'name':n,'group':groups[i],'line':2,'line_index':v-32,'rgb':list(Zp.Z[v-32][1])})
    for v,(n,c) in sorted(Zp.BLOOD.items()):
        line,li=divmod(v,16)
        E.append({'index':v,'id':'line%d_%d'%(line,li),'name':n,'group':'extra','line':line,'line_index':li,'rgb':list(c)})
    return {'game':'94G','palette':'Genesis CRAM, 4 lines x 16; sprite pixels store line*16+index',
            'transparent':0,'source':'Genesis line-2 meanings as used by pc_to_genesis_backport; colours = tools/zones.py guide palette',
            'entries':E}

def pc():
    rgb=list(open(os.path.join(EX,'abdul','act','abdul_palette_complete.act'),'rb').read()[:768])
    names={int(r['index']):r for r in csv.DictReader(open(os.path.join(EX,'status','abdul_palette_indices.csv')))}
    roles={int(r['sprite_index']):r for r in csv.DictReader(open(os.path.join(EX,'status','palette95_indices.csv')))}
    def grp(i,n):
        if i==255:return 'transparent'
        if 144<=i<=158:return 'arm'
        if 159<=i<=163:return 'yoke'
        if 165<=i<=176:return 'jersey'
        if 177<=i<=180:return 'pants'
        if 181<=i<=189:return 'socks'
        if 190<=i<=191:return 'helmet'
        if 192<=i<=254:return 'crest'
        if 'skin' in n or i in(133,134,140):return 'skin'
        if 'shadow' in n:return 'shadow'
        if 'blade' in n:return 'equipment'
        if i==0:return 'outline'
        return 'rink/other'
    E=[]
    for i in range(256):
        r=names.get(i);role=roles.get(i,{}).get('role','')
        n=r['pc_zone'] if r else (role or 'unused')
        e={'index':i,'id':n.replace(' / ','_').replace(' ','_').replace('/','_'),'name':n,'group':grp(i,n),'rgb':rgb[i*3:i*3+3]}
        if r:e['name_source']=r['source']
        if role:e['role']=role
        E.append(e)
    E[255]['id']='transparent';E[255]['name']='transparent (not drawn)'
    return {'game':'95PC','palette':'95 PC sprite palette (index stored in the PPV pixel; mapped to game slots by the team record)',
            'transparent':255,'source':'names: NHL-exclusive-sprites-PC-colors/status/abdul_palette_indices.csv (NHL9XStudio pc-jersey.js ZONES + GUESS rows); colours: abdul_palette_complete.act',
            'entries':E}

def snes():
    return {'game':'94S','status':'stub','transparent':0,
            'note':'SNES 94 zone definitions are not written yet. Fill entries the same way as genesis94.json once the SNES sprite palette line is mapped.',
            'entries':[]}

if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for f,d in(('genesis94.json',genesis()),('pc95.json',pc()),('snes94.json',snes())):
        json.dump(d,open(os.path.join(OUT,f),'w'),indent=1);print(f,len(d['entries']))
