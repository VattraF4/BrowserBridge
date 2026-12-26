#!/usr/bin/env python3
import json, os, subprocess, time, tkinter as tk
HOME = os.path.expanduser("~")
P = HOME + "/Claude/5_system/bb-hub/status.json"
A = HOME + "/Claude/5_system/tools/popup/popup-assets/"
CFG = HOME + "/.config/agent-popup.json"
N, VIS, RH, TOP = 10, 5, 24, 44
W, H = 300, 178
TY, TH = 48, 116
INK = "#1e3a8a"
GREY = "#94a3b8"
cfg = {}
try:
    with open(CFG) as f:
        cfg = json.load(f)
except Exception:
    cfg = {}
def save():
    try:
        os.makedirs(os.path.dirname(CFG), exist_ok=True)
        with open(CFG, "w") as f:
            json.dump(cfg, f)
    except Exception:
        pass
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
    e = (cfg.get("out") or {}).get(str(i))
    if e:
        left = int(e - time.time())
        if left > 0:
            return "Out of tokens %d:%02d:%02d" % (left // 3600, left % 3600 // 60, left % 60), "#ef4444"
        else:
            clear_out(i)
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
        return "Near limit", "#f5b83d"
    return "Ready to work", "#3ecf8e"
root = tk.Tk()
root.withdraw()
root.title("Agents")
root.overrideredirect(True)
root.attributes("-topmost", True)
sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
pass
pass
pass
def clamp(x, y, w, h):
    return max(0, min(int(x), sw - w)), max(0, min(int(y), sh - h))
def wpos():
    p = cfg.get("win") or [sw - W - 20, 40]
    return clamp(p[0], p[1], W, H)
def ipos():
    p = cfg.get("icon") or [sw // 2 + 90, 1]
    return clamp(p[0], p[1], 30, 30)
cv = tk.Canvas(root, width=W, height=H, highlightthickness=0, bd=0)
cv.pack()
cv.create_rectangle(0, 0, W - 1, H - 1, fill="#ffffff", outline="#bfdbfe", tags="drag")
cv.create_rectangle(0, 0, W, 38, fill="#2563eb", outline="", tags="drag")
head = cv.create_text(20, 19, text="", anchor="w", fill="#ffffff", font=("Sans", 11, "bold"), tags="drag")
cv.create_oval(W - 31, 10, W - 13, 28, fill="#1e40af", outline="", tags="hide")
cv.create_text(W - 22, 19, text="-", fill="white", font=("Sans", 11, "bold"), tags="hide")
rows = []
marks = []
for i in range(N):
    dot = cv.create_oval(20, 0, 32, 12, fill=GREY, outline="")
    txt = cv.create_text(40, 0, text="", anchor="w", fill=INK, font=("Sans", 10, "bold"))
    rows.append((dot, txt))
    m_ov = cv.create_oval(258, 0, 272, 14, fill="#eff6ff", outline="#bfdbfe", tags="mark%d" % (i + 1))
    m_tx = cv.create_text(265, 7, text="!", fill="#ef4444", font=("Helvetica", 9, "bold"), tags="mark%d" % (i + 1))
    marks.append((m_ov, m_tx))
cv.create_line(288, TY, 288, TY + TH, width=6, fill="#dbeafe", capstyle="round", tags="sbar")
TL = TH * VIS // N
thumb = cv.create_line(288, TY, 288, TY + TL, width=6, fill="#3b82f6", capstyle="round", tags="sbar")
off = [0]
def layout():
    for i, (dot, txt) in enumerate(rows):
        if off[0] <= i < off[0] + VIS:
            y = TOP + (i - off[0]) * RH + RH // 2
            cv.coords(dot, 20, y - 6, 32, y + 6)
            cv.coords(txt, 40, y)
            cv.coords(marks[i][0], 258, y - 7, 272, y + 7)
            cv.coords(marks[i][1], 265, y)
            cv.itemconfig(dot, state="normal")
            cv.itemconfig(txt, state="normal")
            cv.itemconfig(marks[i][0], state="normal")
            cv.itemconfig(marks[i][1], state="normal")
        else:
            cv.itemconfig(dot, state="hidden")
            cv.itemconfig(txt, state="hidden")
            cv.itemconfig(marks[i][0], state="hidden")
            cv.itemconfig(marks[i][1], state="hidden")
    t = TY + (TH - TL) * off[0] // (N - VIS)
    cv.coords(thumb, 288, t, 288, t + TL)
def set_off(v):
    off[0] = max(0, min(N - VIS, int(v)))
    layout()
def wheel(e):
    up = e.num == 4 or getattr(e, "delta", 0) > 0
    set_off(off[0] + (-1 if up else 1))
def sbar(e):
    set_off(round((e.y - TY - TL / 2) / (TH - TL) * (N - VIS)))
for ev in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
    root.bind_all(ev, wheel)
cv.tag_bind("sbar", "<ButtonPress-1>", sbar)
cv.tag_bind("sbar", "<B1-Motion>", sbar)
D = {}
def d_press(e):
    D["x"], D["y"] = e.x_root - root.winfo_x(), e.y_root - root.winfo_y()
def d_move(e):
    x, y = clamp(e.x_root - D["x"], e.y_root - D["y"], W, H)
    root.geometry("+%d+%d" % (x, y))
def d_release(e):
    cfg["win"] = [root.winfo_x(), root.winfo_y()]
    save()
cv.tag_bind("drag", "<ButtonPress-1>", d_press)
cv.tag_bind("drag", "<B1-Motion>", d_move)
cv.tag_bind("drag", "<ButtonRelease-1>", d_release)
root.bind("<Button-3>", lambda e: root.destroy())
ico = tk.Toplevel(root)
ico.withdraw()
ico.overrideredirect(True)
ico.attributes("-topmost", True)
ic_cv = tk.Canvas(ico, width=30, height=30, highlightthickness=1, highlightbackground="#1d4ed8", bg="#2563eb", bd=0)
ic_cv.pack()
ic_cv.create_oval(8, 8, 22, 22, fill="#ffffff", outline="")
ic_dot = ic_cv.create_oval(21, 21, 28, 28, fill=GREY, outline="white")
I = {"moved": False}
def i_press(e):
    I["x"], I["y"], I["moved"] = e.x_root - ico.winfo_x(), e.y_root - ico.winfo_y(), False
    I["sx"], I["sy"] = e.x_root, e.y_root
def i_move(e):
    if abs(e.x_root - I["sx"]) + abs(e.y_root - I["sy"]) > 4:
        I["moved"] = True
    if I["moved"]:
        x, y = clamp(e.x_root - I["x"], e.y_root - I["y"], 30, 30)
        ico.geometry("+%d+%d" % (x, y))
def i_release(e):
    if I["moved"]:
        cfg["icon"] = [ico.winfo_x(), ico.winfo_y()]
        save()
    else:
        expand()
ic_cv.bind("<ButtonPress-1>", i_press)
ic_cv.bind("<B1-Motion>", i_move)
ic_cv.bind("<ButtonRelease-1>", i_release)
ic_cv.bind("<Enter>", lambda e: ico.attributes("-alpha", 1.0))
ic_cv.bind("<Leave>", lambda e: ico.attributes("-alpha", 0.88))
def glide(w, x0, y0, x1, y1, a0, a1, steps=10, done=None):
    steps = steps * 2
    def step(k):
        t = k / steps
        e = 1 - (1 - t) ** 3
        w.geometry("+%d+%d" % (x0 + (x1 - x0) * e, y0 + (y1 - y0) * e))
        w.attributes("-alpha", a0 + (a1 - a0) * e)
        if k < steps:
            w.after(16, step, k + 1)
        elif done:
            done()
    step(0)
def collapse(e=None):
    cfg["collapsed"] = True
    save()
    ix, iy = ipos()
    def fin():
        root.withdraw()
        show_icon()
    glide(root, root.winfo_x(), root.winfo_y(), ix, iy, 0.97, 0.0, 10, fin)
def show_icon():
    x, y = ipos()
    ico.geometry("+%d+%d" % (x, y))
    ico.attributes("-alpha", 0.0)
    ico.deiconify()
    glide(ico, x, y, x, y, 0.0, 0.88, 8)
def expand():
    cfg["collapsed"] = False
    save()
    ix, iy = ico.winfo_x(), ico.winfo_y()
    def fin():
        ico.withdraw()
        wx, wy = wpos()
        root.geometry("+%d+%d" % (ix, iy))
        root.attributes("-alpha", 0.0)
        root.deiconify()
        glide(root, ix, iy, wx, wy, 0.0, 0.97, 10)
    glide(ico, ix, iy, ix, iy, 0.88, 0.0, 6, fin)
OUTF = HOME + "/Claude/3_agents/out-of-tokens.json"

def write_out():
    try:
        os.makedirs(os.path.dirname(OUTF), exist_ok=True)
        out_dict = {}
        for k, v in list((cfg.get("out") or {}).items()):
            out_dict["agent%s" % k] = int(v)
        tmp = OUTF + ".tmp"
        with open(tmp, "w") as f:
            json.dump(out_dict, f, indent=2)
        os.replace(tmp, OUTF)
    except Exception:
        pass

def refresh_marks():
    out_map = cfg.get("out") or {}
    for i in range(1, 11):
        m_ov, m_tx = marks[i - 1]
        if str(i) in out_map:
            cv.itemconfig(m_ov, fill="#ef4444", outline="#ef4444")
            cv.itemconfig(m_tx, fill="white")
        else:
            cv.itemconfig(m_ov, fill="#eff6ff", outline="#bfdbfe")
            cv.itemconfig(m_tx, fill="#ef4444")

def clear_out(i):
    out_map = cfg.get("out")
    if isinstance(out_map, dict) and str(i) in out_map:
        del out_map[str(i)]
        save()
        write_out()
        refresh_marks()

def toggle_out(i):
    out_map = cfg.get("out") or {}
    if str(i) in out_map:
        clear_out(i)
    else:
        cfg.setdefault("out", {})[str(i)] = time.time() + 5 * 3600
        save()
        write_out()
        refresh_marks()
    tick_out(once=True)

def tick_out(once=False):
    out_map = cfg.get("out") or {}
    for k in list(out_map.keys()):
        try:
            i = int(k)
        except ValueError:
            continue
        if 1 <= i <= len(rows):
            txt_val, col_val = info({}, i)
            cv.itemconfig(rows[i - 1][1], text="Agent %d  %s" % (i, txt_val))
            cv.itemconfig(rows[i - 1][0], fill=col_val)
    if not once:
        root.after(1000, tick_out)

for i in range(1, 11):
    cv.tag_bind("mark%d" % i, "<ButtonPress-1>", lambda e, i=i: toggle_out(i))

cv.tag_bind("hide", "<ButtonPress-1>", collapse)
def tick():
    up = hub_up()
    d = load() if up else {}
    ready = 0
    for i, (dot, txt) in enumerate(rows, 1):
        t, col = info(d, i)
        if t == "Ready to work":
            ready += 1
        cv.itemconfig(dot, fill=col)
        cv.itemconfig(txt, text="Agent %d  %s" % (i, t))
    cv.itemconfig(head, text=("Agents ready: %d / %d" % (ready, N)) if up else "Hub offline")
    ic_cv.itemconfig(ic_dot, fill="#3ecf8e" if ready else GREY)
    root.after(5000, tick)
layout()
tick()
refresh_marks()
tick_out()
if cfg.get("collapsed"):
    root.after(200, show_icon)
else:
    x, y = wpos()
    root.geometry("+%d+%d" % (x, y))
    root.attributes("-alpha", 0.0)
    root.deiconify()
    glide(root, x, y, x, y, 0.0, 0.97, 10)
PROF = [5, 7, 12, 6, 15, 11, 17, 18, 19, 2]
def open_agent(i):
    try:
        subprocess.Popen(["google-chrome", "--profile-directory=Profile %d" % PROF[i - 1], "https://claude.ai"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except Exception:
        pass
for i in range(1, 11):
    tx = rows[i - 1][1]
    cv.tag_bind(tx, "<ButtonPress-1>", lambda e, i=i: open_agent(i))
    cv.tag_bind(tx, "<Enter>", lambda e, tx=tx: (cv.config(cursor="hand2"), cv.itemconfig(tx, fill="#1d4ed8")))
    cv.tag_bind(tx, "<Leave>", lambda e, tx=tx: (cv.config(cursor=""), cv.itemconfig(tx, fill=INK)))
PH = [0.0]
import math
def pulse():
    PH[0] += 0.15
    k = (math.sin(PH[0]) + 1) / 2
    col = "#%02x%02x%02x" % (int(34 + 150 * k), int(197 + 43 * k), int(94 + 118 * k))
    for dot, _t in rows:
        if cv.itemcget(dot, "fill") == "#3ecf8e":
            cv.itemconfig(dot, outline=col, width=2)
        else:
            cv.itemconfig(dot, outline="", width=1)
    root.after(50, pulse)
pulse()
root.mainloop()
