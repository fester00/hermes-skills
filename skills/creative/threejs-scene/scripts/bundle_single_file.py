#!/usr/bin/env python3
"""Bundle a Three.js page into ONE self-contained HTML file.

Usage:
    python3 bundle_single_file.py \
        --html index.html \
        --three js/vendor/three.module.js \
        --orbit js/vendor/OrbitControls.js \
        --module SKINS=js/skins.js --module PLATES=js/plates.js \
        --app js/app.js \
        --out ../office.html

What it does: strips ES `import`/`export` from every module, wraps each one in its
own IIFE (three.js and OrbitControls both declare top-level `const _ray`, so a flat
concatenation fails with "Identifier '_ray' has already been declared"), and inlines
the lot into a single `<script type="module">`, which runs from file:// with no server.

App-side edits (hardcoded data array, removed fetch) are NOT done here — keep them in
the app source or add a targeted replace in the caller.
"""
import argparse
import re
import subprocess
import sys
import tempfile


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def wrap_three(src):
    cut = src.rindex("export {")
    body = src[:cut] + src[cut:].replace("export {", "return {", 1)
    return "const THREE = (function () {\n'use strict';\n" + body + "\n})();"


def wrap_orbit(src, symbols):
    src = re.sub(r"^import \{[^}]*\} from 'three';\n", "", src, count=1, flags=re.S)
    src = src.replace("export { OrbitControls };", "")
    return (
        "const OrbitControls = (function () {\n'use strict';\n"
        "const { " + ", ".join(symbols) + " } = THREE;\n" + src
        + "\nreturn OrbitControls;\n})();"
    )


def export_names(src):
    return re.findall(r"^export function (\w+)", src, re.M)


def wrap_module(name, src):
    names = export_names(src)
    body = src.replace("export function", "function")
    return (
        "const " + name + " = (function () {\n'use strict';\n" + body
        + "\nreturn { " + ", ".join(names) + " };\n})();"
    )


def strip_imports(src):
    lines = src.splitlines(True)
    i = 0
    while i < len(lines) and (lines[i].startswith("import ") or not lines[i].strip()):
        i += 1
    return "".join(lines[i:])


def wrap_app(src, modules):
    deps = "".join(
        "const { " + ", ".join(names) + " } = " + name + ";\n"
        for name, names, _ in modules
    )
    return "(function () {\n'use strict';\n" + deps + strip_imports(src) + "\n})();"


def main():
    ap = argparse.ArgumentParser(description="Bundle a Three.js page into one HTML file")
    ap.add_argument("--html", required=True, help="page with markup and CSS (head is reused)")
    ap.add_argument("--three", required=True, help="build/three.module.js")
    ap.add_argument("--orbit", required=True, help="examples/jsm/controls/OrbitControls.js")
    ap.add_argument("--app", required=True, help="scene script")
    ap.add_argument("--module", action="append", default=[], metavar="NAME=PATH",
                    help="extra ES module of painters, repeatable")
    ap.add_argument("--out", required=True)
    ap.add_argument(
        "--orbit-symbols",
        default="EventDispatcher,MOUSE,Quaternion,Spherical,TOUCH,Vector2,Vector3,Plane,Ray,MathUtils",
        help="names OrbitControls imports from 'three'",
    )
    args = ap.parse_args()

    modules = []
    for spec in args.module:
        name, path = spec.split("=", 1)
        src = read(path)
        modules.append((name, export_names(src), path))

    parts = [
        wrap_three(read(args.three)),
        wrap_orbit(read(args.orbit), [s for s in args.orbit_symbols.split(",") if s]),
    ]
    for name, _, path in modules:
        parts.append(wrap_module(name, read(path)))
    parts.append(wrap_app(read(args.app), modules))

    page = read(args.html)
    marker = '<script type="importmap">'
    head = page.split(marker)[0] if marker in page else page.split("</body>")[0]
    bundle = "\n\n".join(parts)
    doc = head + '<script type="module">\n' + bundle + "\n</script>\n</body>\n</html>\n"
    with open(args.out, "w", encoding="utf-8") as fh:
        fh.write(doc)

    with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False, encoding="utf-8") as fh:
        fh.write(bundle)
        tmp = fh.name
    try:
        res = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        print("node --check:", "OK" if res.returncode == 0 else res.stderr.strip()[:400])
    except FileNotFoundError:
        print("node не найден — синтаксис не проверен", file=sys.stderr)

    print(f"{args.out}: {len(doc) / 1024:.0f} КБ, модулей {len(modules) + 2}")


if __name__ == "__main__":
    main()
