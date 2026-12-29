"""24 s stereo print. Source files are original Sound renders at 48 kHz.
Use the score as the clock. Spot effects cross picture cuts where air and water continue.
"""

import json
import re
import subprocess
from fractions import Fraction
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d, maximum_filter1d
from scipy.signal import butter, resample_poly, sosfilt

ROOT = Path(__file__).resolve().parent.parent
src = ROOT / "sound"
rate = 48000
length = rate * 24
music = np.zeros((length, 2), dtype="float64")
air = music.copy()
fx = music.copy()


def db(d):
    return 10 ** (np.asarray(d) / 20)


def env(t, pairs):
    x, y = np.array(pairs).T
    return np.interp(t, x, y)[:, None]


def filt(a, c, f=2, kind="highpass"):
    return sosfilt(butter(f, c, btype=kind, fs=rate, output="sos"), a, axis=0)


sounds = {}
for source in ("kiln", "tidepool", "breaks", "strikes", "foley", "coast"):
    bank = src if source in ("kiln", "tidepool", "breaks") else ROOT.parent / "film/sound"
    x, sr = sf.read(bank / (source + ".wav"), always_2d=True)
    assert sr == rate and x.shape[1] == 2
    sounds[source] = x
time = np.arange(length) / rate


def spot(
    track,
    key,
    lo,
    hi,
    onto,
    level=0,
    attack=0.005,
    release=0.055,
    speed=1.0,
    pan=0.0,
    hp=42,
    lp=20200,
):
    # Times in seconds, levels in dB, pan from -1 (left) to +1 (right).
    a = sounds[key][round(lo * rate) : round(hi * rate)]
    if speed != 1.0:
        frac = Fraction(1 / speed).limit_denominator(700)
        a = resample_poly(a, frac.numerator, frac.denominator, axis=0)
    a = a.copy()
    if hp:
        a = filt(a, hp)
    if lp < 20000:
        a = filt(a, lp, kind="lowpass")
    start = round(onto * rate)
    t = np.arange(len(a)) / rate
    fade = (
        np.sin(np.pi * 0.5 * np.clip(np.minimum(t / attack, (len(a) / rate - t) / release), 0, 1))[
            :, None
        ]
        ** 2
    )
    a *= fade * (db(level) if isinstance(level, (int, float)) else db(env(t, level)))
    a *= np.sqrt([1.0 - pan, 1.0 + pan])
    track[max(0, start) : min(length, start + len(a))] += a[
        max(0, -start) : min(len(a), length - start)
    ]


# A sound cue is defined by the contact sample in the source and the destination
# picture frame. Handle length and variable speed never shift its contact.
def cue(
    track, key, lo, hit, hi, frame, gain, pan=0.0, speed=1.0, hp=52, lp=19800, ends=(0.009, 0.139)
):
    spot(
        track,
        key,
        lo,
        hi,
        frame / 24 - (hit - lo) / speed,
        gain,
        *ends,
        speed=speed,
        pan=pan,
        hp=hp,
        lp=lp,
    )


