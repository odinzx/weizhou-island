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
for source in ("tide", "strikes", "foley", "coast"):
    x, sr = sf.read(src / (source + ".wav"), always_2d=True)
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


music[:] = sounds["tide"] * db(
    env(
        time,
        [
            (0, 0.8),
            (1.68, 1.5),
            (1.99, -1.1),
            (2.6, -1),
            (3.82, -0.38),
            (4.75, -0.25),
            (5.91, 0.1),
            (6, 0.09),
            (7.97, -0.55),
            (8.23, -0.75),
            (8.71, 0),
            (10.86, 0),
            (11.0, -0.35),
            (13.0, -0.65),
            (14.09, -0.25),
            (16.0, -0.05),
            (17.9, -0.74),
            (19.81, -1.3),
            (19.997, -0.14),
            (20.67, 1.1),
            (22.0, 1.7),
            (23.75, 0.82),
        ],
    )
)
# Surf arrives before the first cut. The largest splash is offset 120 ms into shot 3.
spot(
    air,
    "coast",
    0,
    3.82,
    0,
    [(0, 20.7), (1.46, 22), (2.2, 14.1), (2.85, 9.2), (3.56, 10.4)],
    0.048,
    0.63,
    hp=80,
)
spot(
    air,
    "coast",
    3.66,
    6.18,
    2.445,
    [(0, 8.2), (0.59, 11), (0.98, 11.3), (1.54, 14.1), (2.22, 9)],
    0.49,
    0.38,
    hp=83,
)
# The bubbles in the beach bed cross the change in acoustic space.
spot(
    air,
    "coast",
    10.11,
    12.69,
    3.588,
    [(0, 3), (0.48, 29), (0.97, 26), (1.48, 15)],
    0.28,
    0.51,
    hp=75,
    lp=3200,
)
spot(
    air,
    "coast",
    5.16,
    24,
    5.16,
    [
        (0, 17),
        (0.85, 20.6),
        (3.1, 18),
        (4, 23),
        (5, 16.3),
        (6.75, 16.9),
        (7.8, 24.2),
        (9, 20),
        (12, 15.2),
        (13.7, 18.6),
        (14.79, 15.7),
        (15.6, 19),
        (16.74, 23.2),
        (18.63, 23.4),
    ],
    0.23,
    0.48,
    hp=78,
)
# Close textures. Keep the central channel clear for the plucked line.
spot(fx, "foley", 0, 1.88, 1.942, -9.2, 0.035, 0.326, speed=1.08, pan=-0.19, hp=45, lp=6100)
spot(fx, "foley", 3.002, 4.18, 2.939, -10.8, 0.018, 0.213, speed=0.93, pan=-0.16, hp=250)
spot(fx, "foley", 7.017, 8.52, 4.868, -6.7, 0.088, 0.37, speed=0.767, pan=-0.31, hp=88, lp=5600)
spot(fx, "foley", 9.435, 10.51, 6.397, 1.9, 0.034, 0.25, speed=0.88, pan=0.36, hp=127, lp=8000)
spot(fx, "coast", 3.808, 5.57, 6.578, 8, 0.14, 0.42, speed=1.24, pan=-0.19, hp=269)
spot(fx, "foley", 11.94, 12.64, 9.839, 15.3, 0.08, 0.11, speed=0.94, pan=0.14, hp=165, lp=10500)
spot(fx, "coast", 1.87, 3.78, 12.56, 12.7, 0.39, 0.61, speed=1.14, pan=0.16, hp=130)
# Percussion bridges: wood at 6, the chapel bell over the wall at 8,
# the first brush stroke at 11, then the last roll and one low landing.
spot(fx, "strikes", 2.92, 3.81, 5.918, -11, 0.02, 0.19, speed=0.90, pan=-0.14, hp=123)
spot(fx, "strikes", 10.939, 13.77, 7.927, 4.8, 0.024, 0.43, speed=0.845, pan=0.22, hp=105)
spot(fx, "strikes", 4.919, 5.26, 9.929, -15, 0.03, 0.15, speed=0.87, pan=0.18, hp=96)
spot(fx, "strikes", 0, 2.70, 10.997, -12, 0.001, 0.73, speed=0.94, hp=30)
spot(fx, "strikes", 8.96, 10.35, 13.953, -10, 0.014, 0.32, speed=1.09, pan=-0.35, hp=345)
spot(
    fx,
    "foley",
    14.0,
    15.76,
    18.463,
    [(0, -25), (0.69, -16), (1.16, -12), (1.54, -13)],
    0.024,
    0.13,
    speed=0.924,
    pan=0.06,
    hp=203,
)
spot(fx, "strikes", 0, 2.80, 19.999, -6.55, 0.001, 0.46, speed=0.89, hp=30)
mix = filt(music + fx + air, 24)
mix *= env(time, [(0, 0), (0.002, 1.0), (23.58, 1.0), (23.89, 0.62), (23.99, 0.016), (24.0, 0.0)])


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
    ampl = -15.12 - i
    for passid in range(2):
        gain = db(ampl)
        ceiling = db(-1.94)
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
        if abs(i + 15.12) < 0.07:
            break
        ampl += -15.12 - i
    assert p < -1.5 and abs(i + 15.12) < 0.25
    return y


if __name__ == "__main__":
    sf.write(src / "mix.wav", master(mix), rate, subtype="PCM_24")
