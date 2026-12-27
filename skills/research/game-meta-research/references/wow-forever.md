# WoW Forever — research notes

Classic+ (Blizzard), **patch 1.60.1**, live since 4 Nov 2026. Client builds move weekly
(70790 at launch, 1.60.1.71xxx by December); private-server cores accept only specific builds, so
patch matters twice over.

## System facts that held across hotfixes

- **51 talent points**, one per level from 10 to 60. A tree row unlocks at 5 points per tier: row r
  needs (r-1)*5 points already spent in that tree (row 2 at 5, row 5 at 20, the capstone row 7 at
  30). Dual Specialization unlocks at 40.
- Talents are a **rewrite, not Classic's trees**: renames (Improved Eviscerate → Coup de Grace,
  Improved Sinister Strike → Efficient Strikes), one talent replacing every weapon specialization
  (Hack and Slash: swords/axes → extra attack, daggers/fists → crit, maces → armour ignore, per rank),
  and new actives.
- **Shank** (baseline, level 24) is the class-wide engine: off-hand strike, 5 energy, cannot miss,
  returns 15 energy (25 at rank 2, level 44). **Poised** (18) makes the next ability cheaper when out
  of combat at full energy. Poisons scale with attack power (doubled in the November rework), which is
  why poison talents are worth points in every spec.
- Capstones: Assassination → Mutilate (daggers only), Combat → Adrenaline Rush, Subtlety → Death Mark.

## Source map — and how stale each one runs

