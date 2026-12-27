#!/usr/bin/env python3
"""Decode, encode and validate theforeverguides positional talent codes.

A code is ?b=<tree1>-<tree2>-<tree3>: one digit of points per talent, in tree order
(row by row, left to right), trailing zeros trimmed, empty trees dropped.

  python talent_code.py decode   rogue 00530321251551231-321303
  python talent_code.py validate rogue 00530301-320003-005230331321001151
  python talent_code.py encode   rogue 0053 32 005230331321001151

Talent table is fetched from the site and cached under $XDG_CACHE_HOME/talent_codes.
Before sending any link, decode two or three presets the site publishes and confirm the
decoded allocation matches the point list printed next to them.
"""
import json
import os
import sys
import urllib.request

BASE = "https://theforeverguides.com"
CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.expanduser("~/.cache")), "talent_codes")


def load(cls):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{cls}.json")
    if not os.path.exists(path):
        req = urllib.request.Request(
            f"{BASE}/data/talents/{cls}.json", headers={"User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=30) as resp:
            with open(path, "wb") as fh:
                fh.write(resp.read())
    with open(path) as fh:
        data = json.load(fh)
    names = [tr["name"] for tr in data["trees"]]
    trees = [
        [(t["name"], t["max_rank"], t["row"], t.get("prereq")) for t in tr["talents"]]
        for tr in data["trees"]
    ]
    return names, trees, data.get("tier_points", 5), data.get("total_points", 51)


def decode(code, trees):
    segs = (code.split("-") + [""] * len(trees))[: len(trees)]
    alloc = [[0] * len(tree) for tree in trees]
    for ti, seg in enumerate(segs):
        if len(seg) > len(trees[ti]):
            raise SystemExit(f"tree {ti} has {len(trees[ti])} talents, code gives {len(seg)} digits")
        for i, ch in enumerate(seg):
            alloc[ti][i] = int(ch)
    return alloc


def encode(alloc):
    return "-".join("".join(str(v) for v in row).rstrip("0") for row in alloc).rstrip("-")


def validate(alloc, trees, tier, total):
    errs = []
    for ti, tree in enumerate(trees):
        above = 0
        for row in sorted({t[2] for t in tree}):
            idxs = [i for i, t in enumerate(tree) if t[2] == row]
            for i in idxs:
                name, max_rank, r, prereq = tree[i]
                pts = alloc[ti][i]
                if pts > max_rank:
                    errs.append(f"{name}: {pts} > max rank {max_rank} (foreign code order?)")
                if pts and above < (r - 1) * tier:
                    errs.append(f"{name}: row {r} needs {(r - 1) * tier} points above, has {above}")
                if pts and prereq:
                    src = [j for j, t in enumerate(tree) if t[0] == prereq]
                    if not src or not alloc[ti][src[0]]:
                        errs.append(f"{name}: requires {prereq}")
            above += sum(alloc[ti][k] for k in idxs)
    spent = sum(sum(row) for row in alloc)
    if spent != total:
        errs.append(f"{spent} points spent, need {total}")
    return spent, errs


def report(cls, code):
    names, trees, tier, total = load(cls)
    alloc = decode(code, trees)
    spent, errs = validate(alloc, trees, tier, total)
    print("split:", "/".join(str(sum(row)) for row in alloc) or "-", f"total={spent}")
    for ti, tree in enumerate(trees):
        picks = [f"{tree[i][0]} {alloc[ti][i]}/{tree[i][1]}" for i in range(len(tree)) if alloc[ti][i]]
        print(f"  {names[ti]}: " + (", ".join(picks) if picks else "-"))
    print("re-encoded:", encode(alloc), "| roundtrip ok:", encode(alloc) == code.rstrip("-"))
    print("errors:", errs or "none")
    return 1 if errs else 0


def main(argv):
    if len(argv) < 4:
        print(__doc__)
        return 2
    cmd, cls = argv[1], argv[2]
    if cmd in ("decode", "validate"):
        return report(cls, argv[3])
    if cmd == "encode":
        names, trees, tier, total = load(cls)
        segs = list(argv[3:]) + [""] * len(trees)
        alloc = []
        for ti, tree in enumerate(trees):
            digits = [int(c) for c in segs[ti]] + [0] * len(tree)
            alloc.append(digits[: len(tree)])
        code = encode(alloc)
        rc = report(cls, code)
        print("link:", f"{BASE}/tools/talents/{cls}/?b={code}")
        return rc
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
