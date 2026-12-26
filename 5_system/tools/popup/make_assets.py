#!/usr/bin/env python3
# Builds the popup artwork (PNG files) from the cat and Miku pictures.
# usage: make_assets.py CAT MIKU ICON [OUTDIR]
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 300, 178
PANEL = (8, 38, 196, 170)
HEAD = (8, 6, 292, 32)

def cutout(im, pockets=False):
    im = im.convert("RGB")
    a = np.asarray(im).astype(np.int16)
    cand = ((a.max(2) - a.min(2)) <= 24) & (a.min(2) >= 160)
    seen = np.zeros(cand.shape, bool)
    seen[0, :] = cand[0, :]
    seen[-1, :] |= cand[-1, :]
    seen[:, 0] |= cand[:, 0]
    seen[:, -1] |= cand[:, -1]
    while True:
        g = seen.copy()
        g[1:, :] |= seen[:-1, :]
        g[:-1, :] |= seen[1:, :]
        g[:, 1:] |= seen[:, :-1]
        g[:, :-1] |= seen[:, 1:]
        g &= cand
        if (g == seen).all():
            break
        seen = g
    if pockets:
        white = (a.min(2) >= 248) & cand
        grey = (a.min(2) >= 185) & (a.max(2) <= 225) & cand
        def near(m):
            im_ = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.BoxBlur(9))
            return np.asarray(im_) > 8
        both = near(white) & near(grey)
        seen |= both & cand
    alpha = Image.fromarray(((~seen) * 255).astype(np.uint8))
    alpha = alpha.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    out = im.convert("RGBA")
    out.putalpha(alpha)
    box_ = alpha.point(lambda v: 255 if v > 24 else 0).getbbox()
    return out.crop(box_)

def rmask(size, rect, r):
    s = 4
    m = Image.new("L", (size[0] * s, size[1] * s), 0)
    ImageDraw.Draw(m).rounded_rectangle([v * s for v in rect], radius=r * s, fill=255)
    return m.resize(size, Image.LANCZOS)

def background(cat):
    cat = cat.convert("RGB")
    cw, ch = cat.size
    tw = int(ch * W / H)
    x0 = max(0, min(cw - tw, int(cw * 0.64 - tw / 2)))
    bg = cat.crop((x0, 0, x0 + tw, ch)).resize((W, H), Image.LANCZOS)
    soft = bg.filter(ImageFilter.GaussianBlur(3))
    white = Image.new("RGB", (W, H), (255, 255, 255))
    glass = Image.blend(soft, white, 0.62)
    for rect, r in ((PANEL, 14), (HEAD, 13)):
        bg.paste(glass, (0, 0), rmask((W, H), rect, r))
    d = ImageDraw.Draw(bg)
    d.rectangle([0, 0, W - 1, H - 1], outline=(255, 160, 195), width=2)
    return bg

def main():
    cat, miku, icon = sys.argv[1:4]
    out = os.path.expanduser(sys.argv[4] if len(sys.argv) > 4 else "~/Claude/5_system/tools/popup/popup-assets")
    os.makedirs(out, exist_ok=True)
    background(Image.open(cat)).save(os.path.join(out, "bg.png"))
    m = cutout(Image.open(miku), pockets=True)
    m = m.resize((112, int(m.height * 112 / m.width)), Image.LANCZOS)
    m.save(os.path.join(out, "miku.png"))
    i = cutout(Image.open(icon))
    s = max(i.size)
    sq = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    sq.paste(i, ((s - i.width) // 2, (s - i.height) // 2))
    sq.resize((26, 26), Image.LANCZOS).save(os.path.join(out, "icon.png"))
    print("assets ok", out)

main()
