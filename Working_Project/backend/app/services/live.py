"""Optional live data. Every result says when it was fetched; failures are reported, never replaced by invented data."""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import httpx

from ..config import LIVE_DATA_ENABLED, LIVE_TIMEOUT
from .dataset import store

HN = "https://hn.algolia.com/api/v1/search"
WB = "https://api.worldbank.org/v2/country/{code}/indicator/{ind}"
INDICATORS = {"NY.GDP.MKTP.KD.ZG": "GDP growth (annual %)", "IT.NET.USER.ZS": "Internet users (% of population)", "FP.CPI.TOTL.ZG": "Inflation (annual %)"}


def _get(url, params, transport=None):
    with httpx.Client(timeout=LIVE_TIMEOUT, transport=transport, follow_redirects=True) as c:
        r = c.get(url, params=params)
        r.raise_for_status()
        return r.json()


def discussions(query: str, transport=None) -> list[dict]:
    d = _get(HN, {"query": query, "tags": "story", "hitsPerPage": 6}, transport)
    return [{"title": h["title"], "url": h.get("url") or f"https://news.ycombinator.com/item?id={h['objectID']}", "points": h.get("points") or 0,
             "comments": h.get("num_comments") or 0, "date": (h.get("created_at") or "")[:10]} for h in d.get("hits", []) if h.get("title")]


def indicators(code: str, transport=None) -> list[dict]:
    out = []
    for ind, label in INDICATORS.items():
        d = _get(WB.format(code=code, ind=ind), {"format": "json", "mrnev": 1}, transport)
        if isinstance(d, list) and len(d) > 1 and d[1]:
            out.append({"label": label, "value": round(d[1][0]["value"], 2), "year": d[1][0]["date"]})
    return out


def fetch(query: str, country: str | None, transport=None) -> dict:
    res = {"fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "discussions": None, "indicators": None, "errors": []}
    if not LIVE_DATA_ENABLED:
        res["errors"].append("Live data is switched off (LIVE_DATA_ENABLED=false).")
        return res
    m = store().macro
    code = m[m.country == country].code.iloc[0] if country in set(m.country) else None
    q = re.sub(r"[^\w\s-]", " ", query)[:80]
    with ThreadPoolExecutor(2) as ex:
        jobs = {"discussions": ex.submit(discussions, q, transport)}
        if code:
            jobs["indicators"] = ex.submit(indicators, code, transport)
        for k, j in jobs.items():
            try:
                res[k] = j.result()
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
                src = "Hacker News search" if k == "discussions" else "World Bank API"
                res["errors"].append(f"{src} could not be reached ({type(e).__name__}).")
    return res
