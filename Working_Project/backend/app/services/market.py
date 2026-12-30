"""Market intelligence computed from the bundled datasets. Every figure returned here is a count or ratio over real rows."""
import re
from collections import Counter

import numpy as np
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD

from . import lexicons as lx
from .dataset import PREVIOUS, RECENT, store


def _span(df, years):
    return df[df.year.between(*years)]


def _share(part, whole):
    return len(part) / len(whole) if len(whole) else 0.0


def industry_stats(industry: str) -> dict:
    df = store().df
    d = df[df.industry == industry]
    y = df[df.year.between(2012, 2026)].groupby("year").size()
    yi = d[d.year.between(2012, 2026)].groupby("year").size()
    trend = [{"year": int(k), "companies": int(yi.get(k, 0)), "share": round(100 * yi.get(k, 0) / v, 1)} for k, v in y.items()]
    r, p = _share(_span(d, RECENT), _span(df, RECENT)), _share(_span(d, PREVIOUS), _span(df, PREVIOUS))
    status = d.status.value_counts()
    mature = d[d.year <= 2021]
    return {
        "industry": industry, "companies": len(d), "trend": trend,
        "recent_share": round(100 * r, 1), "previous_share": round(100 * p, 1),
        "share_ratio": round(r / p, 2) if p else None,
        "status": [{"name": k, "value": int(v)} for k, v in status.items()],
        "active_rate": round(100 * (d.status == "Active").mean(), 1),
        "exit_rate_mature": round(100 * mature.status.isin(["Acquired", "Public"]).mean(), 1),
        "inactive_rate_mature": round(100 * (mature.status == "Inactive").mean(), 1),
        "median_team": float(d.team_size.median()) if d.team_size.notna().any() else None,
        "hiring_rate": round(100 * d.is_hiring.mean(), 1),
        "recent_years": list(RECENT), "previous_years": list(PREVIOUS),
    }


def rising_tags(industry: str, n: int = 8, min_recent: int = 8) -> list[dict]:
    """Directory tags whose share of the industry's new companies grew most between the two periods."""
    df = store().df
    d = df[df.industry == industry]
    a, b = _span(d, RECENT), _span(d, PREVIOUS)
    ca, cb = Counter(t for x in a.taglist for t in set(x)), Counter(t for x in b.taglist for t in set(x))
    out = []
    for t, k in ca.items():
        if k < min_recent or t == industry:
            continue
        ra, rb = (k + 1) / (len(a) + 2), (cb[t] + 1) / (len(b) + 2)
        out.append({"tag": t, "recent": k, "previous": cb[t], "recent_share": round(100 * k / len(a), 1),
                    "previous_share": round(100 * cb[t] / max(len(b), 1), 1), "lift": round(ra / rb, 2)})
    return sorted(out, key=lambda x: -x["lift"])[:n]


def neighbourhood(text: str, n: int = 60) -> dict:
    """What happened to the companies most similar to this idea."""
    st = store()
    idx, sim = st.top(text, n)
    d = st.df.iloc[idx]
    base_recent = _share(_span(st.df, RECENT), st.df)
    recent = _share(_span(d, RECENT), d)
    mature = d[d.year <= 2021]
    base_m = st.df[st.df.year <= 2021]
    base_alive = 1 - (base_m.status == "Inactive").mean()
    alive = ((mature.status != "Inactive").sum() + 10 * base_alive) / (len(mature) + 10)  # shrunk towards the base rate
    regions = Counter(r for x in d.regions for r in x.split("|") if r and "emote" not in r and r != "Unspecified")
    return {
        "size": len(d), "recent_share": round(100 * recent, 1), "base_recent_share": round(100 * base_recent, 1),
        "momentum": round(recent / base_recent, 2), "mature_count": len(mature),
        "survival": round(100 * alive, 1), "base_survival": round(100 * base_alive, 1),
        "status": [{"name": k, "value": int(v)} for k, v in d.status.value_counts().items()],
        "regions": [{"name": k, "value": v} for k, v in regions.most_common(6)],
        "mean_similarity": round(float(sim.mean()), 3) if len(sim) else 0,
        "_idx": idx, "_sim": sim,
    }


STOP_TERMS = {"founded", "team", "help", "platform", "use", "using", "make", "customers", "people", "company", "companies", "way", "new", "users", "building", "software"}


def niches(idx, k: int = 4) -> dict:
    """K-means over the similar companies: which sub-markets surround the idea."""
    st = store()
    if len(idx) < 12:
        return {"clusters": [], "points": []}
    X = st.X[idx]
    lab = KMeans(n_clusters=k, n_init=10, random_state=42).fit_predict(st.L[idx])
    xy = TruncatedSVD(n_components=3, random_state=42).fit_transform(X)[:, 1:3]
    names = st.vec.get_feature_names_out()
    clusters, used = [], set()
    glob = np.asarray(X.mean(axis=0)).ravel()
    for c in range(k):
        m = lab == c
        w = np.asarray(X[m].mean(axis=0)).ravel()
        terms = []
        for j in np.argsort(-(2 * w - glob)):
            t = names[j]
            if any(x in STOP_TERMS for x in t.split()) or any(t in u or u in t for u in terms) or t in used:
                continue
            terms.append(t)
            if len(terms) == 3:
                break
        used.update(terms)
        d = st.df.iloc[np.asarray(idx)[m]]
        clusters.append({"id": c, "label": ", ".join(terms), "companies": int(m.sum()),
                         "active_rate": round(100 * (d.status == "Active").mean()), "examples": d.name.head(3).tolist()})
    pts = [{"name": st.df.name[i], "cluster": int(l), "x": round(float(a), 3), "y": round(float(b), 3), "status": st.df.status[i]}
           for i, l, (a, b) in zip(idx, lab, xy)]
    return {"clusters": sorted(clusters, key=lambda c: -c["companies"]), "points": pts}


