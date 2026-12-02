#!/usr/bin/env python3
"""GEO-43 phase 1: animation names that conflict inside Abdul's approved links (data/anim_map.json).

Read-only report (phase 1; the 8 names it found were renamed in phase 2, after which it only prints "0 conflicts").
With --check it only prints the conflict count and exits 1 if any remain. Otherwise, while conflicts exist, it writes:
  docs/anim_name_conflicts.csv        one row per conflicting link class, with a proposed canonical name
  docs/anim_name_conflicts_usage.csv  one row per (name, repo, file): every place a name is used, at origin/main
  samples/56_anim_name_conflicts.png  the list (names, proposal, confidence)
  samples/57_anim_name_reasons.png    one-line reason and evidence per conflict
  samples/58_anim_name_rename_scope.png  where the names live and what a rename would touch

Conflicts are computed from the approved SPA links (union-find classes). The 95 PC name of a class member is its
Studio / HOCKEY.EXE debug-string name (the `alias` in data/anims_95pc.json), not the PCSPA@offset id.
Usage is read with `git grep` at origin/main of the clones under /workspace (set GEO_ROOT to move them).
The proposals, reasons and evidence are written by hand below from the disassemblies and the 95 PC EXE.
"""
import json, os, subprocess, csv, collections, re
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
ROOTS = os.environ.get('GEO_ROOT', '/workspace')
REPOS = ['NHL92Genesis', 'NHLPA93Genesis', 'NHLPA93SNES', 'NHL94Genesis', 'NHL94Genesis-C-Port', 'NHL94SNES', 'NHL94SNES-C-Port',
         'NHL95Genesis', 'NHL95SNES', 'NHL95PC', 'NHL96Genesis', 'NHL94PC', 'NHL9XStudio']
GAMES = ['93G', '94G', '94S', '95PC']

# ---- 1. conflict classes from the approved links ------------------------------------------------------------------
def classes():
    m = json.load(open(os.path.join(ROOT, 'data/anim_map.json')))
    alias = {a['name']: a['alias'] for a in json.load(open(os.path.join(ROOT, 'data/anims_95pc.json')))['anims']}
    par = {}
    def f(x):
        while par.setdefault(x, x) != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for l in m['links']:
        if l['state'] == 'approved':
            par[f(l['a'])] = f(l['b'])
    cl = collections.defaultdict(list)
    for x in list(par):
        cl[f(x)].append(x)
    out = []
    for mem in cl.values():
        names = {}
        ids = {}
        for k in mem:
            g, kind, i = k.split('|')
            names[g] = alias[i] if g == '95PC' else i
            ids[g] = k
        out.append((names, ids))
    return sorted(out, key=lambda t: t[0].get('94S', t[0].get('95PC')))

def conflicts():
    return [(n, i) for n, i in classes() if len(set(n.values())) > 1]

