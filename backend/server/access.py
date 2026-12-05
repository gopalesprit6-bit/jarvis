import settings


def get_access():
    s = settings.get_settings()
    return {
        "permissions": {"screen_viewing": s["screen_viewing"], "camera": s["camera"], "mic": s["mic"]},
        "blocked_apps": s.get("blocked_apps", []),
        "note": "Nothing is blocked by default. You block or unblock apps yourself. Jarvis has no rules of its own."
    }


def block_app(name):
    s = settings.get_settings()
    blocked = s.get("blocked_apps", [])
    if name not in blocked:
        blocked.append(name)
    settings.set_settings({"blocked_apps": blocked})
    return blocked


def unblock_app(name):
    s = settings.get_settings()
    blocked = [a for a in s.get("blocked_apps", []) if a != name]
    settings.set_settings({"blocked_apps": blocked})
    return blocked
