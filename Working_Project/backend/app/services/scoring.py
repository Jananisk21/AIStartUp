"""Feasibility score: six parameters, each built from named components that can be inspected.

parameter = 100 * sum(w_i * v_i) / sum(w_i)   over the components whose value is known
overall   = sum(W_p * parameter_p) / sum(W_p), limited to 44 when neither a problem nor a customer is stated
coverage  = share of component weight that was known, reported beside the score
"""
import math
import re

from . import lexicons as lx

WEIGHTS = {"market_demand": 0.20, "competition": 0.15, "financial": 0.20, "technical": 0.15, "scalability": 0.15, "risk": 0.15}
LABELS = {"market_demand": "Market demand", "competition": "Competition", "financial": "Financial readiness", "technical": "Technical feasibility",
          "scalability": "Scalability", "risk": "Risk safety"}
BANDS = [(75, "Strong"), (60, "Promising"), (45, "Needs work"), (0, "High risk")]


CAP = 44.0  # an idea that names neither a problem nor a customer cannot leave the lowest band


def band(score: float) -> str:
    return next(n for t, n in BANDS if score >= t)


def ratio_score(r: float, k: float = 1.5) -> float:
    """Maps a ratio to 0-1 so that 1x gives 0.5, 2x about 0.74 and 0.5x about 0.26."""
    return r ** k / (1 + r ** k) if r and r > 0 else 0.0


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def _c(name, value, weight, reason, tip=None, source="Dataset"):
    return {"name": name, "value": None if value is None else round(clamp(value), 3), "weight": weight, "reason": reason, "tip": tip, "source": source}


def components(text, profile, ind, nb, comp, inp) -> dict[str, list[dict]]:
    low = text.lower()
    g = lambda k: inp.get(k)
    P = {}
    r = ind.get("share_ratio")
    P["market_demand"] = [
        _c("Momentum of similar companies", ratio_score(nb["momentum"]), .40,
           f"{nb['recent_share']}% of the {nb['size']} most similar companies started in 2024-2026, against {nb['base_recent_share']}% across the dataset.",
           "Look at the fastest-growing themes in this industry and test whether one fits your idea."),
        _c("Industry trend", ratio_score(r) if r else None, .30,
           f"{ind['industry']} made up {ind['recent_share']}% of new companies in 2024-2026 and {ind['previous_share']}% in 2021-2023.",
           "Consider a neighbouring industry or a niche that is still growing."),
        _c("Clear problem and customer", .5 * profile["checks"]["Problem"] + .5 * profile["checks"]["Target customer"], .30,
           "The description " + ("states a problem and a specific customer." if profile["checks"]["Problem"] and profile["checks"]["Target customer"] else "is missing: " + ", ".join(k.lower() for k in ("Problem", "Target customer") if not profile["checks"][k]) + "."),
           "Name one specific customer group and the exact problem they have today.", "Your description"),
    ]
    P["competition"] = [
        _c("Room in the market", 1 - comp["crowding"] / 100, .60,
           f"Active companies sit closer to this idea than they do to {comp['crowding']}% of the companies in the dataset.",
           "Narrow the first market to a customer group the closest companies do not serve."),
        _c("Distinct features", comp["uniqueness"] / 100, .40,
           f"{sum(x['gap'] for x in comp['gap'])} of your {len(comp['gap'])} key terms appear in a quarter or fewer of the closest active companies.",
           "Lead with the features that few competitors mention."),
    ]
    budget, burn, price, custs = g("budget"), g("monthly_cost"), g("price_monthly"), g("customers_year1")
    runway = budget / burn if budget and burn else None
    be = burn / price if burn and price else None
    cap = "High" if re.search(lx.CAPITAL["High"], low) else "Medium" if re.search(lx.CAPITAL["Medium"], low) else "Low"
    P["financial"] = [
        _c("Revenue model", 1.0 if set(profile["revenue_models"]) & lx.RECURRING else .75 if profile["revenue_models"] else .15, .25,
           "Revenue model found: " + ", ".join(profile["revenue_models"]) + "." if profile["revenue_models"] else "No revenue model is described.",
           "State how you will charge, how often and roughly how much.", "Your description"),
        _c("Capital needed", {"Low": .9, "Medium": .55, "High": .25}[cap], .25, f"{cap} capital intensity, judged from the activities you describe.",
           "Start with a version that avoids inventory, vehicles or custom hardware.", "Rule"),
        _c("Runway", runway / 18 if runway is not None else None, .25,
           f"Your budget covers {runway:.1f} months at the planned monthly cost (18 months or more scores full marks)." if runway is not None else "Add a budget and monthly cost to score this.",
           "Cut the monthly cost or raise the budget so that it covers at least 12 to 18 months.", "Your inputs"),
        _c("Break-even reach", (custs / be) if be and custs else None, .25,
           f"You need {math.ceil(be):,} paying customers a month to cover costs and expect {int(custs):,} in year one." if be and custs else "Add a price, monthly cost and year-one customers to score this.",
           "Raise the price, cut fixed costs or plan a stronger sales channel.", "Your inputs"),
    ]
    load = sum(lx.TECHNOLOGIES[t][1] for t in profile["technologies"])
    stage = g("stage")
    tech = g("technical_team")
    P["technical"] = [
        _c("Build complexity", 1 - load, .50, "Technologies found: " + (", ".join(profile["technologies"]) or "none") + ".",
           "Ship a first version with fewer technologies, using ready-made services where possible.", "Rule"),
        _c("Technical team", None if tech is None else 1.0 if tech else .3, .30,
           "Not provided." if tech is None else "A technical co-founder or developer is on the team." if tech else "No technical person is on the team yet.",
           "Find a technical co-founder or a trusted development partner before building.", "Your inputs"),
        _c("Progress so far", {"idea": .35, "prototype": .65, "mvp": .85, "revenue": 1.0}.get(stage), .20,
           f"Current stage: {stage}." if stage else "Not provided.", "Build a clickable prototype and test it with five to ten target customers.", "Your inputs"),
    ]
    deliv = lx.DELIVERY.get(profile["delivery"], (None, .55))[1]
    P["scalability"] = [
        _c("Delivery model", deliv, .50, f"Delivery model: {profile['delivery'].lower()}.", "Move as much of the service as possible into software or a partner network.", "Rule"),
        _c("Recurring revenue", 1.0 if set(profile["revenue_models"]) & lx.RECURRING else .4, .25,
           "Revenue repeats without a new sale each time." if set(profile["revenue_models"]) & lx.RECURRING else "No recurring revenue is described.",
           "Add a subscription, usage fee or maintenance plan.", "Your description"),
        _c("Reachable markets", 1.0 if "Global" in profile["geographies"] or len(profile["geographies"]) > 1 else .6, .25,
           "Markets mentioned: " + (", ".join(profile["geographies"]) or "none") + ".", "Plan which second city, state or country comes after the first.", "Your description"),
    ]
    regs = [(n, v[1]) for n, v in lx.REGULATED.items() if re.search(v[0], low)]
    P["risk"] = [
        _c("Survival of similar companies", clamp((nb["survival"] - 40) / 50), .45,
           f"{nb['survival']}% of similar companies from 2021 or earlier are still active or were acquired (dataset average {nb['base_survival']}%). The value is smoothed because only {nb['mature_count']} matched.",
           "Study the inactive companies on the competitor page and write down why they may have stopped."),
        _c("Regulatory exposure", 1 - min(1, sum(v for _, v in regs)), .30,
           "Regulated areas found: " + (", ".join(n for n, _ in regs) or "none") + ".", "Speak to a qualified adviser about licences and data rules before launch.", "Rule"),
        _c("Completeness of the plan", profile["completeness"] / 100, .25, f"{6 - len(profile['missing'])} of 6 essential plan elements were found.",
           "Fill in the missing elements: " + (", ".join(m.lower() for m in profile["missing"]) or "none") + ".", "Your description"),
    ]
    return P