# ---- 2. hand-written decisions (from the code, see docs/CONSISTENCY.md) -----------------------------------------
# key: the 94S name. conf: high / medium. The 95 PC names are EA's own (HOCKEY.EXE debug string table at 0x109030).
DECIDE = {
 'SPAgpoke': dict(canon='SPAgoaliepoke', conf='high', exe='0x109395',
   reason='EA string "goaliepoke"; same assgoalie poke (puck within $23, 0xF0 cooldown) and same 4/15/6 timing.',
   evidence='94S assgoalie.asm:285 and 95PC assgoalie.c: poke check when the puck carrier is within 0x23, cooldown 0xF0; both 4,15,6 ticks.'),
 'SPAgcover2': dict(canon='SPAgoalieknee', conf='high', exe='0x1093A0',
   reason='EA string "goalieknee"; unused in both games; identical 6/6/20/6/6/8 timing (gcover with a 20 hold).',
   evidence='94S: "nothing sets it". 95PC: only dbg_spalist lists it. Frame/tick lists equal gokneehold apart from the 20-tick hold.'),
 'SPAgcover': dict(canon='SPAgokneehold', conf='high', exe='0x1093AB',
   reason='EA string "gokneehold"; same cover trigger (puck within $14) and identical 6/6/90/6/6/4 timing.',
   evidence='94S assgoalie.asm:275 and 95PC assgoalie.c:122 both hold the puck when an opponent is within $14; 90-tick hold in both.'),
 'SPAgbutterfly': dict(canon='SPAgofallback', conf='medium', exe='0x1093B6',
   reason='EA string "gofallback"; same save-list slot (94S assgoalie_list[8] = 95PC saveanim_m2[9]). 95 dropped one step.',
   evidence='assgoalie_list[6..8] = sprawlr, sprawll, butterfly; 95PC goaliesave_saveanim_m2[7..9] = gofallstick, gofallglove, gofallback. 94S 6/6/20/4 vs 95PC 8/20/4.'),
 'SPAgsprawll': dict(canon='SPAgofallglove', conf='high', exe='0x1093C1',
   reason='EA string "gofallglove"; same save-list slot (7) and identical 4/4/20/4 timing.',
   evidence='assgoalie_list[7] = SPAgsprawll; 95PC goaliesave_saveanim_m2[8] = SPAgofallglove; 4,4,20,4 ticks in both.'),
 'SPAgsprawlr': dict(canon='SPAgofallstick', conf='high', exe='0x1093CD',
   reason='EA string "gofallstick"; same save-list slot (6) and identical 4/4/20/4 timing.',
   evidence='assgoalie_list[6] = SPAgsprawlr; 95PC goaliesave_saveanim_m2[7] = SPAgofallstick; 4,4,20,4 ticks in both.'),
 'SPAonetimerb': dict(canon='SPAonetimeb', conf='high', exe='0x109315',
   reason='EA string "onetimeb"; the 94S disassembly already renamed it (d4ca2c79, 24 Nov); only Studio and the tagger lag.',
   evidence='NHL94SNES, NHL95SNES, NHL94PC, NHL95PC, NHL96Genesis all use SPAonetimeb. Same frames (94S 102..98 = 95PC 101..97).'),
 'SPAonetimerf': dict(canon='SPAonetimef', conf='high', exe='0x10930C',
   reason='EA string "onetimef"; the 94S disassembly already renamed it (d4ca2c79, 24 Nov); only Studio and the tagger lag.',
   evidence='NHL94SNES, NHL95SNES, NHL94PC, NHL95PC, NHL96Genesis all use SPAonetimef. Same frames (94S 98..102 = 95PC 97..101).'),
}
OTHER = {  # name in the games that are not in the link map
 'SPAgpoke': '95SNES SPAgpoke; 95G, 96G: none', 'SPAgcover2': '95SNES: none; 95G, 96G: none',
 'SPAgcover': '95SNES SPAgcover; 95G, 96G: none', 'SPAgbutterfly': '95SNES SPAgbutterfly; 95G has a different SPAgofallback',
 'SPAgsprawll': '95SNES SPAgsprawll; 95G has a different SPAgofallglove', 'SPAgsprawlr': '95SNES SPAgsprawlr; 95G: none',
 'SPAonetimerb': '95SNES, 94PC, 96G, 96PC: SPAonetimeb', 'SPAonetimerf': '95SNES, 94PC, 96G, 96PC: SPAonetimef'}
SCOPE_COMMON = ('NHL94SNES (disassembly, must still MATCH, no hardcoded addresses); NHL94SNES-C-Port (symbols_gen.h regenerated, '
                'game/logic.c); NHL95SNES (suggest only, McMarkis); NHL9XStudio; Sprite Tagger (anims_94s.json rebuild, anim_map.json ids, '
                '94s.tags.json why-text); NHL95PC main docs only (CONSOLE_LINEAGE.md calls these "95 PC only")')
SCOPE_ONE = ('NHL9XStudio (frames94snes.asm, frames95snes.asm, tools/build-snes-frames.js); Sprite Tagger (rebuild anims_94s.json, '
             'anim_map.json ids); docs text in NHL95PC and NHL94PC CONSOLE_LINEAGE.md. No code rename: NHL94SNES, NHL95SNES, '
             'NHL94PC, NHL95PC, NHL96Genesis already use the canonical name.')
FLAGS_GOALIE = ('94S names were set by MHopkins in 4295d487 (15 Oct, "Name the last 12 sprite animations"), from the rendered frames, '
                'not from EA strings. Overrides the earlier-game-wins rule: needs Abdul\'s OK. NHL95SNES is McMarkis: suggest only.')
FLAGS_ONE = ('Abdul already made this call in NHL94SNES (d4ca2c79). NHL95SNES is McMarkis: it already matches.')

