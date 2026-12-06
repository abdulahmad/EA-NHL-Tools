# notes -> NHL 94 cartridge song event stream, with voice limiting for the 5 FM channels
import struct
def limit(notes, voices=5):
    """notes: (start_frame, end_frame, pitch, vel, ch). keep at most `voices` sounding: per onset prefer top and bottom"""
    notes = sorted(set(notes))
    groups = {}
    for n in notes: groups.setdefault(n[0], []).append(n)
    active = []; out = []
    for t in sorted(groups):
        active = [a for a in active if a[1] > t]
        g = sorted({n[2]: n for n in groups[t]}.values(), key=lambda n: n[2])   # one per pitch
        order = [g[-1]] + ([g[0]] if len(g) > 1 else []) + g[-2:0:-1]
        order = order[:voices]
        need = len(order) - (voices - len(active))
        if need > 0:                                  # cut the oldest sounding notes
            active.sort(key=lambda a: a[0])
            for a in active[:need]:
                i = out.index(a); out[i] = (a[0], t, a[2], a[3], a[4])
            active = active[need:]
        # a pitch already sounding on that channel: end it first
        for n in order:
            for a in list(active):
                if a[2] == n[2] and a[4] == n[4]:
                    i = out.index(a); out[i] = (a[0], t, a[2], a[3], a[4]); active.remove(a)
        for n in order: out.append(n); active.append(n)
    return [n for n in out if n[1] > n[0]]

def stream(notes, programs, transpose=-12):
    """notes (start, end, pitch, vel, midi_ch) in frames; programs {midi_ch: patch}; pitch is written + transpose"""
    ev = []
    for s, e, p, v, ch in notes:
        q = p + (transpose if programs.get(ch, 0) < 0x60 else 0)
        ev.append((s, 1, 0x90 | ch, q, v)); ev.append((max(s + 1, e), 0, 0x80 | ch, q, 0x40))
    ev.sort(key=lambda x: (x[0], x[1]))
    body = [(0, 2, 0xC0 | ch, pr, 0) for ch, pr in programs.items()] + ev
    out = bytearray(); t0 = 0; first = True
    for t, _, st, a, b in body:
        dt = t - t0
        while dt > 255:
            if first: out.append(255); first = False
            else: out.append(255)
            out += bytes([0xFF, 0xFF, 0xFF]); dt -= 255
        out.append(dt); first = False
        out += bytes([st, a & 0x7F, b & 0x7F]); t0 = t
    out += bytes([60, 0x00, 0xFF, 0xFF, 0x00])
    return bytes(out)

def install(rom, sid, s, at):
    SST = 0x2C648
    rom[at:at+len(s)] = s; rom[SST+sid*4:SST+sid*4+4] = struct.pack('>I', at)
    return at + ((len(s)+1) & ~1)

def limit_prio(notes, prio, voices=5):
    """voice limit by channel priority (higher wins); ties: the newer note wins"""
    out = []; active = []
    for n in sorted(set(notes)):
        s = n[0]
        active = [a for a in active if out[a][1] > s]
        same = [a for a in active if out[a][2] == n[2] and out[a][4] == n[4]]
        for a in same:
            out[a] = out[a][:1] + (s,) + out[a][2:]; active.remove(a)
        if len(active) >= voices:
            low = min(active, key=lambda a: (prio[out[a][4]], out[a][0]))
            if prio[out[low][4]] > prio[n[4]]: continue
            out[low] = out[low][:1] + (s,) + out[low][2:]; active.remove(low)
        out.append(n); active.append(len(out) - 1)
    return [n for n in out if n[1] > n[0]]

def stream2(notes, programs, transpose):
    ev = []
    for s, e, p, v, ch in notes:
        q = p + transpose.get(ch, 0)
        ev.append((s, 1, 0x90 | ch, q, v)); ev.append((max(s + 1, e), 0, 0x80 | ch, q, 0x40))
    ev.sort(key=lambda x: (x[0], x[1]))
    body = [(0, 2, 0xC0 | ch, pr, 0) for ch, pr in programs.items()] + ev
    out = bytearray(); t0 = 0
    for t, _, st, a, b in body:
        dt = t - t0
        while dt > 255:
            out.append(255); out += bytes([0xFF, 0xFF, 0xFF]); dt -= 255
        out.append(dt); out += bytes([st, a & 0x7F, b & 0x7F]); t0 = t
    out += bytes([60, 0x00, 0xFF, 0xFF, 0x00])
    return bytes(out)
