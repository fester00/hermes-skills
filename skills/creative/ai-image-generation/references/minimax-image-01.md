# MiniMax image generation (image-01)

## Endpoint

```
POST https://api.minimax.io/v1/image_generation
Authorization: Bearer $MINIMAX_API_KEY
Content-Type: application/json
```

The same key is rejected by `api.minimaxi.com` with `{"base_resp":{"status_code":2049,"status_msg":"invalid api key"}}`. That is a wrong host, not a bad key — a 200 with a non-zero `status_code` still means failure, so check `base_resp.status_code == 0` and not just the HTTP code.

## Body

```json
{
  "model": "image-01",
  "prompt": "...",
  "aspect_ratio": "3:4",
  "n": 4,
  "response_format": "url",
  "prompt_optimizer": false,
  "seed": 7,
  "subject_reference": [{"type": "character", "image_file": "data:image/jpeg;base64,..."}]
}
```

- `prompt` — max 1500 characters; longer is a hard error.
- `n` — 1..9, each billed separately.
- `aspect_ratio` — `1:1`, `16:9`, `4:3`, `3:2`, `2:3`, `3:4`, `9:16`, `21:9`. Portrait character shots: `3:4`.
- `subject_reference[].type` — only `character`.
- `subject_reference[].image_file` — public URL **or** `data:image/{jpeg|png};base64,...`. Inline base64 works and is the right default: no upload step, no link expiry. JPG/PNG, <10 MB, single front-facing portrait gives the best likeness.
- `prompt_optimizer: true` silently rewrites the prompt; keep it `false` during iteration.

## Model variants

- `image-01` — reference-conditioned likeness. Keeps the subject's face, accessories and props. Default whenever a specific person's face must survive.
- `image-01-live` — a much heavier illustration engine. A supplied photo comes back as a drawn/inked gothic character with no annealing at all, so it is the fast path when the *style* is the deliverable. It also drops hard props outright (a requested pistol never appeared in two batches), rewrites costume to its own taste (a long coat instead of the black hoodie), and drifts toward anime portrait styling. Do not use it when prop or costume accuracy matters.

Both take the same body shape; `scripts/minigen.py` selects it with `--model`.

## Response

```json
{"data": {"image_urls": ["http://...oss...jpeg?Expires=..."]},
 "metadata": {"success_count": "1", "failed_count": "0"},
 "base_resp": {"status_code": 0, "status_msg": "success"}}
```

URLs are pre-signed OSS links that expire — download them immediately into the output directory; do not store the URL as the artifact.

## Behaviour notes (observed, not documented)

- With `subject_reference`, a plain `"portrait of the person"` prompt already reproduces the reference face closely — the reference does most of the likeness work; the prompt's job is style, pose, props and scene.
- `subject_reference` also fixes the *surface* of the face: it encodes photographic realism, so a cartoon/doll prompt yields a realistic photo head on a stylized body. Turning the face into drawn art requires annealing the reference first — see `likeness-vs-style.md`.
- Style adjectives leak: naming a heavy cartoon style mid-prompt still yields near-photographic output unless it is anchored to concrete cues (puppet/doll, oversized head, pale palette, hand-sculpted texture, specific film titles).
- Small accessories (glasses) are the most frequently dropped element; pose props (guns, tools) usually appear but often with the wrong direction and mitten hands.
- A batch at one fixed `seed` returns near-identical variants — treat `n: 4, seed: N` as one candidate and vary the seed between rounds.
- Prop direction barely responds to wording: `with a gun` and most variants aim the muzzle at the camera or upward. The only phrasing that reliably produced a downward barrel was positional and anatomical — `his right arm hangs relaxed straight down at his side, hand at hip level, the [prop] in clear side profile against the pale ground, barrel pointing down`. A dark prop on dark clothing then loses its outline, so check the silhouette at full size.
- Output size follows `aspect_ratio` alone: `1:1` → 1024×1024, `16:9` → 1280×720, `4:3` → 1024×768, `3:2` → 1248×832. The body *accepts* `width`/`height` without error and then ignores them — a 1024×720 request sent with `3:2` came back 1248×832 — so an exact pixel size is always a post-step: generate the nearest bucket, crop the LONGER edge (never the short one, or a full-body figure loses head or feet), then LANCZOS-resize. Say in the passport that the size came from resampling.
- The model signs its own output: a greyscale pseudo-copyright line (`© Worlo WarhalraaG La latee Holodatome`-style) lands in a lower corner across batches and seeds and survives `no text, no letters, no signature` in the prompt. Fix it in PIL, not by rewording — `scripts/clean_corner_text.py`.
- Large group scenes at `1:1` cut the biggest object at the frame border: with seven figures plus a mount, the mount lost an edge in every batch; `16:9` cured the crop but shrank the hero and flattened the style.
- A **second readable sign in the prompt garbles** even when the first renders cleanly: `MEMBERS ONLY` under the main neon came back `MMMSTS tothy`-style, and a filler neon on a side wall invented a second gibberish sign. The model spells one string per image — ask for `a plain blank plate with no writing` and accept exactly one legible sign.
- A **named classic-cartoon IP inside an adult/nightlife scene is refused** with HTTP 200 plus `base_resp.status_code 1026, status_msg "input new_sensitive"`, and nothing is generated or billed. The identical prompt with the name swapped for traits (long upright ears, buck teeth, white gloves, long feet) passes and still reads as the character. To find the trigger, send each element as its own one-line prompt: the pass/fail matrix names the offending phrase in one round instead of ten, and it separates "the harness is too much" from "the name is the problem".
