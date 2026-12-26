import json, os, subprocess, time, math, tkinter as tk
HOME = os.path.expanduser("~")
P = HOME + "/Claude/5_system/bb-hub/status.json"
CFG = HOME + "/.config/agent-popup.json"
OUTF = HOME + "/Claude/3_agents/out-of-tokens.json"
PROF = [5, 7, 12, 6, 15, 11, 17, 18, 19, 2, 23, 22, 24, 25, 27]
N, VIS, RH, TOP = 15, 5, 50, 74
W, H = 320, 342
TY, TH = TOP, VIS * RH
FONT = "Noto Sans"
NAVY, AQUA, PALE, SLATE, DARK, WHITE, BG = "#1e293b", "#6ccbcf", "#a8e0e4", "#4e88a6", "#4a5568", "#ffffff", "#eef3f6"
STATES = {"ready": (AQUA, WHITE), "warn": (SLATE, WHITE), "limit": (DARK, WHITE), "out": (DARK, WHITE), "off": (PALE, SLATE)}
def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
def hx(c): return "#%02x%02x%02x" % tuple(int(v) for v in c)
def mix(a, b, t): return tuple(a[j] + (b[j] - a[j]) * t for j in range(3))
try:
    cfg = json.load(open(CFG))
except Exception:
    cfg = {}
