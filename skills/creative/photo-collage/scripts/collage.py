#!/usr/bin/env python3
"""Print-ready two-photo collage.

  python collage.py --out collage.jpg --canvas 1181x1772 \
      --top a.jpg:1129:0.0 --bottom b.jpg:569:0.33
  python collage.py --probe a.jpg

--top/--bottom take path:cell_height:fy.  fy is the share of the vertical slack to drop from
0 (show the top of the source) to 1 (show the bottom).  Omit the heights to split evenly.
--canvas accepts WxH or a preset name: 10x15, 13x18, 15x20 (cm, portrait, 300 dpi).
"""
import argparse
import sys

from PIL import Image

PRESETS = {'10x15': (1181, 1772), '13x18': (1535, 2126), '15x20': (1772, 2362)}


def fill(path, w, h, fy):
    im = Image.open(path).convert('RGB')
    iw, ih = im.size
    sc = max(w / iw, h / ih)                      # cover: never leave a gap
    nw, nh = round(iw * sc), round(ih * sc)
    im = im.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2                          # centre horizontally
    top = int(round((nh - h) * fy))               # fy picks the vertical window
    return im.crop((left, top, left + w, top + h))


def probe(path, step=20, thresh=110):
    """Print the dark-pixel fraction every `step` rows: the first jump is the top of the subject."""
    import numpy as np
    g = np.array(Image.open(path).convert('L'))
    dark = (g < thresh).mean(axis=1)
    rows = [i for i, v in enumerate(dark) if v > 0.05]
    print('size', g.shape[1], 'x', g.shape[0])
    print('first row with >5% dark pixels:', rows[0] if rows else None,
          '| last:', rows[-1] if rows else None)
    for i in range(0, g.shape[0], step):
        print(f'{i:5d} {dark[i]:.3f}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='collage.jpg')
    ap.add_argument('--canvas', default='10x15', help='WxH in px, or 10x15 / 13x18 / 15x20')
    ap.add_argument('--margin', type=int, default=26, help='white border, px')
    ap.add_argument('--gutter', type=int, default=22, help='white gap between cells, px')
    ap.add_argument('--top', help='path:height:fy (height and fy optional)')
    ap.add_argument('--bottom', help='path:height:fy')
    ap.add_argument('--probe', help='print the dark-row profile of an image instead of composing')
    a = ap.parse_args()

    if a.probe:
        probe(a.probe)
        return 0
    if not (a.top and a.bottom):
        ap.error('--top and --bottom are required')

    W, H = PRESETS.get(a.canvas, None) or tuple(int(v) for v in a.canvas.lower().split('x'))
    cw = W - 2 * a.margin
    inner = H - 2 * a.margin - a.gutter

    def parts(spec, default_h):
        bits = spec.split(':')
        path = bits[0]
        h = int(bits[1]) if len(bits) > 1 and bits[1] else default_h
        fy = float(bits[2]) if len(bits) > 2 else 0.0
        return path, h, fy

    p1, h1, fy1 = parts(a.top, inner // 2)
    p2, h2, fy2 = parts(a.bottom, inner - h1)
    if h1 + h2 + a.gutter != inner:
        print(f'warning: cells {h1}+{h2} + gutter {a.gutter} != inner {inner}; '
              f'bottom cell set to {inner - h1}', file=sys.stderr)
        h2 = inner - h1

    canvas = Image.new('RGB', (W, H), (255, 255, 255))
    canvas.paste(fill(p1, cw, h1, fy1), (a.margin, a.margin))
    canvas.paste(fill(p2, cw, h2, fy2), (a.margin, a.margin + h1 + a.gutter))
    canvas.save(a.out, quality=95, dpi=(300, 300), subsampling=0)
    print(f'{a.out}: {W}x{H} px = {W/300*2.54:.1f}x{H/300*2.54:.1f} cm @300 dpi, '
          f'cells {cw}x{h1} + {cw}x{h2}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
