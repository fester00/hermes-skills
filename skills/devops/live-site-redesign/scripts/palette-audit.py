#!/usr/bin/env python3
"""Audit a stylesheet palette and check contrast.

Usage:
    python3 palette-audit.py <css-dir-or-file> [more...]
    python3 palette-audit.py src/app            # hue clusters + greens
    python3 palette-audit.py --pairs '#1b1b18:#ffffff,#55663f:#ffffff' src/app

Why: colour complaints ("too many shades of green") are measurable. Cluster
every hex literal by hue and saturation and the drift shows up as two families
with different hues — one olive around 80-90 deg plus a mint/emerald around
130-155 deg. The same numbers become the "before/after" figures in the report.

Contrast block: pass pairs as fg:bg hex values to get WCAG ratios, so the
palette is proved numerically instead of described as "muted" or "pretty".
"""
import colorsys
import glob
import re
import sys
from collections import Counter

GREEN_RANGE = (45, 170)  # hue degrees counted as "green family"
SAT_FLOOR = 12           # percent; below this the value is read as neutral


def hexes_in(paths):
    files = []
    for p in paths:
        if p.endswith('--pairs') or p.startswith('#'):
            continue
        files.extend(glob.glob(f'{p}/*.css') if not p.endswith('.css') else [p])
    counter = Counter()
    for f in sorted(files):
        text = open(f, encoding='utf-8').read()
        # strip comments: a documented old value is not a live colour
        text = re.sub(r'/\*.*?\*/', '', text, flags=re.S)
        for m in re.finditer(r'#([0-9a-fA-F]{6})\b', text):
            counter['#' + m.group(1).lower()] += 1
    return files, counter


def hsv(h):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hh, s, v = colorsys.rgb_to_hsv(r, g, b)
    return hh * 360, s * 100, v * 100


def srgb(c):
    c /= 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def lum(h):
    h = h.lstrip('#')
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * srgb(r) + 0.7152 * srgb(g) + 0.0722 * srgb(b)


def ratio(a, b):
    la, lb = lum(a), lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def report(paths, pairs):
    files, counter = hexes_in(paths)
    families = Counter()
    greens = []
    for h, n in counter.items():
        deg, s, v = hsv(h)
        if s < 8:
            label = 'neutral'
        elif GREEN_RANGE[0] <= deg < GREEN_RANGE[1]:
            label = 'green/olive'
        elif 30 <= deg < GREEN_RANGE[0]:
            label = 'yellow-olive'
        elif deg >= 330 or deg < 30:
            label = 'warm red'
        elif 170 <= deg < 260:
            label = 'blue'
        else:
            label = 'other'
        families[label] += 1
        if GREEN_RANGE[0] <= deg < GREEN_RANGE[1] and s > SAT_FLOOR:
            greens.append((h, n, deg, s, v))

    print(f'files: {len(files)}  unique colours: {len(counter)}')
    print('per family (unique values):')
    for k, v in families.most_common():
        print(f'  {k:14} {v}')

    print(f'\ngreen/olive values: {len(greens)}')
    for h, n, deg, s, v in sorted(greens, key=lambda x: -x[1]):
        print(f'  {h}  x{n:3}  hue={deg:5.1f}  S={s:4.1f}%  V={v:4.1f}%')
    if greens:
        hues = [g[2] for g in greens]
        spread = max(hues) - min(hues)
        print(f'  hue spread: {spread:.0f} deg '
              f'({"one family" if spread <= 25 else "MORE THAN ONE FAMILY — collapse it"})')

    if pairs:
        print('\ncontrast (WCAG):')
        for pair in pairs.split(','):
            fg, _, bg = pair.partition(':')
            r = ratio(fg.strip(), bg.strip())
            mark = 'AA' if r >= 4.5 else ('AA-large only' if r >= 3 else 'FAIL')
            print(f'  {fg.strip()} on {bg.strip()} = {r:5.2f}:1  {mark}')


def main(argv):
    pairs = ''
    paths = []
    for i, a in enumerate(argv):
        if a == '--pairs':
            pairs = argv[i + 1] if i + 1 < len(argv) else ''
        elif i and argv[i - 1] == '--pairs':
            continue
        else:
            paths.append(a)
    if not paths:
        paths = ['src/app']
    report(paths, pairs)


if __name__ == '__main__':
    main(sys.argv[1:])
