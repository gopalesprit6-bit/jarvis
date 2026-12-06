import os
import device
import phone_setup
import settings
import timeutil


def _base_dir():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


APPS = {
    "chrome": ("ps", "Start-Process chrome.exe", "Chrome khol diya, boss."),
    "google chrome": ("ps", "Start-Process chrome.exe", "Chrome khol diya, boss."),
    "kali": ("ps", "Start-Process wt.exe -ArgumentList wsl,-d,kali-linux", "Kali khol diya, boss."),
    "notepad": ("ps", "Start-Process notepad.exe", "Notepad khol diya, boss."),
    "calculator": ("ps", "Start-Process calc.exe", "Calculator khol diya, boss."),
    "explorer": ("ps", "Start-Process explorer.exe", "File Explorer khol diya, boss."),
    "file explorer": ("ps", "Start-Process explorer.exe", "File Explorer khol diya, boss."),
    "settings": ("ps", "Start-Process ms-settings:", "Settings khol diya, boss."),
    "terminal": ("ps", "Start-Process wt.exe", "Terminal khol diya, boss."),
    "edge": ("ps", "Start-Process msedge.exe", "Edge khol diya, boss."),
    "microsoft edge": ("ps", "Start-Process msedge.exe", "Edge khol diya, boss."),
}


def _open_app(text):
    words = text
    for w in ("hello jarvis", "hey jarvis", "i am gopal", "i m gopal", "myself gopal"):
        words = words.replace(w, " ")
    words = " ".join(words.split())
    starts_open = words.startswith("open ") or words.startswith("kholo ") or words.startswith("khol ")
    ends_open = words.endswith(" kholo") or words.endswith(" khol") or " open karo" in words
    if not (starts_open or ends_open):
        return None
    junk = {"open", "browser", "kholo", "khol", "karo", "please", "boss", "the", "jarvis", "hello", "hey", "over", "gopal", "i", "am", "m", "myself", "naam", "mera", "name", "my", "is"}
    name = " ".join([w for w in words.split() if w not in junk])
    if not name:
        return None
    if name in ("vscode", "code", "visual studio code"):
        result = device.open_vscode(_base_dir())
        if isinstance(result, dict) and result.get("ok"):
            return "VS Code khol diya, boss."
        return "VS Code khol nahi paya, boss."
    if name in ("camera",):
        settings.set_settings({"camera": True})
        return "Camera is on. I can see."
    if name in ("mic", "microphone"):
        settings.set_settings({"mic": True})
        return "Mic is on. I am listening."
    if name in ("screen",):
        settings.set_settings({"screen_viewing": True})
        return "Screen viewing is on."
    best = None
    for key in sorted(APPS, key=len, reverse=True):
        if key == name or key in name:
            best = key
            break
    if best is None:
        aliases = {"edge": "msedge.exe", "word": "winword.exe", "excel": "excel.exe", "powerpoint": "powerpnt.exe", "outlook": "outlook.exe", "paint": "mspaint.exe"}
        tried = []
        if name in aliases:
            tried.append(aliases[name])
        tried.append(name + ".exe")
        tried.append(name)
        for cand in tried:
            result = device.run_windows("Start-Process " + cand)
            if isinstance(result, dict) and result.get("ok"):
                return name + " khol diya, boss."
        if len(name.split()) <= 2:
            return "I do not know that app, boss."
        return None
    kind, command, reply = APPS[best]
    if kind == "ps":
        result = device.run_windows(command)
        if isinstance(result, dict) and result.get("ok"):
            return reply
        if best == "kali":
            result2 = device.run_windows("Start-Process wsl.exe -ArgumentList -d,kali-linux")
            if isinstance(result2, dict) and result2.get("ok"):
                return reply
        return "I could not open that app, boss."
    return "I do not know that app, boss."