| Source | Gives | Freshness |
|---|---|---|
| `news.blizzard.com` hotfix article (per-date pages) | The **only** proof a change is live: exact values, dated | Authoritative, lags nothing |
| `foreverguide.net/patch-notes` | Dated hotfix digest with developer notes | Its list can stop weeks behind; use for history, never for "latest" |
| `theforeverguides.com` | Trees with rows/ranks, editorial presets, pre-raid BiS, shareable calculator links, and a machine-readable talent table (`/data/talents/<class>.json`) | Checked-date on the page; presets are pre-log guesses |
| `kami-labs.fr` (`/en/tier-list-wow-forever`, `/en/wow-forever/build-<spec>-wow-forever/`) | Log-derived tier list with its collection date, per-spec ≈DPS, and the **most-played talent split of the Warcraft Logs top-100** with % of players — the single best page for "what do the best actually run" | Re-collects daily-ish; read its "last updated" line |
| `elitistgaming.com/guides/wow-forever-talents/<class>/<spec>` | Point-by-point published builds (often restating Icy Veins' list), stamped with the live client build; its own calculator uses a **different** positional order | Undated; good for point lists, never for codes |
| `icy-veins.com/wow-forever/<spec>-<class>-<role>-pve-spec-builds-talents` | The guide's spec/build page: split, reasoning, hotfix commentary, changelog at the bottom (the short `/…-pve-guide` slug returns 403 to extraction; the `-pve-spec-builds-talents` slug loads) | Updated per tuning wave |
| `forevermeta.gg`, `wowforeverraid.com`, `hypewire.fyi` | Log-derived DPS tables (median of top-50 parses per boss) with read timestamps | Re-read every few hours once raids open |
| `timesaver.gg`, `conquestcapped.com`, `guildorder`, `warcraftmaps`, `mythicsim` | Point-by-point builds, BiS lists with weapon DPS/speed, stat caps; conquestcapped's tier list keeps separate raid and 5-man columns | Mixed; conquestcapped and warcraftmaps carry update dates |

Blizzard's own forums carry a weekly "all 20 DPS specs ranked by N raid parses" thread updated with each
new pull (parse count, per-spec medians, top-100 spot distribution). Quote it as the sample size
behind whichever aggregator supplied the tier order.

Typical week-one numbers to quote alongside a recommendation: ~20k parses over ~15 bosses across the
three launch raids, 10–14 bosses logged per spec, so thin samples decide the tier order.

## Talent-calculator URL format (theforeverguides)

```
https://theforeverguides.com/tools/talents/rogue/?b=<assassination>-<combat>[-<subtlety>]
```

Each segment is **one digit of points per talent, in tree order** (row by row, left to right), with
trailing zeros trimmed. A missing segment means zero points in that tree. Rogue has 17 Assassination
talents, 19 Combat, 18 Subtlety.

Machine-readable validation — use the site's own table and encoder instead of reverse-engineering:

- `https://theforeverguides.com/data/talents/<class>.json` — `trees[].talents[]` with `name`,
  `max_rank`, `row`, `col`, `prereq`, plus `tier_points: 5`, `total_points` and `hotfixes_through`.
- `https://theforeverguides.com/tools/talents/talents.js` — `enc()` is exactly "join each tree's digits,
  strip trailing zeros per tree, join with `-`, strip trailing `-`".
- `scripts/talent_code.py` wraps both: `decode` / `validate` / `encode` (prints the ready link).

Validation trick that makes the format trustworthy:

1. Take two or three presets the site publishes **with their point list written out**.
2. Decode the `?b=` string positionally and check the decoded allocation equals the published one and
   sums to 51. Two matches in a row means the digit order is right.
3. Only then encode your own allocation, re-decode your own string, and check every row gate before
   sending the link.

Codes are **site-specific**. elitistgaming prints codes for the same 51-point builds in a different
positional order: decoding its Subtlety code with theforeverguides' order put 3 points into a 2-rank
talent, which is the tell. Decode a foreign code only with that site's own order, and never quote a
foreign code in a link for another calculator.

A constructed link looks identical to an official one, so say in the answer which links came from the
site and which you built.

## Weapon mechanics worth remembering

- Abilities that add flat damage on top of weapon damage (Sinister Strike) want a **slow main hand with
  high top-end**; a sword or axe lands noticeably harder than a similar-DPS dagger.
- Off-hand mattering means **fast, high-DPS off-hand**: it drives Shank and poison application.
- Builders that require a weapon type (Mutilate, Backstab) remove the choice: daggers in that hand or no
  ability.
- **A weapon-type talent grants ONE bonus, not one per weapon.** Hack and Slash 5/5 reads per type —
  sword/axe 5% extra attack, dagger/fist +5% crit, mace 15% armour ignore — but sword + axe does not
  add up to 10%: the extra attack rolls off main-hand swings only, so a sword/axe in the off-hand
  contributes nothing; dagger/fist crit applies only to the hand holding it; a mace's armour ignore
  applies to both hands from a single mace. This is a recurring question ("меч и топор — по 5% каждый?") and the answer is no: take the best off-hand by stats and DPS, type is a bonus on top.
- **Weapon-type talent bonuses are per rank**, so a 2/5 investment does not justify rerouting the
  whole gear plan.
- **Shank is an off-hand strike** (50% weapon damage, 5 energy, 10 sec cooldown, cannot miss,
  returns 15 energy, 25 at rank 2); Flash of Steel 5/5 adds +15 energy and −2.0 sec cooldown, i.e.
  ~8 sec cooldown and 40 energy back. Poison procs per hit, so a fast off-hand outearns its top-end.
- **Haste does not change the main-hand choice**: Slice and Dice and Blade Flurry (+20% melee
  attack speed for 15 sec) multiply swings, not the weapon damage an instant strike adds, so the
  slow high-top-end main hand stays right at any haste level.

## Example of a meta flip (why freshness matters)

Pre-raid guides (Nov–early Dec 2026) recommended dagger Assassination for single-target raiding. After
the 7 December tuning (Hemorrhage 210% with a dagger, +40% Rupture/Garrote, Mutilate 100%/+50% on
poisoned), the first raid logs put **Subtlety** first across all specs, with Assassination around 88% and
Combat around 85% of it — while Combat kept the only cleave (Blade Flurry) and therefore the dungeon
pick. Treat this as a pattern, not as today's answer: the same week-one flip will happen again after
future tuning waves.
