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
    phone = load_wav(os.path.join(BASE, "data", "enroll-phone.wav"))
    pc = load_wav(os.path.join(BASE, "data", "enroll-pc.wav"))
    print("COMBINED phone-sec=" + str(round(len(phone) / 16000, 1)) + " pc-sec=" + str(round(len(pc) / 16000, 1)))
    both = np.concatenate([phone, pc])
    vec = voiceprint.enroll(both)
    print("ENROLL-SUCCESS voiceprint saved to " + voiceprint.DEFAULT_PATH)
    print("embedding dim=" + str(vec.size) + " norm=" + str(round(float(np.linalg.norm(vec)), 4)))
    for name, audio in (("phone", phone), ("pc", pc), ("both", both)):
        ok, score = voiceprint.verify(audio)
        print("SELF-CHECK " + name + " ok=" + str(ok) + " score=" + str(round(score, 3)))

if __name__ == "__main__":
    main()
