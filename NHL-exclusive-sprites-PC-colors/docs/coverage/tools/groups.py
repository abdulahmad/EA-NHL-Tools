G={
'Skating and movement':'pflip glide skatewp skate turnl turnr stop glideback skateback burst Hold Hold2 flail stumble fake flip',
'Passing and shooting':'passf passb shotf shotb onetimef onetimeb fakeshotf fakeshotb fakeonetimef fakeonetimeb onetimerb onetimerf catch hook hook2',
'Checks (hip, shoulder, cross)':'sweepchk shoulderchkl shoulderchkr hipchkl hipchkr crosscheck',
'Boards, wall, bench checks (94)':'wallright wallleft boardback boardfront boardright boardleft benchcheckr benchcheckl',
'Falls and injuries':'fallfwd fallback injury1 injuryfall',
'Faceoff':'faceoff faceoffr faceoffpoke',
'Goals, cup, anthem, crowd':'celebrate pump pump2 siren bglass stanley anthem1 anthem2 anthem3 anthem4 anthem5 drink getcup brcup gvcup clap stansk',
'Goalie (95 PC set)':'gready gready2 gglover gglovel gglovel2 gstickr gstickl gstackr gstackl gdive gswing gskate gwallright gwallleft goaliepoke goalieknee gokneehold gofallback gofallglove gofallstick blockleft blockright blockfront blockknee',
'Goalie 94G-only (high, slam, stick2)':'ghighl ghighr gslambot gslamtop gstick2l gstick2r',
'Goalie 94S-only (butterfly, sprawl)':'gbutterfly gcover gcover2 gpoke gsprawll gsprawlr',
'Referee':'refglide refskate refturnl refturnr refstop reffallback armupglide armupskate armupturnl armupturnr armupstop refpickup refpointgoa refdrop reffowait refrough refcharge refslash refxcheck refhook reftrip refinterfer refhold refabuseoff refbehind refpenshot refelbow refhistick refanthem1 refanthem2',
'Fights and blood (93G)':'ffall fgrab fheld fhigh fhith fhitl fight finjury flow',
'94S unused slots':'unused1 unused2 unused3',
'Drawn by code (pads, fonts, arrows, logos...)':'(code-drawn)',
'Unused (no SPA, no code write)':'(unused)',
}
M={}
for k,v in G.items():
    for n in v.split(): M[n if n.startswith('(') else 'SPA'+n]=k
def group(spa): return M.get(spa,'??')
