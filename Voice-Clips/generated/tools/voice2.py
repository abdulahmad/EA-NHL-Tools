"""Tuned voices (v2): same Kokoro stock-voice blends idea, but retuned from measurements of the era's clips as a style reference only
(pitch, pitch range, speaking rate, pauses, brightness): lexicon phonemes, explicit pauses, pitch/range retune (Praat PSOLA, formants untouched),
a broad tonal-balance EQ, and no speed-up to fit old buffers."""
import sys, os, json, re, hashlib, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(__file__))
from voice import kokoro, rs, env_db, speech_bounds, arena_ir, compress, active_rms_db, level, write16
from scipy.signal import butter, sosfilt, sosfiltfilt, fftconvolve, firwin2
import parselmouth
from parselmouth.praat import call
import lexicon
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARAMS = json.load(open(f"{BASE}/tools/voice2_params.json"))
EQ = json.load(open(f"{BASE}/tools/voice2_eq.json")) if os.path.exists(f"{BASE}/tools/voice2_eq.json") else {}
RATE = {"rink-announcer": 11025, "highlights-host": 11025, "scouting-host": 16276}
_st = {}
def style(blend):
    key = json.dumps(blend, sort_keys=True)
    if key not in _st:
        k = kokoro(); _st[key] = sum(w * k.get_voice_style(v) for v, w in blend.items()).astype(np.float32)
    return _st[key]
def trim(a, sr, lead=0.02, tail=0.02, rel=-45):
    s, e = speech_bounds(a, sr, rel); return a[max(0, s - int(lead * sr)): e + int(tail * sr)]
def _stretch(m, pt, a, sr, st, dtmpl=None):
    """duration tier on the Manipulation: (1) lengthen the stressed vowel (the loudest voiced nucleus) by factor st[0] over about st[1] s; (2) a per-kind 8-point duration template over the
    clip (factors, mean 1) measured on phrase-matched pairs"""
    T = len(a) / sr; tc = None; f = w = 1.0
    if st:
        f, w = st; n = call(pt, "Get number of points"); t = np.array([call(pt, "Get time from index", i) for i in range(1, n + 1)]); hop = int(0.005 * sr)
        e = np.array([np.sqrt(np.mean(a[i:i + 2 * hop] ** 2)) for i in range(0, len(a) - 2 * hop, hop)]); e = np.convolve(e, np.ones(5) / 5, "same")
        ev = np.array([e[min(len(e) - 1, int(x / 0.005))] for x in t]); ev = np.convolve(ev, np.ones(5) / 5, "same"); tc = float(t[int(np.argmax(ev))])
    dt = call("Create DurationTier", "st", 0, T); nb = len(dtmpl) if dtmpl else 0
    for x in np.linspace(0, T, 61):
        v = float(np.interp(x / T, (np.arange(nb) + 0.5) / nb, dtmpl)) if nb else 1.0
        if tc is not None:
            d = abs(x - tc); v *= 1 + (f - 1) * float(np.clip((w / 2 + 0.03 - d) / 0.03, 0, 1))
        call(dt, "Add point", float(x), v)
    call([dt, m], "Replace duration tier")
def gain_shape(a, sr, g):
    """per-kind loudness envelope template (8 points, dB) over the clip"""
    if not g: return a
    x = np.arange(len(a)) / max(1, len(a) - 1); return a * 10 ** (np.interp(x, (np.arange(len(g)) + 0.5) / len(g), g) / 20)
def fshift(a, sr, ratio):
    """formant shift ratio (all formants x ratio, pitch and duration untouched) via Praat Change gender"""
    if not ratio or abs(ratio - 1) < 1e-3: return a
    return call(parselmouth.Sound(a, sr), "Change gender", 75, 600, ratio, 0, 1, 1).values[0].astype(np.float64)
