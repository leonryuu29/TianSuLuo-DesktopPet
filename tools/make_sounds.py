# -*- coding: utf-8 -*-
"""
天素罗原创音效合成器（开发期工具，运行桌宠时不需要）

用谐波叠加 + 共振峰从零合成，没有采样任何人的录音，也没有克隆任何声优。
"欧耶" 的音高走向是先扬后塌、尾巴往下掉，所以听起来像在哭丧。

用法: uv run --with numpy python tools/make_sounds.py
"""
import os
import wave

import numpy as np

SR = 32000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sounds")
RNG = np.random.default_rng(39)

# 元音共振峰 (F1, F2, F3)，已按小体型玩偶上移
V = {
    "o": (640, 1050, 3300), "u": (430, 900, 3100), "i": (380, 3100, 3900),
    "e": (740, 2650, 3700), "a": (1080, 1750, 3500), "l": (430, 1500, 3400),
    "y": (380, 2500, 3300), "m": (330, 1300, 2900), "h": (900, 1700, 3300),
}


def curve(points, n):
    """[(秒, 值), ...] 插值成逐采样曲线"""
    t, v = zip(*points)
    return np.interp(np.arange(n) / SR, t, v)


def voice(dur, f0, vowels, amp, vib=0.0, vib_hz=6.5, breath=0.03):
    """f0 / amp: [(秒, 值)]；vowels: [(秒, 元音)]"""
    n = int(dur * SR)
    t = np.arange(n) / SR
    pitch = curve(f0, n) * (1 + vib * np.sin(2 * np.pi * vib_hz * t))
    phase = 2 * np.pi * np.cumsum(pitch) / SR
    forms = [curve([(a, V[v][i]) for a, v in vowels], n) for i in range(3)]

    def envelope(freq):
        g = 0.0
        for f, bw, gain in zip(forms, (130, 190, 280), (1.0, 0.75, 0.35)):
            g = g + gain / (1 + ((freq - f) / bw) ** 2)
        return g + 0.015

    x = np.zeros(n)
    for k in range(1, 40):
        freq = pitch * k
        if freq.min() > SR * 0.45:
            break
        x += np.where(freq < SR * 0.45, np.sin(phase * k) * envelope(freq) / k ** 0.65, 0)
    noise = np.convolve(RNG.normal(size=n), np.ones(4) / 4, "same")
    x = x / np.abs(x).max() + breath * noise
    return x * curve(amp, n)


def silence(dur):
    return np.zeros(int(dur * SR))


def save(name, x, peak=0.8):
    fade = int(0.006 * SR)
    x = x.copy()
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade:] *= np.linspace(1, 0, fade)
    x = np.tanh(1.3 * x / np.abs(x).max())
    pcm = (x / np.abs(x).max() * peak * 32767).astype("<i2")
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print(f"{name:12s} {len(x) / SR:.2f}s")


def ouye(p=1.0, s=1.0, droop=1.0, vib=0.012):
    """欧——耶——：p 音高倍率，s 时长倍率，droop 越小尾巴塌得越狠"""
    f0 = [(0, 347), (.12, 364), (.28, 398), (.40, 380), (.60, 378), (.72, 360),
          (.82, 345 * droop), (.95, 295 * droop)]
    amp = [(0, 0), (.05, .9), (.2, .85), (.38, .45), (.55, 1), (.75, .85), (.86, .35), (.95, 0)]
    vow = [(0, "o"), (.22, "u"), (.40, "i"), (.52, "e"), (.95, "e")]
    sc = lambda pts, k=1.0: [(a * s, b * k) for a, b in pts]
    return voice(.95 * s, sc(f0, p), [(a * s, b) for a, b in vow], sc(amp), vib=vib)


