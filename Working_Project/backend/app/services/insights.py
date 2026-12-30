"""Rule-based insight writer. It only restates evidence that earlier stages computed, so it also works with no LLM."""
from . import lexicons as lx


def _i(text, source):
    return {"text": text, "source": source}


def swot(ctx) -> dict:
    p, nb, ind, comp, sc = ctx["profile"], ctx["neighbourhood"], ctx["industry"], ctx["competitors"], ctx["score"]
    S, W, O, T = [], [], [], []
    val = {c["name"]: c for q in sc["parameters"] for c in q["components"]}
    gaps = [g["term"] for g in comp["gap"] if g["gap"]]
    if p["differentiator"]: S.append(_i("A differentiator is stated: " + p["differentiator"][0], "Your description"))
    if p["checks"]["Problem"] and p["checks"]["Target customer"]: S.append(_i(f"The idea targets a specific group ({p['segments'][0]['name'].lower()}) with a named problem.", "Your description"))
    if val["Recurring revenue"]["value"] == 1: S.append(_i(f"Recurring revenue through {', '.join(p['revenue_models']).lower()}.", "Your description"))
    if val["Delivery model"]["value"] >= .75: S.append(_i(f"A {p['delivery'].lower()} model can grow without costs rising at the same rate.", "Rule"))
    if val["Technical team"]["value"] == 1: S.append(_i("A technical team member is already in place.", "Your inputs"))
    if (val["Runway"]["value"] or 0) >= .66: S.append(_i(val["Runway"]["reason"], "Your inputs"))
    if len(S) < 2: S.append(_i(f"Strongest scoring area is {sc['strongest'].lower()}.", "Score"))
    for m in p["missing"][:3]: W.append(_i(f"The description does not cover: {m.lower()}.", "Your description"))
    if val["Technical team"]["value"] is not None and val["Technical team"]["value"] < .5: W.append(_i("No technical person is on the team yet.", "Your inputs"))
    if val["Build complexity"]["value"] < .6: W.append(_i("The product combines several demanding technologies: " + ", ".join(p["technologies"]) + ".", "Rule"))
    if val["Runway"]["value"] is not None and val["Runway"]["value"] < .66: W.append(_i(val["Runway"]["reason"], "Your inputs"))
    if val["Capital needed"]["value"] < .6: W.append(_i(val["Capital needed"]["reason"], "Rule"))
    if len(W) < 2: W.append(_i(f"Lowest scoring area is {sc['weakest'].lower()} ({min(q['score'] for q in sc['parameters']):g} of 100).", "Score"))
    if nb["momentum"] > 1.05: O.append(_i(f"Interest is rising: {nb['recent_share']}% of similar companies started in 2024-2026, compared with {nb['base_recent_share']}% overall.", "Dataset"))
    for t in ctx["rising"][:2]: O.append(_i(f"'{t['tag']}' is growing within {ind['industry']}: {t['recent_share']}% of new companies in 2024-2026, up from {t['previous_share']}%.", "Dataset") if t["lift"] > 1 else _i(f"'{t['tag']}' is a common theme in {ind['industry']}.", "Dataset"))
    if gaps: O.append(_i("Few close competitors mention: " + ", ".join(gaps[:4]) + ".", "Dataset"))
    adj = [s for s in ctx["segments"] if not s["stated"]]
    if adj: O.append(_i(f"Similar companies also serve {adj[0]['name'].lower()} ({adj[0]['coverage']}% of them), a possible second market.", "Dataset"))
    names = [c["name"] for c in comp["items"] if c["status"] != "Inactive"][:3]
    if names: T.append(_i(f"Close existing companies include {', '.join(names)}.", "Dataset"))
    if comp["crowding"] >= 60: T.append(_i(f"Crowded space: active companies are closer to this idea than to {comp['crowding']}% of companies in the dataset.", "Dataset"))
    if nb["momentum"] < .95: T.append(_i(f"Fewer new companies are entering: {nb['recent_share']}% of similar companies are from 2024-2026, compared with {nb['base_recent_share']}% overall.", "Dataset"))
    T.append(_i(f"About {100 - nb['survival']:.0f}% of similar companies from 2021 or earlier are now inactive (smoothed).", "Dataset"))
    if val["Regulatory exposure"]["value"] < 1: T.append(_i(val["Regulatory exposure"]["reason"], "Rule"))
    return {"strengths": S[:5], "weaknesses": W[:5], "opportunities": O[:5], "threats": T[:5]}


