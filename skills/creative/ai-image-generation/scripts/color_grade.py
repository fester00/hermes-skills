#!/usr/bin/env python3
"""Palette grade for generated art: cool/warm cast, saturation, tint, vignette, grain.

Use when a *palette* requirement cannot be prompted — the reference image anchors the
subject's skin tone, so "pale blue corpse skin" keeps coming back warm no matter how
many negatives you add. Grade the accepted frame instead of spending batches on wording.

PIL only, no numpy. Vignette mask is built small and resized, so it runs in well under a
second even on a 2:3 poster.

Examples:
  color_grade.py in.jpeg out.jpeg --cool 0.82 0.96 1.10 --sat 0.80 --vignette 0.55
  color_grade.py in.jpeg out.jpeg --tint '#1e3444' --tint-amt 0.15 --grain 6
  color_grade.py in.jpeg out.jpeg --warm 1.06 1.00 0.92 --sat 1.05 --vignette 0.25
"""
import argparse
from PIL import Image, ImageChops, ImageEnhance


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _vignette_mask(size, strength, inner=0.35):
    """Radial falloff, computed at low res then upscaled."""
    w, h = size
    small = (max(2, w // 8), max(2, h // 8))
    m = Image.new("L", small, 0)
    px = m.load()
    cx, cy = small[0] / 2, small[1] / 2
    maxd = (cx ** 2 + cy ** 2) ** 0.5
    for y in range(small[1]):
        for x in range(small[0]):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5 / maxd
            t = max(0.0, d - inner) / max(1e-6, 1.0 - inner)
            px[x, y] = max(0, min(255, int(255 - 255 * strength * t)))
    return m.resize(size, Image.LANCZOS)


def grade(src, dst, cool=None, warm=None, sat=1.0, tint=None, tint_amt=0.0,
          vignette=0.0, grain=0.0, quality=95):
    im = Image.open(src).convert("RGB")
    if cool or warm:
        w = cool or warm
        r, g, b = im.split()
        im = Image.merge("RGB", (
            r.point(lambda x: min(255, int(x * w[0]))),
            g.point(lambda x: min(255, int(x * w[1]))),
            b.point(lambda x: min(255, int(x * w[2]))),
        ))
    if sat != 1.0:
        im = ImageEnhance.Color(im).enhance(sat)
    if tint and tint_amt:
        im = Image.blend(im, Image.new("RGB", im.size, _hex(tint)), tint_amt)
    if vignette:
        m = _vignette_mask(im.size, vignette)
        im = ImageChops.multiply(im, Image.merge("RGB", (m, m, m)))
    if grain:
        n = Image.effect_noise(im.size, grain).convert("L")
        n = n.point(lambda x: 128 + (x - 128) * 0.6)
        im = Image.blend(im, ImageChops.overlay(im, Image.merge("RGB", (n, n, n))), 0.10)
    im.save(dst, quality=quality)
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--cool", nargs=3, type=float, metavar=("R", "G", "B"),
                    help="per-channel multipliers, e.g. 0.82 0.96 1.10 for a cold cast")
    ap.add_argument("--warm", nargs=3, type=float, metavar=("R", "G", "B"))
    ap.add_argument("--sat", type=float, default=1.0)
    ap.add_argument("--tint", default=None, help="hex colour mixed over the whole frame")
    ap.add_argument("--tint-amt", type=float, default=0.0)
    ap.add_argument("--vignette", type=float, default=0.0)
    ap.add_argument("--grain", type=float, default=0.0)
    a = ap.parse_args()
    print(grade(a.src, a.dst, cool=a.cool, warm=a.warm, sat=a.sat, tint=a.tint,
                tint_amt=a.tint_amt, vignette=a.vignette, grain=a.grain))


if __name__ == "__main__":
    main()
