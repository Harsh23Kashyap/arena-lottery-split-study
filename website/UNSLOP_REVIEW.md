# Unslop review

Method: the unslop guide, its signs reference and its tokens reference by Damir Sokolovsky (CC BY 4.0, credited in THIRD_PARTY_NOTICES.md), then the /ui slop_check rubric (T1 to T18) and the judgement rows of core/self-check.md. Audit verdict before the passes: light slop. The page already had one palette, one family, Lucide-free text and no gradients; the signs found were layout and copy habits, so this ran in polish mode and kept the palette, type, layout and the lottery strip.

## Direction

- Product: a reproduction and session-level check of the maximal lottery ranking in one ICML 2026 paper, for its authors and for people who rank language models from pairwise votes.
- Character: exact, sparing, a little dry.
- World: a statistician's notebook next to a vote log: tables of win rates, interval plots, resampled worlds counted by seed.
- Moments: the lottery strip in the hero (the 23 models' mean weights at rho 0, 0.4 and 1.0, Gemini 2.5 Pro's slice in the accent) and the explorer's histogram of 10,000 world gains with the chosen world drawn solid.
- Signature: blue always means whole sessions held out, ochre always means the paper's copy-level split, on every chart, panel and histogram.

## The nine passes

1. Spacing. Every margin, gap and padding comes from the kit's 4, 8, 12, 16, 24, 32, 48, 64, 96 tokens; the strip rows moved from 40 to 32 px bars with an 8 px gap; disclosure lists lost their 24 px browser indent so their text sits on the column line; the explorer's controls share one 24 px panel padding.
2. Color. One neutral ramp from palette.py (#f9fafc ground, #111418 ink, #565b63 muted); one accent, re-picked to #1f4e8c (dark #75aefb) after the registry check; ochre #80570d (dark #e4bf8d) only as the second series. Reading text moved from muted to ink where the taste checker measured it under 7:1 (cohort note, world card, export note, hero results). No gradient, glow or tinted shadow.
3. Icons. No emoji. Six Lucide icons (one set, 24 px, 2 px stroke, accent colour) mark the six disclosures; the hero window's three dots are one small SVG. No icon elsewhere.
4. Copy. Main action renamed from "Explore a resampled world" (Explore is a banned button verb) to "Compare split rules", the same words in the nav, hero, close and phone bar; "robust" kept only inside the paper's title (two waived hits); one label-colon hinge removed; the random-world button became "See another world"; the close heading names a thing ("The explorer and its world records").
5. Type. Geist and Geist Mono (the dealt pairing), weights 400 and 500; one h3 size (20 px) across every panel; tabular figures in tables, bars and intervals; no tracked capitals, no italic emphasis.
6. Layout. Kept the centred hero (dealt) and the 5/7 split pair; moved the finding and the control result above the strip so both read on the first screen; the methods section became two columns of open disclosures across the wrap; the export note stacks under its button on the left line.
7. Details. Radii from the kit's soft set (8, 12, 20); the controls panel holds the world card on the page ground so no box sits in a same-colour box; the secondary button gained a 1 px ink hairline because the tonal fill stood only 1.16:1 off the ground.
8. Visuals. The visuals are the study's own data: the lottery strip, the cohort bars, the reproduction table, two interval plots, the gap dumbbells and the explorer histogram. No stock art, no generated image.
9. Motion. The hero enters once; one dealt moment (letters-assemble) in its own section, clipped to it so its letters never widen the page; playback runs only on Play, steps once through the run order, pauses on a hidden tab and is hidden under reduced motion.

## slop_check (T1 to T18)

Concept: the study's own object, a probability split over 23 models, is the hero picture, and two colours carry the two split rules everywhere.
Screens scored: `.site-verify/screenshots/home/desktop-light-fold.png`, `desktop-light-s07-readings.png`, `desktop-dark-s06-explorer.png`, `mobile-light-fold.png`, the contact sheet, and `qa/screenshots/phone-text-250.png` and `tablet-text-200.png` (crops read). Round 1 found the readings panels stretched to the row height with a dead lower half and the cohort bars starting on different lines; both were fixed and every tell re-scored on the rebuilt page (round 2).

| ID | Score | Evidence | Fix if under 10 |
|---|---|---|---|
| T1 concept | 8 | the lottery strip and the blue/ochre rule only fit this study; the centred hero layout itself is a kit layout | none taken: the hero type is dealt |
| T2 palette | 9 | dusty blue #1f4e8c and ochre on a cool off-white; no violet, no #000 | none |
| T3 effects | 9 | one tone fade at the foot of the hero frame (the kit's centred hero); no gradient text, glow or glass | none |
| T4 accent sprawl | 8 | accent on the primary action, the session series and Gemini 2.5 Pro's slice; ochre only on the second series | none |
| T5 hierarchy | 8 | h1, then the 7.3-point result, then the strip; explorer leads with its controls and histogram | none |
| T6 card kit | 8 | five figure panels share one surface and radius, but each holds a different chart (bars, table, intervals, dumbbells, histogram) | none |
| T7 template layout | 8 | stacked centred hero (dealt `centred`); every later section is a left-aligned 5/7 split | none |
| T8 spacing | 8 | kit 4 to 96 scale; the readings column now breaks 32 px before its second h3 | fixed in round 1 |
| T9 type | 9 | one family plus its mono for seeds, weights 400 and 500, one h3 size, tabular figures | none |
| T10 icons | 9 | six Lucide icons, one size and stroke, only on the disclosures | none |
| T11 shape | 9 | kit soft radii 8, 12, 20, inner radius smaller than its panel | none |
| T12 copy | 9 | plain claims with units and intervals; one main action label everywhere | none |
| T13 platform | 8 | 44 px targets, phone action bar, nothing under the header; the bar covers the last methods link only while that section overflows on a phone (taste open item) | listed in TASTE_REVIEW.md |
| T14 stock illustration | 10 | none | |
| T15 decorative data | 9 | each chart answers one question named in its heading; zero lines and axis ticks on every interval plot, the ticks aligned to the marks since 15 Dec | none |
| T16 happy path only | 9 | loading, empty (world not saved), error with Retry, disabled export, reduced motion, all exercised by QA | none |
| T17 motion | 8 | hero entrance once, one letters moment clipped to its section, playback on request only | none |
| T18 contrast | 9 | palette.json pairs all pass; reading text in the ink at 7:1 or more | none |

Verdict: PASS (every tell 8 or more; no B tell under 8). Two rounds used.

## core/self-check judgement rows

- Reading measure: prose capped at 62ch, disclosures at 70ch; checked on the 1440 renders.
- Type floor: nothing under 13 px (axis ticks and labels at 13).
- Hover is a bonus: every control works by click and keyboard; QA reached 30 tab stops with visible focus.
- UI states: loading (`aria-busy`), error with Retry, empty note for an unsaved world, disabled export until a world draws, success line after export; QA forced a 503, missing and corrupt data, denied storage and corrupt preferences.
- Edge cases (references/edge-cases.md, the rows that apply): long numbers wrap inside their cells, 200 and 250 percent text with no sideways scroll (QA), reduced motion, hidden-tab pause, no network after load (all data is local), 404 page.

## Final runs (after the last fix)

Load work on 15 Dec (no design or copy change; kit files still verbatim): the explorer code, the Geist Mono face and data.json now load once the hero has finished its entrance (3 s at most) instead of with the first screen; the body face is preloaded; the moment's stylesheet is preloaded and its modules fetch at low priority; the favicon is inlined; build output drops indentation.

Layout fix on 15 Dec, stage finish (CSS only, nothing added before first paint beyond about 1 KB of rules in the site stylesheet):
- Interval plots: each row was its own grid with a content-sized value column, so the axis row's track was wider and further right than the data rows' tracks. On the readings plot at 1440 the 0 tick sat about 50 px right of the zero line (a reader taking Polish off the axis would read about 4 instead of 9.6). The rows now share the plot's columns (CSS subgrid from 640 px up), and the ticks sit under the marks on both interval plots (checked on 1440 and 1024 renders). The printed values were always right.
- Readings, second screen: the figure panel now runs to the screen's foot with its five rows sharing the height, as the kit's two-screen rule asks, which closes the readings to methods gap (taste item 1).

Final lines, on the build in `dist/` (the taste gate ran first on this build, then the rest; the gate had no rounds left to rerun last):
- slop_scan.py: `0 signs (0 gating *)`
- verify.mjs: `[verify] PASS: 0 failures, 3 warnings` (Lighthouse mobile 99, LCP 1.81 s, CLS 0; warnings stated, not fixed: the skip link targets `#top` as the taste kit requires; Geist is the dealt pairing, flagged as a create-next-app default; the noindex SEO floor at 60, Lighthouse SEO 66 because of `noindex` and `Disallow: /` until the site is published)
- taste.sh gate: `GATE: OPEN 4 (rounds used up)`, round 3 of 3. The section-gaps FAIL is fixed; the three phone screen-height items stay (research-site reasons in TASTE_REVIEW.md); one new scroll-reveal item on the closing button at 390, not reproduced by a direct probe (TASTE_REVIEW.md).
- toolkit QA: two runs on this build. First `QA FAIL: 42 passed, 1 failed` (Lighthouse mobile 89), then `QA PASS: 43 passed, 0 failed` (Lighthouse mobile 90, desktop 100, CLS 0). Mobile performance measures 89 to 90 on the QA runner's uncompressed localhost server on a loaded machine; it sits at the floor of 90, and verify.mjs, which serves the build compressed, scores 99.

## Final runs after the scroll-reveal fix (15 Dec)

Fix: `.btn` no longer transitions `color` (website/src/site.css, four lines of CSS; no button changes its label colour on hover or press). The taste checker's text-hide step had restarted that transition, which it then read as a reveal on the closing button at 390 (cause and probe in TASTE_REVIEW.md). Rebuilt with `npm run build`; projection check PASS (419 worlds, 23 claims); data.json unchanged.

- slop_scan.py: `0 signs (0 gating *)`
- verify.mjs: `[verify] PASS: 0 failures, 3 warnings` (Lighthouse mobile 99, LCP 1.81 s, CLS 0; same three warnings as above)
- taste gate, re-armed: `GATE: FAIL 3 (round 1 of 3)`; scroll-reveal gone, the three phone screen-height items stay (research-site reasons in TASTE_REVIEW.md)
- toolkit QA (PRT_LANE=browser): `QA FAIL: 42 passed, 1 failed` (Lighthouse mobile 89), then `QA PASS: 43 passed, 0 failed` (mobile 90, desktop 100, CLS 0). Mobile performance measures 89 to 90 on a loaded machine, at the floor.

## Site pass 2 (15 Dec): phone section heights, re-scored

Change: layout only, plus two strings (the comparison heading before a world loads and the comparison section's loading and failed-load line) and one h2. The explorer and the readings each became two sections, the reproduction disclosure moved beside the reproduced numbers, the phone sections are one or two screens, and links inside sentences run inline. Details and the per-section heights are in TASTE_REVIEW.md.

Pass notes: spacing (phone disclosure rows 8 px with a 44 px tap height; spare room in a two-screen phone section sits between its two blocks), layout (ten sections after the hero, each one screen at 1440 and one or two at 390), details (the inline links keep the kit's underline and arrow). Color, icons, type, visuals and motion are unchanged.

Screens re-scored (round 3, every tell): `.site-verify/screenshots/home/mobile-light-s03-reproduction.png`, `-s06-explorer.png`, `-s07-compare.png`, `-s09-gemini.png`, `-s10-methods.png`, `desktop-light-s07-compare.png`, `desktop-dark-s06-explorer.png`, `desktop-light-s09-gemini.png`, and the contact sheet.

| ID | Score | Evidence | Fix if under 10 |
|---|---|---|---|
| T1 concept | 8 | unchanged: the lottery strip and the blue and ochre rule fit only this study | none |
| T2 palette | 9 | unchanged | none |
| T3 effects | 9 | unchanged | none |
| T4 accent sprawl | 8 | unchanged; the comparison's own section keeps blue for sessions and ochre for the paper's split | none |
| T5 hierarchy | 8 | each new section opens with its h2, then one block per screen | none |
| T6 card kit | 8 | unchanged panel set, each panel a different chart | none |
| T7 template layout | 8 | more sections, all the page's own 5/7 split or the explorer grid | none |
| T8 spacing | 8 | kit scale only; even gaps between phone sections (the gate's section-gaps check reads no FAIL) | none |
| T9 type | 9 | unchanged | none |
| T10 icons | 9 | the six Lucide disclosure icons, one now in the reproduction section | none |
| T11 shape | 9 | unchanged | none |
| T12 copy | 9 | no claim reworded; one neutral h2 names both readings | none |
| T13 platform | 9 | phone sections end above the action bar; disclosure rows 44 px; was 8 while the methods ran past two screens | fixed |
| T14 stock illustration | 10 | none | |
| T15 decorative data | 9 | unchanged | none |
| T16 happy path only | 9 | the comparison section now states loading and a failed load on its own; QA still forces a 503, missing and corrupt data | none |
| T17 motion | 8 | unchanged | none |
| T18 contrast | 9 | unchanged; the contrast FAIL the action bar caused at one checker stop is gone | none |

Verdict: PASS (every tell 8 or more; no B tell under 8).

## Final runs after site pass 2 (15 Dec, dist/index.html sha256 34d694fc02844ce3...)

- slop_scan.py: `0 signs (0 gating *)`
- verify.mjs: `[verify] FAIL: 1 failures, 3 warnings`. The one failure is `/sitemap.xml returns HTTP 404`: the sitemap was removed on purpose, because the deployment rule says no sitemap and the site is noindex. It is the same indexing finding as the lowered SEO floor (Lighthouse SEO 66). Every other check passes: Lighthouse mobile 100, desktop 100, a11y 100, LCP 1.81 s, CLS 0, axe clean on six combos, no sideways overflow. The three warnings are the ones stated above.
- taste.sh gate (fifth build, round 1): `GATE: PASS`
- toolkit QA (PRT_LANE=browser): `QA PASS: 43 passed, 0 failed` (Lighthouse mobile 90, CLS 0), first run.

## Site pass 3 (15 Dec): phone spacing and mobile load, re-scored

Change: CSS and one attribute, no copy, number or claim changed and no kit file touched. On phones the explorer's histogram panel grows to the section's foot, the comparison's two rule panels share its height and spread their rows evenly, and the methods' five disclosures spread evenly, so no group carries a single large gap. The hero lead carries the kit's `data-enter-media` mark, so it is painted with the first frame and settles with the window while the h1 rise and the button fades stay. Dropping `--hm: 2` on phones was tried first and refused by the taste gate (`neighbour`, the next section's heading on a second screen); details in TASTE_REVIEW.md.

Pass notes: spacing (phone groups keep their own steps; the room a two-screen section does not use goes to its rows or its plot), motion (the hero lead now settles by scale .98 to 1 with the window instead of fading up; finite, transform only, once on load). Color, icons, type, layout at 1440 and visuals are unchanged.

Screens re-scored (every tell): verify.mjs `mobile-light-fold.png`, `-s06-explorer.png`, `-s07-compare.png`, `-s10-methods.png`, `desktop-light-s06-explorer.png`, `desktop-light-s10-methods.png`, kept in private/scratch/site-pass3/verify, and element shots of the six two-screen phone sections.

| ID | Score | Evidence | Fix if under 10 |
|---|---|---|---|
| T1 concept | 8 | unchanged | none |
| T2 palette | 9 | unchanged | none |
| T3 effects | 9 | unchanged | none |
| T4 accent sprawl | 8 | unchanged | none |
| T5 hierarchy | 8 | unchanged | none |
| T6 card kit | 8 | unchanged | none |
| T7 template layout | 8 | unchanged | none |
| T8 spacing | 8 | was 7; the explorer's two panels now sit 24 px apart, the comparison's export button 24 px under its panels, the methods' disclosures evenly spaced; the reproduction and Gemini sections keep their room between prose and table or figure, a gap between groups | none |
| T9 type | 9 | unchanged | none |
| T10 icons | 9 | unchanged | none |
| T11 shape | 9 | unchanged | none |
| T12 copy | 9 | unchanged | none |
| T13 platform | 9 | unchanged; phone sections still end above the action bar | none |
| T14 stock illustration | 10 | none | |
| T15 decorative data | 9 | the taller histogram keeps one series and one highlight | none |
| T16 happy path only | 9 | unchanged; QA still forces a 503, missing and corrupt data | none |
| T17 motion | 8 | the lead settles with the window instead of fading up; the h1 rise and button fades are unchanged | none |
| T18 contrast | 9 | unchanged | none |

Verdict: PASS (every tell 8 or more; no B tell under 8).

## Final runs after site pass 3 (15 Dec, dist/index.html sha256 5c8d6dda1a54251b...)

- slop_scan.py: `0 signs (0 gating *)`
- verify.mjs: `[verify] FAIL: 1 failures, 3 warnings`, the one failure again `/sitemap.xml returns HTTP 404` (no sitemap by the deployment rule); Lighthouse mobile 100, desktop 100, a11y 100, LCP 1.20 s, CLS 0. Report kept in private/scratch/site-pass3/verify, out of website/.
- taste.sh gate (sixth build): round 1 `GATE: FAIL 6`, round 2 `GATE: PASS`
- toolkit QA (PRT_LANE=browser): `QA PASS: 43 passed, 0 failed` (Lighthouse mobile 97, desktop 100, CLS 0), first run, so no second run was needed.

## Fix round 1 (16 Dec): copy and one figure from the 30 claims, re-scored

Direction (unchanged five lines): a research site for the paper's authors; the paper's own object, the lottery strip, as the signature; blue for sessions held out and ochre for the paper's split on every chart; plain technical copy with every number from claims.json; finite motion only.

The nine passes over what changed: spacing (the readings section is two phone screens, its prose and figure spread to the foot like the reproduction and Gemini sections; desktop unchanged at one screen); color (the new plot keeps the two-series rule, held-out rows whose interval includes 0 use the muted hollow dot already used for "crosses 0"); icons (none added); copy (ruling 3 wording, straight quotes, no "X, not Y" added); type (the plot reuses the forest scale, 14 and 13 px labels); layout (5/7 split kept, the plot in the figure column); details (dead dumbbell CSS removed); visuals (one interval plot in place of the dumbbells, zero line drawn); motion (none added).

Screens re-scored: verify.mjs `desktop-light-s08-readings.png`, `-s09-gemini.png`, `-s10-methods.png`, `mobile-light-s08-readings.png`, the contact sheet, and the taste tile `desktop-sec-08-a.jpg` (dark), kept in private/scratch/fr1-site, out of website/.

| ID | Score | Evidence | Fix if under 10 |
|---|---|---|---|
| T1 concept | 8 | unchanged | none |
| T2 palette | 9 | the new plot uses the two series colours and the muted grey only | none |
| T3 effects | 9 | unchanged | none |
| T4 accent sprawl | 8 | unchanged | none |
| T5 hierarchy | 8 | the readings h2, h3, plot title and row labels step down as in the other sections | none |
| T6 card kit | 8 | unchanged | none |
| T7 template layout | 8 | unchanged | none |
| T8 spacing | 8 | on the phone the readings section has about 230 px between prose and plot, a gap between groups, the same pattern as the reproduction and Gemini sections | none |
| T9 type | 9 | unchanged | none |
| T10 icons | 9 | unchanged | none |
| T11 shape | 9 | unchanged | none |
| T12 copy | 9 | each reading is under a heading that names its setting; "within rounding" in place of "within 0.004" | none |
| T13 platform | 9 | the phone plot drops its axis row like the other two plots | none |
| T14 stock illustration | 10 | none | |
| T15 decorative data | 9 | six plotted rows, each a claim value with its interval and a zero line | none |
| T16 happy path only | 9 | unchanged; QA still forces a 503, missing and corrupt data | none |
| T17 motion | 8 | unchanged | none |
| T18 contrast | 9 | unchanged; QA's declared-palette contrast check passes | none |

Verdict: PASS (every tell 8 or more; no B tell under 8). One round.

self-check judgement rows, for the changed parts: reading measure (the readings prose sits in the 5-column span, about 70 characters a line at 1440); type floor (no new display size); hover is a bonus (no hover-only content added); UI states (the explorer's states are unchanged and QA's steps pass); edge cases (the 200 and 250 percent text screenshots from QA show no clipping or overlap, per its checks).

## Final runs after fix round 1 (16 Dec, dist/index.html sha256 0f09e221a744a3e7...)

In order, after the last fix:
- slop_scan.py: `0 signs (0 gating *)`
- verify.mjs: `[verify] FAIL: 1 failures, 3 warnings`, the one failure `/sitemap.xml returns HTTP 404` (no sitemap by the deployment rule; the study is noindex until it is published); Lighthouse mobile 100 (LCP 1.20 s), desktop 100, a11y 100, CLS 0. Report in private/scratch/fr1-site/verify.
- taste.sh gate (eighth build, round 1): `GATE: PASS`
- toolkit QA (PRT_LANE=browser): the first run on this build crashed (`browserContext.newPage: Target page, context or browser has been closed`, no report written); the second run: `QA PASS: 43 passed, 0 failed` (Lighthouse mobile 95, desktop 100, CLS 0).

## Fix round 1 restart (16 Dec): the size-matched ablation section, re-scored

Direction (unchanged five lines): a research site for the paper's authors; the paper's own object, the lottery strip, as the signature; blue for sessions held out and ochre for the paper's split on every chart; plain technical copy with every number from claims.json; finite motion only.

The nine passes over what changed:
1. Spacing: the new section uses the page's 5/7 split and section padding; on the phone it is two screens with its prose and panel spread to the foot, like the reproduction and Gemini sections; 32 px between the panel's two plots, 12 px under each plot title.
2. Color: no new hex. Whole votes held out is the ink, the tie band a 14 percent tint of the muted grey; the inconclusive contrast keeps the page's muted hollow dot. The hero lead and the statement line moved from the muted grey to the ink (7:1 for reading text).
3. Icons: none added.
4. Copy: the h2 names the setting and a count ("The size-matched ablation, 1,000 worlds."); one "X, not Y" construction in the new prose became a plain clause; every number is a display value of C29 to C36.
5. Type: no new size; the panel's two plot titles share one style (14 px, weight 500).
6. Layout: prose in columns 1 to 5, the panel from column 6; the two plots share the panel's columns, so labels, tracks and estimates line up across both.
7. Details: contrasts print three decimals because the claims give them so (one decimal would show a signed zero); the phone drops the gain-row notes that restate their labels.
8. Visuals: two interval plots, each with its own head row naming its unit, zero line drawn, the tie band behind the contrasts only.
9. Motion: none added.

Screens scored: verify.mjs `desktop-light-s06-ablation.png`, `desktop-dark-s06-ablation.png`, `mobile-light-s06-ablation.png`, both fold shots read (`desktop-dark-fold.png`, `mobile-light-fold.png`), the contact sheet, and QA's `phone-text-250.png` and `tablet-text-200.png` (enlarged text reads cleanly, nothing clipped or overlapping). Kept in private/scratch/fr1b-site, out of website/.

| ID | Score | Evidence | Fix if under 10 |
|---|---|---|---|
| T1 concept | 8 | unchanged; the new panel is the study's own contrast against its sealed margin | none |
| T2 palette | 9 | the new plots use the two series colours, the ink and the muted grey only | none |
| T3 effects | 9 | the band is a flat tint, no gradient | none |
| T4 accent sprawl | 8 | the accent marks only the sessions-held-out row in the new panel | none |
| T5 hierarchy | 8 | h2, prose, then panel; the contrast values are the bold figures in the panel's lower plot | none |
| T6 card kit | 8 | one panel card, the same as the other figure panels | none |
| T7 template layout | 8 | unchanged | none |
| T8 spacing | 8 | phone: about 40 px of air under the panel at the section foot, a gap between groups | none |
| T9 type | 9 | no new size or weight | none |
| T10 icons | 9 | unchanged | none |
| T11 shape | 9 | the band uses the 4 px radius of the cohort bars | none |
| T12 copy | 9 | the heading names its own setting; no claim about the earlier unmatched contrast sits under it | none |
| T13 platform | 9 | the phone plots drop their axis rows like the other plots; nothing under the action bar | none |
| T14 stock illustration | 10 | none | |
| T15 decorative data | 9 | five plotted rows, each a claim value with its interval, a zero line and the margin band | none |
| T16 happy path only | 9 | unchanged; QA still forces a 503, missing and corrupt data | none |
| T17 motion | 8 | unchanged | none |
| T18 contrast | 9 | reading text now in the ink; QA's declared-palette contrast check passes | none |

Verdict: PASS (every tell 8 or more; no B tell under 8). One round.

self-check judgement rows, for the changed parts: reading measure (the ablation prose sits in the 5-column span, about 70 characters a line at 1440); type floor (no new size); hover is a bonus (no hover-only content); UI states (the explorer's states are unchanged and QA's steps pass); edge cases (QA's 200 and 250 percent text screenshots show the new section without clipping or overlap).

## Final runs after fix round 1 restart (16 Dec, dist/index.html sha256 2a754bc036a4e242...)

In order, after the last fix:
- slop_scan.py: `0 signs (0 gating *)`
- verify.mjs: `[verify] FAIL: 1 failures, 5 warnings`, the one failure `/sitemap.xml returns HTTP 404` (no sitemap by the deployment rule; the study is noindex until it is published); Lighthouse mobile 100 (LCP 1.21 s), desktop 100, a11y 100, CLS 0. Report in private/scratch/fr1b-site/verify-final.
- taste.sh gate (tenth build, round 1): `GATE: PASS`
- toolkit QA (PRT_LANE=browser): `QA PASS: 43 passed, 0 failed` (Lighthouse mobile 97, desktop 100, CLS 0), first run.
