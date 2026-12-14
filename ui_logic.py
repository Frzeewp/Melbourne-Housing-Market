"""Input rules and result-card math. No Streamlit calls, so it can be unit tested."""
# Placeholder threshold: the team should confirm it.
LUXURY_WARNING_AUD = 3_000_000
FIRST_YEAR, LAST_YEAR = 1800, 2018
# Ranges the pipeline keeps; values outside them are silently treated as missing.
LIMITS_ROOMS = (1, 10)
LIMITS_BATHROOM = (1, 8)
LIMITS_CAR = (0, 10)
LIMITS_LANDSIZE = (0, 50_000)
LIMITS_BUILDING_AREA = (15, 2000)


# Typed fields: widget key -> accepted range. Anything outside counts as empty.
TYPED_RANGES = {"landsize": LIMITS_LANDSIZE, "building_area": LIMITS_BUILDING_AREA,
                "year_built": (FIRST_YEAR, LAST_YEAR)}

TYPE_LABELS = {"h": "RUMAH", "u": "UNIT", "t": "TOWNHOUSE"}


def hero_captions(inputs):
    """Decorative summary of the inputs for the hero. Empty parts are left out."""
    def joined(*parts):
        return " / ".join(part for part in parts if part)

    suburb, rooms, baths = inputs.get("Suburb"), inputs.get("Rooms"), inputs.get("Bathroom")
    place = joined(suburb.upper(), TYPE_LABELS.get(inputs.get("Type"))) if suburb else "PILIH SUBURB"
    size = joined(f"{rooms} KAMAR" if rooms is not None else "",
                  f"{baths} KM MANDI" if baths is not None else "")
    captions = [f"[001] {place}"]
    if size:
        captions.append(f"[002] {size}")
    return captions + ["[003] DATA 2016 - 2018"]


def out_of_range(state, key):
    value = state.get(key)
    low, high = TYPED_RANGES[key]
    return value is not None and not state.get(f"{key}_unknown") and not low <= value <= high


def typed_value(state, key):
    if state.get(f"{key}_unknown") or out_of_range(state, key):
        return None
    return state.get(key)


def read_inputs(state):
    """Map widget state to the inputs of model_service.predict. None means unknown."""
    return {
        "Suburb": state.get("suburb"),
        "Type": state.get("type"),
        "Rooms": state.get("rooms"),
        "Bathroom": state.get("bathroom"),
        "Car": state.get("car"),
        "Landsize": typed_value(state, "landsize"),
        "BuildingArea": typed_value(state, "building_area"),
        "YearBuilt": typed_value(state, "year_built"),
    }


def area_mismatch(inputs):
    land, building = inputs.get("Landsize"), inputs.get("BuildingArea")
    return bool(inputs.get("Type") == "h" and land and building is not None and building > 2 * land)


def is_luxury(price):
    return price >= LUXURY_WARNING_AUD


def next_motion(previous, price, bar):
    """Record what to animate from and to. Unchanged values keep the record, so nothing replays."""
    target = (int(round(price, -3)), tuple(round(value, 2) for value in bar))
    if previous and previous["to"] == target:
        return previous
    # With no earlier result the price counts up from 0 and the bar starts in place.
    start = previous["to"] if previous else (0, target[1])
    return {"seq": previous["seq"] + 1 if previous else 1, "from": start, "to": target}


def bar_positions(low, price, high):
    """(left inset, tick, right inset) in percent on a scale from low*0.85 to high*1.15."""
    start, end = low * 0.85, high * 1.15

    def percent(value):
        return (value - start) / (end - start) * 100

    return percent(low), percent(price), 100 - percent(high)
