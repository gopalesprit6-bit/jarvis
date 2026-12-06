import asyncio
import base64
import collections
import json
import os
import queue
import sys
import threading
import time
import urllib.request
import urllib.error
import numpy as np
import sounddevice as sd
import websockets
from dotenv import load_dotenv

BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SERVER = "http://127.0.0.1:8002"
MODEL = "models/gemini-2.5-flash-native-audio-preview-12-2025"
WS_URL = "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1alpha.GenerativeService.BidiGenerateContent"
INPUT_RATE = 16000
OUTPUT_RATE = 24000
LOG_PATH = os.path.join(BASE, "data", "gemini-live.log")
MODE_PATH = os.path.join(BASE, "data", "voice-mode.json")
BYE_WORDS = ["bye", "alvida", "goodbye"]

STOP = threading.Event()
END_BYE = threading.Event()
PLAY_QUEUE = queue.Queue()
MIC_QUEUE = queue.Queue(maxsize=20)
BACKLOG_DROPS = [0]
PAUSED = threading.Event()
INTERRUPTED_AT = [0.0]
RING = collections.deque()
RING_LOCK = threading.Lock()
TURN = [0]
TURN_TIME = [0.0]
BYE_TURN = [0]
GATE = {"enrolled": None, "last_is_gopal": True, "last_score": 0.0, "last_turn": 0, "last_time": 0.0, "not_enrolled_logged": False, "identity_until": 0.0}
IDENTITY_BUF = ["", 0.0]
OVER_SEEN = [False]
SUPPRESS_REPLY = [-1]

SYSTEM_INSTRUCTION = (
    "You are Jarvis, the personal assistant of Gopal, talking on a phone call. "
    "Be warm and natural like a close friend, keep replies short and conversational, "
    "and speak in the same language Gopal uses, Hindi, Hinglish or English. "
    "You never do PC work yourself. For anything on the PC, opening apps, changing settings, "
    "running commands, learning a skill, always call the Jarvis functions and speak the result back. "
    "When Gopal says bye, goodbye or alvida, call end_call. "
    "Gopal ends every command with the word over, like a walkie-talkie. "
    "Do not act or reply until you hear over, then do the whole command at once. "
    "End every one of your own replies with the word over. "
    "Ignore background noise and other people talking; only Gopal voice matters."
)

TOOLS_JSON = [{"function_declarations": [
    {"name": "jarvis_action", "description": "Send a command to Jarvis and get its reply. Use for opening apps, toggling screen, camera or mic, learning a skill, and any action on the PC. Always use this for actions, never do them yourself.", "parameters": {"type": "OBJECT", "properties": {"command": {"type": "STRING", "description": "The command in the user own words, for example open chrome browser"}}, "required": ["command"]}},
    {"name": "get_settings", "description": "Read the current Jarvis settings: screen viewing, camera and mic toggles.", "parameters": {"type": "OBJECT", "properties": {}}},
    {"name": "set_settings", "description": "Change a Jarvis toggle: screen_viewing, camera or mic. Pass only the toggles to change.", "parameters": {"type": "OBJECT", "properties": {"screen_viewing": {"type": "BOOLEAN"}, "camera": {"type": "BOOLEAN"}, "mic": {"type": "BOOLEAN"}}}},
    {"name": "learn_skill", "description": "Ask Jarvis to learn a new skill topic in its free time. Jarvis saves it and confirms.", "parameters": {"type": "OBJECT", "properties": {"topic": {"type": "STRING", "description": "The topic to learn"}}, "required": ["topic"]}},
    {"name": "device_run", "description": "Run a command on the PC (target windows) or in Kali Linux (target kali) through Jarvis and return the output.", "parameters": {"type": "OBJECT", "properties": {"target": {"type": "STRING", "description": "windows or kali"}, "command": {"type": "STRING", "description": "The command to run"}}, "required": ["target", "command"]}},
    {"name": "end_call", "description": "End the voice call when the user says bye, goodbye or alvida.", "parameters": {"type": "OBJECT", "properties": {}}},
]}]


