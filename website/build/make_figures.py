"""Draw the page's static figures from validated results into src/figures/, where vite.config.ts inlines them.

Every value comes from results/extension/endpoints.json, results/posthoc-1/endpoints.json (the post-hoc paired
changes, no lottery fitted), results/amendment-2/endpoints.json (the size-matched ablation) or public/data.json (itself projected from validated results); the printed numbers use
the rounding that claims.json lists as display values.
"""
import html
import json
import os

HERE = os.path.dirname(__file__)
PKG = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT = os.path.join(HERE, "..", "src", "figures")
ENDS = json.load(open(os.path.join(PKG, "results", "extension", "endpoints.json")))
POSTHOC = json.load(open(os.path.join(PKG, "results", "posthoc-1", "endpoints.json")))
ABL = json.load(open(os.path.join(PKG, "results", "amendment-2", "endpoints.json")))
DATA = json.load(open(os.path.join(HERE, "..", "public", "data.json")))

SHORT = {
    "gemini-2.5-pro": "Gemini 2.5 Pro", "deepseek-r1-0528": "DeepSeek R1", "o3-2025-04-16": "o3",
    "chatgpt-4o-latest-20250326": "ChatGPT-4o", "llama-4-maverick-03-26-experimental": "Llama 4 Maverick (exp.)",
}


def one(v, places="0.1"):
    from decimal import Decimal, ROUND_HALF_UP
    return str(Decimal(str(v)).quantize(Decimal(places), rounding=ROUND_HALF_UP))


def lottery_strip():
    """Three 100 percent bars, one per rho, split into the 23 models' mean lottery weights (200 control resamples)."""
    rows = [("rho=0.0", "ρ 0"), ("rho=0.4", "ρ 0.4"), ("rho=1.0", "ρ 1.0")]
    out = []
    for key, lab in rows:
        weights = DATA["lottery_mean_percent"][key]
        order = sorted(range(len(weights)), key=lambda m: (m != DATA["gemini_index"], -weights[m]))
        segs = []
        for rank, m in enumerate(order):
            share = weights[m]
            if share <= 0:
                continue
            name = SHORT.get(DATA["models"][m], DATA["models"][m])
            lead = m == DATA["gemini_index"]
            cls = "seg seg--lead" if lead else ("seg seg--b" if rank % 2 else "seg seg--a")
            inner = f'<span class="seg__label">{html.escape(name)} {share:.2f}%</span>' if lead else ""
            segs.append(f'<span class="{cls}" style="--w:{share:.3f}%" title="{html.escape(name)}">{inner}</span>')
        out.append(f'<div class="strip__row" data-rho="{key}"><span class="strip__rho">{lab}</span><span class="strip__bar">{"".join(segs)}</span></div>')
    return "".join(out)


def forest(rows, lo, hi, ticks, unit_label, axis_head="Gain in points, 95 percent interval", places="0.1", band=None):
    """rows: (label, mean, p2.5, p97.5, series, note). One SVG track per row, the numbers as live text beside it.
    band: (low, high) of a tie margin drawn behind every track."""
    out = ['<div class="forest" role="table" aria-label="' + html.escape(unit_label) + '">',
           '<div class="forest__row forest__row--head" role="row"><span role="columnheader">Setting</span>'
           '<span role="columnheader" class="forest__axis-head">' + html.escape(axis_head) + '</span><span role="columnheader">Estimate</span></div>']
    sx = lambda v: 100 * (v - lo) / (hi - lo)
    for label, mean, a, b, series, note in rows:
        band_vars = f";--bl:{sx(band[0]):.2f}%;--br:{sx(band[1]):.2f}%" if band else ""
        band_el = '<i class="forest__band"></i>' if band else ""
        svg = (f'<span class="forest__track" aria-hidden="true" style="--z:{sx(0):.2f}%;--a:{sx(a):.2f}%;--b:{sx(b):.2f}%;--m:{sx(mean):.2f}%{band_vars}">'
               f'{band_el}<i class="forest__zero"></i><i class="forest__ci forest__ci--{series}"></i><i class="forest__dot forest__dot--{series}"></i></span>')
        out.append(f'<div class="forest__row" role="row"><span role="cell" class="forest__label">{html.escape(label)}'
                   f'{f"<small>{html.escape(note)}</small>" if note else ""}</span>'
                   f'<span role="cell" class="forest__cell">{svg}</span>'
                   f'<span role="cell" class="forest__val"><b>{one(mean, places)}</b> {one(a, places)} to {one(b, places)}</span></div>')
    tick_html = "".join(f'<i style="--t:{sx(t):.2f}%">{t}</i>' for t in ticks)
    out.append(f'<div class="forest__row forest__row--axis" aria-hidden="true"><span></span><span class="forest__cell forest__ticks">{tick_html}</span><span></span></div>')
    out.append("</div>")
    return "".join(out)