def aggregate(P: dict, weights: dict | None = None) -> dict:
    W = weights or WEIGHTS
    params, tot, cov = [], 0.0, 0.0
    ws = sum(W.values()) or 1
    for key, comps in P.items():
        known = [c for c in comps if c["value"] is not None]
        kw = sum(c["weight"] for c in known)
        s = 100 * sum(c["weight"] * c["value"] for c in known) / kw if kw else 50.0
        params.append({"key": key, "label": LABELS[key], "score": round(s, 1), "weight": round(W[key] / ws, 3), "coverage": round(kw, 2), "components": comps})
        tot += W[key] / ws * s
        cov += W[key] / ws * kw
    ranked = sorted(params, key=lambda p: -p["score"])
    tips = []
    for p in params:
        for c in p["components"]:
            if c["value"] is None or c["value"] >= .7 or not c["tip"]:
                continue
            gain = p["weight"] * c["weight"] / p["coverage"] * (1 - c["value"]) * 100
            tips.append({"parameter": p["label"], "component": c["name"], "action": c["tip"], "max_gain": round(gain, 1)})
    tips.sort(key=lambda t: -t["max_gain"])
    basics = next((c for c in P.get("market_demand", []) if c["name"] == "Clear problem and customer"), None)
    capped = bool(basics) and basics["value"] == 0 and tot > CAP
    overall = round(min(tot, CAP) if capped else tot, 1)
    return {"overall": overall, "band": band(overall), "coverage": round(100 * cov), "capped": capped, "parameters": params,
            "strongest": ranked[0]["label"], "weakest": ranked[-1]["label"], "improvements": tips[:6],
            "explanation": f"The score of {overall:g} is a weighted average of six parameters. {ranked[0]['label']} helps most ({ranked[0]['score']:g}) and {ranked[-1]['label'].lower()} holds it back most ({ranked[-1]['score']:g}). "
                           + (f"The score is limited to {CAP:g} because the description names neither a problem nor a specific customer. " if capped else "")
                           + f"{round(100 * cov)}% of the scoring inputs were available."}
