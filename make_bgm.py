"""make_bgm.py — 纯标准库合成 ambient BGM（零依赖、零版权）
和弦 pad（Am-F-C-G 流行进行）+ 90BPM 轻节拍 + 呼吸感 LFO
输出：docs/bgm.wav（44100Hz 16bit 单声道）
"""
import math
import random
import struct
import wave

SR = 44100
DUR = 82                                   # 覆盖视频 1:20 + 余量
N = int(SR * DUR)
buf = [0.0] * N

# 和弦进行（A 小调流行进行，各音频率 Hz）
CHORDS = [
    [220.00, 261.63, 329.63],              # Am
    [174.61, 220.00, 261.63],              # F
    [130.81, 196.00, 261.63],              # C
    [196.00, 246.94, 293.66],              # G
]
CHORD_DUR = 4.0                            # 每和弦 4 秒
ATT, REL = 0.8, 0.8                        # 和弦包络：防接缝咔哒

# ---------- pad：三音正弦叠加 + 梯形包络 ----------
n_chords = int(math.ceil(DUR / CHORD_DUR))
for ci in range(n_chords):
    t0 = ci * CHORD_DUR
    t1 = min(t0 + CHORD_DUR, DUR)
    i0, i1 = int(t0 * SR), int(t1 * SR)
    for i in range(i0, i1):
        t = i / SR
        # 梯形包络
        dt_in, dt_out = t - t0, t1 - t
        env = min(dt_in / ATT, 1.0, dt_out / REL)
        # 全局呼吸 LFO
        breath = 0.85 + 0.15 * math.sin(2 * math.pi * 0.08 * t)
        s = 0.0
        for f in CHORDS[ci % 4]:
            s += math.sin(2 * math.pi * f * t)
        buf[i] += 0.055 * env * breath * s / 3

# ---------- kick：90BPM，55Hz 指数衰减 ----------
BEAT = 60 / 90                             # 0.6667s
for b in range(int(DUR / BEAT)):
    t0 = b * BEAT
    i0 = int(t0 * SR)
    for j in range(int(0.25 * SR)):
        idx = i0 + j
        if idx >= N:
            break
        tj = j / SR
        buf[idx] += 0.09 * math.sin(2 * math.pi * 55 * tj) * math.exp(-tj * 18)

# ---------- hihat：八分音符，轻噪声突发 ----------
random.seed(7)                             # 固定种子：可复现
for b in range(int(DUR / (BEAT / 2))):
    t0 = b * BEAT / 2
    i0 = int(t0 * SR)
    for j in range(int(0.03 * SR)):
        idx = i0 + j
        if idx >= N:
            break
        tj = j / SR
        buf[idx] += 0.012 * (random.random() * 2 - 1) * math.exp(-tj * 120)

# ---------- 全局淡入淡出 ----------
FADE_IN, FADE_OUT = 2.0, 3.5
for i in range(N):
    t = i / SR
    g = 1.0
    if t < FADE_IN:
        g *= t / FADE_IN
    if t > DUR - FADE_OUT:
        g *= max(0.0, (DUR - t) / FADE_OUT)
    buf[i] *= g

# ---------- 写 wav ----------
with wave.open("docs/bgm.wav", "w") as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(b"".join(
        struct.pack("<h", max(-32767, min(32767, int(v * 32767))))
        for v in buf))
print(f"✅ BGM 已生成：docs/bgm.wav（{DUR}s，Am-F-C-G @ 90BPM）")