def gain(arm, rule):
    g = ENDS[arm][rule]["worst_group_gain_rho0.4_vs_rho0"]
    return g["mean"], g["p2.5"], g["p97.5"]


def ablation():
    """The size-matched ablation: the gain under each split rule, then the two contrasts against the sealed tie margin."""
    g = ABL["gain_by_arm"]
    arms = [("Row copies, the paper's split", g["rows"], "r", "copies of a vote may sit on both sides"),
            ("Whole votes held out", g["vote"], "v", "no vote on both sides"),
            ("Whole sessions held out", g["session"], "s", "no session on both sides")]
    rows = [(lab, e["mean"], e["p2.5"], e["p97.5"], series, note) for lab, e, series, note in arms]
    gains = forest(rows, -2, 13, [0, 5, 10], "Worst-language gain under each split rule, size-matched ablation, 1,000 worlds")
    margin = ABL["decision"]["margin_points"]
    c = ABL["contrasts"]
    pairs = [("Session leakage", "session_leakage_session_minus_vote", "whole sessions minus whole votes"),
             ("Duplicate leakage", "duplicate_leakage_vote_minus_rows", "whole votes minus row copies")]
    rows = []
    for lab, key, note in pairs:
        e = c[key]
        inside = -margin < e["p2.5"] and e["p97.5"] < margin
        label = ABL["decision"][key]
        rows.append((lab, e["mean"], e["p2.5"], e["p97.5"], "v" if inside else "t", f"{note}; {label}"))
    contrasts = forest(rows, -3.2, 3.4, [-2, 0, 2], "Paired contrasts of the worst-language gain against the sealed tie margin",
                       axis_head="Contrast in points; band is the tie margin", places="0.001", band=(-margin, margin))
    return gains, contrasts


def main():
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "lottery.html"), "w").write(lottery_strip())

    arms = [
        ("Whole sessions held out", *gain("primary", "session"), "s", "10,000 worlds, the primary result"),
        ("The paper's split, same worlds", *gain("primary", "rows"), "r", "copies of a vote may sit on both sides"),
        ("No copy of a vote crosses", *gain("secondary_votes", "vote"), "s", "2,000 worlds"),
        ("Sessions no lottery saw before the seal", *gain("secondary_untouched", "session"), "s", "29,722 votes, 2,000 worlds"),
        ("Latest 20 percent of votes by time", *gain("secondary_time", "time"), "t", "10,000 worlds; crosses 0"),
    ]
    open(os.path.join(OUT, "forest-arms.html"), "w").write(
        forest(arms, -6, 24, [-5, 0, 5, 10, 15, 20], "Worst-language gain of the robust lottery at rho 0.4 over the maximal lottery, by held-out setting"))

    gem = ENDS["primary"]["session"]["rho0.4_minus_gemini"]
    names = {"en": "English", "pl": "Polish", "ru": "Russian", "zh": "Chinese", "overall": "All four languages"}
    rows = [(names[k], gem[k]["mean"], gem[k]["p2.5"], gem[k]["p97.5"], "s" if gem[k]["p2.5"] > 0 else "t",
             "" if gem[k]["p2.5"] > 0 else "crosses 0") for k in ("pl", "ru", "zh", "en", "overall")]
    open(os.path.join(OUT, "forest-gemini.html"), "w").write(
        forest(rows, -4, 20, [0, 5, 10, 15], "Robust lottery at rho 0.4 minus Gemini 2.5 Pro alone, held-out win rate with whole sessions held out"))
    b4 = POSTHOC["figure_b4_paired"]
    sides = (("gap_change_rho1_minus_rho0", "Gap shrinkage"), ("train_change_rho1_minus_rho0", "Train side"),
             ("heldout_change_rho1_minus_rho0", "Held-out side"))
    rows = []
    for rule, series, rule_name in (("rows", "r", "the paper's split"), ("session", "s", "sessions held out")):
        for key, side in sides:
            e = b4[rule][key]
            crosses = e["p2.5"] < 0 < e["p97.5"]
            rows.append((side, e["mean"], e["p2.5"], e["p97.5"], "t" if crosses else series,
                         f"{rule_name}; includes 0" if crosses else rule_name))
    open(os.path.join(OUT, "forest-gap.html"), "w").write(
        forest(rows, -8, 12, [-5, 0, 5, 10], "Change from rho 0 to rho 1.0 in overall win rate, paired within each of 10,000 worlds",
               axis_head="Change in points, 95 percent interval"))
    gains, contrasts = ablation()
    open(os.path.join(OUT, "forest-ablation-gains.html"), "w").write(gains)
    open(os.path.join(OUT, "forest-ablation-contrasts.html"), "w").write(contrasts)
    print("wrote", sorted(os.listdir(OUT)))


if __name__ == "__main__":
    main()
