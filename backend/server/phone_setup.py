import json
import os
import subprocess

ADB = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Android", "Sdk", "platform-tools", "adb.exe")


def run_adb(args, timeout=120):
    result = subprocess.run([ADB] + args, capture_output=True, text=True, timeout=timeout)
    return result.stdout + result.stderr


def list_devices():
    out = run_adb(["devices"], timeout=30)
    devices = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def setup_phone(apk_path):
    devices = list_devices()
    if not devices:
        return {"ok": False, "error": "No phone connected over USB. Connect the phone with a USB-C cable and allow USB debugging."}
    if not apk_path or not os.path.exists(apk_path):
        return {"ok": False, "error": "Jarvis phone app (APK) is not built yet. Build it first, then say the setup command again.", "devices": devices}
    out = run_adb(["-s", devices[0], "install", "-r", apk_path], timeout=300)
    if "Success" in out:
        return {"ok": True, "device": devices[0], "detail": "Jarvis installed on the phone."}
    return {"ok": False, "error": out, "devices": devices}
