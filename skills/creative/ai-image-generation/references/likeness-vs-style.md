# Keeping a real person recognizable inside a heavy art style

Use when the brief pairs a supplied photo with a strongly stylized look — cartoon, stop-motion puppet, caricature, anime, comic ink. The goal is a drawn character that still reads as that specific person, not a portrait with a filter.

## Why prompt-only fails

`subject_reference` encodes the *photograph*. Style adjectives change rendering, not identity, so a heavy-style prompt produces a realistic photo head on a stylized body — the "big-head meme" failure: correct genre, wrong surface. No amount of `flat cel shading, hand-painted, not a photograph, no skin pores` fixes it in a single pass, because the reference keeps pulling every pixel back toward photography.

## Reference annealing

Two short rounds, portrait-only, before any scene is generated.

1. **Round 1 — stylize the face alone.** Input: the cropped head-and-shoulders photo. `aspect_ratio: 1:1`, batch of 4, prompt is *only* style + face (no scene, no props, no pose). Pick the most stylized image that is still clearly the same person; keep it as `ref/ref_cartoon_1.jpg`.
2. **Round 2 — stylize again.** Same prompt, `subject_reference = ref_cartoon_1.jpg`. The model now has a drawn face as its identity anchor and simplifies further. Save the best as `ref/ref_cartoon_2.jpg`.
3. **Scene.** Build the full picture with `subject_reference = ref_cartoon_2.jpg`. The scene prompt's style block then only has to *preserve* stylization — one line at the top is enough.

Keep every intermediate. If a later round loses likeliness, re-anneal from `ref_cartoon_1.jpg` rather than starting from the photo again.

**Anneal quality propagates, including its defects.** Whatever the chosen intermediate looks like becomes the scene's ground truth: a mustache invented during the anneal comes back in every scene round no matter how many `no moustache, clean-shaven` clauses you add, and a slicked-back hairline in the ref locks in a slicked-back hairline on the figure. Screen the anneal output on the same trait list you will judge the scene by (facial hair, hairline, skin surface) before spending scene batches on it. To repair one, run a fresh single-purpose pass from the raw photo that states only the missing correction plus the medium, and rebuild the scene from that file — the repair pass usually comes back less stylized, so compare the two chains rather than assuming the newer one is better.

## Re-targeting to a different style canon

When the brief moves from one film/artist canon to another (say from a general gothic cartoon to one specific stop-motion feature), edit the style block; do not rewrite it. Keep the clauses that already flipped the renderer — `stop-motion puppet aesthetic`, `surface slightly rough and hand-made`, `NOT photorealistic and NOT glossy 3D`, the named comparison films — and replace only the canon-specific layer: palette, proportion story, era and costume silhouette. A wholesale replacement that drops the medium and texture cues reads as a neutral style request and the model slides back to photographic or glossy-Pixar within one round, on the very same annealed reference that had been working.

## Round-1/2 prompt skeleton (portrait anneal)

```
Flat 2D cartoon illustration, painted stop-motion puppet, [genre] style: bold ink
outlines, flat cel shading, painted matte surfaces, big expressive eyes. Drawn art,
not a photograph, no skin pores.

Cartoon portrait of this man, head and shoulders, facing the viewer.

FACE: recognizable as the reference character, <skin palette>, <actual face shape>,
<facial hair exactly as it is, or: clean-shaven, no mustache, no beard, no stubble>,
<hairline and forehead>, <eyebrows>, large eyes with calm eyelids.
Round thin wire-rimmed glasses worn normally on his nose, both lenses over his eyes.
HAIR: <length and texture as it really is>, <gathered into a ponytail / loose>.
```

Swap the style clause and the palette/physique lines per brief; leave the structure. Every `<...>` value is transcribed from a `vision_analyze` read of the crop — they are placeholders, never defaults. Copying a plausible-looking face description out of this skeleton is how the caricature ends up as a thin mustachioed stranger instead of the subject.

## Recognition anchors vs. killers

Write the face down from the reference instead of assuming it. Descriptors are executed asymmetrically: naming a feature the subject does not have creates it (a stray `light stubble` becomes a full goatee; `wide jaw` alone becomes hollow cheeks), while omitting a feature the subject does have silently drops it. Transcribe first, then negate what the model adds on its own — `clean-shaven, no mustache, no beard, no stubble, round full face`.

Anchors to state explicitly (they carry identity once realism is gone): hair volume and length, hairstyle (gathered, loose, ponytail), facial hair, glasses shape, jaw/chin shape, the smile with teeth.

Exaggerations to forbid by name, because the style pushes them automatically: high forehead / receding hairline / visible scalp / slicked-back top, stretched neck, enormous ears, bulging eyes. Name the negation (`never a high forehead, never visible scalp`) — a positive instruction alone is not enough.

## Stop-motion block that actually lands

For a puppet/carved-doll look, naming the medium, the surface and the two neighbouring mediums to avoid is what flips the renderer — `cartoon` or `gothic illustration` on their own stay photographic:

```
Gothic [director] cartoon, stop-motion puppet aesthetic ([film], [film]): exaggerated
proportions — elongated face, large eyes set in dark hollows, thin limbs, sharp angles;
strong silhouette, graphic shapes, bleak palette of black, grey and pale tones with rare
accents; surface slightly rough and hand-made, NOT photorealistic and NOT glossy 3D.
Expressive, slightly unnatural pose, gothic drama.
```

Naming both negatives matters: `not photorealistic` alone still lets the model return a glossy Pixar-style 3D render, which reads as neither photograph nor puppet. As always this block only *preserves* the medium — it has to ride on the annealed reference, since the same text over the raw photo comes back photographic.

## Known limits (report these, don't hide them)

- A palette carried by the reference cannot be prompted away. Asking for a cold corpse-blue complexion over a warm-toned photo reference returns the photo's own skin tone every time. Grade the accepted frame in PIL instead (`scripts/color_grade.py`): a mild channel shift toward blue, saturation ~0.8, a tint blend, vignette and light grain gets the canon look without touching the drawing — then look at the graded file, since a heavy cast reads as dirty rather than gothic.
- A specific *expression* is the hardest thing to carry: a warm natural smile tends to become a wide toothy grin, and forcing the mouth closed (smirk) changes the perceived person — the open smile is an anchor, keep it and constrain `mouth narrower than his face, no lipstick, no gum showing`.
- Small stray marks can appear on teeth and lens frames at close crop; check the full-size final, not the contact sheet.
- Likeness itself cannot be judged on a contact sheet: at grid scale a gaunt mustachioed caricature passes as "recognizable". Open the chosen file at full size next to the reference crop and compare trait by trait before calling it done.
- Hand-held props at close range often grow an extra finger or lose their silhouette against dark clothing — place the prop against a pale background or accept the compromise and say so.

## Budget

2 anneal rounds (2 x 4 images) + at most 3 scene batches. If the surface is still photographic after annealing plus two scene rounds, the style is beyond this model's reference conditioning — deliver the strongest stylized option and state the gap instead of spending another ten batches on wording.