def risks(ctx) -> list[dict]:
    q = {x["key"]: x for x in ctx["score"]["parameters"]}
    val = {c["name"]: c for x in ctx["score"]["parameters"] for c in x["components"]}
    lvl = lambda s: "High" if s < 45 else "Medium" if s < 65 else "Low"
    reg = val["Regulatory exposure"]
    return [
        {"name": "Market risk", "level": lvl(q["market_demand"]["score"]), "score": q["market_demand"]["score"], "why": val["Momentum of similar companies"]["reason"], "action": "Interview 15 to 20 target customers and ask what they pay for today."},
        {"name": "Competition risk", "level": lvl(q["competition"]["score"]), "score": q["competition"]["score"], "why": val["Room in the market"]["reason"], "action": "Pick one customer group the closest companies ignore and serve it first."},
        {"name": "Financial risk", "level": lvl(q["financial"]["score"]), "score": q["financial"]["score"], "why": val["Runway"]["reason"], "action": "Track monthly cost against cash and set a date to decide on funding."},
        {"name": "Technical risk", "level": lvl(q["technical"]["score"]), "score": q["technical"]["score"], "why": val["Build complexity"]["reason"], "action": "Prove the hardest technical part with a small prototype first."},
        {"name": "Regulatory risk", "level": lvl(100 * reg["value"]), "score": round(100 * reg["value"], 1), "why": reg["reason"], "action": "Get professional advice on licences, contracts and personal data."},
        {"name": "Business survival risk", "level": lvl(100 * val["Survival of similar companies"]["value"]), "score": round(100 * val["Survival of similar companies"]["value"], 1), "why": val["Survival of similar companies"]["reason"], "action": "Review why similar inactive companies stopped."},
    ]


MODELS = [
    # name, summary, preferred delivery types, trigger revenue model, buyer type
    ("Subscription (SaaS)", "Customers pay a fixed amount every month or year.", {"Software"}, "Subscription", "B2B"),
    ("Freemium", "A free plan brings users in, paid plans add features.", {"Software"}, "Freemium", "B2C"),
    ("Marketplace commission", "Take a percentage of each transaction between two sides.", {"Marketplace"}, "Commission", "Any"),
    ("Usage-based pricing", "Customers pay for what they use, such as per call, scan or order.", {"Software"}, "Usage-based", "B2B"),
    ("Product sale plus service plan", "Sell the product once, then charge for support, data or supplies.", {"Physical product / hardware"}, "One-time sale", "Any"),
    ("Pay per service", "Charge for each job or visit, with packages for repeat customers.", {"On-ground service"}, "One-time sale", "B2C"),
    ("Licensing to businesses", "Larger companies pay to use the product under their own brand.", {"Software", "Physical product / hardware"}, "Licensing", "B2B"),
    ("Advertising and partnerships", "Free for users, partners pay to reach them. Needs a large audience.", {"Software"}, "Advertising", "B2C"),
]


def _cap(t):
    return t[:1].upper() + t[1:]


def business_models(profile) -> list[dict]:
    buyer = profile["segments"][0]["type"] if profile["segments"] else "Any"
    out = []
    for name, desc, deliv, trig, who in MODELS:
        fit, why = 20, []
        if profile["delivery"] in deliv: fit += 35; why.append(f"suits a {profile['delivery'].lower()} model")
        if trig in profile["revenue_models"]: fit += 35; why.append("matches the revenue model you described")
        if who in ("Any", buyer): fit += 10; why.append(f"common for {buyer} customers" if who == buyer else "works for businesses and consumers")
        out.append({"name": name, "description": desc, "fit": fit, "why": _cap("; ".join(why)) + "." if why else "Possible, but nothing in the description points to it."})
    return sorted(out, key=lambda x: -x["fit"])[:4]


def canvas(ctx) -> list[dict]:
    p, seg = ctx["profile"], ctx["segments"]
    bm = ctx["business_models"][0]["name"]
    need = seg[0]["needs"] if seg else ["Ease of use", "Fair pricing"]
    b2b = bool(seg) and seg[0]["type"] == "B2B"
    return [
        {"block": "Customer segments", "items": [s["name"] for s in seg[:3]] or ["Not stated yet"]},
        {"block": "Value proposition", "items": (p["solution"] or p["differentiator"] or ["Not stated yet"])[:1]},
        {"block": "Channels", "items": ["Direct sales and referrals", "Industry associations"] if b2b else ["App stores and search", "Community and referrals"]},
        {"block": "Customer relationships", "items": ["Guided onboarding", "Named support contact"] if b2b else ["Self-service", "In-app support"]},
        {"block": "Revenue streams", "items": p["revenue_models"] or [f"Suggested: {bm}"]},
        {"block": "Key activities", "items": ["Product development", "Customer support", f"Meeting needs: {need[0].lower()}"]},
        {"block": "Key resources", "items": p["technologies"][:3] or ["Team", "Customer data"]},
        {"block": "Key partners", "items": ["Technology providers", "Distribution partners"]},
        {"block": "Cost structure", "items": [ctx["score"]["parameters"][2]["components"][1]["reason"], "People, hosting and marketing"]},
    ]


