# UI contract: maximal lotteries reproduction study

Written before markup. The page is a static Vite + TypeScript build from the site starter, styled with the tasteskill kit (system.css, motion, layout, one moment) copied into `public/assets`, under /ui Site mode: system cursor, fonts self-hosted through @fontsource, no /ui single-file infrastructure.

## Audience and job

Readers: the paper's authors and researchers in social choice and AI evaluation, then anyone checking a model ranking. The page's one job: show that the robust lottery's worst-language gain holds when whole sessions are held out, next to the paper's own split, and let a reader open any saved resampled world and export it. Main action: "Compare split rules" (renamed 14 Dec from "Explore a resampled world": copy.md bans Explore as a button verb) (taste category "Maximal lotteries reproduction study", kind tech).

## Plan in screens (taste, kind tech)

Line 1: kind tech (a research software subject: page type software, site-kind software).
Line 2: deal. Hero `centred` (deal.mjs, `--type software --kind tech --has ui`). Palette: the first deal, charcoal-room-sage, is refused because its accent #8fa68e sits 4.3 CIEDE2000 from a recent registry entry; the second deal, blue-black-cornflower, is taken for the dark theme (night ground, sky accent), with its accent stepped to #75a9f7 and a light theme derived from the same blue for reading in daylight. It fits the subject because the paper's object is a chart of probabilities over models, and a cool, ink-like blue keeps the numbers legible on both grounds. Type: Geist + Geist Mono (first pairing dealt), self-hosted. Nav `nav-cards` dealt, re-dealt to `nav-centre` (no photographs for its cards). Footer `footer-columns`. Close `close-word`. Rhythm `dark-band` (the explorer section on the inverse ground). Buttons `tonal`. Mark `dots`. Moment: `marquee-row` dealt first and re-dealt with `--fits statement` because a perpetual loop breaks the study's finite-motion rule; `letters-assemble` taken.

| id | one idea | picture | kind | screens |
|---|---|---|---|---|
| hero | the question, the finding with its denominator, the control, the saved lottery | the lottery strip window | object | 1 |
| paper | what a maximal lottery is and what rho does | the vote cohort by language | diagram | 1 |
| reproduction | which published numbers we matched and how close | the comparison table | type | 1 |
| extension | holding out sessions keeps the gain | interval plot of five arms | diagram | 1 |
| statement | the gain survives unseen sessions | letters-assemble moment | type | 1 |
| explorer | open one world, compare the two split rules, export it | live application with the 10,000-world histogram | object | 2 |
| readings | where our reading of the paper differs, as a setup difference | train and held-out bars | diagram | 2 |
| methods | disclosures: application, extension, reproduction, methods and limits, evidence, sources and licences | none (FAQ-like list) | type | 1 |
| footer.closing | the main action again, links, the two disclosure lines | the name set wide | type | 1 |

## Token plan

| Role | Light | Dark | Use |
|---|---|---|---|
| Ground | #f9fafc | #11151d | page |
| Surface | #f1f4f7 | #1a202b | panels, the inverse band uses ink-on-ground swap |
| Ink | #111418 | #e9edf3 | text, hairlines at 12 to 15 percent |
| Muted | #565b63 | #a0a5ac | labels, axis text, a heading's grey run-on |
| Accent (session rule, our work, the action) | #1f4e8c | #75aefb | primary button, links, focus, the held-out-session series |
| Ochre (the paper's copy-level split) | #80570d | #e4bf8d | the comparison series only |

Two families: Geist (display 500, text 400, labels 500) and Geist Mono for seeds and hashes only. Spacing from 8, 16, 24, 32, 48, 64, 96 (kit tokens `--s-*`). Type: the kit's scale (h1 72/40, h2 48/30, lead 20, body 16/26, small 14, labels 13); three weights at most (400, 500, and the kit's 600 for the dots mark only, unused here).

Layout concept: a column of screens on one 1280 wrap, the hero centred on the page axis over one lit window, every later section top-aligned on the left line with a 5/7 split pair (text on columns 1 to 5, the visual from column 6).

```
+--------------------------------------------------------------+
| dots name          Paper Reproduction Extension Explorer  [Compare split rules] |
|                 pill: ICML 2026 paper, held-out check        |
|            Reproducing maximal lottery rankings              |
|          lead: question + what the paper showed              |
|          [Compare split rules] [Read the method]       |
| +----------------------- window --------------------------+ |
| | rho 0   [#################### Gemini 72.97 ####|..]     | |
| | rho 0.4 [########### 51.86 ####|######|###|....]        | |
| | rho 1   [###### 34.60 |#####|####|###|##|#|...]         | |
| | finding 7.3 (2.2 to 12.3)   control 6.6 (1.2 to 11.8)    | |
| +---------------------------------------------------------+ |
+--------------------------------------------------------------+
```

Alignment: hero centred (the dealt `centred` hero is the one exception on the page axis); every section head and every split left-aligned on the wrap's left line.

