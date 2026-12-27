#!/usr/bin/env python3
"""Generate images through MiniMax image-01 (text-to-image or subject reference).

Usage:
  minigen.py --prompt-file p.txt --out out/run1 [--ref portrait.jpg]
             [--aspect 3:4] [--n 4] [--seed 7] [--model image-01|image-01-live]

API key: $MINIMAX_API_KEY, else ~/.minimax_api_key.
Prints JSON {"saved": [...], "failed": [...]} or {"error": ...} with the raw API body.
Stdlib only.
"""
import argparse, base64, json, os, sys, urllib.error, urllib.request

ENDPOINT = os.environ.get("MINIMAX_IMAGE_ENDPOINT", "https://api.minimax.io/v1/image_generation")
KEY_CANDIDATES = ["~/.minimax_api_key", "~/.hermes/.minimax_api_key"]


def api_key():
    k = os.environ.get("MINIMAX_API_KEY")
    if k:
        return k.strip()
    for p in KEY_CANDIDATES:
        p = os.path.expanduser(p)
        if os.path.isfile(p):
            return open(p).read().strip()
    sys.exit(json.dumps({"error": "no api key: set MINIMAX_API_KEY or ~/.minimax_api_key"}))


def b64_data_url(path):
    mime = "image/png" if path.lower().endswith(".png") else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True, help="output prefix, e.g. out/run1")
    ap.add_argument("--ref", default=None, help="reference portrait for likeness")
    ap.add_argument("--aspect", default="3:4")
    ap.add_argument("--n", type=int, default=4)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--model", default="image-01", choices=["image-01", "image-01-live"],
                    help="image-01-live stylizes far harder but drops props and rewrites costume")
    ap.add_argument("--optimize-prompt", action="store_true")
    a = ap.parse_args()

    prompt = open(a.prompt_file, encoding="utf-8").read().strip()
    if not 0 < len(prompt) <= 1500:
        sys.exit(json.dumps({"error": f"prompt length {len(prompt)} not in 1..1500"}))

    body = {"model": a.model, "prompt": prompt, "aspect_ratio": a.aspect,
            "n": a.n, "response_format": "url",
            "prompt_optimizer": bool(a.optimize_prompt)}
    if a.seed is not None:
        body["seed"] = a.seed
    if a.ref:
        body["subject_reference"] = [{"type": "character", "image_file": b64_data_url(a.ref)}]

    req = urllib.request.Request(
        ENDPOINT, data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": f"Bearer {api_key()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            resp = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(json.dumps({"error": f"HTTP {e.code}", "body": e.read().decode()[:2000]}))

    if resp.get("base_resp", {}).get("status_code") not in (0, None):
        sys.exit(json.dumps({"error": "api", "response": resp})[:3000])

    urls = (resp.get("data") or {}).get("image_urls") or []
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    saved, failed = [], []
    for i, u in enumerate(urls, 1):
        p = f"{a.out}_{i}.jpeg"
        try:
            urllib.request.urlretrieve(u, p)
            (saved if os.path.getsize(p) > 10000 else failed).append(p)
        except Exception as e:  # report, do not abort the batch
            failed.append({"i": i, "reason": repr(e)})
    print(json.dumps({"saved": saved, "failed": failed, "meta": resp.get("metadata")},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