def oulou(p=1.0, s=1.0):
    """哦——漏——：一路往下掉"""
    f0 = [(0, 400), (.15, 430), (.38, 370), (.48, 390), (.62, 350), (1.05, 215)]
    amp = [(0, 0), (.05, .9), (.3, .8), (.40, .3), (.50, 1), (.8, .7), (1.05, 0)]
    vow = [(0, "o"), (.32, "o"), (.40, "l"), (.50, "o"), (.8, "u"), (1.05, "u")]
    sc = lambda pts, k=1.0: [(a * s, b * k) for a, b in pts]
    return voice(1.05 * s, sc(f0, p), [(a * s, b) for a, b in vow], sc(amp), vib=.03, vib_hz=7)


def syllable(dur, hz0, hz1, v0, v1, breath=.03):
    return voice(dur, [(0, hz0), (dur, hz1)], [(0, v0), (dur * .3, v1), (dur, v1)],
                 [(0, 0), (dur * .2, 1), (dur * .7, .8), (dur, 0)], breath=breath)


def cry():
    """呜哇啊啊啊——，后半段抽抽"""
    head = voice(1.0, [(0, 330), (.3, 520), (.7, 500), (1, 430)], [(0, "u"), (.25, "a"), (1, "a")],
                 [(0, 0), (.1, .7), (.35, 1), (.9, .9), (1, .2)], vib=.05, vib_hz=8)
    sobs = [np.r_[syllable(.17, 470 - 25 * i, 380 - 25 * i, "h", "a", .12), silence(.06)] for i in range(4)]
    return np.r_[head, *sobs]


def lue():
    """略略略略略"""
    return np.concatenate([syllable(.13, 430 + 18 * (i % 2), 400, "l", "e") for i in range(6)])


def hehe():
    """嘿嘿嘿（憋着坏）"""
    return np.concatenate([np.r_[syllable(.12, 400 - 16 * i, 340 - 16 * i, "h", "e", .14), silence(.05)]
                           for i in range(4)])


def crunch():
    out = []
    for _ in range(4):
        n = int(.13 * SR)
        x = np.zeros(n)
        for at in RNG.integers(0, int(n * .6), 14):
            m = min(n - at, int(RNG.uniform(.003, .014) * SR))
            x[at:at + m] += RNG.normal(size=m) * np.linspace(1, 0, m) * RNG.uniform(.4, 1)
        x = np.diff(x, prepend=0)
        out += [x, silence(.11)]
    return np.concatenate(out)


def sweep(dur, f0, f1, wobble=0.0, wob_hz=18, decay=5.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur) * (1 + wobble * np.sin(2 * np.pi * wob_hz * t) * np.exp(-3 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + .3 * np.sin(2 * ph)) * np.exp(-decay * t)


def snore():
    n = int(1.5 * SR)
    t = np.arange(n) / SR
    rumble = np.sign(np.sin(2 * np.pi * 34 * t)) * .4 + RNG.normal(size=n) * .5
    rumble = np.convolve(rumble, np.ones(24) / 24, "same") * np.sin(np.pi * np.clip(t / .8, 0, 1)) ** 2
    whistle = np.sin(2 * np.pi * np.cumsum(np.interp(t, [.9, 1.5], [900, 620])) / SR)
    whistle *= .16 * np.sin(np.pi * np.clip((t - .9) / .6, 0, 1))
    return rumble + whistle


def main():
    os.makedirs(OUT, exist_ok=True)
    save("ouye_1", ouye())
    save("ouye_2", ouye(1.12, .82))
    save("ouye_3", ouye(.86, 1.15, .85, .02))
    save("ouye_sad_1", ouye(.80, 1.6, .72, .035))
    save("ouye_spin_1", np.concatenate([ouye(1 + .06 * i, .55) for i in range(4)]))
    save("oulou_1", oulou())
    save("oulou_2", np.concatenate([oulou(1.15, .55), oulou(1.05, .55), oulou(.92, 1.0)]))
    save("cry_1", cry())
    save("lue_1", lue())
    save("hehe_1", hehe())
    save("crunch_1", crunch(), .5)
    save("boing_1", sweep(.45, 170, 330, .35), .6)
    save("splat_1", np.r_[sweep(.16, 190, 60, decay=14), sweep(.2, 420, 300, .2, decay=12) * .4], .8)
    save("snore_1", snore(), .4)


if __name__ == "__main__":
    main()