Signature: the lottery strip. Each row is one lottery (rho 0, 0.4, 1.0) drawn as a 100 percent bar split into the 23 models' mean weights over the 200 control resamples; Gemini 2.5 Pro's slice carries its share (72.97, 51.86, 34.60 percent, claim C10). It is the paper's own object, a probability split over models, and it shows the claim under test directly: as rho grows the mass spreads over a stable set of strong models. It reappears in the explorer as the per-world view.

Accent re-pick (14 Dec): the first accent, #2a5aa0, sat 14.0 CIEDE2000 from an earlier registry entry, under the 15 floor. `palette.py '#1f4e8c'` gives the replacement: 18.2 from the nearest of the 20 most recent entries, 7.96:1 as link text on the light ground, 8.09:1 for its dark step #75aefb on the dark ground, OKLCH hue 256.6 (blue, clear of the banned violet band). The explorer band's dark-theme accent moves to #a4c9fc (brand-300). Claimed with `prt registry-claim`.

## Critique of the plan against the defaults

- Palette: a cool blue on near-white could be any SaaS page. Kept because it is the dealt palette and the second deal was forced by the registry; made specific by giving colour a job: blue is always the session rule and ochre always the paper's split, on every chart and the explorer. No gradient, no glow, no purple, no #000.
- Look 2 (near-black plus one bright accent) is the dark theme's risk: the dark ground is lifted to #11151d with a #1a202b surface and the accent is a mid blue, not acid or neon.
- Look 4 (identical rounded cards): no card rows; the sections use a table, an interval plot, a histogram and a list, so no two neighbours share a layout.
- Look 5 (template chrome): no eyebrows over headings, no middle-dot meta, mono only for seeds and hashes, no arrow glyphs except the kit's one drawn arrow on the primary button.
- Hero: a big-number hero would be the default. Revised to the lottery strip itself, with the numbers inside the window as a result row.
- Charts: default chart colours and gridlines replaced by the two-series rule, one hairline axis, direct labels, no legend box.

## Control states

| Surface | Loading | Empty | Error | Success | Disabled |
|---|---|---|---|---|---|
| Explorer | `#status` with `aria-busy="true"`: "Loading the saved worlds" | a world list filtered to nothing says so and offers "Show all saved worlds" | `#error`: what failed and a Retry button | the world's panels drawn, `#app[data-ready]` | Export disabled until a world is drawn |
| Playback (lottery spread) | n/a | n/a | n/a | steps rho 0, 0.4, 1.0 once, then stops | Play hidden under reduced motion (all three rows shown) |
| Export | n/a | n/a | a status line if the download fails | "Saved world_record_<seed>.json" in the status line | as above |

## Motion

The hero enters once (`data-enter`); the kit's hover layer on buttons and links; one dealt moment (`letters-assemble`, scroll-linked inside its own section, at rest under reduced motion); the lottery spread plays only when the visitor presses Play, runs three steps, pauses on a hidden tab, and is replaced by the static three-row view under reduced motion.

## Copy tone

Voice: technical-dry. Exact, not cold; dry nowhere. "We" for the work, the paper's authors by name. Sentences 8 to 18 words, one longer one per section where it explains. House words: lottery, rho, held-out, session, world, split rule. Every number comes from claims.json; per-world values in the explorer come from data.json, projected from the validated `primary_sessions.jsonl` and checked by `build/check_projection.py`. No model-generated or scraped text is shown (only model names), so no redaction is needed; the methods list says so.

## References used

1. figma.com (described in the kit's layout reference): one section per screen, the hero alone on the first screen. Decision: every section is one or two screens at 1440x900.
2. x.ai (the dealt `centred` hero is modelled on it): a centred headline over one window. Decision: the lottery strip is the window.
3. The paper's own Figure 4 (Gemini 2.5 Pro's lottery weight across rho): decision to make the weight split the signature.
4. The dataviz skill's form heuristic: an interval plot for estimates with intervals, a histogram for a distribution. Decision: forest plot for the five arms, a histogram of 10,000 world gains in the explorer.
5. /ui `references/ui-scenarios.md` state table: decision to design loading, empty, error, success and disabled for the explorer before markup.

## Fix round 1 revision (15 Dec), written before the markup changed

What changes: the copy and one figure, from the 30 claims in claims.json; the token plan, type, layout concept, signature, deal and section list stay as above, so the registry claim and the earlier taste and QA passes keep their meaning.

| Section | Change | Claims |
|---|---|---|
| reproduction | "within 0.004" becomes "matches the displayed two-decimal values within rounding"; "seeds" becomes "resampling streams"; one table row added, the post-hoc worst-language gain 6.273 against 6.72, labelled post-hoc with no tolerance set in advance | C10, C28 |
| statement | "a rule fixed before the run" becomes "a locally hash-sealed rule" | C3 |
| readings | the dumbbell figure of mean levels is replaced by an interval plot of the paired changes from rho 0 to rho 1.0 (gap shrinkage, train side, held-out side, under each split rule); the prose states the two held-out intervals include 0 and that the rho 0 train win rate of 50 is an identity of Definition 2 (mechanical) | C14, C15, C24 |
| gemini | the split-rule paragraph is headed as a protocol difference and gives the 1.43 distinct-vote ratio beside the amended contrast | C20, C26 |
| methods | "frozen" becomes "locally hash-sealed"; the evidence line is scoped to what the second implementation recomputed, plus the 100-world experiment-level check; the sealed three-arm ablation is named as unfinished with no contrast value; "new users" wording removed | C18, C29, C30 |

