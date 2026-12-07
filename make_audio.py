#!/usr/bin/env python3
"""Synth pad soundtrack: 80s New Age ambient — pure stdlib WAV."""
import math, struct, wave, os
SR = 44100
DUR = 60.0
N = int(SR*DUR)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio.wav")

def note(f, t, dur, amp=0.2, detune=0.001):
    n0, n1 = int(t*SR), int((t+dur)*SR)
    seg = []
    for i in range(n0, min(n1, N)):
        tt = (i-n0)/SR
        env = min(tt/1.5, 1.0)*math.exp(-tt*0.35)
        v = math.sin(2*math.pi*f*tt) + 0.5*math.sin(2*math.pi*f*(1+detune)*tt) + 0.35*math.sin(2*math.pi*f*0.5*tt)
        seg.append(v*env*amp)
    return seg

buf = [0.0]*N
# chord progression: Am - F - C - G feel (new age)
chords = [(220.0, 261.63, 329.63), (174.61, 220.0, 349.23), (130.81, 261.63, 392.0), (196.0, 246.94, 392.0)]
bar = 7.5
for ci, ch in enumerate(chords):
    for rep in range(2):
        t0 = ci*bar + rep*bar/2
        if t0 >= DUR: break
        for k, f in enumerate(ch):
            for i, v in enumerate(note(f*0.5, t0, bar*0.55, amp=0.10-0.02*k)):
                buf[t0*SR.__int__() if False else int(t0*SR)+i] += v
# shimmer bells
import random
rnd = random.Random(5)
for _ in range(40):
    t0 = rnd.uniform(2, DUR-4)
    f = rnd.choice([880, 1108.7, 1318.5, 1760])
    for i, v in enumerate(note(f, t0, 3.0, amp=0.05)):
        j = int(t0*SR)+i
        if j < N: buf[j] += v
# gentle noise wash (vapor)
for i in range(N):
    buf[i] += 0.01*math.sin(2*math.pi*55*i/SR)*math.sin(i*0.0001)
peak = max(abs(min(buf)), max(buf))
data = b''.join(struct.pack('<h', int(32767*0.8*b/peak)) for b in buf)
w = wave.open(OUT, 'wb')
w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes(data); w.close()
print("audio done", os.path.getsize(OUT))