def _search(text):
    low = text
    topic = None
    for marker in ("search about ", "search for ", "search "):
        if marker in low:
            topic = low.split(marker, 1)[1].strip()
            break
    if not topic:
        return None
    for tail in (" over", " please", " boss", " karo", " kar do"):
        if topic.endswith(tail):
            topic = topic[: -len(tail)].strip()
    if not topic:
        return None
    import urllib.parse
    q = urllib.parse.quote_plus(topic)
    url = "https://www.bing.com/search?q=" + q
    result = device.run_windows("Start-Process msedge.exe \"" + url + "\"")
    if isinstance(result, dict) and result.get("ok"):
        return "Edge me " + topic + " search kar diya, boss."
    return "Search khol nahi paya, boss."


def handle_command(message):
    text = message.strip().lower()
    if text in ("off the camera", "camera off", "turn off the camera", "turn the camera off"):
        settings.set_settings({"camera": False})
        return "Camera is off."
    if text in ("on the camera", "camera on", "turn on the camera", "turn the camera on", "on the camera and see"):
        settings.set_settings({"camera": True})
        return "Camera is on. I can see."
    if text in ("off the screen", "screen off", "stop watching the screen", "turn off the screen"):
        settings.set_settings({"screen_viewing": False})
        return "Screen viewing is off."
    if text in ("on the screen", "screen on", "watch the screen", "turn on the screen"):
        settings.set_settings({"screen_viewing": True})
        return "Screen viewing is on."
    if text in ("mic off", "turn off the mic", "mute", "turn the mic off"):
        settings.set_settings({"mic": False})
        return "Mic is off."
    if text in ("mic on", "turn on the mic", "unmute", "turn the mic on"):
        settings.set_settings({"mic": True})
        return "Mic is on. I am listening."
    if "setup my phone" in text or "set up my phone" in text or text == "setup phone":
        apk = os.path.join(_base_dir(), "frontend", "phone-app", "jarvis.apk")
        result = phone_setup.setup_phone(apk)
        if isinstance(result, dict) and result.get("ok"):
            return "Phone setup done."
        detail = result.get("error") if isinstance(result, dict) else str(result)
        return "Phone setup could not finish: " + str(detail)
    if any(phrase in text for phrase in ("what time is it", "what's the time", "time", "samay", "kya samay hua", "abhi kitna baje")):
        now = timeutil.now_ist()
        return f"Current IST time is {now['time']} on {now['date']} ({now['timezone']})."
    if text.startswith("learn ") or "seekh lo" in text:
        import learn
        if text.startswith("learn "):
            topic = message.strip()[len("learn "):].strip()
        else:
            topic = message.strip().split("seekh lo", 1)[1].strip()
            if not topic:
                topic = message.strip()
        if not topic:
            return "Kya seekhna hai, boss? Topic bhi bata do."
        result = learn.learn_skill(topic)
        if result.get("ok"):
            first = result.get("summary", "")
            return "Yes boss, seekh liya. " + topic + " - saved." + (" " + first if first else "")
        return "Seekh nahi paya: " + str(result.get("error", "unknown error"))
    if text.startswith("add feature ") or text.startswith("add a feature ") or "khud me " in text or "apne liye " in text:
        import selfcode
        desc = message.strip()
        for prefix in ("add feature ", "add a feature "):
            if text.startswith(prefix):
                desc = message.strip()[len(prefix):].strip()
                break
        if "khud me " in text:
            desc = message.strip().split("khud me ", 1)[1].strip()
        elif "apne liye " in text:
            desc = message.strip().split("apne liye ", 1)[1].strip()
        desc = desc.replace(" add karo", "").replace(" banao", "").strip()
        if not desc:
            return "Kya add karna hai, boss? Feature bhi bata do."
        result = selfcode.queue_feature(desc)
        if result.get("queued"):
            return "Yes boss, " + desc + " likh raha hoon, ho jaye to bata dunga."
        return "Add nahi kar paya: " + str(result.get("error", "unknown error"))
    searched = _search(text)
    if searched is not None:
        return searched
    opened = _open_app(text)
    if opened is not None:
        return opened
    return None