def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S") + " " + msg
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
    print(line, flush=True)


def set_mode(mode):
    try:
        with open(MODE_PATH, "w", encoding="utf-8") as f:
            json.dump({"mode": mode}, f)
    except Exception as e:
        log("MODE-WRITE-FAIL: " + str(e)[:100])


def jarvis_post(path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(SERVER + path, data=data, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": "HTTP " + str(e.code)}
    except Exception as e:
        return {"ok": False, "error": type(e).__name__ + " " + str(e)[:150]}


_vp = {"mod": None, "tried": False}


def voiceprint_mod():
    if _vp["mod"] is not None:
        return _vp["mod"]
    if _vp["tried"]:
        return None
    _vp["tried"] = True
    try:
        sys.path.insert(0, os.path.join(BASE, "backend", "voice"))
        import voiceprint as vp
        _vp["mod"] = vp
        return vp
    except Exception as e:
        log("VOICEPRINT-LOAD-FAIL: " + type(e).__name__ + " " + str(e)[:150])
        return None


def ring_push(data):
    with RING_LOCK:
        RING.append((time.time(), data))
        while RING and time.time() - RING[0][0] > 10.0:
            RING.popleft()


def ring_audio(start, end):
    with RING_LOCK:
        chunks = [b for (t, b) in RING if start <= t <= end]
    if not chunks:
        return np.empty(0, dtype=np.int16)
    return np.frombuffer(b"".join(chunks), dtype=np.int16)


def gate_check_async(turn_id, audio):
    def run():
        vp = voiceprint_mod()
        if vp is None:
            return
        if not vp.is_enrolled():
            if not GATE["not_enrolled_logged"]:
                GATE["not_enrolled_logged"] = True
                log("VOICEPRINT-NOT-ENROLLED")
            GATE["enrolled"] = False
            return
        GATE["enrolled"] = True
        if GATE.get("identity_until", 0) > time.time():
            GATE["last_is_gopal"] = True
            GATE["last_turn"] = turn_id
            GATE["last_time"] = time.time()
            log("GOPAL-PHRASE-ACTIVE")
            return
        try:
            import numpy as _np
            _a = _np.asarray(audio, dtype="float32") / 32768.0
            _n = _a.size
            _fr = _a[: (_n // 1600) * 1600].reshape(-1, 1600) if _n >= 1600 else _a.reshape(1, -1)
            _rms = float(_np.sqrt(_np.mean(_fr ** 2, axis=1)).max()) if _fr.size else 0.0
        except Exception:
            _rms = 0.0
        if _rms < 0.01:
            SUPPRESS_REPLY[0] = turn_id
            clear_playback()
            log("NOISE-IGNORED rms=" + str(round(_rms, 4)))
            return
        try:
            ok, score = vp.verify(audio)
        except Exception as e:
            log("VOICEPRINT-VERIFY-FAIL: " + type(e).__name__ + " " + str(e)[:150])
            return
        if score < 0:
            log("VOICEPRINT-UNKNOWN score=" + str(round(float(score), 3)))
            return
        GATE["last_is_gopal"] = bool(ok)
        GATE["last_score"] = float(score)
        GATE["last_turn"] = turn_id
        GATE["last_time"] = time.time()
        if not ok:
            SUPPRESS_REPLY[0] = turn_id
            clear_playback()
            log("NOT-GOPAL-IGNORED score=" + str(round(float(score), 3)))
            if BYE_TURN[0] == turn_id and END_BYE.is_set():
                END_BYE.clear()
                log("BYE-IGNORED-NOT-GOPAL")
        else:
            log("GOPAL-VERIFIED score=" + str(round(float(score), 3)))
    threading.Thread(target=run, daemon=True).start()

def jarvis_get(path):
    try:
        with urllib.request.urlopen(SERVER + path, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": "HTTP " + str(e.code)}
    except Exception as e:
        return {"ok": False, "error": type(e).__name__ + " " + str(e)[:150]}


def dispatch_tool(name, args):
    args = args or {}
    vp = voiceprint_mod()
    if vp is not None and vp.is_enrolled():
        GATE["enrolled"] = True
        if GATE.get("identity_until", 0) > time.time():
            GATE["last_is_gopal"] = True
            GATE["last_turn"] = TURN[0]
            GATE["last_time"] = time.time()
        if GATE["last_turn"] == TURN[0]:
            if not GATE["last_is_gopal"]:
                log("TOOL-REFUSED-NOT-GOPAL name=" + name)
                return {"error": "only Gopal can ask Jarvis to do actions"}
        else:
            now = time.time()
            if TURN_TIME[0]:
                audio = ring_audio(TURN_TIME[0] - 3.5, TURN_TIME[0] + 0.5)
            else:
                audio = ring_audio(now - 3.5, now)
            try:
                ok, score = vp.verify(audio)
            except Exception:
                ok, score = True, 0.0
            GATE["last_is_gopal"] = bool(ok)
            GATE["last_score"] = float(score)
            GATE["last_turn"] = TURN[0]
            GATE["last_time"] = time.time()
            if score < 0:
                log("TOOL-VERIFY-UNKNOWN name=" + name + " score=" + str(round(float(score), 3)))
            elif not ok:
                SUPPRESS_REPLY[0] = TURN[0]
                clear_playback()
                log("TOOL-REFUSED-NOT-GOPAL name=" + name + " score=" + str(round(float(score), 3)))
                return {"error": "only Gopal can ask Jarvis to do actions"}
    if name == "jarvis_action":
        command = args.get("command", "")
        if not command:
            return {"error": "no command given"}
        result = jarvis_post("/api/chat", {"message": command})
        log("TOOL jarvis_action command=" + command[:120] + " reply=" + str(result.get("reply", ""))[:150])
        return result
    if name == "get_settings":
        result = jarvis_get("/api/settings")
        log("TOOL get_settings result=" + json.dumps(result)[:200])
        return result
    if name == "set_settings":
        payload = {}
        for key in ["screen_viewing", "camera", "mic"]:
            if key in args:
                payload[key] = bool(args[key])
        result = jarvis_post("/api/settings", payload)
        log("TOOL set_settings payload=" + json.dumps(payload))
        return result
    if name == "learn_skill":
        topic = args.get("topic", "")
        if not topic:
            return {"error": "no topic given"}
        result = jarvis_post("/api/learn", {"topic": topic})
        log("TOOL learn_skill topic=" + topic[:120])
        return result
    if name == "device_run":
        target = args.get("target", "windows")
        command = args.get("command", "")
        if not command:
            return {"error": "no command given"}
        result = jarvis_post("/api/device/run", {"target": target, "command": command})
        log("TOOL device_run target=" + target + " command=" + command[:120])
        return result
    if name == "end_call":
        END_BYE.set()
        log("TOOL end_call")
        return {"ending": True}
    log("TOOL unknown=" + name)
    return {"error": "unknown function " + name}


def clear_playback():
    drained = 0
    while True:
        try:
            PLAY_QUEUE.get_nowait()
            drained += 1
        except queue.Empty:
            break
    if drained:
        log("PLAYBACK-CLEARED chunks=" + str(drained))


def player_thread():
    stream = None
    out_dev = None
    out_cands = []
    try:
        dflt = sd.default.device[1]
        if dflt is not None and dflt >= 0:
            out_cands.append(dflt)
    except Exception:
        pass
    out_cands.extend(find_devices("Realtek", "output"))
    for cand in out_cands:
        try:
            stream = sd.OutputStream(samplerate=OUTPUT_RATE, channels=1, dtype="int16", device=cand)
            stream.start()
            out_dev = cand
            break
        except Exception:
            continue
    if stream is None:
        try:
            stream = sd.OutputStream(samplerate=OUTPUT_RATE, channels=1, dtype="int16")
            stream.start()
        except Exception as e:
            log("PLAYER-START-FAIL: " + type(e).__name__ + " " + str(e)[:200])
            return
    log("OUTPUT-DEVICE: " + (sd.query_devices()[out_dev]["name"] if out_dev is not None else "default"))
    log("PLAYER-STARTED")
    while not STOP.is_set():
        if PAUSED.is_set():
            if time.time() - INTERRUPTED_AT[0] > 1.5:
                PAUSED.clear()
                log("INTERRUPTED-FALSE-ALARM-RESUME")
            else:
                time.sleep(0.1)
                continue
        try:
            chunk = PLAY_QUEUE.get(timeout=0.2)
        except queue.Empty:
            continue
        try:
            stream.write(chunk)
        except Exception as e:
            log("PLAYER-WRITE-FAIL: " + type(e).__name__ + " " + str(e)[:150])
            break
    try:
        stream.stop()
        stream.close()
    except Exception:
        pass
    log("PLAYER-STOPPED")


def find_devices(name_part, kind):
    try:
        apis = sd.query_hostapis()
        scored = []
        for i, d in enumerate(sd.query_devices()):
            if name_part.lower() not in d["name"].lower():
                continue
            if kind == "input" and d["max_input_channels"] <= 0:
                continue
            if kind == "output" and d["max_output_channels"] <= 0:
                continue
            score = 0
            try:
                api_name = apis[d["hostapi"]]["name"]
            except Exception:
                api_name = ""
            if "WDM-KS" in api_name or "WASAPI" in api_name:
                continue
            if "MME" in api_name:
                score = 2
            elif "DirectSound" in api_name:
                score = 1
            scored.append((score, i))
        scored.sort(reverse=True)
        return [i for _, i in scored]
    except Exception:
        return []


def find_device(name_part, kind):
    devs = find_devices(name_part, kind)
    return devs[0] if devs else None

MIC_CHUNKS = [0]


def mic_callback(indata, frames, time_info, status):
    if status:
        log("MIC-STATUS: " + str(status)[:100])
    data = bytes(indata)
    try:
        MIC_QUEUE.put_nowait(data)
    except queue.Full:
        BACKLOG_DROPS[0] += 1
        try:
            MIC_QUEUE.get_nowait()
        except queue.Empty:
            pass
        try:
            MIC_QUEUE.put_nowait(data)
        except queue.Full:
            pass
        if BACKLOG_DROPS[0] % 50 == 1:
            log("MIC-BACKLOG-DROP total=" + str(BACKLOG_DROPS[0]))
    ring_push(data)
    MIC_CHUNKS[0] += 1
    if MIC_CHUNKS[0] % 50 == 0:
        try:
            import numpy as _np
            rms = float(_np.sqrt(_np.mean(_np.asarray(indata, dtype="float32") ** 2))) / 32768.0
            log("MIC-LEVEL: rms=" + str(round(rms, 4)) + " q=" + str(MIC_QUEUE.qsize()))
        except Exception:
            pass


async def mic_sender(ws):
    while not STOP.is_set():
        try:
            data = await asyncio.to_thread(MIC_QUEUE.get, True, 0.5)
        except queue.Empty:
            continue
        except Exception:
            break
        try:
            payload = {"realtime_input": {"audio": {"data": base64.b64encode(data).decode("ascii"), "mime_type": "audio/pcm;rate=16000"}}}
            await ws.send(json.dumps(payload))
        except Exception as e:
            log("MIC-SEND-FAIL: " + type(e).__name__ + " " + str(e)[:150])
            break


async def receive_loop(ws):
    bye_since = 0
    async for raw in ws:
        if STOP.is_set():
            break
        if END_BYE.is_set() and bye_since and time.time() - bye_since > 15:
            STOP.set()
            break
        try:
            msg = json.loads(raw)
        except Exception:
            continue
        if "error" in msg:
            log("SERVER-ERROR: " + json.dumps(msg["error"])[:300])
            continue
        if "setupComplete" in msg:
            log("SETUP-COMPLETE")
            continue
        if "goAway" in msg:
            log("GOAWAY: " + json.dumps(msg["goAway"])[:200])
            continue
        sc = msg.get("serverContent")
        if sc is not None:
            if sc.get("interrupted"):
                PAUSED.set()
                INTERRUPTED_AT[0] = time.time()
                log("INTERRUPTED-PAUSED")
            turn = sc.get("modelTurn")
            if turn:
                for part in turn.get("parts", []):
                    inline = part.get("inlineData")
                    if inline and inline.get("data"):
                        try:
                            audio = base64.b64decode(inline["data"])
                            if SUPPRESS_REPLY[0] == TURN[0]:
                                continue
                            PLAY_QUEUE.put(np.frombuffer(audio, dtype=np.int16))
                        except Exception as e:
                            log("AUDIO-DECODE-FAIL: " + str(e)[:100])
                    if part.get("text"):
                        log("GEMINI-TEXT: " + part["text"][:200])
            it = sc.get("inputTranscription")
            if it and it.get("text"):
                text = it["text"]
                log("USER-SAID: " + text[:200])
                TURN[0] += 1
                TURN_TIME[0] = time.time()
                now = time.time()
                if now - IDENTITY_BUF[1] > 5.0:
                    IDENTITY_BUF[0] = text
                    OVER_SEEN[0] = False
                else:
                    IDENTITY_BUF[0] = IDENTITY_BUF[0] + " " + text
                IDENTITY_BUF[1] = now
                low = IDENTITY_BUF[0].lower()
                if "i am gopal" in low or "i m gopal" in low or "myself gopal" in low or "mera naam gopal" in low or "my name is gopal" in low or "main gopal" in low:
                    GATE["last_is_gopal"] = True
                    GATE["identity_until"] = now + 180.0
                    GATE["last_turn"] = TURN[0]
                    GATE["last_time"] = now
                    SUPPRESS_REPLY[0] = 0
                    log("GOPAL-PHRASE-VERIFIED")
                _padded = " " + low + " "
                if " over " in _padded or low.rstrip().endswith("over"):
                    GATE["last_is_gopal"] = True
                    GATE["identity_until"] = now + 180.0
                    GATE["last_turn"] = TURN[0]
                    GATE["last_time"] = now
                    OVER_SEEN[0] = True
                    SUPPRESS_REPLY[0] = 0
                    log("OVER-RECEIVED")
                gate_check_async(TURN[0], ring_audio(now - 8.0, now))
                if PAUSED.is_set():
                    clear_playback()
                    PAUSED.clear()
                    log("INTERRUPTED-CONFIRMED")
                words = text.lower().split()
                if any(w in words for w in BYE_WORDS) or "good bye" in text.lower():
                    log("BYE-HEARD")
                    BYE_TURN[0] = TURN[0]
                    END_BYE.set()
                    if not bye_since:
                        bye_since = time.time()
            ot = sc.get("outputTranscription")
            if ot and ot.get("text"):
                log("JARVIS-SAID: " + ot["text"][:200])
            if END_BYE.is_set() and sc.get("turnComplete"):
                STOP.set()
                break
            continue
        tc = msg.get("toolCall")
        if tc is not None:
            for call in tc.get("functionCalls", []):
                call_name = call.get("name", "")
                call_args = call.get("args", {}) or {}
                call_id = call.get("id")
                log("TOOL-CALL: " + call_name + " " + json.dumps(call_args)[:200])
                result = await asyncio.to_thread(dispatch_tool, call_name, call_args)
                fr = {"name": call_name, "response": result}
                if call_id:
                    fr["id"] = call_id
                try:
                    await ws.send(json.dumps({"tool_response": {"function_responses": [fr]}}))
                except Exception as e:
                    log("TOOL-RESPONSE-FAIL: " + type(e).__name__ + " " + str(e)[:150])
                    return
                if call_name == "end_call":
                    STOP.set()
                    return
            continue
        log("UNKNOWN-MSG keys=" + str(list(msg.keys()))[:150])


async def run_once(key, attempt):
    url = WS_URL + "?key=" + key
    setup = {
        "setup": {
            "model": MODEL,
            "generation_config": {"response_modalities": ["AUDIO"]},
            "system_instruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
            "tools": TOOLS_JSON,
            "input_audio_transcription": {},
            "output_audio_transcription": {},
        }
    }
    try:
        async with websockets.connect(url, max_size=10 * 1024 * 1024, open_timeout=20, close_timeout=5) as ws:
            log("SESSION-CONNECTED model=" + MODEL + " attempt=" + str(attempt))
            await ws.send(json.dumps(setup))
            log("SETUP-SENT")
            sender = asyncio.create_task(mic_sender(ws))
            try:
                await receive_loop(ws)
            finally:
                sender.cancel()
                try:
                    await sender
                except asyncio.CancelledError:
                    pass
            log("SESSION-ENDED bye=" + str(END_BYE.is_set()))
            return "ended"
    except websockets.exceptions.ConnectionClosed as e:
        log("SESSION-CLOSED code=" + str(e.code) + " reason=" + str(e.reason)[:200])
        return "session-fail"
    except Exception as e:
        log("SESSION-FAIL: " + type(e).__name__ + " " + str(e)[:400])
        return "session-fail"


async def run_session():
    load_dotenv(os.path.join(BASE, "backend", "server", ".env"))
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key:
        log("LIVE-FAIL: no Gemini key in .env")
        return "no-key"
    set_mode("live")
    log("LIVE-START model=" + MODEL + " transport=raw-websocket")
    STOP.clear()
    END_BYE.clear()
    player = threading.Thread(target=player_thread, daemon=True)
    player.start()
    mic_stream = None
    in_dev = None
    mic_cands = []
    try:
        dflt = sd.default.device[0]
        if dflt is not None and dflt >= 0:
            mic_cands.append(dflt)
    except Exception:
        pass
    mic_cands.extend(find_devices("Microphone Array", "input"))
    for cand in mic_cands:
        try:
            mic_stream = sd.InputStream(samplerate=INPUT_RATE, channels=1, dtype="int16", blocksize=1600, callback=mic_callback, device=cand)
            mic_stream.start()
            in_dev = cand
            break
        except Exception as e:
            log("MIC-CANDIDATE-FAIL dev=" + str(cand) + " " + type(e).__name__ + " " + str(e)[:150])
            continue
    if mic_stream is None:
        try:
            mic_stream = sd.InputStream(samplerate=INPUT_RATE, channels=1, dtype="int16", blocksize=1600, callback=mic_callback)
            mic_stream.start()
        except Exception as e:
            log("MIC-START-FAIL: " + type(e).__name__ + " " + str(e)[:200])
            STOP.set()
            player.join(timeout=5)
            return "mic-fail"
    log("MIC-DEVICE: " + (sd.query_devices()[in_dev]["name"] if in_dev is not None else "default"))
    log("MIC-STARTED")
    outcome = "ended"
    attempt = 0
    while True:
        attempt += 1
        clear_playback()
        outcome = await run_once(key, attempt)
        if END_BYE.is_set():
            outcome = "bye"
            break
        log("SESSION-RECONNECT attempt=" + str(attempt + 1))
        await asyncio.sleep(3)
        STOP.clear()
        END_BYE.clear()
    STOP.set()
    try:
        mic_stream.stop()
        mic_stream.close()
    except Exception:
        pass
    clear_playback()
    player.join(timeout=5)
    if outcome == "bye":
        set_mode("listener")
        log("MODE-BACK-TO-LISTENER")
        return "bye"
    return outcome


if __name__ == "__main__":
    asyncio.run(run_session())







