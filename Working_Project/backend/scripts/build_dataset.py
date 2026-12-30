"""Rebuild the bundled datasets from their public sources.

Usage (needs internet):  python scripts/build_dataset.py
Offline from saved copies: python scripts/build_dataset.py --src FOLDER
Sources
  companies : https://github.com/yc-oss/api  (unofficial mirror of the public Y Combinator directory)
  gdp / population : https://github.com/datasets/gdp , https://github.com/datasets/population
                     (World Bank World Development Indicators, CC BY 4.0)
"""
import argparse, io, json, re
from datetime import date
from pathlib import Path
import pandas as pd

URLS = {
    "companies": "https://raw.githubusercontent.com/yc-oss/api/main/companies/all.json",
    "gdp": "https://raw.githubusercontent.com/datasets/gdp/main/data/gdp.csv",
    "population": "https://raw.githubusercontent.com/datasets/population/main/data/population.csv",
}
FILES = {"companies": "yc-oss_api_main_companies_all.json",
         "gdp": "datasets_gdp_main_data_gdp.csv",
         "population": "datasets_population_main_data_population.csv"}
OUT = Path(__file__).resolve().parents[1] / "data"


def load(key, src):
    if src:
        return (Path(src) / FILES[key]).read_bytes()
    import httpx
    r = httpx.get(URLS[key], timeout=120, follow_redirects=True)
    r.raise_for_status()
    return r.content


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", help="folder with already downloaded raw files")
    src = ap.parse_args().src
    OUT.mkdir(exist_ok=True)
    rows = []
    for c in json.loads(load("companies", src)):
        m = re.search(r"(\d{4})", c.get("batch") or "")
        text = re.sub(r"\s+", " ", (c.get("long_description") or "")).strip()
        rows.append({
            "id": c["id"], "name": c["name"], "one_liner": (c.get("one_liner") or "").strip(),
            "description": text[:1500], "industry": c.get("industry") or "Unspecified",
            "subindustry": c.get("subindustry") or "", "tags": "|".join(c.get("tags") or []),
            "batch": c.get("batch") or "", "year": int(m.group(1)) if m else None,
            "status": c.get("status") or "", "stage": c.get("stage") or "",
            "team_size": c.get("team_size"), "location": c.get("all_locations") or "",
            "regions": "|".join(c.get("regions") or []), "website": c.get("website") or "",
            "url": c.get("url") or "", "top_company": bool(c.get("top_company")),
            "is_hiring": bool(c.get("isHiring")),
        })
    df = pd.DataFrame(rows)
    df = df[(df.one_liner != "") | (df.description != "")]
    df.to_csv(OUT / "companies.csv.gz", index=False)
    gdp = pd.read_csv(io.BytesIO(load("gdp", src))).rename(columns={"Value": "gdp_usd"})
    pop = pd.read_csv(io.BytesIO(load("population", src))).rename(columns={"Value": "population"})
    macro = pop.merge(gdp, how="left", on=["Country Name", "Country Code", "Year"])
    macro = macro[macro.Year >= 2000]
    macro.columns = ["country", "code", "year", "population", "gdp_usd"]
    macro.to_csv(OUT / "macro.csv", index=False)
    meta = {"snapshot_date": date.today().isoformat(), "companies": len(df),
            "year_min": int(df.year.min()), "year_max": int(df.year.max()),
            "macro_last_year": int(macro.year.max()), "sources": URLS}
    (OUT / "dataset_meta.json").write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
