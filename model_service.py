"""Model loading, suburb lookup and prediction."""
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

import pipeline_lib

DATA_DIR = Path(__file__).parent / "data"
OPTIONAL_FIELDS = pipeline_lib.USER_FIELDS
# App column name -> column name in the exported lookup tables.
LOCATION_COLS = {"Distance": "Distance", "Lattitude": "Lat", "Longtitude": "Long", "Propertycount": "Propertycount"}


class UnknownSuburbError(ValueError):
    """The suburb is not listed in known_suburbs.csv."""


@st.cache_resource
def load_model():
    pipeline_lib.register_for_unpickling()
    return joblib.load(DATA_DIR / "best_pipeline.joblib")


@st.cache_data
def load_lookups():
    def read(name):
        return pd.read_csv(DATA_DIR / name, float_precision="round_trip")

    with open(DATA_DIR / "app_notes.json", encoding="utf-8") as f:
        notes = json.load(f)
    return {
        "known": sorted(read("known_suburbs.csv")["Suburb"].dropna()),
        "suburbs": read("suburb_lookup.csv").set_index("Suburb"),
        "regions": read("region_medians.csv").set_index("Regionname"),
        "notes": notes,
    }


def build_row(inputs):
    """One-row DataFrame: Suburb (needed by the pipeline) plus the 12 features."""
    lookups = load_lookups()
    suburb = inputs.get("Suburb")
    if suburb not in lookups["known"] or suburb not in lookups["suburbs"].index:
        raise UnknownSuburbError(f"Suburb tidak didukung: {suburb}")
    if inputs.get("Type") not in ("h", "t", "u"):
        raise ValueError("Type must be 'h', 't' or 'u'")
    if inputs.get("Rooms") is None:
        raise ValueError("Rooms is required")

    info = lookups["suburbs"].loc[suburb]
    row = {"Suburb": suburb, "Rooms": inputs["Rooms"], "Type": inputs["Type"]}
    for field in OPTIONAL_FIELDS:
        value = inputs.get(field)
        row[field] = np.nan if value is None else value
    for column, source in LOCATION_COLS.items():
        value = info[source]
        if pd.isna(value) and info["Regionname"] in lookups["regions"].index:
            value = lookups["regions"].loc[info["Regionname"], source]
        row[column] = value
    row["Regionname"] = info["Regionname"]
    order = ["Suburb", "Rooms", "Type", "Bathroom", "Car", "Landsize", "BuildingArea", "YearBuilt",
             "Distance", "Lattitude", "Longtitude", "Propertycount", "Regionname"]
    return pd.DataFrame([row], columns=order)


def predict(inputs):
    price = float(np.expm1(load_model().predict(build_row(inputs)))[0])
    low_factor, high_factor = load_lookups()["notes"]["range_factors"]["known_suburb"]["interval_90"]
    return {"price": price, "low": price * low_factor, "high": price * high_factor}


def range_note():
    """Page text shown under the range bar."""
    return "Kisaran wajar untuk properti serupa berdasarkan data 2016 sampai 2018."


def format_price(value):
    """Round to the nearest 1,000 and use Indonesian thousand separators."""
    return "AUD " + f"{round(value, -3):,.0f}".replace(",", ".")