def kind_of(path):
    b = os.path.basename(path).lower()
    if b.endswith(('.c', '.h', '.cpp')): return 'C identifier'
    if b.endswith('.json'): return 'JSON'
    if b.endswith('.csv'): return 'CSV (name map)'
    if b.endswith('.md'): return 'doc'
    if b.endswith('.js'): return 'JS'
    if re.match(r'frames.*\.asm$', b) or '/tables/' in path: return 'asm table label'
    if b.endswith(('.asm', '.inc', '.s')): return 'asm label / reference'
    return 'other'

def grep(repo, name):
    p = subprocess.run(['git', '-C', os.path.join(ROOTS, repo), 'grep', '-I', '-n', '-P', r'(?<![A-Za-z0-9])' + name + r'(?![A-Za-z0-9])',
                        'origin/main', '--', '.', ':!*.lst'], capture_output=True, text=True).stdout
    rows = []
    for line in p.splitlines():
        parts = line.split(':', 3)
        if len(parts) >= 4: rows.append((parts[1], int(parts[2]), parts[3]))
    return rows

def tagger_rows(name):
    rows = []
    for fn in ('anims_94s.json', 'anims_95pc.json', 'anim_map.json', '94s.tags.json', '95pc.tags.json'):
        t = open(os.path.join(ROOT, 'data', fn)).read()
        c = len(re.findall(r'(?<![A-Za-z0-9])' + name + r'(?![A-Za-z0-9])', t))
        if c: rows.append(('data/' + fn, c))
    return rows

def sha(repo):
    return subprocess.run(['git', '-C', os.path.join(ROOTS, repo), 'rev-parse', '--short=8', 'origin/main'], capture_output=True, text=True).stdout.strip()

def build():
    conf = conflicts()
    old_names = [n['94S'] for n, i in conf]
    new_names = [DECIDE[n['94S']]['canon'] for n, i in conf]
    usage = []
    defs = {}
    for name in sorted(set(old_names + new_names)):
        for r in REPOS:
            rows = grep(r, name)
            by = collections.Counter(f for f, _, _ in rows)
            for f, c in sorted(by.items()):
                usage.append((name, 'old' if name in old_names else 'canonical', r, f, c, kind_of(f)))
            for f, ln, txt in rows:
                if re.match(r'(?:SPA\w+)[ \t]*(?::|=|equ\b)', txt) and not f.startswith('docs/') and not f.endswith(('.md', '.csv')):
                    defs.setdefault(name, []).append('%s:%s:%d' % (r, f, ln))
        for f, c in tagger_rows(name):
            usage.append((name, 'old' if name in old_names else 'canonical', 'EA-NHL-Tools (Sprite Tagger)', f, c, kind_of(f)))
    return conf, usage, defs

def write_csv(conf, usage, defs):
    docs = os.path.join(ROOT, 'docs')
    with open(os.path.join(docs, 'anim_name_conflicts.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['id', 'link_class_94S', 'link_class_95PC', 'name_93G', 'name_94G', 'name_94S', 'name_95PC_exe_string', 'exe_string_offset',
                    'other_games', 'proposed_canonical', 'confidence', 'reason', 'evidence', 'defined_at_current_94S_name',
                    'defined_at_canonical_name', 'renames_touch', 'flags', 'status'])
        for k, (n, ids) in enumerate(conf, 1):
            d = DECIDE[n['94S']]
            one = n['94S'].startswith('SPAonetime')
            w.writerow(['C%d' % k, ids['94S'], ids['95PC'], n.get('93G', '(none)'), n.get('94G', '(none)'), n['94S'], n['95PC'], d['exe'],
                        OTHER[n['94S']], d['canon'], d['conf'], d['reason'], d['evidence'], '; '.join(defs.get(n['94S'], [])),
                        '; '.join(defs.get(d['canon'], [])), SCOPE_ONE if one else SCOPE_COMMON, FLAGS_ONE if one else FLAGS_GOALIE,
                        'proposal only: nothing renamed'])
    with open(os.path.join(docs, 'anim_name_conflicts_usage.csv'), 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['name', 'role', 'repo', 'file', 'occurrences', 'kind'])
        w.writerows(usage)

# ---- 3. images ----------------------------------------------------------------------------------------------------
FB = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; FR = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
BG = (16, 18, 24); WHITE = (245, 245, 245); AMBER = (255, 212, 0); BLUE = (130, 200, 255); GREY = (170, 176, 188)
BAND = [(24, 27, 36), (32, 36, 48)]; W = 1000

