#!/usr/bin/env python3
"""Turns the voice clips of your own NHL 95 PC and NHL '94 Sega CD files into WAV files, one folder per voice, as the
reference material for GROK_PROMPT.md. The WAVs are the games' audio: keep them on your computer, never in a repository.

  python3 export_reference.py --pc95 DIR --segacd DIR --out reference

  --pc95    a folder with NHL 95 PC's XBRUCE2.VIV and XRBARR2.VIV (copied off the disc)
  --segacd  NHL '94 Sega CD's data track files (RON0028.PCM ..., BOSTON.PCM ...)
  --out     where the WAVs go: rink-announcer-95pc/, ron-barr-95pc/, ron-barr-segacd/

The decoders follow NHL94Genesis-C-Port native/announcer.c (95 PC: 4-bit Fibonacci rink clips, 47 FB packed speech)
and native/segacd.c (RF5C164 sign-magnitude bytes at 16276 Hz). Each WAV keeps the game's own rate; listing.csv in each
folder gives the clip name, its length and what kind of line it is.
"""
import argparse, csv, glob, os, struct, wave

FIB = [-34, -21, -13, -8, -5, -3, -2, -1, 1, 2, 3, 5, 8, 13, 21, 34]
KIND = {"NUM": "number", "COR": "rink phrase", "TEA": "team (opener)", "FRM": "team (three stars)", "PEN": "penalty",
        "RNK": "where the game is", "AWA": "away team", "HOM": "home team", "BAR": "Ron Barr phrase", "INT": "Ron Barr intro"}


def be24(p): return p[0] << 16 | p[1] << 8 | p[2]


def speech(s):
    """a 47 FB clip: byte pair coded, then delta coded 8-bit signed (95 PC UnpackBytePair + ReadSpeechSample)"""
    p = 5
    total = be24(s[p:p + 3]); p += 3
    st, src, dst, out = [0] * 256, [0] * 256, [0] * 256, bytearray()
    st[s[p]] = 1; p += 1
    pairs = s[p]; p += 1
    for _ in range(pairs):
        src[s[p]], dst[s[p]], st[s[p]] = s[p + 1], s[p + 2], 0xFF
        p += 3

    def expand(c):
        stack = [c]
        while stack:
            c = stack.pop()
            if st[c] == 0xFF: stack += [dst[c], src[c]]
            else: out.append(c)
    while p < len(s) and len(out) < total:
        c = s[p]; p += 1
        if not st[c]: out.append(c)
        elif st[c] == 1:
            if p >= len(s) or not s[p]: break
            out.append(s[p]); p += 1
        else: expand(src[c]); expand(dst[c])
    pcm, acc = [], 0
    for v in out[5:]:
        pcm.append(((v + acc) & 0xFF) - (256 if (v + acc) & 0x80 else 0))
        acc = (acc + v) & 0xFF
    return [x * 256 for x in pcm]


def rink(b):
    pcm, acc = [], 0
    for x in b:
        for nib in (x & 15, x >> 4):
            acc = (acc + FIB[nib] + 128) % 256 - 128
            pcm.append(acc * 256)
    return pcm


def viv(path):
    d = open(path, "rb").read()
    count = struct.unpack(">H", d[4:6])[0] if d[:2] == b"\xc0\xfb" else struct.unpack(">H", d[2:4])[0]
    o = 6
    for _ in range(count):
        off, size = be24(d[o:o + 3]), be24(d[o + 3:o + 6]); o += 6
        e = d.index(b"\0", o); name = d[o:e].decode("latin-1").upper(); o = e + 1
        b = d[off:off + size]
        yield name, speech(b) if b[:2] == b"\x47\xfb" else rink(b)


def write(path, pcm, rate):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes(struct.pack(f"<{len(pcm)}h", *[max(-32768, min(32767, v)) for v in pcm]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pc95")
    ap.add_argument("--segacd")
    ap.add_argument("--out", default="reference")
    a = ap.parse_args()
    lists = {}

    def put(voice, name, pcm, rate, kind):
        d = os.path.join(a.out, voice); os.makedirs(d, exist_ok=True)
        write(os.path.join(d, name.replace(".", "_") + ".wav"), pcm, rate)
        lists.setdefault(voice, []).append([name, f"{len(pcm) / rate:.2f}", rate, kind])

    if a.pc95:
        for fn, voice_of in (("XBRUCE2.VIV", lambda ext: "ron-barr-95pc" if ext in ("RNK", "AWA", "HOM", "BAR", "INT") else "rink-announcer-95pc"),
                             ("XRBARR2.VIV", lambda ext: "ron-barr-95pc")):
            p = next((x for x in glob.glob(os.path.join(a.pc95, "*")) if os.path.basename(x).upper() == fn), None)
            if not p: print(f"no {fn} in {a.pc95}"); continue
            for name, pcm in viv(p):
                ext = name.rsplit(".", 1)[-1]
                voice = voice_of(ext)
                if voice in lists and any(r[0] == name for r in lists[voice]): continue   # (XBRUCE2 keeps copies of Ron Barr's)
                put(voice, name, pcm, 11025, KIND.get(ext, ext))
    if a.segacd:
        for p in sorted(glob.glob(os.path.join(a.segacd, "*"))):
            n = os.path.basename(p).upper()
            if not n.endswith(".PCM"): continue
            pcm = []
            for x in open(p, "rb").read():
                if x == 0xFF: break
                pcm.append(((x & 0x7F) << 8) * (1 if x & 0x80 else -1))
            put("ron-barr-segacd", n, pcm, 16276, "scouting paragraph" if n.startswith("RON") else "welcome (arena, team)")
    for voice, rows in lists.items():
        with open(os.path.join(a.out, voice, "listing.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["clip", "seconds", "rate", "kind"]); w.writerows(rows)
        print(f"{voice}: {len(rows)} clips")


main()
