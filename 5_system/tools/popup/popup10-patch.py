p = "agent-popup10.py"
s = open(p).read()
def rep(a, b):
    global s
    if a not in s:
        print("MISS " + a[:40])
    s = s.replace(a, b)
rep("""width=26, height=26, highlightthickness=0, bd=0, bg=BG""", """width=26, height=26, highlightthickness=0, bd=0, bg="#000000\"""")
rep("""ico = tk.Toplevel(root)""", """ico = tk.Toplevel(root, bg="#000000")""")
open(p, "w").write(s)
print("PATCHED")