if not isinstance(cfg, dict): cfg = {}
def save():
    try:
        os.makedirs(os.path.dirname(CFG), exist_ok=True)
        json.dump(cfg, open(CFG, "w"))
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
        d = json.load(open(P))
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}
def info(d, i):
    e = (cfg.get("out") or {}).get(str(i))
    if e:
        left = int(e - time.time())
        if left > 0:
            return "Out %d:%02d:%02d" % (left // 3600, left % 3600 // 60, left % 60), "out"
        clear_out(i)
    a = d.get("agent%d" % i)
    if not isinstance(a, dict) or not a.get("online"):
        return "Offline", "off"
    try:
        age = time.time() - float(a.get("last_seen", 0))
    except Exception:
        age = 9999
    if age > 60:
        return "Offline", "off"
    s = a.get("state", "ok")
    if s == "limit": return "Limit reached", "limit"
    if s == "warn": return "Near limit", "warn"
    return "Ready to work", "ready"
root = tk.Tk()
root.withdraw()
root.title("Agents")
root.overrideredirect(True)
root.attributes("-topmost", True)
sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
def clamp(x, y, w, h): return max(0, min(int(x), sw - w)), max(0, min(int(y), sh - h))
def wpos():
    p = cfg.get("win") or [sw - W - 20, 40]
    return clamp(p[0], p[1], W, H)
def ipos():
    p = cfg.get("icon") or [sw // 2 + 90, 1]
    return clamp(p[0], 3, 26, 26)
cv = tk.Canvas(root, width=W, height=H, highlightthickness=0, bd=0, bg=BG)
cv.pack()
def rr(x1, y1, x2, y2, r, **kw):
    pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
    return cv.create_polygon(pts, smooth=True, **kw)
rr(10, 14, W - 4, H - 2, 22, fill="#d3dde4", outline="", tags="drag")
rr(6, 6, W - 10, H - 8, 22, fill=WHITE, outline="", tags="drag")
cv.create_text(28, 34, text="Agents", anchor="w", fill=NAVY, font=(FONT, 14, "bold"), tags="drag")
cv.create_line(28, 52, 54, 52, width=3, fill=AQUA, capstyle="round")
rr(W - 150, 20, W - 54, 48, 14, fill=AQUA, outline="")
head = cv.create_text(W - 102, 34, text="", fill=WHITE, font=(FONT, 9, "bold"))
cv.create_oval(W - 44, 22, W - 20, 46, fill=PALE, outline="", tags="hide")
cv.create_text(W - 32, 33, text="-", fill=SLATE, font=(FONT, 12, "bold"), tags="hide")
R = []
for i in range(N):
    y = TOP + i * RH
    tg = ("row%d" % i,)
    pill = rr(22, y, W - 62, y + 40, 20, fill=PALE, outline="", tags=tg)
    dot = cv.create_oval(38, y + 15, 48, y + 25, fill=WHITE, outline="", tags=tg)
    nm = cv.create_text(58, y + 20, text="Agent %d" % (i + 1), anchor="w", fill=SLATE, font=(FONT, 10, "bold"), tags=tg)
    st = cv.create_text(W - 76, y + 20, text="", anchor="e", fill=SLATE, font=(FONT, 8), tags=tg)
    mo = cv.create_oval(W - 56, y + 9, W - 34, y + 31, fill=PALE, outline="", tags=("mark%d" % i,))
    mx = cv.create_text(W - 45, y + 20, text="x", fill=SLATE, font=(FONT, 9, "bold"), tags=("mark%d" % i,))
    R.append({"y": y, "items": [pill, dot, nm, st, mo, mx], "pill": pill, "dot": dot, "nm": nm, "st": st, "mo": mo, "mx": mx, "cur": rgb(PALE), "hov": 0, "state": "off"})
    rw = R[-1]
    tb = cv.create_rectangle(58, y + 32, W - 80, y + 36, fill="#ffffff", outline="", tags=tg)
    tf = cv.create_rectangle(58, y + 32, 58, y + 36, fill="#2e9e5b", outline="", tags=tg)
    tt = cv.create_text(W - 76, y + 8, text="", anchor="e", fill=SLATE, font=(FONT, 7), tags=tg)
    rw["items"] += [tb, tf, tt]; rw["tf"] = tf; rw["tt"] = tt
cv.create_line(298, TY + 8, 298, TY + TH - 8, width=5, fill="#e2eaef", capstyle="round", tags="sbar")
TL = (TH - 16) * VIS // N
thumb = cv.create_line(298, TY + 8, 298, TY + 8 + TL, width=5, fill=PALE, capstyle="round", tags="sbar")
off = [0]
def layout():
    for i, r in enumerate(R):
        ny = TOP + (i - off[0]) * RH
        vis = off[0] <= i < off[0] + VIS
        for it in r["items"]:
            cv.move(it, 0, ny - r["y"])
            cv.itemconfig(it, state="normal" if vis else "hidden")
        r["y"] = ny
    t = TY + 8 + (TH - 16 - TL) * off[0] // (N - VIS)
    cv.coords(thumb, 298, t, 298, t + TL)
def set_off(v):
    off[0] = max(0, min(N - VIS, int(v)))
    layout()
def wheel(e):
    up = e.num == 4 or getattr(e, "delta", 0) > 0
    set_off(off[0] + (-1 if up else 1))
def sbar(e):
    set_off(round((e.y - TY - 8 - TL / 2) / (TH - 16 - TL) * (N - VIS)))
for ev in ("<Button-4>", "<Button-5>", "<MouseWheel>"):
    root.bind_all(ev, wheel)
cv.tag_bind("sbar", "<ButtonPress-1>", sbar)
cv.tag_bind("sbar", "<B1-Motion>", sbar)
def open_agent(i):
    try:
        subprocess.Popen(["google-chrome", "--profile-directory=Profile %d" % PROF[i - 1], "https://claude.ai"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except Exception:
        pass
def write_out():
    try:
        os.makedirs(os.path.dirname(OUTF), exist_ok=True)
        o = {}
        for k, v in list((cfg.get("out") or {}).items()):
            o["agent%s" % k] = int(v)
        json.dump(o, open(OUTF + ".tmp", "w"), indent=2)
        os.replace(OUTF + ".tmp", OUTF)
    except Exception:
        pass
def clear_out(i):
    m = cfg.get("out")
    if isinstance(m, dict) and str(i) in m:
        del m[str(i)]
        save()
        write_out()
def toggle_out(i):
    m = cfg.get("out") or {}
    if str(i) in m:
        clear_out(i)
    else:
        cfg.setdefault("out", {})[str(i)] = time.time() + 5 * 3600
        save()
        write_out()
def hover(i, v):
    R[i]["hov"] = v
    cv.config(cursor="hand2" if v else "")
for i in range(N):
    cv.tag_bind("row%d" % i, "<Enter>", lambda e, i=i: hover(i, 1))
    cv.tag_bind("row%d" % i, "<Leave>", lambda e, i=i: hover(i, 0))
    cv.tag_bind("row%d" % i, "<ButtonPress-1>", lambda e, i=i: open_agent(i + 1))
    cv.tag_bind("mark%d" % i, "<ButtonPress-1>", lambda e, i=i: toggle_out(i + 1))
    cv.tag_bind("mark%d" % i, "<Enter>", lambda e: cv.config(cursor="hand2"))
    cv.tag_bind("mark%d" % i, "<Leave>", lambda e: cv.config(cursor=""))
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
def anim():
    ph = time.time()
    for r in R:
        t = rgb(STATES[r["state"]][0])
        if r["hov"]: t = mix(t, rgb(NAVY), 0.14)
        r["cur"] = mix(r["cur"], t, 0.25)
        cv.itemconfig(r["pill"], fill=hx(r["cur"]))
        if r["state"] == "ready":
            k = (math.sin(ph * 3) + 1) / 2
            cv.itemconfig(r["dot"], fill=hx(mix(rgb("#ffffff"), rgb("#3ecf8e"), k)))
    root.after(40, anim)
def tk_load():
    try:
        import urllib.request
        j = json.load(urllib.request.urlopen("http://127.0.0.1:8790/api/agents", timeout=1))
        return {a["name"]: a for a in j["agents"]}
    except Exception:
        return {}
TK = {}
FULL = {}
H5 = {"t": 0, "up": False, "d": {}}
def tick():
    if time.time() - H5["t"] > 5:
        H5["t"] = time.time()
        H5["up"] = hub_up()
        H5["d"] = load() if H5["up"] else {}
        TK.clear(); TK.update(tk_load())
    ready = 0
    for i, r in enumerate(R):
        t, s = info(H5["d"], i + 1)
        if s == "ready": ready += 1
        r["state"] = s
        a = TK.get("agent%d" % (i + 1))
        if a:
            pc = max(0, min(100, a["percent"])); stale = a.get("status") == "stale"
            cv.coords(r["tf"], 58, r["y"] + 32, 58 + int(182 * pc / 100), r["y"] + 36)
            cv.itemconfig(r["tf"], fill="#a0aec0" if stale else ("#c0392b" if pc >= 90 else "#e0a030" if pc >= 70 else "#2e9e5b"))
            cv.itemconfig(r["tt"], text="%dk/%dk %d%%%s" % (a["used"] // 1000, a["limit"] // 1000, pc, " old" if stale else ""))
            if pc >= 100 and not stale and not (cfg.get("out") or {}).get(str(i + 1)) and not FULL.get(i):
                cfg.setdefault("out", {})[str(i + 1)] = time.time() + 5 * 3600; save(); write_out()
            FULL[i] = pc >= 100
        else:
            cv.coords(r["tf"], 58, r["y"] + 32, 58, r["y"] + 36); cv.itemconfig(r["tt"], text="")
        fg = STATES[s][1]
        cv.itemconfig(r["st"], text=t, fill=fg)
        cv.itemconfig(r["nm"], fill=fg)
        if s != "ready": cv.itemconfig(r["dot"], fill=fg)
        out = str(i + 1) in (cfg.get("out") or {})
        cv.itemconfig(r["mo"], fill=DARK if out else PALE)
        cv.itemconfig(r["mx"], fill=WHITE if out else SLATE)
    cv.itemconfig(head, text=("%d / %d ready" % (ready, N)) if H5["up"] else "Hub offline")
    icon_update(ready)
    root.after(1000, tick)
ico = tk.Toplevel(root, bg="#000000")
ico.withdraw()
ico.overrideredirect(True)
ico.attributes("-topmost", True)
ic_cv = tk.Canvas(ico, width=26, height=26, highlightthickness=0, bd=0, bg="#000000")
ic_cv.pack()
ic_cv.create_oval(1, 1, 25, 25, fill=WHITE, outline="#2563eb", width=2)
GI = tk.PhotoImage(file=HOME + "/Claude/5_system/tools/popup/popup-assets/gura20.png")
ic_cv.create_image(13, 13, image=GI)
ic_dot = ic_cv.create_oval(17, 17, 25, 25, fill=PALE, outline=WHITE, width=1)
def icon_update(ready):
    ic_cv.itemconfig(ic_dot, fill="#3ecf8e" if ready else PALE)
I = {"moved": False}
def i_press(e):
    I["x"], I["y"], I["moved"] = e.x_root - ico.winfo_x(), e.y_root - ico.winfo_y(), False
    I["sx"], I["sy"] = e.x_root, e.y_root
def i_move(e):
    if abs(e.x_root - I["sx"]) + abs(e.y_root - I["sy"]) > 4:
        pass
    if I["moved"]:
        x, y = clamp(e.x_root - I["x"], e.y_root - I["y"], 36, 36)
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
ic_cv.bind("<Leave>", lambda e: ico.attributes("-alpha", 0.9))
def glide(w, x0, y0, x1, y1, a0, a1, steps=20, done=None):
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
def show_icon():
    x, y = ipos()
    ico.geometry("+%d+%d" % (x, y))
    ico.attributes("-alpha", 0.0)
    ico.deiconify()
    glide(ico, x, y, x, y, 0.0, 0.9, 16)
def collapse(e=None):
    cfg["collapsed"] = True
    save()
    ix, iy = ipos()
    def fin():
        root.withdraw()
        show_icon()
    glide(root, root.winfo_x(), root.winfo_y(), ix, iy, 0.97, 0.0, 20, fin)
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
        glide(root, ix, iy, wx, wy, 0.0, 0.97, 20)
    glide(ico, ix, iy, ix, iy, 0.9, 0.0, 10, fin)
cv.tag_bind("hide", "<ButtonPress-1>", collapse)
layout()
tick()
anim()
if cfg.get("collapsed"):
    root.after(200, show_icon)
else:
    x, y = wpos()
    root.geometry("+%d+%d" % (x, y))
    root.attributes("-alpha", 0.0)
    root.deiconify()
    glide(root, x, y, x, y, 0.0, 0.97, 20)
root.mainloop()
