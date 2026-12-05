import json
import os


def base_dir():
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def settings_path():
    folder = os.path.join(base_dir(), "data")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, "settings.json")


DEFAULTS = {"screen_viewing": True, "camera": True, "mic": True, "blocked_apps": ["Google Pay", "PhonePe", "Paytm", "BHIM UPI"]}
BOOL_KEYS = ["screen_viewing", "camera", "mic"]


def get_settings():
    path = settings_path()
    if not os.path.exists(path):
        return dict(DEFAULTS)
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    merged = dict(DEFAULTS)
    merged.update(data)
    return merged


def set_settings(patch):
    current = get_settings()
    for key in BOOL_KEYS:
        if key in patch:
            current[key] = bool(patch[key])
    if "blocked_apps" in patch and isinstance(patch["blocked_apps"], list):
        current["blocked_apps"] = patch["blocked_apps"]
    with open(settings_path(), "w", encoding="utf-8") as f:
        json.dump(current, f, indent=2)
    return current
