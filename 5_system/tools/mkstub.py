"""mkstub.py NAME... or --revert NAME...: make NAME.py an execv stub for chhmuonh, backup NAME.py.bak-rust."""
import os,sys,shutil
D=os.path.dirname(os.path.realpath(__file__))
STUB="#"+chr(33)+"/usr/bin/env python3\nimport os,sys\nB=os.path.join(os.path.dirname(os.path.realpath(__file__)),\"chhmuonh\")\nos.execv(B,[B,\"%s\"]+sys.argv[1:])\n"
def stub(n):
 p=os.path.join(D,n+".py")
 if not os.path.exists(p): sys.exit("missing "+p)
 if open(p).read()==STUB%n: print("already",n); return
 b=p+".bak-rust"
 if not os.path.exists(b): shutil.copy2(p,b)
 t=p+".tmp"
 open(t,"w").write(STUB%n)
 os.chmod(t,os.stat(p).st_mode)
 compile(open(t).read(),t,"exec")
 os.replace(t,p); print("stubbed",n)
def revert(n):
 p=os.path.join(D,n+".py"); b=p+".bak-rust"
 if not os.path.exists(b): sys.exit("no backup "+b)
 shutil.copy2(b,p); print("reverted",n)
a=sys.argv[1:]
if a[:1]==["--revert"]: [revert(n) for n in a[1:]]
elif a: [stub(n) for n in a]
else: sys.exit("usage: mkstub.py NAME... | --revert NAME...")