def font(sz, bold=True): return ImageFont.truetype(FB if bold else FR, sz)
def wrap(d, text, f, width):
    out, cur = [], ''
    for wd in text.split():
        t = (cur + ' ' + wd).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = wd
    if cur: out.append(cur)
    return out

def img_list(conf, path):
    f1, f2, fh = font(24), font(20), font(17)
    rowh = 52; H = 180 + rowh * len(conf) + 150
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    d.text((16, 12), '%d animation name conflicts in the approved links' % len(conf), font=f1, fill=AMBER)
    d.text((16, 48), "62 link classes from Abdul's 151 approved SPA links; 54 agree.", font=f2, fill=WHITE)
    d.text((16, 76), 'All 8 are 94S <-> 95 PC. 93G and 94G do not have these animations.', font=f2, fill=WHITE)
    d.text((16, 104), 'Proposal only. Nothing is renamed yet.', font=f2, fill=AMBER)
    cols = [(16, '#'), (66, '94S name (now)'), (330, '95 PC name (EA)'), (594, 'Proposed'), (880, 'Sure?')]
    y = 150
    for x, t in cols: d.text((x, y), t, font=fh, fill=GREY)
    y += 28
    for k, (n, ids) in enumerate(conf, 1):
        dd = DECIDE[n['94S']]
        d.rectangle([0, y, W, y + rowh - 4], fill=BAND[k % 2])
        d.text((16, y + 10), 'C%d' % k, font=f2, fill=WHITE)
        d.text((66, y + 10), n['94S'].replace('SPA', ''), font=f2, fill=BLUE)
        d.text((330, y + 10), n['95PC'].replace('SPA', ''), font=f2, fill=WHITE)
        d.text((594, y + 10), dd['canon'].replace('SPA', ''), font=f2, fill=AMBER)
        d.text((880, y + 10), dd['conf'], font=f2, fill=WHITE)
        y += rowh
    y += 14
    for line in ['Names shown without the SPA prefix.',
                 '"95 PC name" is the debug string in HOCKEY.EXE (offset 0x109030 table).',
                 'C1-C6 goalie saves: need your OK (EA names replace the 94S ones).',
                 'C7-C8 one-timers: 94S disassembly already uses the EA name.']:
        d.text((16, y), line, font=fh, fill=WHITE); y += 26
    im.crop((0, 0, W, y + 14)).save(path)

def img_reasons(conf, path):
    f1, f2, fh = font(22), font(18), font(16, False)
    im = Image.new('RGB', (W, 3200), BG); d = ImageDraw.Draw(im)
    d.text((16, 12), 'Why each proposed name', font=f1, fill=AMBER)
    d.text((16, 44), 'EA names come from the 95 PC EXE strings; the match is proven by code.', font=fh, fill=WHITE)
    y = 80
    for k, (n, ids) in enumerate(conf, 1):
        dd = DECIDE[n['94S']]
        lines = wrap(d, dd['reason'], f2, 960)
        ev = wrap(d, 'Proof: ' + dd['evidence'], fh, 960)
        h = 34 + 24 * len(lines) + 21 * len(ev) + 14
        d.rectangle([0, y, W, y + h - 6], fill=BAND[k % 2])
        d.text((16, y + 6), 'C%d  ' % k, font=f2, fill=WHITE)
        d.text((70, y + 6), n['94S'].replace('SPA', '') + '  ->  ', font=f2, fill=BLUE)
        wx = 70 + d.textlength(n['94S'].replace('SPA', '') + '  ->  ', font=f2)
        d.text((wx, y + 6), dd['canon'].replace('SPA', ''), font=f2, fill=AMBER)
        yy = y + 34
        for l in lines: d.text((16, yy), l, font=f2, fill=WHITE); yy += 24
        for l in ev: d.text((16, yy), l, font=fh, fill=GREY); yy += 21
        y += h
    im.crop((0, 0, W, y + 10)).save(path)