# Let the hollow notes breathe. Leave room for the valve noise and the first bass note.
music[:] = sounds["kiln"] * db(
    env(
        time,
        [
            (0, -12),
            (1.32, -3),
            (2.17, 1.7),
            (4.53, 1.25),
            (5.6, -0.42),
            (6.45, -0.77),
            (7.63, -2.25),
            (8.1, -0.52),
            (8.55, 1.05),
            (9.5, 0.05),
            (10.33, 0.59),
            (10.98, 0.85),
            (11.89, 1.1),
            (12.64, 0.54),
            (13.92, -2.88),
            (14.79, -4.39),
            (16.24, -4.25),
            (17.23, -4.46),
            (18.84, -4.06),
            (19.68, -3.61),
            (19.985, -2.91),
            (20.006, -0.27),
            (21.29, -0.23),
            (22.65, -2.27),
            (22.89, -97),
        ],
    )
)
# Perspective. The horn, seabird and shingle return on the final tidal pool.
spot(
    air,
    "coast",
    0,
    3.931,
    -0.05,
    [(0, 22), (1.44, 25.1), (2.32, 17), (3.01, 15), (3.67, 11)],
    0.1,
    0.58,
    hp=93,
)
spot(air, "tidepool", 0, 2.623, -0.023, 12.4, 0.064, 0.48, speed=0.871, pan=-0.226, hp=49)
spot(air, "tidepool", 3.562, 4.85, 0.813, 14.88, 0.04, 0.27, speed=0.957, pan=0.293, hp=148)
cue(fx, "strikes", 0, 0.015, 2.41, 1, -12.3, 0, 0.809, 33, 10450, (0.001, 0.45))
# Break the crust just before the breaker. Carry spray below the waterline.
cue(fx, "foley", 0, 0.05, 1.895, 58, -9.8, -0.197, 1.185, 43, 6200, (0.025, 0.42))
cue(fx, "breaks", 2.094, 2.195, 2.527, 77, -15.85, 0.088, 0.705, 41, 7600)
cue(air, "coast", 3.54, 4.217, 5.77, 87, 10.98, -0.18, 1.085, 105, 20000, (0.37, 0.45))
cue(fx, "foley", 2.978, 3.085, 4.207, 87, -10.88, 0.11, 0.922, 265, 15500, (0.038, 0.288))
cue(air, "tidepool", 6.621, 7.544, 9.478, 109, 7.91, -0.151, 1.14, 141, 2109, (0.27, 0.356))
cue(air, "breaks", 0.024, 0.121, 2.033, 109, 1.92, 0.228, 0.808, 67, 1681, (0.13, 0.71))
cue(fx, "breaks", 2.947, 3.024, 5.213, 133, -9.9, -0.28, 0.87, 50, 9373, (0.012, 0.724))
spot(
    air,
    "coast",
    5.32,
    19.194,
    5.367,
    [
        (0, 19.9),
        (0.89, 18.1),
        (2.2, 23),
        (3.31, 21.1),
        (4.29, 19.4),
        (5.99, 18.25),
        (6.61, 21.9),
        (8.68, 23.87),
        (9.61, 18.91),
        (11.45, 16.6),
        (13.24, 21.0),
    ],
    0.19,
    0.59,
    hp=63,
)
# A dry stroke of wood on the print; real fingers release in the following shot.
cue(fx, "strikes", 2.932, 2.992, 3.65, 158, -13.87, -0.178, 0.812, 74)
cue(fx, "foley", 9.407, 9.53, 10.38, 169, 1.15, 0.283, 0.813, 148)
cue(air, "coast", 3.706, 4.20, 5.522, 187, 9.7, -0.087, 1.43, 218, 19000, (0.17, 0.318))
cue(fx, "breaks", 5.608, 5.689, 6.59, 186, -12.81, 0.227, 0.728, 123, 12150)
cue(fx, "strikes", 10.92, 10.995, 13.812, 208, 6.73, 0.26, 0.741, 106, 20000, (0.022, 0.49))
cue(fx, "breaks", 11.062, 11.131, 12.31, 208, -9.42, 0.08, 0.697, 61, 6300)
cue(fx, "tidepool", 12.402, 12.523, 12.911, 237, 12.35, 0.047, 1.151, 267)
cue(fx, "foley", 12.04, 12.164, 12.666, 254, 12.84, -0.21, 0.831, 185)
cue(fx, "breaks", 8.355, 8.474, 10.5, 264, -11.83, -0.075, 0.865, 248, 14630, (0.039, 0.35))
cue(fx, "strikes", 4.921, 4.997, 5.47, 270, -17.63, 0.11, 1.094, 167)
# Space after the lid. A wave links the steam to the cliff. Set two replies
# on the fine subdivisions of the score before the final acceleration.
cue(air, "coast", 1.79, 2.46, 3.711, 291, 15.46, 0.19, 1.08, 76, 17880, (0.303, 0.464))
cue(fx, "strikes", 0, 0.012, 2.76, 288, -8.8, 0, 0.94, 31, 13000, (0.001, 0.678))
cue(fx, "breaks", 12.358, 12.47, 13.351, 308, -12.2, -0.23, 1.16, 72, 6300)
cue(fx, "strikes", 2.919, 2.989, 3.68, 317, -13.9, 0.22, 1.064, 111)
cue(fx, "strikes", 4.928, 4.991, 5.26, 323, -15.72, 0.1, 0.848, 141)
cue(fx, "tidepool", 14.431, 14.64, 17.348, 329, 11.77, -0.154, 1.13, 130, 19900, (0.046, 0.521))
cue(fx, "strikes", 8.876, 9.0, 10.04, 351, -7.15, 0.21, 1.21, 314)
cue(fx, "strikes", 4.92, 4.987, 5.56, 372, -13.75, -0.124, 0.71, 121)
cue(
    fx,
    "foley",
    14,
    14.185,
    15.922,
    443,
    [(0, -22), (0.66, -15), (1.11, -13), (1.41, -17)],
    0.05,
    1.011,
    184,
    13700,
    (0.029, 0.194),
)
# The last hit is part of the score. Only its sub-bass gets a little weight.
cue(fx, "strikes", 0, 0.012, 2.23, 480, -9.27, 0, 0.843, 34, 933, (0.001, 0.667))
spot(
    air,
    "coast",
    18.478,
    23.92,
    19.445,
    [(0, 12), (0.47, 14.7), (1.04, 17.0), (2.0, 15.65), (3.5, 18.83), (4.04, 15.8)],
    0.41,
    0.6,
    speed=1.181,
    hp=85,
)
spot(air, "tidepool", 18.03, 23.867, 19.54, 20.87, 0.42, 0.47, speed=1.19, pan=0.142, hp=109)
spot(air, "tidepool", 0.155, 2.523, 21.363, 3.17, 0.14, 0.446, speed=0.871, pan=-0.281, hp=49)
# Stereo print.
air *= db(
    env(
        time,
        [
            (0, -2.5),
            (1.48, -1.23),
            (3.35, -0.6),
            (4.9, 0.5),
            (5.5, 0.3),
            (8.0, 0.14),
            (11.0, -0.1),
            (14.0, 0.6),
            (17.0, 0.0),
            (19.2, -0.1),
            (20.05, -2.3),
            (21.9, -1.6),
            (23.4, -2.45),
        ],
    )
)
envelope = env(
    time,
    [
        (0, 0),
        (0.007, 1.0),
        (23.34, 1.0),
        (23.689, 0.794),
        (23.899, 0.196),
        (23.98, 0.003),
        (24.0, 0.0),
    ],
)
mix = filt(music + fx + air, 25) * envelope