def customer_segments(profile: dict, idx) -> list[dict]:
    """Segments named in the idea plus segments that similar companies serve."""
    d = store().df.iloc[idx]
    n = max(len(d), 1)
    stated = {s["name"] for s in profile["segments"]}
    rows = []
    for name, (_, typ, needs) in lx.SEGMENTS.items():
        if name == "General consumers" and name not in stated:
            continue
        hits = d[store().seg[name][idx]]
        if name not in stated and len(hits) < max(4, 0.08 * n):
            continue
        rows.append({"name": name, "type": typ, "stated": name in stated, "similar_companies": len(hits),
                     "coverage": round(100 * len(hits) / n), "active_rate": round(100 * (hits.status == "Active").mean()) if len(hits) else None,
                     "needs": needs, "examples": hits.name.head(3).tolist(),
                     "priority": "Primary" if name in stated else "Adjacent"})
    rows.sort(key=lambda r: (not r["stated"], -r["similar_companies"]))
    return rows[:6]


CUE = re.compile(r"\b(struggl\w*|spend\w* (?:hours|days|weeks)|manually|wast(?:e|ed|ing)|painful|time-consuming|frustrat\w+|lack of|inefficien\w+|error-prone|fragmented|too expensive|outdated|manual (?:work|process\w*|entry|data)|difficult to|hard to|hours (?:a|per|every|each) (?:day|week)|no (?:easy|simple|good) way|lose \w+|don't have (?:access|time)|opaque|nightmare)\b", re.I)


# sentences that sell a product or tell company history are not customer problems
PITCH = re.compile(r"\b(we|our|us|founded|launched|joining|yc|batch|allows?|helps?|enables?|replaces?|reducing|reduces|without|with \w+ tools|streamlines?|turns?|democrati\w+|disrupt|is building|provides|powered)\b", re.I)


def problem_sentences(idx, n: int = 5) -> list[dict]:
    """Customer problems quoted from the public descriptions of real companies. Plain problem statements come first."""
    st, plain, pitch = store(), [], []
    for i in idx:
        cands = [s.strip() for s in re.split(r"(?<=[.!?])\s+", st.df.description[i]) if CUE.search(s) and 45 < len(s) < 190]
        good = [s for s in cands if not PITCH.search(s)]
        for pool, dst in ((good, plain), (cands, pitch)):
            if pool:
                y = st.df.year[i]
                dst.append({"plain": dst is plain, "text": pool[0], "row": int(i), "company": st.df.name[i], "url": st.df.url[i], "year": int(y) if y == y else None})
                break
        if len(plain) >= n:
            break
    return (plain + pitch)[:n]


def macro(country: str) -> dict | None:
    m = store().macro
    d = m[m.country == country].sort_values("year")
    if d.empty:
        return None
    g = d.dropna(subset=["gdp_usd"])
    last = d.iloc[-1]
    out = {"country": country, "population": int(last.population), "population_year": int(last.year),
           "series": [{"year": int(r.year), "gdp_bn": round(r.gdp_usd / 1e9, 1)} for r in g[g.year >= 2010].itertuples()]}
    if len(g) > 5:
        a, b = g.iloc[-6], g.iloc[-1]
        out |= {"gdp_usd": float(b.gdp_usd), "gdp_year": int(b.year), "gdp_per_capita": round(b.gdp_usd / b.population),
                "gdp_cagr5": round(100 * ((b.gdp_usd / a.gdp_usd) ** (1 / (b.year - a.year)) - 1), 1)}
    return out


def market_size(country: str | None, target_pct, reach_pct, share_pct, annual_price, target_count=None) -> dict:
    """Bottom-up TAM / SAM / SOM. The base is a customer count entered by the user (useful for B2B) or a share of the
    World Bank population. Every percentage, count and price is the user's assumption."""
    res = {"country": country, "inputs": {"target_pct": target_pct, "reach_pct": reach_pct, "share_pct": share_pct, "annual_price": annual_price, "target_count": target_count},
           "tam": None, "sam": None, "som": None, "missing": []}
    m = macro(country) if country else None
    if not target_count:
        if not m:
            res["missing"].append("country")
        if not target_pct:
            res["missing"].append("share of people who fit the target customer, or a customer count")
    for k, label in (("reach_pct", "share you can serve"), ("share_pct", "share you can win"), ("annual_price", "price per customer")):
        if not res["inputs"][k]:
            res["missing"].append(label)
    if target_count:
        c = target_count
    elif m and target_pct:
        res["population"], res["population_year"] = m["population"], m["population_year"]
        c = m["population"] * target_pct / 100
    else:
        return res
    price = annual_price or None
    mk = lambda n: {"customers": round(n), "value": round(n * price) if price else None}
    res["tam"] = mk(c)
    if reach_pct:
        res["sam"] = mk(c * reach_pct / 100)
        if share_pct:
            res["som"] = mk(c * reach_pct / 100 * share_pct / 100)
    return res
