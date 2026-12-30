"""Loads the bundled public datasets and fits the text models once per process."""
import hashlib
import json
import re
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import normalize

from ..config import DATA_DIR, VAR_DIR
from . import lexicons as lx

RECENT = (2024, 2026)    # latest three complete cohort years
PREVIOUS = (2021, 2023)  # the three years before
INDUSTRIES = ["B2B", "Consumer", "Education", "Fintech", "Government", "Healthcare", "Industrials", "Real Estate and Construction"]
MODEL_VERSION = "5"


def make_vectorizer():
    return TfidfVectorizer(sublinear_tf=True, stop_words="english", ngram_range=(1, 2), min_df=2,
                           max_features=60000, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z0-9+#-]{1,}\b")


class Store:
    def __init__(self):
        df = pd.read_csv(DATA_DIR / "companies.csv.gz")
        for c in ["one_liner", "description", "tags", "batch", "status", "stage", "location", "regions", "website", "url", "subindustry", "industry", "name"]:
            df[c] = df[c].fillna("").astype(str)
        df["text"] = (df.one_liner + ". " + df.description).str.strip()
        df["taglist"] = df.tags.str.split("|").map(lambda t: [x for x in t if x])
        self.df = df.reset_index(drop=True)
        self.macro = pd.read_csv(DATA_DIR / "macro.csv")
        self.meta = json.loads((DATA_DIR / "dataset_meta.json").read_text())
        self.countries = sorted(self.macro[self.macro.year == self.macro.year.max()].country.unique())
        self._fit()

    def _fit(self):
        digest = hashlib.md5((DATA_DIR / "companies.csv.gz").read_bytes()).hexdigest()[:10]
        cache = VAR_DIR / f"models_{digest}_{sklearn.__version__}_{MODEL_VERSION}.joblib"
        if cache.exists():
            self.vec, self.X, self.svd, self.L, self.clf, self.crowd_ref, self.seg = joblib.load(cache)
            return
        self.vec = make_vectorizer()
        # retrieval text also contains the directory tags of each company
        self.X = self.vec.fit_transform(self.df.text + " " + self.df.tags.str.replace("|", " "))
        self.svd = TruncatedSVD(n_components=150, random_state=42)
        self.L = normalize(self.svd.fit_transform(self.X))
        labelled = self.df.industry.isin(INDUSTRIES)
        self.clf = LogisticRegression(C=8, max_iter=2000, class_weight="balanced")
        # the classifier sees descriptions only: a user's idea has no tags
        self.clf.fit(self.vec.transform(self.df.text[labelled]), self.df.industry[labelled])
        # reference distribution of "mean similarity to the 10 closest active companies"
        rng = np.random.default_rng(42)
        active = np.where(self.df.status == "Active")[0]
        ref = []
        for i in rng.choice(len(self.df), 800, replace=False):
            s = self.similarity(self.df.text.iloc[i])
            s[i] = -1
            ref.append(np.sort(s[active])[-10:].mean())
        self.crowd_ref = np.sort(ref)
        # which customer segments each company description mentions
        low = self.df.text.str.lower()
        self.seg = {n: low.str.contains(re.sub(r"\((?!\?)", "(?:", v[0]), regex=True).values for n, v in lx.SEGMENTS.items()}
        joblib.dump((self.vec, self.X, self.svd, self.L, self.clf, self.crowd_ref, self.seg), cache)

    def similarity(self, text: str) -> np.ndarray:
        """Blend of word overlap (TF-IDF) and latent topic similarity (LSA)."""
        q = self.vec.transform([text])
        if q.nnz == 0:
            return np.zeros(len(self.df))
        lex = (self.X @ q.T).toarray().ravel()
        lat = self.L @ normalize(self.svd.transform(q)).ravel()
        return 0.5 * lex + 0.5 * np.clip(lat, 0, 1)

    def top(self, text: str, n: int, mask=None):
        s = self.similarity(text)
        if mask is not None:
            s = np.where(mask, s, -1)
        idx = np.argsort(-s)[:n]
        idx = idx[s[idx] > 0]
        return idx, s[idx]


@lru_cache(maxsize=1)
def store() -> Store:
    return Store()
