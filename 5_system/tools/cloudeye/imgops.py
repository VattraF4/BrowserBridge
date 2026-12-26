"""Image helpers for cloudeye: fitted JPEG conversion and zoomed crops.

Pillow is imported inside the functions only, so importing this module
never fails on a machine without Pillow.
"""

import io

MAX_W = 1280
MAX_BYTES = 130000
MIN_ZOOM_W = 8
MIN_FIT_W = 320
_QUALITIES = tuple(range(85, 35, -5))  # 85, 80, ..., 40


class ImageError(Exception):
    """Raised when an image cannot be decoded, cropped or fitted."""


def image_size(path):
    """Return the (width, height) of the image file at path."""
    from PIL import Image

    with Image.open(path) as image:
        return image.size


def _to_rgb(image):
    """Return image as RGB, pasting any alpha channel onto white."""
    from PIL import Image

    if image.mode == "P" and "transparency" in image.info:
        image = image.convert("RGBA")
    if image.mode in ("RGBA", "LA"):
        alpha = image.split()[-1]
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=alpha)
        return background
    return image.convert("RGB")


def _downscale_to_max_w(image, max_w):
    """Return image downscaled so its width is at most max_w; never upscale."""
    from PIL import Image

    width, height = image.size
    if width > max_w:
        new_height = max(1, round(height * max_w / width))
        image = image.resize((max_w, new_height), Image.LANCZOS)
    return image


def _save_fitted(image, dst, max_bytes):
    """Save image as JPEG trying qualities high to low; return an info dict
    when one fits under max_bytes, else None."""
    for quality in _QUALITIES:
        buffer = io.BytesIO()
        image.save(buffer, "JPEG", quality=quality)
        data = buffer.getvalue()
        if len(data) <= max_bytes:
            with open(dst, "wb") as handle:
                handle.write(data)
            return {"bytes": len(data), "quality": quality}
    return None


def _fit_and_save(image, dst, max_w, max_bytes):
    """Downscale image to max_w, then save a JPEG under max_bytes: lower
    qualities first, shrinking the width by 15 percent when needed. Raise
    ImageError when the width would drop below MIN_FIT_W."""
    from PIL import Image

    image = _downscale_to_max_w(image, max_w)
    while True:
        info = _save_fitted(image, dst, max_bytes)
        if info is not None:
            info["width"], info["height"] = image.size
            return info
        new_width = int(image.size[0] * 0.85)
        if new_width < MIN_FIT_W:
            raise ImageError("cannot fit image under %d bytes" % max_bytes)
        new_height = max(1, round(image.size[1] * new_width / image.size[0]))
        image = image.resize((new_width, new_height), Image.LANCZOS)


def make_jpeg(src, dst, max_w=MAX_W, max_bytes=MAX_BYTES):
    """Convert the image at src to a fitted JPEG at dst. Return a dict with
    width, height, bytes and quality. Alpha is pasted onto white; the image
    is downscaled to max_w (never upscaled) and saved trying quality 85 down
    to 40, shrinking the width by 15 percent when nothing fits."""
    from PIL import Image

    with Image.open(src) as original:
        return _fit_and_save(_to_rgb(original), dst, max_w, max_bytes)


def zoom_jpeg(src, dst, x, y, w, h, max_w=MAX_W, max_bytes=MAX_BYTES):
    """Crop (x, y, w, h) pixels of the ORIGINAL image at src, upscale with
    LANCZOS by factor min(4, max_w/w) but never below 1, and save a fitted
    JPEG at dst. Return a dict with width, height, bytes and quality. Raise
    ImageError when the box is smaller than 8x8 or not fully inside the
    image."""
    from PIL import Image

    with Image.open(src) as original:
        width, height = original.size
        if w < MIN_ZOOM_W or h < MIN_ZOOM_W:
            raise ImageError("zoom box must be at least %dx%d pixels"
                             % (MIN_ZOOM_W, MIN_ZOOM_W))
        if x < 0 or y < 0 or x + w > width or y + h > height:
            raise ImageError("zoom box is outside the image")
        rgb = _to_rgb(original)
        crop = rgb.crop((x, y, x + w, y + h))
        factor = max(1.0, min(4.0, max_w / float(w)))
        if factor > 1.0:
            crop = crop.resize((max(1, round(w * factor)), max(1, round(h * factor))),
                               Image.LANCZOS)
        return _fit_and_save(crop, dst, max_w, max_bytes)