def measure(x):
    out = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostdin",
            "-f",
            "f32le",
            "-ac",
            "2",
            "-ar",
            str(rate),
            "-i",
            "-",
            "-af",
            "loudnorm=I=-15:TP=-1.5:LRA=10:print_format=json",
            "-f",
            "null",
            "-",
        ],
        input=x.astype("<f4").tobytes(),
        capture_output=True,
        check=True,
    )
    r = json.loads(re.search(r"\{[^{}]+\}", out.stderr.decode()).group(0))
    return float(r["input_i"]), float(r["input_tp"]), float(r["input_lra"])


# Static gain, stereo linked peak control, no per-shot loudness normalization.
def master(a):
    i, p, lra = measure(a)
    print("premix", i, p, lra)
    peak = np.max(abs(a), axis=1)
    ampl = -15.22 - i
    for passid in range(2):
        gain = db(ampl)
        ceiling = db(-2.1)
        protect = maximum_filter1d(peak, 1101, mode="nearest")
        reduce = np.minimum(1, ceiling / np.maximum(protect * gain, 1e-6))
        # Smooth in a 2 ms window, with 11.5 ms lookahead and release margin.
        reduce = gaussian_filter1d(reduce, 91, mode="nearest")
        y = a * gain * reduce[:, None]
        i, p, lra = measure(y)
        print(
            "master",
            i,
            "LUFS",
            p,
            "dBTP",
            "LRA",
            lra,
            "maximum attenuation",
            round(-20 * np.log10(reduce.min()), 2),
        )
        if abs(i + 15.22) < 0.07:
            break
        ampl += -15.22 - i
    assert p < -1.5 and abs(i + 15.22) < 0.25
    return y, gain * reduce[:, None]


if __name__ == "__main__":
    full, link = master(mix)
    sf.write(src / "mix.wav", full, rate, subtype="PCM_24")
    check = np.zeros_like(full)
    for label, a in [("score", music), ("ambience", air), ("sync", fx)]:
        stem = filt(a, 25) * envelope * link
        assert np.max(abs(stem)) < 1
        sf.write(src / (label + ".wav"), stem, rate, subtype="PCM_24")
        check += sf.read(src / (label + ".wav"))[0]
    max_err = float(np.max(abs(check - sf.read(src / "mix.wav")[0])))
    print("sum of three stems vs master, max absolute sample error", max_err)
    assert max_err < 3.5e-7
