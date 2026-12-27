# Blocky characters and procedural textures

## Proportions (1 unit = 1 m)

Legs 0.72 tall (0.19 wide), torso 0.52 × 0.66 × 0.28, head 0.46 cube, arms upper 0.36 + forearm 0.32 (0.15 thick). Shoulder pivot at y 1.36; elbow group at −0.36 inside the shoulder so the forearm bends.

## Per-face materials

`BoxGeometry` group order is **+x, −x, +y, −y, +z, −z**.

- Head: `[skin, skin, hair, skin, faceTexture, hair]` — the face belongs on `+z`, so the character faces `+z`. Orient room groups to match.
- Torso: `[shirt, shirt, shirt, shirt, nameTexture, shirt]`.

## Pixel-art canvas textures

16×16 head drawn in 2-pixel blocks with `imageSmoothingEnabled = false`; `CanvasTexture` with `magFilter = minFilter = NearestFilter`, `generateMipmaps = false`, `colorSpace = SRGBColorSpace`. Same treatment for the 64×96 jersey and 16×48 limbs.

## Name on the jersey

Draw a 5×7 glyph font at integer coordinates with `fillRect`. In a 64 px-wide texture with 6 px padding only **4 characters** fit at scale 2, while scale 1 (7 px glyphs) is unreadable at room distance. For 5–10 characters, generate candidates — single line, splits at `-`/`_`, balanced two-line split — and keep the largest scale, preferring fewer lines on ties.

## Standing at a desk

`shoulder.rotation.x ≈ -0.34`, `elbow.rotation.x ≈ -0.84`, `elbow.rotation.z = -side * 0.22` brings both hands down onto the keyboard. Typing = ±0.05 on the shoulder and ±0.12 on the elbow at 5–6 rad/s with a per-agent phase offset; idle head yaw `sin(t*0.7)*0.28`. Character stands behind the desk (`z ≈ -0.26`), desk top at y 0.75, keyboard at z 0.5 — chest and name clear the desk edge.

## Metal name plate

Canvas 1024×384: rounded base, metal gradient, inner shadow, frame, two screws, autofit title down to 40 px, subtitle at 0.7 alpha. Corners are transparent, so the material needs `transparent: true` (or `alphaTest`) — an opaque `MeshStandardMaterial` paints black corners onto a light wall.
