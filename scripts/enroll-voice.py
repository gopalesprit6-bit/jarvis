import os
import sys
import time
import numpy as np
import sounddevice as sd

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(BASE, "backend", "voice"))
import voiceprint

SECONDS = 30
RATE = 16000


def main():
    print("Jarvis voice enrollment - speak naturally for 30 seconds.")
    print("Read a few sentences out loud, normal voice, near the laptop.")
    print("Recording starts in 3 seconds ...")
    time.sleep(3)
    print("RECORDING - speak now")
    audio = sd.rec(int(SECONDS * RATE), samplerate=RATE, channels=1, dtype="int16")
    sd.wait()
    print("RECORDING-DONE - computing voiceprint ...")
    vec = voiceprint.enroll(audio.reshape(-1))
    print("ENROLL-SUCCESS voiceprint saved to " + voiceprint.DEFAULT_PATH)
    print("embedding dim=" + str(vec.size) + " norm=" + str(round(float(np.linalg.norm(vec)), 4)))
    ok, score_self = voiceprint.verify(audio.reshape(-1))
    print("SELF-CHECK ok=" + str(ok) + " score=" + str(round(score_self, 3)) + " (same voice should be near 1.0)")
    print("Done. Jarvis will now only reply to and work for this voice.")


if __name__ == "__main__":
    main()
