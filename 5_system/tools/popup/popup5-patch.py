p = "agent-popup5.py"
s = open(p).read()
def rep(a, b):
    global s
    if a not in s:
        print("MISS " + a[:40])
    s = s.replace(a, b)
for a, b in [("#5b3a6b", "#1e3a8a"), ("#b8aec4", "#94a3b8"), ("#f06c8a", "#ef4444"), ("#fde2ea", "#eff6ff"), ("#f0b4c8", "#bfdbfe"), ("#c2185b", "#1d4ed8"), ("#f6dbe6", "#dbeafe"), ("#f08fb4", "#3b82f6"), ("#ffd9e8", "#2563eb"), ("#ff9fc4", "#1d4ed8"), ("#f4a6c0", "#1e40af")]:
    rep(a, b)
rep("""bg = tk.PhotoImage(file=A + "bg.png")""", "pass")
rep("""mk = tk.PhotoImage(file=A + "miku.png")""", "pass")
rep("""ic = tk.PhotoImage(file=A + "icon.png")""", "pass")
rep("""cv.create_image(0, 0, image=bg, anchor="nw", tags="drag")""", """cv.create_rectangle(0, 0, W - 1, H - 1, fill="#ffffff", outline="#bfdbfe", tags="drag")\ncv.create_rectangle(0, 0, W, 38, fill="#2563eb", outline="", tags="drag")""")
rep("""fill=INK, font=("Sans", 10, "bold"), tags="drag")""", """fill="#ffffff", font=("Sans", 11, "bold"), tags="drag")""")
rep("""ic_cv.create_image(15, 15, image=ic)""", """ic_cv.create_oval(8, 8, 22, 22, fill="#ffffff", outline="")""")
rep("""(1 - t) ** 2""", """(1 - t) ** 3""")
rep("""a1, steps=10, done=None):""", """a1, steps=10, done=None):\n    steps = steps * 2""")
rep("""PH = [0]""", """PH = [0.0]\nimport math""")
rep("""PH[0] ^= 1""", """PH[0] += 0.15\n    k = (math.sin(PH[0]) + 1) / 2\n    col = "#%02x%02x%02x" % (int(34 + 150 * k), int(197 + 43 * k), int(94 + 118 * k))""")
rep("""outline="#b8f0d4" if PH[0] else "#3ecf8e", width=2)""", """outline=col, width=2)""")
rep("""root.after(700, pulse)""", """root.after(50, pulse)""")
open(p, "w").write(s)
print("PATCHED")