def retune(a, sr, f0, rng, delta=None, tmpl=None, tscale=1.0, stretch=None, dtmpl=None):
    """pitch median -> f0 Hz, pitch range x rng, and either the end-minus-start slope of the contour -> delta semitones, or (round 2) the whole slow contour
    -> a per-kind template (8 points over the voiced stretch, semitones re the median; measured on the era's clips as a style reference) while the clip's own
    fast word-level movement is kept; durations and formants untouched (Praat PSOLA through a Manipulation object)"""
    if not f0 and rng == 1.0 and delta is None and tmpl is None and not stretch and not dtmpl: return a
    snd = parselmouth.Sound(a, sr)
    m = call(snd, "To Manipulation", 0.01, 70, 400); pt = call(m, "Extract pitch tier")
    n = call(pt, "Get number of points")
    if n < 4: return a
    v = np.array([call(pt, "Get value at index", i) for i in range(1, n + 1)]); med = float(np.median(v)); q = max(1, n // 4)
    if tmpl is not None:
        t = np.array([call(pt, "Get time from index", i) for i in range(1, n + 1)]); tn = (t - t[0]) / max(1e-6, t[-1] - t[0]); st = 12 * np.log2(v / med)
        nb = len(tmpl); cen = (np.arange(nb) + 0.5) / nb; own = np.array([np.median(st[(tn >= i / nb) & (tn <= (i + 1) / nb)]) if ((tn >= i / nb) & (tn <= (i + 1) / nb)).any() else np.nan for i in range(nb)])
        ok = np.isfinite(own); own_c = np.interp(tn, cen[ok], own[ok]); tm = np.interp(tn, cen, np.asarray(tmpl, float)) * tscale
        new = tm + (st - own_c) * rng; new -= np.median(new) - np.median(tm)
        f = (f0 or med) * 2 ** (new / 12)
        npt = call("Create PitchTier", "r2", call(pt, "Get start time"), call(pt, "Get end time"))
        for ti, fi in zip(t, f): call(npt, "Add point", float(ti), float(fi))
        call([npt, m], "Replace pitch tier")
        if stretch or dtmpl: _stretch(m, pt, a, sr, stretch, dtmpl)
        return call(m, "Get resynthesis (overlap-add)").values[0].astype(np.float64)
    own = 12 * np.log2(np.median(v[-q:]) / np.median(v[:q]))
    slope = 0.0 if delta is None else (delta - own * rng)
    call(pt, "Formula", f"{f0 or med}*(self/{med})^{rng}*2^((((x-xmin)/(xmax-xmin))-0.5)*{slope}/12)")
    call([pt, m], "Replace pitch tier")
    if stretch or dtmpl: _stretch(m, pt, a, sr, stretch, dtmpl)
    return call(m, "Get resynthesis (overlap-add)").values[0].astype(np.float64)
def articulate(a, sr, per_s, depth_db=-40, width=0.06, rng=None, dmin=6):
    """the era's announcer articulates: 30-60 ms breaks between words/name parts. Deepen the natural energy valleys of the clip (no timing from the model is available)
    to per_s breaks per second of speech, 'width' s wide, depth_db deep (raised-cosine window)."""
    if not per_s: return a
    hop = int(0.005 * sr); n = len(a) // hop; e = 20 * np.log10(np.sqrt(np.mean(a[:n * hop].reshape(n, hop) ** 2, axis=1)) + 1e-9)
    idx = np.where(e > e.max() - 30)[0]
    if len(idx) < 10: return a
    s0, s1 = idx[0], idx[-1]; span = (s1 - s0 + 1) * 0.005; lo = s0 + int(0.15 * (s1 - s0)); hi = s1 - int(0.12 * (s1 - s0)); w = 20; cand = []
    for i in range(max(lo, w), min(hi, n - w)):
        if e[i] == e[i - 3:i + 4].min():
            left = e[i - w:i].max(); right = e[i + 1:i + w + 1].max()
            if min(left, right) - e[i] > dmin: cand.append((e[i] - min(left, right), i))
    cand.sort(); want = per_s * span; k = int(want) + (1 if (rng or np.random.default_rng(0)).random() < want - int(want) else 0); chosen = []
    for _, i in cand:
        if len(chosen) >= k: break
        if all(abs(i - j) > 25 for j in chosen): chosen.append(i)
    y = a.copy(); half = int(width * sr / 2)
    for i in chosen:
        c = i * hop + hop // 2; lo_, hi_ = max(0, c - half), min(len(y), c + half); t = np.linspace(0, np.pi, hi_ - lo_)
        y[lo_:hi_] *= 10 ** (depth_db / 20) + (1 - 10 ** (depth_db / 20)) * (0.5 + 0.5 * np.cos(t * 2))
    return y
def sentences(t):
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9'\"])", lexicon.normalise(t)) if s.strip()]
def rng_for(clip, role):
    return np.random.default_rng(int(hashlib.md5(f"{role}|{clip}".encode()).hexdigest()[:8], 16))
def kp_speed(P, kind): return P.get("kinds", {}).get(kind or "", {}).get("speed", P["speed"])
def span_s(a, sr, rel=-27):
    e, fr = env_db(a, sr, 10); idx = np.where(e > np.percentile(e, 95) + rel)[0]; return max(0.05, (idx[-1] - idx[0] + 1) * 0.01) if len(idx) else 0.05
_syl = {}
def nsyl(text):
    import vsummary
    if text not in _syl: _syl[text] = vsummary.syllables(text)
    return _syl[text]
def synth(role, text, kind=None, clip="", speed=None, P=None): return synth1(role, text, kind, clip, speed, P)
def synth1(role, text, kind=None, clip="", speed=None, P=None):
    """-> mono float at 24 kHz, speech only (no lead/tail), pauses inserted"""
    P = P or PARAMS[role]; k = kokoro(); st = style(P["blend"]); sp = speed or kp_speed(P, kind)
    kp = P.get("kinds", {}).get(kind or "", {}); f0 = kp.get("f0", P.get("f0")); rg = kp.get("range", P.get("range", 1.0)); dl = kp.get("delta", P.get("delta"))
    sents = sentences(text) if P.get("split_sentences") else [lexicon.normalise(text)]
    rng = rng_for(clip, role); pieces = []; sr = 24000
    for i, s in enumerate(sents):
        if P.get("comma_drop"): s = re.sub(r"(?<!\d),(?!\d)", lambda m: "" if rng.random() < P["comma_drop"] else ",", s)
        ph = lexicon.to_phonemes(k, s)
        a, sr = k.create(ph, voice=st, speed=sp, lang="en-us", is_phonemes=True, sentence_pause=0.0, clause_pause=P.get("clause_pause", 0.0))
        a = trim(a.astype(np.float64), sr, 0.02, P.get("trim_tail", 0.03), -50); f = int(0.008 * sr); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
        if P.get("sdtmpl") or P.get("sgtmpl"):
            if P.get("sdtmpl"): a = retune(a, sr, None, 1.0, None, None, 1.0, None, P["sdtmpl"])
            a = gain_shape(a, sr, P.get("sgtmpl"))
        if i: pieces.append(np.zeros(int(sr * float(np.clip(rng.lognormal(np.log(P["sentence_pause"]), P.get("sentence_pause_sd", 0.3)), P.get("pause_min", 0.15), P.get("pause_max", 0.6))))))
        pieces.append(a)
    a = np.concatenate(pieces)
    a = fshift(a, sr, kp.get("fshift", P.get("fshift")))
    a = articulate(a, sr, kp.get("dips", P.get("dips")), P.get("dip_db", -40), P.get("dip_w", 0.06), rng, kp.get("dip_min", P.get("dip_min", 6)))
    a = retune(a, sr, f0, rg, dl, kp.get("tmpl", P.get("tmpl")), kp.get("tscale", P.get("tscale", 1.0)), kp.get("stretch", P.get("stretch")), kp.get("dtmpl", P.get("dtmpl")))
    return gain_shape(a, sr, kp.get("gtmpl", P.get("gtmpl"))), sr
def eq_curve(role, P=None):
    c = (P or {}).get("eq") or EQ.get(role)
    if not c: return None
    return c
def apply_eq(x, sr, curve, depth=1.0):
    if not curve: return x
    f = [0] + list(curve["f"]) + [sr / 2]; g = [0] + [v * depth for v in curve["db"]] + [curve["db"][-1] * depth * 0.0]
    h = firwin2(1023, f, 10 ** (np.array(g) / 20), fs=sr)
    return fftconvolve(x, h, mode="same")
def pa_colour(x, sr, P):
    x = sosfilt(butter(2, P.get("hp", 70), "high", fs=sr, output="sos"), x)
    x = sosfilt(butter(4, 5500, "low", fs=sr, output="sos"), x)
    pres = sosfilt(butter(2, [1500, 3500], "band", fs=sr, output="sos"), x)
    y = x + P.get("presence", 0.3) * pres
    return np.tanh(1.4 * y / (np.max(np.abs(y)) + 1e-9)) * np.max(np.abs(y))
def booth(x, sr, P):
    x = sosfilt(butter(2, P.get("hp", 85), "high", fs=sr, output="sos"), x)
    return x
def process(role, a, sr, kind=None, eq=True, P=None):
    P = P or PARAMS[role]; x = rs(a, sr, 44100); sr = 44100
    kp = P.get("kinds", {}).get(kind or "", {}); lead = kp.get("lead", P.get("lead", 0.03)); tail = kp.get("tail", P.get("tail", 0.1))
    x = np.concatenate([np.zeros(int(lead * sr)), x])
    if P.get("reverb"):
        dry = pa_colour(x, sr, P); wet = fftconvolve(dry, arena_ir(sr, P.get("rt", 1.5)))[: len(dry) + int(tail * sr)]
        y = np.concatenate([dry, np.zeros(len(wet) - len(dry))]) + P.get("wet", 0.55) * wet
        f = int(0.08 * sr); y[-f:] *= np.linspace(1, 0, f) ** 2
    else:
        y = booth(x, sr, P); y = np.concatenate([y, np.zeros(int(tail * sr))]); f = int(0.01 * sr); y[-f:] *= np.linspace(1, 0, f)
    if eq: y = apply_eq(y, sr, eq_curve(role, P), P.get("eq_depth", 1.0))
    y = compress(y, sr, P.get("thr", -22), P.get("ratio", 2.0))
    master = level(y / (np.max(np.abs(y)) + 1e-9), sr, P["rms"] + 1.0, -1.0)
    g = sosfiltfilt(butter(8, P["lp_game"], "low", fs=sr, output="sos"), y)
    R = RATE[role]; g = rs(g, sr, R); game = level(g, R, P["rms"], P["peak"])
    pk = np.max(np.abs(game)); want = 10 ** (P["peak"] / 20)
    if P.get("force_peak", True) and pk < want * 0.97: game = np.tanh(game * min(want / pk, 1.4) * 0.9 / want) / np.tanh(0.9) * want
    if P.get("noise"):
        nz = np.random.default_rng(7).standard_normal(len(game)); nz = sosfilt(butter(2, [120, min(P["lp_game"], R / 2 - 200)], "band", fs=R, output="sos"), nz)
        game = game + nz / (np.sqrt(np.mean(nz ** 2)) + 1e-12) * 10 ** (P["noise"] / 20)
    return master, game
def span_game(g, R):
    e, fr = env_db(g, R, 10); thr = max(np.percentile(e, 5) + 6, np.percentile(e, 95) - 30); idx = np.where(e > thr)[0]
    return max(0.05, (idx[-1] - idx[0] + 1) * 0.01) if len(idx) else 0.05
def render(role, text, kind=None, clip="", speed=None, eq=True, P=None):
    P = P or PARAMS[role]; kp = P.get("kinds", {}).get(kind or "", {}); tgt = kp.get("sps", P.get("sps"))
    if not tgt or speed or P.get("split_sentences"):
        a, sr = synth(role, text, kind, clip, speed, P); return process(role, a, sr, kind, eq, P)
    sp = kp_speed(P, kind); syl = nsyl(lexicon.normalise(text)); best = None
    for _ in range(4):
        a, sr = synth(role, text, kind, clip, sp, P); m, g = process(role, a, sr, kind, eq, P)
        sps = syl / span_game(g, RATE[role]); err = abs(sps / tgt - 1)
        if best is None or err < best[0]: best = (err, m, g)
        if err < 0.05: break
        sp = float(np.clip(sp * (tgt / sps) ** 0.9, 0.55, 1.8))
    return best[1], best[2]
