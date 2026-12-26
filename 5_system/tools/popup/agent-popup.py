#!/usr/bin/env python3
import json, os, subprocess, time, tkinter as tk
P = os.path.expanduser("~/Claude/5_system/bb-hub/status.json")
N = 10
VIS = 5
RH = 20
W = 190
BG = "#111827"
GREY = "#6b7280"
def hub_up():
    try:
        r = subprocess.run(["systemctl", "--user", "is-active", "bb-hub"], capture_output=True, text=True, timeout=3)
        return r.stdout.strip() == "active"
    except Exception:
        return False
def load():
    try:
        with open(P) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}
def info(d, i):
    a = d.get("agent%d" % i)
    if not isinstance(a, dict) or not a.get("online"):
        return "Offline", GREY
    try:
        age = time.time() - float(a.get("last_seen", 0))
    except Exception:
        age = 9999
    if age > 60:
        return "Offline", GREY
    s = a.get("state", "ok")
    if s == "limit":
        return "Limit reached", "#ef4444"
    if s == "warn":
        return "Near limit", "#eab308"
    return "Ready to work", "#22c55e"
root = tk.Tk()
root.title("Agents")
root.overrideredirect(True)
root.attributes("-topmost", True)
root.configure(bg=BG)
head = tk.Label(root, text="", font=("Sans", 9, "bold"), fg="white", bg=BG, anchor="w")
head.pack(fill="x", padx=8, pady=(5, 2))
box = tk.Frame(root, bg=BG)
box.pack(padx=(8, 2), pady=(0, 5))
cv = tk.Canvas(box, width=W, height=VIS * RH, bg=BG, highlightthickness=0, yscrollincrement=RH)
sb = tk.Scrollbar(box, orient="vertical", command=cv.yview, width=8)
cv.configure(yscrollcommand=sb.set, scrollregion=(0, 0, W, N * RH))
cv.pack(side="left")
sb.pack(side="left", fill="y")
items = []
for i in range(N):
    y = i * RH + RH // 2
    dot = cv.create_oval(2, y - 5, 12, y + 5, fill=GREY, outline="")
    txt = cv.create_text(20, y, text="", anchor="w", fill="white", font=("Sans", 9))
    items.append((dot, txt))
def wheel(e):
    up = e.num == 4 or getattr(e, "delta", 0) > 0
    cv.yview_scroll(-1 if up else 1, "units")
def tick():
    up = hub_up()
    d = load() if up else {}
    ready = 0
    for i, (dot, txt) in enumerate(items, 1):
        t, col = info(d, i)
        if t == "Ready to work":
            ready += 1
        cv.itemconfig(dot, fill=col)
        cv.itemconfig(txt, text="Agent %d  %s" % (i, t))
    head.config(text=("Agents ready: %d / %d" % (ready, N)) if up else "Hub offline")
    root.after(5000, tick)
def place():
    root.update_idletasks()
    root.geometry("+%d+40" % (root.winfo_screenwidth() - root.winfo_reqwidth() - 20))
def start_drag(e):
    root._dx = e.x_root - root.winfo_x()
    root._dy = e.y_root - root.winfo_y()
def drag(e):
    root.geometry("+%d+%d" % (e.x_root - root._dx, e.y_root - root._dy))
head.bind("<Button-1>", start_drag)
head.bind("<B1-Motion>", drag)
root.bind_all("<Button-4>", wheel)
root.bind_all("<Button-5>", wheel)
root.bind_all("<MouseWheel>", wheel)
root.bind("<Button-3>", lambda e: root.destroy())
tick()
place()
root.mainloop()
