import numpy as np
import pytest

import model_service as ms
from pipeline_lib import predict_price

CASES = [
    {"Suburb": "Richmond", "Type": "h", "Rooms": 3, "Bathroom": 1, "Car": 1, "Landsize": 200,
     "BuildingArea": 120, "YearBuilt": 1920},
    {"Suburb": "Brunswick", "Type": "u", "Rooms": 2, "Bathroom": 1, "Car": 1, "Landsize": 0,
     "BuildingArea": 70, "YearBuilt": 2005},
    {"Suburb": "Albert Park", "Type": "t", "Rooms": 3, "Bathroom": 2, "Car": 2, "Landsize": 180,
     "BuildingArea": 150, "YearBuilt": 2010},
    {"Suburb": "Airport West", "Type": "h", "Rooms": 4, "Bathroom": 2, "Car": 2, "Landsize": 600},
    {"Suburb": "Abbotsford", "Type": "u", "Rooms": 1},
    {"Suburb": "Albanvale", "Type": "h", "Rooms": 3, "Landsize": 100, "BuildingArea": 500},
]


def assert_same(inputs):
    expected = predict_price(ms.load_model(), inputs)
    assert abs(np.log1p(ms.predict(inputs)["price"]) - np.log1p(expected)) < 1e-6


@pytest.mark.parametrize("inputs", CASES)
def test_parity_with_notebook(inputs):
    assert_same(inputs)


def test_parity_for_every_known_suburb():
    for suburb in ms.load_lookups()["known"]:
        assert_same({"Suburb": suburb, "Type": "h", "Rooms": 3})


def test_unknown_suburb_is_rejected():
    with pytest.raises(ms.UnknownSuburbError):
        ms.predict({"Suburb": "Newtonville", "Type": "h", "Rooms": 3})
