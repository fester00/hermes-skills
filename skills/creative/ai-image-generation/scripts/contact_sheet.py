#!/usr/bin/env python3
"""Merge a generated batch into one labelled comparison grid.

Usage: contact_sheet.py "out/v1_*.jpeg" out/sheet_v1.jpg [--cols 2]
Needs Pillow. Scales each cell to a fixed width, keeps aspect ratio.
"""
import argparse, glob, os
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("pattern")
ap.add_argument("out")
ap.add_argument("--cols", type=int, default=2)
ap.add_argument("--width", type=int, default=440)
a = ap.parse_args()

files = sorted(glob.glob(a.pattern))
if not files:
    raise SystemExit(f"no files matched {a.pattern}")

cells = []
for f in files:
    im = Image.open(f).convert("RGB")
    h = round(im.height * a.width / im.width)
    cells.append((os.path.basename(f), im.resize((a.width, h))))

cols = min(a.cols, len(cells))
rows = (len(cells) + cols - 1) // cols
row_h = max(c[1].height for c in cells) + 22
sheet = Image.new("RGB", (cols * a.width, rows * row_h), (18, 18, 18))
d = ImageDraw.Draw(sheet)
for i, (name, im) in enumerate(cells):
    x, y = (i % cols) * a.width, (i // cols) * row_h
    d.text((x + 6, y + 4), name, fill=(235, 235, 235))
    sheet.paste(im, (x, y + 20))

os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
sheet.save(a.out, quality=90)
print(f"{a.out} {sheet.size} from {len(cells)} files")