def action_plan(ctx) -> list[dict]:
    tips = ctx["score"]["improvements"]
    seg = ctx["segments"][0]["name"].lower() if ctx["segments"] else "target customers"
    comp = [c["name"] for c in ctx["competitors"]["items"] if c["status"] != "Inactive"][:3]
    steps = [
        {"when": "Week 1", "title": "Close the biggest gap", "detail": tips[0]["action"] if tips else "Write a one-page plan with problem, customer, price and channel."},
        {"when": "Weeks 1-2", "title": "Talk to customers", "detail": f"Interview 15 to 20 {seg}. Ask how they handle the problem now and what it costs them."},
        {"when": "Week 3", "title": "Study the competition", "detail": f"Try the products of {', '.join(comp)}. Note price, onboarding and complaints." if comp else "List the workarounds customers use today."},
        {"when": "Weeks 4-8", "title": "Build the smallest useful version", "detail": "Build only what is needed to solve the main problem for five pilot customers."},
        {"when": "Weeks 9-12", "title": "Test willingness to pay", "detail": "Charge pilot customers, even at a discount, and measure how many stay."},
    ]
    if len(tips) > 1:
        steps.insert(3, {"when": "Week 4", "title": f"Improve {tips[1]['parameter'].lower()}", "detail": tips[1]["action"]})
    return steps


def financials(inp) -> dict:
    """Arithmetic on the user's own figures only."""
    b, m, p, c = (inp.get(k) for k in ("budget", "monthly_cost", "price_monthly", "customers_year1"))
    out = {"currency": inp.get("currency") or "INR", "inputs": {"budget": b, "monthly_cost": m, "price_monthly": p, "customers_year1": c}, "projection": [],
           "runway_months": round(b / m, 1) if b and m else None, "break_even_customers": -(-m // p) if m and p else None,
           "missing": [n for n, v in (("starting budget", b), ("monthly cost", m), ("monthly price", p), ("year-one customers", c)) if not v]}
    if not out["missing"]:
        cash = b
        for k in range(1, 13):
            rev = p * c * k / 12
            cash += rev - m
            out["projection"].append({"month": k, "revenue": round(rev), "cost": round(m), "cash": round(cash)})
        out["lowest_cash"] = min(x["cash"] for x in out["projection"])
        out["assumption"] = "Customers grow in a straight line from zero to the year-one figure. Taxes, one-off costs and customer losses are not included."
    return out


def narrative(ctx) -> dict:
    p, nb, ind, comp, sc = ctx["profile"], ctx["neighbourhood"], ctx["industry"], ctx["competitors"], ctx["score"]
    seg = ctx["segments"][0]["name"].lower() if ctx["segments"] else "a customer group that is not specified yet"
    top = [c["name"] for c in comp["items"] if c["status"] != "Inactive"][:3]
    summary = (f"{ctx['title']} is a {ind['industry']} idea aimed at {seg}. {(p['solution'] or [''])[0]} "
               f"It scores {sc['overall']:g} out of 100 ({sc['band'].lower()}). {sc['strongest']} is the strongest area and {sc['weakest'].lower()} is the weakest. "
               + (f"The closest companies found are {', '.join(top)}. " if top else "No close company was found in the dataset. ")
               + f"{nb['survival']}% of comparable older companies are still operating or were acquired.")
    bottom = {"Strong": "The evidence supports moving to customer tests now.", "Promising": "Worth pursuing once the weakest area is addressed.",
              "Needs work": "Refine the idea before spending money on development.", "High risk": "Rework the concept before going further."}[sc["band"]]
    ins = [_i(f"{ind['industry']} accounted for {ind['recent_share']}% of new companies in 2024-2026, against {ind['previous_share']}% in 2021-2023.", "Dataset"),
           _i(f"Among similar companies, {nb['recent_share']}% started in 2024-2026 (dataset average {nb['base_recent_share']}%).", "Dataset"),
           _i(f"Of {ind['industry']} companies from 2021 or earlier, {ind['exit_rate_mature']}% were acquired or listed and {ind['inactive_rate_mature']}% are inactive.", "Dataset")]
    if ctx["rising"]:
        ins.append(_i("Fastest-growing themes in this industry: " + ", ".join(t["tag"] for t in ctx["rising"][:4]) + ".", "Dataset"))
    needs = []
    for s in ctx["segments"][:3]:
        needs += [_i(f"{s['name']}: {n.lower()}", "Rule") for n in s["needs"][:2]]
    recs = [_i(t["action"] + f" This could add up to {t['max_gain']:g} points.", "Score") for t in sc["improvements"][:5]]
    return {"summary": " ".join(summary.split()), "bottom_line": bottom, "market_insights": ins, "customer_needs": needs, "recommendations": recs}
