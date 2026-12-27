---
name: photo-collage
description: Use when making print-ready photo collages for a frame.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [photo, collage, print, pillow, layout, images]
    related_skills: [ai-image-generation]
---

# Print-ready photo collages

When the user drops photos in chat and asks for "коллаж" / "под рамку" / "формат 10 на 15", the
deliverable is one JPEG at the frame's exact pixel size that will not cut off anybody's head.

## When to Use

- "сделай коллаж из двух фото и формат для рамки 10 на 15", "print-ready", "под рамку",
  "сложи фото в одно", "распечатать в 13×18".
- Any request to place two to four user photos on one printable canvas, or to re-crop photos to a
  standard photo-paper size.

## Rules

1. **Frame size → pixels at 300 dpi, and build the canvas at exactly that size.** 10×15 cm →
   1181×1772 (portrait) or 1772×1181 (landscape); 13×18 → 1535×2126; 15×20 → 1772×2362. Save with
   `dpi=(300,300)`, JPEG quality 95. Say the size in the delivery line so the print shop gets it.
2. **Pick the orientation from the photos, not from the canvas default.** Sources are usually
   portrait (9:16 phone, 3:4 camera) — stacking two of them works; side-by-side usually crops them
   to slivers.
3. **Equal cells are a trap with mixed sources.** A 9:16 portrait cannot fill a 4:3 half without
   cutting the crown of the head. Give the taller photo the taller cell and let the other one be a
   wide band — 10×15 with 26 px margin and 22 px gutter gives 1129 px of inner height: cell 1 at
   1129 (square, fits a 9:16 portrait head-to-collar) + cell 2 at 569 (wide, fits a 3:4 scene) sums
   exactly. Cells do not have to be the same shape.
4. **Crop with «cover» math, not by resizing to the cell.** `scale = max(w/iw, h/ih)`, resize LANCZOS,
   centre horizontally, then take the vertical offset as a fraction `fy` of the leftover slack
   (0 = show the very top of the source, 1 = the bottom).
5. **Measure the subject before choosing fy.** With Pillow + numpy, the per-row dark-pixel fraction
   finds a hair/head top on a bright studio backdrop; start the crop 10–25 px ABOVE that first dark
   row. Starting exactly on it still reads as a cut head.
6. **Always look at the result before sending.** `vision_analyze` the finished canvas, then zoom the
   cells' edges (`PIL.Image.crop` into a check file) asking literally "is the crown cut? are faces or
   limbs cut?". Two iterations is normal; shipping unseen is not.
7. **Deliver the file plus one line of spec** and the obvious redos (no white margin, landscape,
   captions/date). Write the final file somewhere durable like `~/collage_10x15.jpg` and send it with
   `MEDIA:/abs/path`.

## Recipe

`scripts/collage.py` — two photos → one print canvas, per-cell height and `fy`, optional `--probe` to
print the dark-row profile for choosing fy:

```bash
python scripts/collage.py --out ~/collage_10x15.jpg --canvas 1181x1772 \
    --top /path/portrait.jpg:1129:0.0 --bottom /path/scene.jpg:569:0.33
python scripts/collage.py --probe /path/portrait.jpg          # pick fy from the first dark rows
```

Omit cell heights to split the inner height evenly.

## Pitfalls

- **`vision_analyze` downscales.** The coordinates it reports are in the downscaled image — multiply
  back by its scale factor (it states it) before converting to source pixels.
- Letterboxing a portrait into a wide cell with blurred side bars is the fallback of last resort; a
  height re-split almost always solves it better.
- Cropping the top of a group shot is easy to miss: check that BOTH subjects' tops (a leaning owl's
  head, a hand) have headroom, not only the main face.
- Re-running the collage after a tweak overwrites the file the user already has — write the retry to
  the same path only once it is actually better, or keep `_v2` while iterating.
