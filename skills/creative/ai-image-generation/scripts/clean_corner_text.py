#!/usr/bin/env python3
"""Erase model-invented text in a corner (pseudo-copyright lines, stray signatures).

Mirrors the ground from directly above the text band, matches its per-channel
mean to the destination band, blurs it, and pastes through a wide feathered
mask. A straight clone without the brightness match leaves a visible smear.

Usage:
  clean_corner_text.py IN OUT --band x0,y0,x1,y1 [--band ...] \
      [--feather 22] [--blur 3] [--size 768] [--verify-out corner.jpg]

Coordinates are ORIGINAL-image pixels; --size is applied after cleaning.
Print the enlarged --verify-out crop and check it with vision before sending.
"""
import argparse
import sys

from PIL import Image, ImageFilter, ImageStat


def clean(im, band, feather, blur):
    x0, y0, x1, y1 = band
    w, h = x1 - x0, y1 - y0
    src = im.crop((x0, y0 - h - 2, x1, y1 - h - 2)).transpose(Image.FLIP_TOP_BOTTOM)
    dst_mean = ImageStat.Stat(im.crop(band)).mean
    src_mean = ImageStat.Stat(src).mean
    scale = [d / s if s else 1.0 for d, s in zip(dst_mean, src_mean)]
    px = src.load()
    for y in range(src.height):
        for x in range(src.width):
            r, g, b = px[x, y]
            px[x, y] = (min(255, int(r * scale[0])),
                        min(255, int(g * scale[1])),
                        min(255, int(b * scale[2])))
    src = src.filter(ImageFilter.GaussianBlur(blur))
    mask = Image.new("L", (w, h), 255).filter(ImageFilter.GaussianBlur(feather))
    im.paste(src, (x0, y0), mask)
    return im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--band", action="append", required=True,
                    help="x0,y0,x1,y1 in original pixels; repeat for several lines")
    ap.add_argument("--feather", type=float, default=22)
    ap.add_argument("--blur", type=float, default=3)
    ap.add_argument("--size", type=int, default=0, help="downscale to NxN afterwards")
    ap.add_argument("--verify-out", default=None,
                    help="write a 2x zoom around the first band for vision_analyze")
    a = ap.parse_args()

    bands = [tuple(int(v) for v in b.split(",")) for b in a.band]
    for band in bands:
        if len(band) != 4:
            sys.exit("band must be x0,y0,x1,y1")

    orig = Image.open(a.src)
    ow, oh = orig.size
    im = orig.convert("RGB")
    for band in bands:
        im = clean(im, band, a.feather, a.blur)

    scale = 1.0
    if a.size:
        im = im.resize((a.size, a.size), Image.LANCZOS)
        scale = a.size / ow
    im.save(a.dst, quality=95, subsampling=1)

    if a.verify_out:
        x0, y0, x1, y1 = bands[0]
        pad = 30
        box = (max(0, int((x0 - pad) * scale)), max(0, int((y0 - pad) * scale)),
               min(im.width, int((x1 + pad) * scale)), min(im.height, int((y1 + pad) * scale)))
        crop = im.crop(box)
        crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS).save(a.verify_out, quality=95)

    print({"out": a.dst, "size": Image.open(a.dst).size, "verify": a.verify_out})


if __name__ == "__main__":
    main()
