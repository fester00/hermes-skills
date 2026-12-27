---
name: game-meta-research
description: Use when researching current builds/meta for a live game.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [gaming, builds, meta, research, freshness, hotfixes]
    related_skills: [harness-prompt-harvesting]
---

# Live-game build and meta research

The user wants a build, rotation, gear or weapon recommendation for a game whose numbers move under
them — retail, Classic+, or a private server. The deliverable is a build they can load today, plus the
reasoning that survives the next hotfix.

## When to Use

- "make me a dungeon build and a raid build for <class>", "which weapon type is max DPS", "what spec
  is best right now".
- Follow-ups inside the same session: "is this data fresh?", "give me the calculator link", "why did
  we take that talent", "give me the max-DPS variant without X".

## Rules

1. **Pin the game version before reading a single guide.** The same class name means different trees
   across vanilla, Classic+, a WotLK-era private server and retail. Put the expansion, patch and
   client build in the answer's first line. A recommendation set built on the wrong client is
   worthless, and the mistake is silent — the guides read plausibly either way.
2. **Dated data outranks guides.** Prefer, in order: the official hotfix/patch note for the exact
   date, then aggregator sites reading combat logs after the content opened, then guide sites
   (checked for their own date stamp).
3. **An announcement is not a live change.** Guide pages routinely say "announced for Monday" while
   only the official hotfix feed proves it shipped. Check the feed for that date, then say "confirmed
   live" or "still only announced" — never blur the two.
4. **Deliver the calculator link, not prose.** This user reads the allocation off a ready build link.
   Give the link, the allocation written out tree by tree, and the provenance. If you constructed the
   link yourself, say so and show how you validated the format.
5. **Separate "safe for pugs" from "max DPS" and name the axis.** Survivability picks are dead weight
   when the player never takes the hit; explain the trigger mechanic, not a verdict.
6. **Admit the ceiling.** When a tree has no damage talents left, the honest answer is "talents are
   solved, DPS now comes from rotation, weapon speed and consumables". Do not invent a rebuild to look
   responsive.
7. **State the sample.** Week-one logs cover few bosses with few parses per spec: give the counts and
   the read timestamp, and name the next scheduled tuning wave if one exists.
8. **Count the sources the user asked for.** When they name a guide site (often by voice-to-text,
   e.g. "аси вейнс" = Icy Veins) and a number ("five sources, all current"), close with exactly that
   many numbered sources, each with its own date and the one claim it backs — not a pile of links.
9. **Confirm the split against what the top players actually run.** Log aggregators publish the
   most-played talent split of the top-100 parses per spec ("12/8/31 · 93% of players"). When it
   matches the guide build, say so — that turns a pre-raid editorial pick into measured evidence;
   when it disagrees, the log split wins.
10. **Cap the menu at three builds and grade each one.** Raid single-target, group/cleave, and one
    fallback (bosses immune to your damage school, or the weapon type the player already owns). For
    every build name the content it is for and its measured standing — "second of 20 specs at 93% of
    the leader, but zero AoE so B tier in five-mans". Ungraded, the fallback reads as one more top
    pick and the user has to ask what it is actually for.

## Procedure

1. Identify game, patch and client build; pull the tree layout (rows, ranks, prerequisites) from a
   client-derived source rather than from memory.
2. Collect three things in parallel: one or two guide sites for the reasoning, the official hotfix
   feed for what is live, an aggregator for what actually wins.
3. Build two presets — group/cleave content and single-target boss content — and validate the
   allocation programmatically against row gates (each row needs N points spent above it, capstones
   need a deep investment). Summing points to 51 is not validation.
4. Check every link returns 200. Where the calculator encodes the build in the URL, do not eyeball the
   format: fetch the calculator's own talent table and encoder (`scripts/talent_code.py` runs the
   decode/encode/validate loop), decode two or three presets the site publishes and confirm each
   reproduces its published point list, then encode your own allocation and re-decode it.
5. Answer in this order: version → what changed recently and when → build A + link → build B + link →
   weapon/gear verdict per spec → caveats.

## Pitfalls

- **The optimal spec flips the moment the first logs appear.** A build taken from pre-release guides can
  be second-best within days of the content opening; re-read the aggregator before restating last
  session's answer, and re-issue the build if it moved. Correcting yourself in one sentence is worth
  more than defending the old pick.
- **A "DPS talent" is only DPS when you are hit.** Parry/counterattack lines proc on frontal attacks:
  behind the target they contribute nothing. Say where the player stands, not just the numbers.
- **Weapon verdicts follow the ability, not the class.** Abilities that add flat damage per swing want
  a slow, high top-end weapon; abilities that strike with the off-hand want a fast, high-DPS one; a
  builder that requires a weapon type removes the choice entirely.
- **Calculator URLs encode ranks positionally** — one misplaced digit yields a valid but different
  build, so decode your own link back before sending it.
- **Positional order is per-site, so a code is only valid on the calculator it came from.** Decode
  another site's code with your calculator's talent order and it lands on real talents at real ranks —
  a plausible, wrong build. The cheap tell is a rank above a talent's maximum. Never paste a foreign
  site's code into a link you hand over; rebuild the allocation in the calculator you cite.
- **Do not carry a session's point allocation forward as canon.** Hotfixes move values weekly; the
  allocation is a starting point that must be re-checked, and the reference file records mechanics and
  sources, not the current best build.

## Support files

- `references/wow-forever.md` — WoW Forever (Classic+ 1.60.1): system facts, what each source site
  gives and how stale it runs, the talent-calculator URL format with its validation trick, and the
  ability mechanics that outlived several hotfixes.
- `scripts/talent_code.py` — decode / encode / validate a positional talent code against the
  calculator's own talent table (row gates, max ranks, prerequisites, 51-point total).
