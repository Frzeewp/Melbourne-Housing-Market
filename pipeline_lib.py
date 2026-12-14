"""Custom pipeline code copied unchanged from Datascape.ipynb (cell 9)."""
import sys

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

SEED = 42

NUM_FEATURES = ["Rooms", "Bathroom", "Car", "Landsize", "BuildingArea", "YearBuilt",
                "Distance", "Propertycount", "Lat", "Long"]

CAT_FEATURES = ["Type", "Regionname"]

FEATURES = NUM_FEATURES + CAT_FEATURES

LOOKUP_COLS = ["Distance", "Propertycount", "Lat", "Long"]

TYPE_IMPUTE_COLS = ["BuildingArea", "Landsize", "YearBuilt", "Bathroom"]

USER_FIELDS = ["Bathroom", "Car", "Landsize", "BuildingArea", "YearBuilt"]

RENAME = {"Lattitude": "Lat", "Longtitude": "Long"}

def apply_validity_rules(df, report=None):
    """Return a copy of df where invalid cells are NaN. If report (dict) is given, it receives the count per column."""
    out = df.copy()

    def mark(col, mask):
        mask = mask & out[col].notna()
        if report is not None:
            report[col] = report.get(col, 0) + int(mask.sum())
        out.loc[mask, col] = np.nan

    if "YearBuilt" in out:
        mark("YearBuilt", (out["YearBuilt"] < 1800) | (out["YearBuilt"] > 2018))
    if "Landsize" in out:
        mark("Landsize", out["Landsize"] > 50000)
    if "BuildingArea" in out:
        ba = out["BuildingArea"]
        bad = (ba > 2000) | (ba == 0) | (ba < 15)
        if "Type" in out and "Landsize" in out:
            bad = bad | ((out["Type"] == "h") & (out["Landsize"] > 0) & (ba > 2 * out["Landsize"]))
        mark("BuildingArea", bad)
    if "Bathroom" in out:
        mark("Bathroom", (out["Bathroom"] == 0) | (out["Bathroom"] > 8))
    if "Car" in out:
        mark("Car", out["Car"] > 10)
    return out

def _prepare(X):
    """Rename columns, force numeric dtypes, apply validity rules. Works for training data and for one app row."""
    X = pd.DataFrame(X).rename(columns=RENAME).copy()
    for col in NUM_FEATURES:
        if col in X.columns:
            X[col] = pd.to_numeric(X[col], errors="coerce")
    for col in ["Suburb", "Type", "Regionname"]:
        if col in X.columns:
            X[col] = X[col].replace("", np.nan)
    return apply_validity_rules(X)