def img_scope(usage, path):
    f1, f2, fh, fs = font(22), font(18), font(16), font(15, False)
    goalie_old = ['SPAgpoke', 'SPAgcover2', 'SPAgcover', 'SPAgbutterfly', 'SPAgsprawll', 'SPAgsprawlr']
    goalie_new = [DECIDE[o]['canon'] for o in goalie_old]
    one_old = ['SPAonetimerb', 'SPAonetimerf']; one_new = ['SPAonetimeb', 'SPAonetimef']
    def cnt(repo, names):
        return sum(c for n, role, r, f, c, k in usage if r == repo and n in names)
    rows = [
     ('NHL94SNES', 'disassembly', 'rename, MATCH build'),
     ('NHL94SNES-C-Port', 'C port', 'regenerate + logic.c'),
     ('NHL95SNES', 'McMarkis', 'suggest only'),
     ('NHL95PC', 'disasm + C', 'docs fix only (main)'),
     ('NHL94Genesis-C-Port', 'C port mods', 'none: has EA names'),
     ('NHL95Genesis', 'disassembly', 'none'),
     ('NHL96Genesis', 'disassembly', 'none'),
     ('NHL94PC', 'disassembly', 'docs text only'),
     ('NHL9XStudio', 'Studio', 'rename in data + tool'),
     ('EA-NHL-Tools (Sprite Tagger)', 'tagger', 'rebuild json, ids'),
    ]
    H = 120 + 46 * len(rows) + 330
    im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im)
    d.text((16, 12), 'Where the names live, and what a rename touches', font=f1, fill=AMBER)
    d.text((16, 44), 'Counts = mentions at origin/main. old = 94S names, EA = proposed.', font=fs, fill=WHITE)
    x0 = [16, 296, 456, 616, 780]
    y = 74
    for x, t in zip(x0, ['Repo', 'Goalie old', 'Goalie EA', 'Timer old / EA', 'Action']):
        d.text((x, y), t, font=fh, fill=GREY)
    y += 28
    for k, (repo, what, act) in enumerate(rows):
        d.rectangle([0, y, W, y + 40], fill=BAND[k % 2])
        d.text((16, y + 2), repo.replace('EA-NHL-Tools (Sprite Tagger)', 'Sprite Tagger'), font=fh, fill=WHITE)
        d.text((16, y + 21), what, font=fs, fill=GREY)
        d.text((296, y + 9), str(cnt(repo, goalie_old)), font=f2, fill=BLUE)
        d.text((456, y + 9), str(cnt(repo, goalie_new)), font=f2, fill=AMBER)
        d.text((616, y + 9), '%d / %d' % (cnt(repo, one_old), cnt(repo, one_new)), font=f2, fill=WHITE)
        d.text((780, y + 3), act.split(',')[0] if len(act) > 20 else act, font=fs, fill=WHITE)
        y += 46
    y += 12
    for t in ['Flags for the rename phase:',
              '- 94S names C1-C6 came from MHopkins (4295d487): override needs your OK.',
              '- NHL95SNES is McMarkis: suggestions only, nothing pushed.',
              '- Open non-Abdul PR: NHL94Genesis #239 (Mhopkinsinc, Sega CD). Not related.',
              '- NHL95PC CONSOLE_LINEAGE.md calls 4 of them "95 PC only": wrong now.',
              '- anim_map.json and 94s.tags.json are your data: id migration needs your OK.',
              '- 95G has gofallback / gofallglove with different data: left open.',
              'Old counts for the timers in 94S / 95S / 95 PC / 94 PC are doc history.']:
        d.text((16, y), t, font=fh if t.endswith(':') else f2 if False else fh, fill=AMBER if t.endswith(':') else WHITE); y += 30
    im.crop((0, 0, W, y + 12)).save(path)

if __name__ == '__main__':
    import sys
    if '--check' in sys.argv or not conflicts():
        # Phase 2 (renamed 2 Dec 2026): the approved SPA links have one name per class. Read-only; the phase-1 report
        # files (docs/anim_name_conflicts*.csv, samples 56-58) stay as the record of the 8 renames.
        left = conflicts()
        print(len(left), 'conflicts in', len([1 for n, i in classes()]), 'approved SPA link classes')
        for n, i in left: print('  still conflicting:', n)
        sys.exit(1 if left else 0)
    conf, usage, defs = build()
    print(len(conf), 'conflicts; usage rows', len(usage))
    write_csv(conf, usage, defs)
    S = os.path.join(ROOT, 'samples')
    img_list(conf, os.path.join(S, '56_anim_name_conflicts.png'))
    img_reasons(conf, os.path.join(S, '57_anim_name_reasons.png'))
    img_scope(usage, os.path.join(S, '58_anim_name_rename_scope.png'))
    for n, i in conf: print(n, '->', DECIDE[n['94S']]['canon'])
