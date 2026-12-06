from datetime import datetime
from zoneinfo import ZoneInfo

def now_ist() -> dict:
    """Return current time information for Asia/Kolkata timezone.

    Returns:
        dict: {"time": "HH:MM:SS", "date": "YYYY-MM-DD", "timezone": "Asia/Kolkata"}
    """
    tz = ZoneInfo("Asia/Kolkata")
    now = datetime.now(tz)
    return {
        "time": now.strftime("%H:%M:%S"),
        "date": now.strftime("%Y-%m-%d"),
        "timezone": "Asia/Kolkata",
    }
