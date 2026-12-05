import json
import os
import time
import numpy as np
import sounddevice as sd
from faster_whisper import WhisperModel
import pyttsx3
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SERVER = "http://127.0.0.1:8002"
SAMPLE_RATE = 16000
CHUNK_SECONDS = 4
WAKE_WORDS = ["hello jarvis", "hey jarvis"]


def log(msg):
    path = os.path.join(BASE, "data", "voice.log")
    with open(path, "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M:%S") + " " + msg + "\n")
    print(msg, flush=True)


def mic_on():
    try:
        with open(os.path.join(BASE, "data", "settings.json"), "r", encoding="utf-8") as f:
            return json.load(f).get("mic", True)
    except Exception:
        return True


def speak(text):
    engine = pyttsx3.init()
    engine.say(text)
    engine.runAndWait()
    engine.stop()


def ask_jarvis(message):
    payload = json.dumps({"message": message}).encode("utf-8")
    req = urllib.request.Request(SERVER + "/api/chat", data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("reply", "")


def transcribe(model, audio):
    segments, _ = model.transcribe(audio.flatten(), beam_size=1)
    return " ".join([s.text for s in segments]).strip()


def main():
    log("VOICE-LISTENER-STARTED")
    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    log("WHISPER-TINY-LOADED")
    while True:
        if not mic_on():
            time.sleep(5)
            continue
        audio = sd.rec(int(CHUNK_SECONDS * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32")
        sd.wait()
        text = transcribe(model, audio).lower()
        if not text:
            continue
        log("HEARD: " + text)
        if any(w in text for w in WAKE_WORDS):
            log("WAKE-WORD-DETECTED")
            speak("Yes boss.")
            audio2 = sd.rec(int(8 * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32")
            sd.wait()
            command = transcribe(model, audio2)
            if command:
                log("COMMAND: " + command)
                reply = ask_jarvis(command)
                log("REPLY: " + reply[:200])
                speak(reply)


if __name__ == "__main__":
    main()
