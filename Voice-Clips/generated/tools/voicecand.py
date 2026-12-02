"""Raw Kokoro stock male voices on role test lines: pitch, range, syllable rate, brightness (no processing), to pick blends near the style targets."""
import sys, os, json, numpy as np; sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault("OMP_NUM_THREADS", "4")
from voice import kokoro, rs
import vmetrics, vsummary, soundfile as sf
LINES = {
 "rink": ["Boston.", "from Pittsburgh,", "for roughing.", "Seattle.", "from Tampa Bay,", "for abuse of officials."],
 "hl": ["the Boston Bruins,", "Climate Pledge Arena in Seattle,", "the Toronto Maple Leafs.", "the Spectrum in Philadelphia,"],
 "scout": ["Sean has scored 120 goals and 280 points in 410 games over six seasons. Last season he had 22 goals and 51 points in 80 games. His best year was twenty twenty-three with 61 points. Use Sean on your second line where he can chip in.",
           "Welcome to a sold out Climate Pledge Arena, home of the Kraken. Seattle comes in with a deep forward group and a goalie who can steal a game on any night."],
}
VOICES = ["am_adam", "am_echo", "am_eric", "am_fenrir", "am_liam", "am_michael", "am_onyx", "am_puck", "am_santa", "bm_daniel", "bm_fable", "bm_george", "bm_lewis"]
if __name__ == "__main__":
    k = kokoro(); out = {}
    for v in VOICES:
        out[v] = {}
        for grp, lines in LINES.items():
            rows = []
            for t in lines:
                a, sr = k.create(t, voice=v, speed=1.0, lang="en-us"); a = a.astype(np.float64)
                p = f"/workspace/voice-review/work/cand_{v}_{grp}_{len(rows)}.wav"; sf.write(p, a, sr)
                m = vmetrics.measure(p); m["syl"] = vsummary.syllables(t); m["sps"] = m["syl"] / max(m["span"], 0.05); rows.append(m)
            out[v][grp] = {x: float(np.median([r[x] for r in rows])) for x in ("f0_med", "f0_p10", "f0_p90", "f0_range_st", "f0_sd_st", "sps", "tilt", "centroid", "hi2k", "pause_med")}
        print(v, {g: (round(d["f0_med"]), round(d["f0_range_st"], 1), round(d["sps"], 2), round(d["centroid"])) for g, d in out[v].items()}, flush=True)
    json.dump(out, open("/workspace/voice-review/metrics/candidates.json", "w"), indent=1)
