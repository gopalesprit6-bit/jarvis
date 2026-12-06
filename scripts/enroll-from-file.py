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
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BASE, "data", "enroll-phone.wav")
    print("ENROLL-FILE loading " + path)
    audio = load_wav(path)
    print("ENROLL-FILE seconds=" + str(round(len(audio) / 16000, 1)))
    vec = voiceprint.enroll(audio)
    print("ENROLL-SUCCESS voiceprint saved to " + voiceprint.DEFAULT_PATH)
    print("embedding dim=" + str(vec.size) + " norm=" + str(round(float(np.linalg.norm(vec)), 4)))
    ok, score_self = voiceprint.verify(audio)
    print("SELF-CHECK ok=" + str(ok) + " score=" + str(round(score_self, 3)) + " (same voice should be near 1.0)")

if __name__ == "__main__":
    main()