Layout of the new figure, inside the existing 5/7 split (text columns 1 to 5, figure from column 6):

```
| Setting                          | change, 95 percent interval   | estimate        |
| Gap shrinkage, paper's split     |        |----o----|            | 4.5  1.1 to 7.8 |
| Train side, paper's split        | |--o--|  :                   | -5.0 -7.0 to -3.3 |
| Held-out side, paper's split     |    |---o:----|               | -0.6 -4.6 to 3.0 |
| (the same three rows, sessions held out, in the accent blue)     |
|                                 -5   0   5   10                                |
```

Series rule kept from the token plan: ochre is the paper's split, blue is sessions held out; a held-out row whose interval includes 0 uses the muted hollow dot the page already uses for "crosses 0".

The first screen does not change: LOCAL_STATUS.json has sensitive_finding true, so the Figure B.4 reading stays in the readings section, framed as reading the figure's two sides separately, never as an error in the paper.

Critique of the revision. (1) Six rows of one interval plot could read as a dashboard strip; kept because the paired changes are estimates with intervals, the dataviz form for that, and the zero line is the point of the figure. (2) A second forest on the page repeats the extension's form; the two answer different questions and sit four screens apart, and the readings section keeps its own heading. (3) More words in the methods and readings would push phone sections past two screens; each new sentence replaced an old one of similar length, and the phone heights are re-measured by the gate.

## Fix round 1 restart revision (16 Dec), written before the markup changed

What changes: one new section and two disclosure sentences, from the 36 claims in claims.json (C30 to C36 are new or replaced). The token plan, type, layout concept, signature, deal and the other sections stay as above, so the registry claim keeps its meaning.

| Section | Change | Claims |
|---|---|---|
| ablation (new, after the statement) | the size-matched three-rule ablation leads the new results: session leakage is a tie, duplicate leakage is inconclusive, why it stays open (session resampling, a projected half-width of about 2.0), and the unmatched training sides; one panel with two interval plots: the gain under each of the three rules, then the two contrasts on their own axis with the plus or minus 2.0 tie band drawn | C30, C31, C32, C33, C34 |
| methods | the extension disclosure drops "275 of 1,000 worlds have run" and gives the two attempts; the evidence disclosure adds what the second implementation and the 50-world clean rerun covered for the ablation | C35, C36 |
| nav | one link, "Ablation", between Extension and Readings | none |

The readings section (Figure B.4 paired changes) stays second among the new results and does not change.

Layout of the new section, inside the existing 5/7 split:

```
| h2 Three split rules at matched test size. (muted) Holding out sessions adds nothing beyond whole votes. |
| prose, columns 1 to 5            | panel, columns 6 to 12                                   |
| sealed design, 1,000 worlds      | Gain by split rule      0    5    10                     |
| C30 tie, C31 inconclusive        |  row copies (paper)        |--o--|        6.6 1.8 to 10.8 |
| C33 why, C34 training sides      |  whole votes                 |-o-|       7.3 3.6 to 10.7 |
|                                  |  whole sessions              |-o-|       7.3 3.6 to 10.5 |
|                                  | Contrast, tie band +-2.0   -2    0    2                  |
|                                  |  sessions minus votes   [  |-o-|  ]     -0.006 ...       |
|                                  |  votes minus row copies [ |--o--]--|    0.648 ...        |
```

Series: ochre for the paper's row-copy rule, blue for whole sessions held out (as everywhere on the page), the ink colour for whole votes held out, which is a rule the page has not shown before; the two contrasts use the ink dot when inside the band and the muted hollow dot when the interval leaves it, the page's existing mark for "not settled". The band is a 12 percent tint of the muted grey, no new hex. Contrasts print three decimals because the claims give them that way and -0.006 would round to a signed zero.

Phone: the section is two screens (`--hm: 2`), prose then panel, the same pattern as the reproduction and Gemini sections; the axis rows drop on phones as in the other plots, so the band and zero line carry the scale.

Critique. (1) A third interval panel on the page risks a dashboard rhythm; kept because the ablation's result is two intervals against a margin, and the band is the one thing the figure must show; the section has its own heading and sits between the statement and the dark explorer band, so no two forest panels touch. (2) Two axes in one panel can mislead if read as one scale; each plot has its own head row naming its unit, and the contrast axis is drawn wider per point so the band reads. (3) Adding a sixth nav link could crowd the centred nav at 1440 and tablets; the link text is one word and the gate measures the nav at 1440 and 390. (4) The heading must name its own setting: it says "matched test size", and no claim about the earlier unmatched contrast (C20) moves under it.
