import os
import phone_setup
import settings


def _base_dir():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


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
    return None

