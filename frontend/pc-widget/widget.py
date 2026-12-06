import json
import os
import tkinter as tk
import urllib.request

BASE = "http://127.0.0.1:8002"
NAMES = {"mic": "Mic", "camera": "Camera", "screen_viewing": "Screen"}
LOCK_PATH = "E:\\Jarvis\\data\\widget.lock"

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

class Widget:
    def __init__(self, root):
        self.root = root
        self.expanded = False
        self.collapse_after_id = None
        root.title("Jarvis")
        root.overrideredirect(True)
        root.attributes("-topmost", True)
        root.configure(bg="#202124")
        self.icon_frame = tk.Frame(root, bg="#202124")
        self.icon_label = tk.Label(self.icon_frame, text="J", fg="#ffffff", bg="#202124", font=("Segoe UI", 14, "bold"))
        self.icon_label.pack(fill="both", expand=True)
        self.controls_frame = tk.Frame(root, bg="#202124")
        self.label = tk.Label(self.controls_frame, text="Jarvis", fg="#ffffff", bg="#202124", font=("Segoe UI", 10, "bold"))
        self.label.pack(side="left", padx=(2, 8))
        self.buttons = {}
        for key in ("mic", "camera", "screen_viewing"):
            b = tk.Button(self.controls_frame, text=NAMES[key], width=10, fg="#202124", bg="#8ab4f8", font=("Segoe UI", 9), relief="flat", command=lambda k=key: self.toggle(k))
            b.pack(side="left", padx=3)
            self.buttons[key] = b
        self.close = tk.Button(self.controls_frame, text="X", fg="#ffffff", bg="#202124", font=("Segoe UI", 9, "bold"), relief="flat", command=self.close_widget)
        self.close.pack(side="left", padx=(6, 0))
        root.bind("<Enter>", self.on_enter)
        root.bind("<Leave>", self.on_leave)
        self.show_collapsed()
        self.refresh()
        self.root.after(5000, self.poll)
    def place(self, width, height):
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = sw - width - 12
        y = sh - height - 56
        self.root.geometry("%dx%d+%d+%d" % (width, height, x, y))
    def show_collapsed(self):
        self.expanded = False
        self.controls_frame.pack_forget()
        self.icon_frame.pack(fill="both", expand=True)
        self.place(36, 36)
    def show_expanded(self):
        self.expanded = True
        self.icon_frame.pack_forget()
        self.controls_frame.pack(fill="both", expand=True, padx=6, pady=6)
        self.place(360, 64)
        self.refresh()
    def on_enter(self, event):
        if self.collapse_after_id is not None:
            self.root.after_cancel(self.collapse_after_id)
            self.collapse_after_id = None
        if not self.expanded:
            self.show_expanded()
    def on_leave(self, event):
        if self.collapse_after_id is not None:
            self.root.after_cancel(self.collapse_after_id)
        self.collapse_after_id = self.root.after(500, self.show_collapsed)
    def refresh(self):
        s = get_settings()
        if not s:
            return
        for key, b in self.buttons.items():
            on = bool(s.get(key, False))
            b.configure(bg="#8ab4f8" if on else "#5f6368", fg="#202124" if on else "#ffffff", text=NAMES[key] + (" ON" if on else " OFF"))
    def poll(self):
        if self.expanded:
            self.refresh()
        self.root.after(5000, self.poll)
    def toggle(self, key):
        s = get_settings() or {}
        s[key] = not bool(s.get(key, False))
        post_settings(s)
        self.refresh()
    def close_widget(self):
        try:
            os.remove(LOCK_PATH)
        except Exception:
            pass
        self.root.destroy()

if __name__ == "__main__":
    import traceback
    if not single_instance():
        raise SystemExit(0)
    try:
        with open("E:\\Jarvis\\data\\widget.log", "a", encoding="utf-8") as f:
            f.write("WIDGET-START hover-style\n")
        root = tk.Tk()
        Widget(root)
        root.mainloop()
    except Exception:
        with open("E:\\Jarvis\\data\\widget.log", "a", encoding="utf-8") as f:
            f.write(traceback.format_exc())
