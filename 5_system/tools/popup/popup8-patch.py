p = "agent-popup8.py"
s = open(p).read()
a = "        I[\"moved\"] = True"
if a not in s: print("MISS")
s = s.replace(a, "        pass")
open(p, "w").write(s)
print("PATCHED")
