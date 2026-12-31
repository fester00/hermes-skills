#!/usr/bin/env python3
"""Extract text from a legacy Word 97-2003 .doc (OLE2) without LibreOffice.

Usage:
    python extract_doc.py file.doc            # print to stdout
    python extract_doc.py file.doc -o out.txt

How it works: opens the WordDocument stream, picks the table stream named by the FIB flag at
0x000A (1Table/0Table), reads the piece table (Clx -> Pcdt) and decodes every piece — cp1251
when the compressed bit (0x40000000) is set on the piece's fc field, UTF-16LE otherwise.
Needs only `olefile` (`"$HERMES_HOME/hermes-agent/venv/bin/pip" install --quiet olefile`).

Limits: formatting, tables and headers are flattened into text runs; \x07 (cell/row boundary)
becomes a tab and \x0c (page break) a newline.
"""

from __future__ import annotations

import argparse
import struct
import sys


def extract(path: str) -> str:
    import olefile  # imported here so --help works without the package

    ole = olefile.OleFileIO(path)
    wd = ole.openstream("WordDocument").read()
    flags = struct.unpack_from("<H", wd, 0x000A)[0]
    table_name = "1Table" if (flags & 0x0200) else "0Table"
    tbl = ole.openstream(table_name).read()

    fc_clx, lcb_clx = struct.unpack_from("<II", wd, 0x01A2)
    clx = tbl[fc_clx: fc_clx + lcb_clx]

    i = 0
    while i < len(clx) and clx[i] == 0x01:  # skip Prc entries
        cb = struct.unpack_from("<H", clx, i + 1)[0]
        i += 3 + cb
    if i >= len(clx) or clx[i] != 0x02:
        raise ValueError("no piece table (Pcdt) in Clx")
    lcb = struct.unpack_from("<I", clx, i + 1)[0]
    pcdt = clx[i + 5: i + 5 + lcb]

    n = (len(pcdt) - 4) // 12
    cps = [struct.unpack_from("<I", pcdt, 4 * k)[0] for k in range(n + 1)]
    base = 4 * (n + 1)

    parts = []
    for k in range(n):
        pcd = pcdt[base + 8 * k: base + 8 * k + 8]
        fc_field = struct.unpack_from("<I", pcd, 2)[0]
        count = cps[k + 1] - cps[k]
        if fc_field & 0x40000000:  # compressed: cp1251, byte offsets are fc/2
            fc = (fc_field & 0x3FFFFFFF) // 2
            parts.append(wd[fc: fc + count].decode("cp1251", errors="replace"))
        else:
            fc = fc_field & 0x3FFFFFFF
            parts.append(wd[fc: fc + count * 2].decode("utf-16-le", errors="replace"))
    return "".join(parts).replace("\r", "\n").replace("\x07", "\t").replace("\x0c", "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("path")
    ap.add_argument("-o", "--output")
    args = ap.parse_args()

    text = extract(args.path)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(text)
        print(f"{len(text)} chars -> {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
