import json
import tkinter as tk
import urllib.request

BASE = "http://127.0.0.1:8002"
NAMES = {"mic": "Mic", "camera": "Camera", "screen_viewing": "Screen"}

def get_settings():
    try:
        with urllib.request.urlopen(BASE + "/api/settings", timeout=5) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None

def post_settings(payload):
    try:
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(BASE + "/api/settings", data=data, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:
        return None

class Widget:
    def __init__(self, root):
        self.root = root
        root.title("Jarvis")
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.geometry("360x64+1200+40")
        root.configure(bg="#202124")
        self.frame = tk.Frame(root, bg="#202124")
        self.frame.pack(fill="both", expand=True, padx=6, pady=6)
        self.label = tk.Label(self.frame, text="Jarvis", fg="#ffffff", bg="#202124", font=("Segoe UI", 10, "bold"))
        self.label.pack(side="left", padx=(2, 8))
        self.buttons = {}
        for key in ("mic", "camera", "screen_viewing"):
            b = tk.Button(self.frame, text=NAMES[key], width=10, fg="#202124", bg="#8ab4f8", font=("Segoe UI", 9), relief="flat", command=lambda k=key: self.toggle(k))
            b.pack(side="left", padx=3)
            self.buttons[key] = b
        self.close = tk.Button(self.frame, text="X", fg="#ffffff", bg="#202124", font=("Segoe UI", 9, "bold"), relief="flat", command=root.destroy)
        self.close.pack(side="left", padx=(6, 0))
        self.label.bind("<ButtonPress-1>", self.start_drag)
        self.label.bind("<B1-Motion>", self.do_drag)
        self.frame.bind("<ButtonPress-1>", self.start_drag)
        self.frame.bind("<B1-Motion>", self.do_drag)
        self.refresh()
        self.root.after(5000, self.poll)
    def start_drag(self, event):
        self._x = event.x
        self._y = event.y
    def do_drag(self, event):
        x = self.root.winfo_x() + event.x - self._x
        y = self.root.winfo_y() + event.y - self._y
        self.root.geometry("+%d+%d" % (x, y))
    def refresh(self):
        s = get_settings()
        if not s:
            return
        for key, b in self.buttons.items():
            on = bool(s.get(key, False))
            b.configure(bg="#8ab4f8" if on else "#5f6368", fg="#202124" if on else "#ffffff", text=NAMES[key] + (" ON" if on else " OFF"))
    def poll(self):
        self.refresh()
        self.root.after(5000, self.poll)
    def toggle(self, key):
        s = get_settings() or {}
        s[key] = not bool(s.get(key, False))
        post_settings(s)
        self.refresh()

import os

LOCK_PATH = "E:\\Jarvis\\data\\widget.lock"

def single_instance():
    try:
        if os.path.exists(LOCK_PATH):
            with open(LOCK_PATH, "r", encoding="utf-8") as f:
                old_pid = int(f.read().strip())
            try:
                os.kill(old_pid, 0)
                return False
            except Exception:
                pass
        with open(LOCK_PATH, "w", encoding="utf-8") as f:
            f.write(str(os.getpid()))
        return True
    except Exception:
        return True

if __name__ == "__main__":
    if not single_instance():
        raise SystemExit(0)
    import traceback
    try:
        with open("E:\\Jarvis\\data\\widget.log", "a", encoding="utf-8") as f:
            f.write("WIDGET-START\n")
        root = tk.Tk()
        Widget(root)
        root.mainloop()
    except Exception:
        with open("E:\\Jarvis\\data\\widget.log", "a", encoding="utf-8") as f:
            f.write(traceback.format_exc())


