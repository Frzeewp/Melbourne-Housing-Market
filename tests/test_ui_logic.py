import pandas as pd
import pytest

import model_service as ms
import ui_logic as ui
from pipeline_lib import apply_validity_rules

BASE = {"Suburb": "Richmond", "Type": "h", "Rooms": 3}


def test_price_and_range_text():
    assert ms.format_price(1_250_400) == "AUD 1.250.000"
    assert ms.format_price(999_600) == "AUD 1.000.000"
    assert ms.range_note() == "Kisaran wajar untuk properti serupa berdasarkan data 2016 sampai 2018."


@pytest.mark.parametrize("low, price, high", [(74, 100, 134), (1, 1_000, 1_000_000)])
def test_bar_positions(low, price, high):
    left, tick, right = ui.bar_positions(low, price, high)
    assert 0 <= left < tick < 100 - right <= 100
    start, end = low * 0.85, high * 1.15
    assert tick == pytest.approx((price - start) / (end - start) * 100)


@pytest.mark.parametrize("kind", ["h", "u", "t"])
def test_single_factor_range(kind):
    result = ms.predict({**BASE, "Type": kind})
    low, high = ms.load_lookups()["notes"]["range_factors"]["known_suburb"]["interval_90"]
    assert result["low"] == pytest.approx(result["price"] * low)
    assert result["high"] == pytest.approx(result["price"] * high)


def test_widget_limits_are_kept_by_the_pipeline():
    for end in (0, 1):
        row = pd.DataFrame([{"Type": "u", "Bathroom": ui.LIMITS_BATHROOM[end], "Car": ui.LIMITS_CAR[end],
                             "Landsize": ui.LIMITS_LANDSIZE[end],
                             "BuildingArea": ui.LIMITS_BUILDING_AREA[end]}])
        assert not apply_validity_rules(row).isna().any().any()


def test_unknown_and_late_values_become_none():
    state = {"building_area": 100, "building_area_unknown": True, "year_built": 2019, "landsize": 0}
    inputs = ui.read_inputs(state)
    assert inputs["BuildingArea"] is None and inputs["YearBuilt"] is None
    assert inputs["Landsize"] == 0
    assert ui.out_of_range(state, "year_built")
    for key, value in (("building_area", 10), ("landsize", 60_000), ("year_built", 1700)):
        assert ui.out_of_range({key: value}, key)
        assert ui.typed_value({key: value}, key) is None
    assert ui.read_inputs({"year_built": 2018})["YearBuilt"] == 2018


@pytest.mark.parametrize("kind, land, building, expected", [
    ("h", 100, 201, True), ("h", 100, 200, False), ("h", 0, 201, False),
    ("u", 100, 201, False), ("h", None, 201, False), ("h", 100, None, False)])
def test_area_mismatch(kind, land, building, expected):
    assert ui.area_mismatch({"Type": kind, "Landsize": land, "BuildingArea": building}) is expected


def test_luxury_threshold():
    assert ui.is_luxury(ui.LUXURY_WARNING_AUD)
    assert not ui.is_luxury(ui.LUXURY_WARNING_AUD - 1)
    assert not ui.is_luxury(ms.predict(BASE)["price"])
    luxury = {"Suburb": "Toorak", "Type": "h", "Rooms": 5, "Bathroom": 4, "Car": 3,
              "Landsize": 1000, "BuildingArea": 450}
    assert ui.is_luxury(ms.predict(luxury)["price"])


def test_next_motion():
    bar = (10.0, 40.0, 20.0)
    first = ui.next_motion(None, 1_250_400, bar)
    assert first == {"seq": 1, "from": (0, bar), "to": (1_250_000, bar)}
    assert ui.next_motion(first, 1_250_100, bar) is first
    second = ui.next_motion(first, 900_000, (12.0, 41.0, 19.0))
    assert second["seq"] == 2 and second["from"] == first["to"]


def test_hero_captions_without_suburb():
    assert ui.hero_captions({"Type": "h", "Rooms": 3}) == [
        "[001] PILIH SUBURB", "[002] 3 KAMAR", "[003] DATA 2016 - 2018"]


def test_hero_captions_full_and_empty_parts():
    inputs = {"Suburb": "Richmond", "Type": "h", "Rooms": 3, "Bathroom": 2}
    assert ui.hero_captions(inputs)[:2] == ["[001] RICHMOND / RUMAH", "[002] 3 KAMAR / 2 KM MANDI"]
    assert ui.hero_captions({"Suburb": "Richmond"}) == ["[001] RICHMOND", "[003] DATA 2016 - 2018"]
