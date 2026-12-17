"""Overview findings generated from the selected portfolio's own evidence (DESIGN_SPEC §7.1, D-017).

Every clause has a written condition, tested in tests/test_api.py. Language rules: the past tense for
evidence; "within the 95% binomial reference interval" describes a test outcome, never reliability. Binomial
intervals assume independent breaches. Condition cells below the engine's minimum expected breaches (`judged`
false) are never used for a claim (ChatGPT M6 review, correction 3)."""

INDEPENDENCE = "Binomial intervals assume independent breaches."

CONDITION_PHRASES = {
    "Calm": "calm markets", "Normal": "normal markets", "Turbulent": "turbulent markets",
    "Correlations falling": "periods of falling correlation", "Correlations stable": "periods of stable correlation",
    "Correlations rising": "periods of rising correlation",
}


def _row(rows, condition, model):
    return next(r for r in rows if r["condition"] == condition and r["model"] == model)


def _side(row):
    """'within', 'more' (broke more often than designed) or 'less', from the reference interval."""
    if row["ratio_lower"] > 1:
        return "more"
    if row["ratio_upper"] < 1:
        return "less"
    return "within"


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def overview(evidence, synthetic=False):
    var = {r["model"]: r for r in evidence["var99"]}
    g = var["Gaussian"]
    vol, corr = evidence["reliability"]["vol_state"], evidence["reliability"]["corr_state"]
    opening = ("Over this synthetic history, the portfolio’s" if synthetic
               else "From 1987 to 2020, this portfolio’s")
    headline = (f"{opening} bell-curve risk limit was broken {g['breaches']:,} times. "
                f"It was designed to be broken about {round(g['expected'])}.")

    turb = _row(vol, "Turbulent", "Gaussian")
    side = _side(turb) if turb["judged"] else "unjudged"
    if side == "unjudged":
        clause1 = "Turbulent markets had too few expected breaks to judge."
    elif side == "more":
        clause1 = f"In turbulent markets the limit broke at {turb['ratio']:.1f}× its designed rate."
    elif side == "less":
        clause1 = "In turbulent markets the limit broke less often than designed."
    else:
        clause1 = "In turbulent markets its break rate fell within the 95% binomial reference interval."

    fhs_rows = [r for r in vol + corr if r["model"] == "FHS" and r["condition"] != "All conditions"]
    judged = [r for r in fhs_rows if r["judged"]]
    unjudged = len(fhs_rows) - len(judged)
    outside = [(r["condition"], _side(r)) for r in judged if _side(r) != "within"]
    every = "every market condition" if not unjudged else "every market condition with enough expected breaks to judge"
    overall = _side(_row(vol, "All conditions", "FHS"))
    if overall == "within" and not outside:
        clause2 = f"Filtered historical simulation’s breaks fell within the 95% binomial reference intervals in {every}."
    elif overall == "within":
        groups = {}
        for cond, s in outside:
            groups.setdefault(s, []).append(CONDITION_PHRASES.get(cond, cond))
        parts = [f"broke {'more' if s == 'more' else 'less'} often than designed in {_join(c)}" for s, c in groups.items()]
        clause2 = ("Filtered historical simulation’s breaks fell within the 95% binomial reference interval "
                   f"overall, but it {' and '.join(parts)}.")
    else:
        clause2 = (f"Filtered historical simulation broke {'more' if overall == 'more' else 'less'} often than "
                   "designed overall (outside the 95% binomial reference interval).")
    return {"headline": headline, "standfirst": f"{clause1} {clause2} {INDEPENDENCE}",
            "conditions": {"turbulent_gaussian": side, "fhs_overall": overall, "unjudged_cells": unjudged,
                           "fhs_outside": [{"condition": c, "side": s} for c, s in outside]}}
