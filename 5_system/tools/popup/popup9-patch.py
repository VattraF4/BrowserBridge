p = "agent-popup9.py"
s = open(p).read()
def rep(a, b):
    global s
    if a not in s:
        print("MISS " + a[:40])
    s = s.replace(a, b)
rep("""width=36, height=36,""", """width=26, height=26,""")
rep("""ic_cv.create_oval(2, 2, 34, 34, fill=WHITE, outline="#2563eb", width=2)""", """ic_cv.create_oval(1, 1, 25, 25, fill=WHITE, outline="#2563eb", width=2)""")
rep("gura30.png", "gura20.png")
rep("""ic_cv.create_image(18, 18, image=GI)""", """ic_cv.create_image(13, 13, image=GI)""")
rep("""ic_dot = ic_cv.create_oval(24, 24, 34, 34, fill=PALE, outline=WHITE, width=2)""", """ic_dot = ic_cv.create_oval(17, 17, 25, 25, fill=PALE, outline=WHITE, width=1)""")
rep("""return clamp(p[0], p[1], 36, 36)""", """return clamp(p[0], 3, 26, 26)""")
open(p, "w").write(s)
print("PATCHED")
