import os
import sys
import wave
import numpy as np
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "backend", "voice"))
import voiceprint

def load_wav(path):
    w = wave.open(path, "rb")
    n = w.getnframes()
    rate = w.getframerate()
    ch = w.getnchannels()
    raw = w.readframes(n)
    w.close()
    a = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
    if ch == 2:
        a = a.reshape(-1, 2).mean(axis=1)
    if rate != 16000:
        idx = np.linspace(0, len(a) - 1, int(len(a) * 16000 / rate))
        a = np.interp(idx, np.arange(len(a)), a)
    return a.astype(np.int16)

def main():
    print("ENROLLED=" + str(voiceprint.is_enrolled()))
    d = np.load(voiceprint.DEFAULT_PATH)
    print("NPZ-KEYS=" + str(list(d.keys())))
    for k in d.keys():
        arr = d[k]
        print("KEY " + str(k) + " shape=" + str(arr.shape) + " dtype=" + str(arr.dtype) + " norm=" + str(round(float(np.linalg.norm(arr)), 4)))
    for name in ("enroll-phone.wav", "enroll-pc.wav"):
        try:
            audio = load_wav(os.path.join(BASE, "data", name))
            ok, score = voiceprint.verify(audio)
            print("VERIFY " + name + " ok=" + str(ok) + " score=" + str(round(float(score), 3)))
        except Exception as e:
            print("VERIFY-ERROR " + name + " " + type(e).__name__ + " " + str(e)[:200])

if __name__ == "__main__":
    main()
