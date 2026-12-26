import fcntl, os, struct, subprocess, time
from pathlib import Path
out = subprocess.run([str(Path.home() / "Claude/bin/chh"), "shot"], capture_output=True, text=True, check=True).stdout
img = [l[6:] for l in out.splitlines() if l.startswith("orig: ")][0]
N = subprocess.DEVNULL
with open(img, "rb") as f:
    subprocess.run(["wl-copy", "--type", "image/png"], stdin=f, stdout=N, stderr=N, check=True)
fd = os.open("/dev/uinput", os.O_WRONLY)
fcntl.ioctl(fd, 0x40045564, 1)
for k in (29, 47, 28):
    fcntl.ioctl(fd, 0x40045565, k)
os.write(fd, struct.pack("80sHHHHI256i", b"paste-shot", 3, 1, 1, 1, 0, *([0] * 256)))
fcntl.ioctl(fd, 0x5501)
time.sleep(1)
def ev(t, c, v): os.write(fd, struct.pack("llHHi", 0, 0, t, c, v))
def key(c, v): ev(1, c, v); ev(0, 0, 0); time.sleep(0.05)
key(29, 1); key(47, 1); key(47, 0); key(29, 0)
time.sleep(3)
key(28, 1); key(28, 0)
time.sleep(0.5)
fcntl.ioctl(fd, 0x5502)