class SuburbLookupImputer(BaseEstimator, TransformerMixin):
    """Learns all medians and the suburb lookup in fit(), outputs the 12 model features in transform().

    Mode A (training / CV): Distance, Lat, Long, Propertycount are in the input -> only missing values are filled.
    Mode B (web app): those columns are absent -> they are filled from the suburb lookup, and an unseen suburb
    falls back to the Regionname medians (the user must pick a Regionname).
    impute="suburb_type": optional fields filled by Suburb x Type median -> Type median -> global median.
    impute=None: optional fields (Bathroom, Car, Landsize, BuildingArea, YearBuilt) stay NaN (tree models).
    If the input has a Date column it is used only to find the latest Distance per suburb; it is never a feature.
    """

    def __init__(self, impute="suburb_type"):
        self.impute = impute

    def fit(self, X, y=None):
        if self.impute not in ("suburb_type", None):
            raise ValueError("impute must be 'suburb_type' or None")
        X = _prepare(X)
        self.n_rows_fit_ = len(X)
        medcols = [c for c in NUM_FEATURES if c in X.columns]
        self.global_median_ = X[medcols].median().to_dict()
        self.type_median_ = X.groupby("Type")[TYPE_IMPUTE_COLS].median()
        self.suburb_type_median_ = X.groupby(["Suburb", "Type"])[TYPE_IMPUTE_COLS].median()
        self.suburb_median_ = X.groupby("Suburb")[LOOKUP_COLS].median()

        look = X.groupby("Suburb").agg(
            Regionname=("Regionname", lambda s: s.dropna().mode().iloc[0] if s.notna().any() else "Unknown"),
            Lat=("Lat", "median"), Long=("Long", "median"),
            Propertycount=("Propertycount", "median"), n_rows=("Suburb", "size"))
        if "Date" in X.columns:
            dates = pd.to_datetime(X["Date"], format="%d/%m/%Y", errors="coerce")
            tmp = X.assign(_date=dates).dropna(subset=["_date", "Distance"])
            last = tmp[tmp["_date"] == tmp.groupby("Suburb")["_date"].transform("max")]
            latest = last.groupby("Suburb")["Distance"].median()
        else:
            latest = X.groupby("Suburb")["Distance"].median()
        look.insert(0, "Distance", latest.reindex(look.index))
        look["Distance"] = look["Distance"].fillna(self.suburb_median_["Distance"])
        self.suburb_lookup_ = look
        self.region_median_ = look.groupby("Regionname")[LOOKUP_COLS].median()
        return self

    def transform(self, X):
        X = _prepare(X)
        for col in ["Suburb", "Type", "Regionname"]:
            if col not in X.columns:
                X[col] = np.nan
        look, region = self.suburb_lookup_, self.region_median_
        user_region = X["Regionname"]

        if all(c in X.columns for c in LOOKUP_COLS):
            X["Regionname"] = user_region.fillna("Unknown")
            for c in ["Lat", "Long"]:
                X[c] = (X[c].fillna(X["Suburb"].map(self.suburb_median_[c]))
                        .fillna(X["Regionname"].map(region[c])).fillna(self.global_median_[c]))
            for c in ["Distance", "Propertycount"]:
                X[c] = X[c].fillna(X["Suburb"].map(self.suburb_median_[c])).fillna(self.global_median_[c])
        else:
            X["Regionname"] = X["Suburb"].map(look["Regionname"]).fillna(user_region).fillna("Unknown")
            for c in LOOKUP_COLS:
                X[c] = (X["Suburb"].map(look[c]).fillna(X["Regionname"].map(region[c]))
                        .fillna(self.global_median_[c]))

        if self.impute == "suburb_type":
            key = pd.MultiIndex.from_arrays([X["Suburb"], X["Type"]])
            for c in TYPE_IMPUTE_COLS:
                if c not in X.columns:
                    X[c] = np.nan
                st = pd.Series(self.suburb_type_median_[c].reindex(key).to_numpy(), index=X.index)
                X[c] = X[c].fillna(st).fillna(X["Type"].map(self.type_median_[c])).fillna(self.global_median_[c])
            if "Car" not in X.columns:
                X["Car"] = np.nan
            X["Car"] = X["Car"].fillna(self.global_median_["Car"])
        else:
            for c in USER_FIELDS:
                if c not in X.columns:
                    X[c] = np.nan
        return X[FEATURES]

def predict_price(pipeline, row):
    """row: dict with Suburb, Type, Rooms (required) and optional Bathroom, Car, Landsize, BuildingArea,
    YearBuilt, Regionname (used only for an unseen suburb). Returns the price in AUD."""
    for key in ["Suburb", "Type", "Rooms"]:
        if row.get(key) in (None, ""):
            raise ValueError(f"{key} is required")
    if row["Type"] not in ("h", "t", "u"):
        raise ValueError("Type must be 'h', 't' or 'u'")
    return float(np.expm1(pipeline.predict(pd.DataFrame([row])))[0])

def register_for_unpickling():
    """The notebook saved the model with the class under __main__, so expose it there before joblib.load."""
    setattr(sys.modules["__main__"], "SuburbLookupImputer", SuburbLookupImputer)


register_for_unpickling()
