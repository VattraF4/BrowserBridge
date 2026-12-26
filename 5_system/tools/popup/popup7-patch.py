p = "agent-popup7.py"
s = open(p).read()
def rep(a, b):
    global s
    if a not in s:
        print("MISS " + a[:40])
    s = s.replace(a, b)
rep("""ic_cv.create_oval(2, 2, 34, 34, fill="#2563eb", outline=WHITE, width=2)""", """ic_cv.create_oval(2, 2, 34, 34, fill=WHITE, outline="#2563eb", width=2)\nGI = tk.PhotoImage(file=HOME + "/Claude/5_system/tools/popup/popup-assets/gura30.png")\nic_cv.create_image(18, 18, image=GI)""")
rep("""ic_dot = ic_cv.create_oval(13, 13, 23, 23, fill=WHITE, outline="")""", """ic_dot = ic_cv.create_oval(24, 24, 34, 34, fill=PALE, outline=WHITE, width=2)""")
open(p, "w").write(s)
print("PATCHED")
