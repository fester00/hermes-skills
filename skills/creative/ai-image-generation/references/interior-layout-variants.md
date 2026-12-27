# Interior / floor-plan prompt set

For "design the same room N ways" briefs: one room, fixed shell, N furniture arrangements. The shell is a contract; only the layout axis moves between variants. Built for `image-01` and true for any model that answers a spatial prompt.

## Three blocks, always in this order

1. **CAMERA + SHELL** — byte-identical in every variant of the set.
2. **LAYOUT** — the only block that changes per variant.
3. **STYLE** — byte-identical in every variant when layouts are being compared; swap it only when the *finish* is the axis under test.

Keeping 1 and 3 frozen is what makes seven images readable as seven answers to one question, and it lets a single failing variant be regenerated with a new seed without re-deciding the rest.

## CAMERA + SHELL block

```
Photorealistic interior photo, wide-angle 24 mm, camera at 1.5 m eye height standing in the open
ENTRY POINT of a narrow <room type>, looking straight down the room toward the window.
TRUE-TO-SCALE GEOMETRY: the room is 2.8 m wide and 4.0 m long, ceiling 2.6 m, clearly longer
than wide. The entrance is in the NEAR wall (the 2.8 m wall), its frame and open leaf at the edges
of the frame. The single large window is centred in the OPPOSITE FAR 2.8 m wall, four metres away,
the only daylight. Real metric sizes: <each item with its cm>. Correct perspective, straight
verticals, ceiling visible, no fisheye, nothing oversized or floating.
```

Notes that earned their place:

- **Camera position first, in the first clause.** It fixes the whole coordinate system of the image; a vantage point stated mid-prompt is decorative.
- **A raised camera is only approximate.** `camera at 2.3 m, close to the ceiling, tilted 25 degrees down, so the whole floor layout is visible` reliably buys *more floor and a downward tilt*, not a literal 2.3 m — some frames come back near standing height. Say so instead of spending rounds on it.
- **Name both reference walls by which end of which dimension they sit on**: `entrance in the NEAR 2.8 m wall`, `window centred in the OPPOSITE FAR 2.8 m wall`. "The left wall" alone is meaningless — the model has no orientation until the camera is fixed.
- **Every furniture item carries centimetres.** Beds `90 by 200 cm`, desks `120 by 60 cm`, wardrobe `60 cm deep and 200 cm tall`, rug `120 by 180 cm`. Sizes are the only thing that keeps the furniture in scale with the room.
- **Close with the perspective envelope**: `correct perspective, straight verticals, ceiling visible, no fisheye, nothing oversized or floating`.
- **Forbid invented openings**: `the two long walls are SOLID, no window on them, the only window is at the far end`. Without it the model cuts an extra window into a long wall in roughly one batch out of two, and the picture looks perfectly plausible while the plan is wrong.

## LAYOUT block — frame-relative beats wall-relative

Name positions by what the camera sees, then attach the wall as a secondary cue:

| Unreliable | Renders |
|---|---|
| `a bed placed sideways across the far end` | a second bed along a wall, or no second bed at all |
| `IN THE FOREGROUND, the first bed runs along the left wall away from the camera. AT THE FAR END the second bed lies ACROSS the room, its long side parallel to the window wall, its head against the right wall, its foot pointing left, covering the lower third of the window` | the sideways bed, first try |
| `a divider between the two beds` | a shelf somewhere unrelated |
| `in the MIDDLE OF THE ROOM, halfway between the door and the window, stands a narrow open shelving unit 30 cm deep and 150 cm tall, standing across the floor, splitting the space into a near half and a far half` | a divider where the sentence says |
| `two beds and a wardrobe` | one bed; the wardrobe takes the other |
| `TWO single beds, one on the left and one on the right, both fully visible in the frame` + `the wardrobe stands against the long wall behind the right bed, never in place of a bed` | both beds, wardrobe behind one |
| `two desks under the window` | one small table with one chair |
| `two desks 120 by 60 cm pushed together into ONE long 240 cm table that nearly fills the 2.8 m window wall, with two chairs in front of them, their backs to the camera` | the long double workstation |

Rules distilled:

- Count-sensitive items get a **number in caps + a per-side assignment + a ban on substitution** (`never in place of a bed`).
- Multi-item surfaces need to be described as **one object with a total width**, not as N objects placed near each other.
- Positions are given relative to **camera / door / window / floor halves**, never only to walls.
- **One concept per variant.** A layout that stacks three spatial novelties renders none of them; the variants that came back exactly as briefed were the simple ones (beds head-to-head at the far end, desks flanking the door, a divider across the middle).

## Layout axes worth a set

Pick seven that differ structurally, not cosmetically: mirror pair · sleeping half vs work half · bunk / loft beds · floor-to-ceiling divider · built-in window workstations · corner (L-shaped) desk · wall-lined row of beds with open floor. Vary the style in a *separate* pass, not inside the layout pass.

## Compliance checklist, run per shot at full size

1. Entry visible at the frame edges; window on the opposite wall; **no extra openings** on the long walls.
2. Room reads longer than wide, ceiling visible.
3. Every required item present, in the count briefed (count beds, count desks, count chairs).
4. Furniture plausibly sized against the room and against each other.
5. The layout's defining move is actually there — the thing that makes this variant different from the other six.
6. Artifacts: merged legs, floating objects, warped perspective, invented corner text.

Items the model will still get wrong at acceptable-looking quality: exact camera height, one of two similar items (a second desk becoming a side table), and the precise wall a wardrobe sits on. Report those as deviations rather than spending batches — a generative frame is a concept, not a measured drawing. When the user needs real dimensions, build the plan as SVG or Three.js from the numbers instead of prompting for it.
