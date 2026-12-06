import json
import os
import re
import threading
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
COMMAND_SECONDS = 8
AWAKE_SECONDS = 60
WAKE_WORDS = ["hello jarvis", "hey jarvis"]
STOP_WORDS = ["ruko", "ruk", "wait", "stop", "bas", "chup"]
BYE_WORDS = ["bye", "alvida", "goodbye"]

MODEL = None
stop_event = threading.Event()
speaking_done = threading.Event()
current_engine = None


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


def voice_mode():
    try:
        with open(os.path.join(BASE, "data", "voice-mode.json"), "r", encoding="utf-8") as f:
            return json.load(f).get("mode", "listener")
    except Exception:
        return "listener"


def transcribe(model, audio):
    segments, _ = model.transcribe(audio.flatten(), beam_size=1)
    return " ".join([s.text for s in segments]).strip()


def ask_jarvis(message):
    payload = json.dumps({"message": message}).encode("utf-8")
    req = urllib.request.Request(SERVER + "/api/chat", data=payload, headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data.get("reply", "")


def is_stop(text):
    words = text.lower().split()
    return any(w in words for w in STOP_WORDS)


def is_bye(text):
    lowered = text.lower()
    if "good bye" in lowered:
        return True
    return any(w in lowered.split() for w in BYE_WORDS)


def is_wake(text):
    t = text.lower()
    if "jarvis" in t or "jarviz" in t or "jarwis" in t:
        return True
    return any(w in t for w in WAKE_WORDS)


def strip_wake(text):
    cleaned = text.lower()
    cleaned = re.sub(r"\b(hello|hallo|hallu|helo|hey|hi)\s+(jarvis|jarviz|jarwis)\b", " ", cleaned)
    cleaned = re.sub(r"\b(jarvis|jarviz|jarwis)\b", " ", cleaned)
    for w in WAKE_WORDS:
        cleaned = cleaned.replace(w, " ")
    return " ".join(cleaned.split())


def barge_in_watcher():
    while not speaking_done.is_set():
        try:
            audio = sd.rec(int(2 * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32")
            sd.wait()
        except Exception:
            break
        if speaking_done.is_set():
            break
        try:
            text = transcribe(MODEL, audio)
        except Exception:
            continue
        if not text:
            continue
        log("BARGE-HEARD: " + text)
        if is_stop(text):
            log("BARGE-IN-STOP: " + text)
            stop_event.set()
            try:
                if current_engine is not None:
                    current_engine.stop()
            except Exception:
                pass
            break


def speak(text):
    global current_engine
    if not text:
        return
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    if not sentences:
        sentences = [text]
    stop_event.clear()
    speaking_done.clear()
    engine = pyttsx3.init()
    current_engine = engine
    watcher = threading.Thread(target=barge_in_watcher, daemon=True)
    watcher.start()
    try:
        for sentence in sentences:
            if stop_event.is_set():
                break
            engine.say(sentence)
            engine.runAndWait()
            if stop_event.is_set():
                break
    finally:
        speaking_done.set()
        try:
            engine.stop()
        except Exception:
            pass
        current_engine = None
        watcher.join(timeout=5)


def handle_command(command):
    log("COMMAND: " + command)
    try:
        reply = ask_jarvis(command)
    except Exception as e:
        reply = "Sorry boss, server se baat nahi ho payi."
        log("ASK-ERROR: " + str(e))
    log("REPLY: " + reply[:200])
    speak(reply)


def record_and_transcribe(seconds):
    audio = sd.rec(int(seconds * SAMPLE_RATE), samplerate=SAMPLE_RATE, channels=1, dtype="float32")
    sd.wait()
    return transcribe(MODEL, audio)


def main():
    global MODEL
    log("VOICE-LISTENER-STARTED")
    MODEL = WhisperModel("tiny", device="cpu", compute_type="int8")
    log("WHISPER-TINY-LOADED")
    awake_until = 0
    while True:
        if not mic_on():
            time.sleep(5)
            continue
        if voice_mode() == "live":
            log("VOICE-MODE-LIVE-EXIT")
            return
        if awake_until and time.time() > awake_until:
            awake_until = 0
            log("AWAKE-MODE-OFF")
        awake = awake_until > 0
        seconds = COMMAND_SECONDS if awake else CHUNK_SECONDS
        text = record_and_transcribe(seconds).lower()
        if not text:
            continue
        log("HEARD: " + text)
        if awake:
            cmd = strip_wake(text)
            if is_bye(cmd):
                awake_until = 0
                log("AWAKE-MODE-OFF")
                speak("Theek hai, boss.")
                continue
            if not cmd:
                speak("Yes boss.")
                awake_until = time.time() + AWAKE_SECONDS
                continue
            handle_command(cmd)
            awake_until = time.time() + AWAKE_SECONDS
            continue
        if is_wake(text):
            log("WAKE-WORD-DETECTED")
            rest = strip_wake(text)
            speak("Yes boss.")
            awake_until = time.time() + AWAKE_SECONDS
            log("AWAKE-MODE-ON")
            if rest:
                if is_bye(rest):
                    awake_until = 0
                    log("AWAKE-MODE-OFF")
                    speak("Theek hai, boss.")
                    continue
                handle_command(rest)
                awake_until = time.time() + AWAKE_SECONDS
                continue
            command = record_and_transcribe(COMMAND_SECONDS)
            if command:
                cmd = strip_wake(command.lower())
                if is_bye(cmd):
                    awake_until = 0
                    log("AWAKE-MODE-OFF")
                    speak("Theek hai, boss.")
                    continue
                if cmd:
                    handle_command(cmd)
                    awake_until = time.time() + AWAKE_SECONDS


if __name__ == "__main__":
    main()


