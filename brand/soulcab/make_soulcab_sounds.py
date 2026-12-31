"""Makes Soulcab's sixteen sounds from sine waves and noise. Original work for Soulcab; no recording or Wuber sound is used.

    python3 brand/soulcab/make_soulcab_sounds.py <out folder>

Needs numpy and ffmpeg (libvorbis). Same input, same sound: the noise is seeded. The file names are the ones the addon plays.
"""
import os, subprocess, sys
import numpy as np

SR = 44100
NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}
rng = np.random.default_rng(1)


def hz(name):
    return 440 * 2 ** ((NOTE[name[:-1]] + 12 * (int(name[-1]) + 1) - 69) / 12)


def tone(f, dur, kind="bell", glide=1.0):
    t = np.arange(int(SR * dur)) / SR
    ph = 2 * np.pi * np.cumsum(f * glide ** (t / dur)) / SR
    parts = {"bell": [(1, 1, 5), (2.0, .45, 8), (3.01, .22, 13), (5.4, .1, 24)],      # glass
             "wood": [(1, 1, 16), (3.9, .25, 40), (9.2, .06, 70)],                        # marimba
             "horn": [(1, 1, 3), (2, .6, 3.5), (3, .4, 4), (4, .22, 5), (5, .12, 6)],     # a soft cab horn
             "pad": [(1, 1, 2), (1.005, .8, 2), (2, .25, 3), (.5, .4, 2)]}[kind]
    y = sum(a * np.sin(ph * m) * np.exp(-d * t / max(dur, .25) * .9) for m, a, d in parts)
    att = {"bell": .003, "wood": .002, "horn": .018, "pad": .12}[kind]
    y *= np.minimum(1, t / att) * np.minimum(1, (dur - t) / min(.06, dur / 3))
    return y / sum(p[1] for p in parts)


def hiss(dur, up=True):
    n = int(SR * dur)
    t = np.linspace(0, 1, n)
    x = np.diff(rng.standard_normal(n + 1))
    k = np.exp(-np.linspace(0, 5, 24)); x = np.convolve(x, k / k.sum(), "same")
    return x * (t ** 2 * np.minimum(1, (1 - t) * 12) if up else (1 - t) ** 3)


def mix(length, *parts):
    """parts: (start second, samples, gain, pan -1..1)"""
    out = np.zeros((int(SR * length), 2))
    for at, y, g, pan in parts:
        i = int(at * SR)
        y = y[: max(0, len(out) - i)]
        for ch, k in ((0, np.sqrt((1 - pan) / 2)), (1, np.sqrt((1 + pan) / 2))):
            out[i:i + len(y), ch] += y * g * k
            j = i + int(SR * (.057 if ch else .071))                                        # one short echo, for room
            e = y[: max(0, len(out) - j)]
            out[j:j + len(e), 1 - ch] += e * g * k * .18
    f = int(SR * .025)
    out[-f:] *= np.linspace(1, 0, f)[:, None]
    return out


def run(notes, step, dur, kind="bell", start=0, g=1):
    return [(start + i * step, tone(hz(n), dur, kind), g, (-.25, .25)[i % 2]) for i, n in enumerate(notes)]


def meter(at, g=.5):
    """a taxi meter's tick"""
    return (at, tone(2300, .035, "wood"), g, 0)


SOUNDS = {  # name: (peak, samples)
    "tap": (.35, mix(.11, meter(0, 1), (0, tone(900, .06, "wood"), .6, 0))),
    "error": (.6, mix(.36, *run(["E4", "C4"], .11, .22, "wood"))),
    "ride_request": (.8, mix(.6, *run(["G5", "G5"], .15, .13, "horn"), *run(["D6"], 0, .3, "bell", .3, .8))),
    "driver_yes": (.7, mix(.5, *run(["A5", "E6"], .1, .35))),
    "summon_ready": (.85, mix(1.25, (0, hiss(.4), .35, 0), *run(["D5", "A5", "D6", "F#6"], .09, .75, "bell", .3), (.25, tone(hz("D4"), .95, "pad"), .7, 0))),
    "paid": (.7, mix(.56, meter(0), meter(.06), *run(["B5", "E6"], .08, .4, "bell", .1))),
    "payment_ready": (.6, mix(.44, meter(0), *run(["E6"], 0, .35, "bell", .06))),
    "food_on_way": (.6, mix(.6, *run(["C5", "E5", "G5"], .11, .3, "wood"))),
    "food_arrived": (.7, mix(.78, *run(["C5", "E5", "G5"], .09, .3, "wood"), *run(["C6"], 0, .48, "bell", .28))),
    "chat_lead": (.5, mix(.4, *run(["F#5", "B5"], .09, .24, "wood"))),
    "milestone": (.8, mix(1.35, *run(["G4", "B4", "D5", "G5"], .11, .5), *run(["B5", "D6"], .02, .85, "bell", .46), (.4, tone(hz("G3"), .9, "pad"), .7, 0))),
    "baller_mode": (.8, mix(1.4, *run(["E4", "G4", "A4"], .13, .2, "horn"), *run(["C5"], 0, .6, "horn", .42), *run(["E6", "A6"], .09, .6, "bell", .62, .6))),
    "wuber_hour": (.85, mix(1.55, *run(["C5", "C5"], .17, .14, "horn"), *run(["C5", "E5", "G5", "C6"], .1, .8, "bell", .42), (.4, tone(hz("C4"), 1.1, "pad"), .7, 0))),
    "glow_up_bronze": (.75, mix(.97, (0, hiss(.25), .2, 0), *run(["D5", "A5"], .12, .7, "bell", .15))),
    "glow_up_silver": (.8, mix(1.17, (0, hiss(.3), .25, 0), *run(["D5", "A5", "D6"], .11, .8, "bell", .18))),
    "glow_up_gold": (.85, mix(1.47, (0, hiss(.4), .3, 0), *run(["D5", "F#5", "A5", "D6", "F#6"], .1, .9, "bell", .22), (.3, tone(hz("D4"), 1.1, "pad"), .8, 0))),
}


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for name, (peak, y) in SOUNDS.items():
        pcm = (y / np.abs(y).max() * peak * 32767).astype("<i2").tobytes()
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "libvorbis", "-q:a", "4",
                        "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact", os.path.join(out, name + ".ogg")], input=pcm, check=True)


main()
