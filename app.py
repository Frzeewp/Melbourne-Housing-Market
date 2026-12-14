"""Page layout. Inputs on the left, live price estimate, warnings and model limits."""
import html
import json
import logging

import streamlit as st

import model_service as ms
import ui_logic as ui
from effects import SCRIPT as EFFECTS, scramble
from motion import SCRIPT
from styles import CSS

TYPE_LABELS = ui.TYPE_LABELS
LIMITS = [
    "Properti mewah cenderung diprediksi lebih rendah dari harga sebenarnya.",
    "Hanya suburb di daftar yang didukung.",
    "Harga bersumber dari data 2016 sampai 17 Maret 2018, bukan harga saat ini.",
    "Rentang adalah perkiraan, bukan jaminan.",
]


def mono(text):
    st.markdown(scramble(text), unsafe_allow_html=True)


def optional_number(label, key, **kwargs):
    """Number input with an OPSIONAL tag and a TIDAK TAHU toggle that yields None."""
    st.markdown(scramble("OPSIONAL", "span", "tag"), unsafe_allow_html=True)
    unknown = st.session_state.get(f"{key}_unknown", False)
    st.number_input(label, value=None, step=1, key=key, bind="query-params", disabled=unknown, **kwargs)
    st.toggle("TIDAK TAHU", key=f"{key}_unknown", bind="query-params")


def limit_note(key):
    """Inline note when a typed value is outside the accepted range."""
    if ui.out_of_range(st.session_state, key):
        low, high = ui.TYPED_RANGES[key]
        st.markdown(f'<div class="warn">Isi {low} sampai {high}. Angka di luar itu dianggap kosong.</div>',
                    unsafe_allow_html=True)


def result_html():
    """Return (result card HTML, list of warning blocks) for the current inputs."""
    if not st.session_state.get("suburb"):
        st.session_state.pop("motion", None)
        return '<p class="price empty">PILIH SUBURB UNTUK MULAI</p>', []
    try:
        inputs = ui.read_inputs(st.session_state)
        result = ms.predict(inputs)
        low, price, high = result["low"], result["price"], result["high"]
        left, tick, right = ui.bar_positions(low, price, high)
    except Exception:
        logging.exception("Prediction failed")
        st.session_state.pop("motion", None)
        return '<div class="err">Prediksi gagal dihitung. Periksa isian lalu coba lagi.</div>', []
    warnings = []
    if ui.area_mismatch(inputs):
        warnings.append('<div class="warn">Luas bangunan jauh lebih besar dari luas tanah, '
                        'jadi angka ini tidak dipakai model. Pastikan angkanya benar.</div>')
    if ui.is_luxury(price):
        warnings.append('<div class="warn">Properti mewah cenderung diprediksi lebih rendah dari harga '
                        'sebenarnya. Anggap angka ini sebagai batas bawah.</div>')
    low_text, high_text = ms.format_price(low), ms.format_price(high)
    tag = '<span class="tag m">ADA PERINGATAN</span>' if warnings else ""
    motion = ui.next_motion(st.session_state.get("motion"), price, (left, tick, right))
    st.session_state["motion"] = motion
    (from_price, (left0, tick0, right0)), (to_price, _) = motion["from"], motion["to"]
    price_html = (f'<p class="price" data-seq="{motion["seq"]}" data-from="{from_price}" data-to="{to_price}">'
                  f'<span class="real">{ms.format_price(price)}</span><span class="anim" aria-hidden="true"></span></p>')
    parity = "odd" if motion["seq"] % 2 else "even"
    # Class "d" is desktop only, class "m" is the mobile bar only.
    card = "".join([
        scramble("PERKIRAAN HARGA", cls="mono d"),
        f'<div class="top">{price_html}{tag}</div>',
        f'<p class="mono m short">RENTANG: {low_text} SAMPAI {high_text}</p>',
        f'<div class="d">{scramble("PERKIRAAN RENTANG 90%", cls="mono range")}',
        f'<div class="bar {parity}" aria-hidden="true" style="--l:{left:.2f}%;--t:{tick:.2f}%;--r:{right:.2f}%;'
        f'--l0:{left0}%;--t0:{tick0}%;--r0:{right0}%">'
        '<i></i><b></b></div>',
        f'<div class="ends"><p class="mono">BAWAH: {low_text}</p><p class="mono">ATAS: {high_text}</p></div>',
        f'<p>{ms.range_note()}</p>', *warnings, "</div>",
    ])
    return card, warnings


st.set_page_config(page_title="Harga Rumah Melbourne", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
# First, so the intro covers the page before the content below is rendered.
with st.container(key="effects"):
    st.html(EFFECTS, unsafe_allow_javascript=True)

try:
    lookups = ms.load_lookups()
    with open(ms.DATA_DIR / "model_meta.json", encoding="utf-8") as f:
        meta = json.load(f)
except FileNotFoundError as error:
    st.error(f"Berkas data tidak ditemukan: {error.filename}")
    st.stop()

with st.container(key="skip"):
    st.markdown('<a class="skip" href="#hasil" target="_self">Lewati ke hasil</a>', unsafe_allow_html=True)

with st.container(key="header"):
    st.title("HARGA RUMAH MELBOURNE", anchor=False)
    mono("DATA 2016 SAMPAI 17 MAR 2018 / MODEL <span translate='no'>HISTGRADIENTBOOSTING</span> / GALAT SEKITAR 20%")
    captions = st.empty()  # filled after the inputs exist

left, right = st.columns([5, 7], gap="large")

with left:
    with st.container(key="location"):
        st.header("01 LOKASI", anchor=False)
        suburb = st.selectbox("Suburb", lookups["known"], index=None,
                              placeholder="Pilih suburb", key="suburb", bind="query-params")
        info = "&nbsp;"
        if suburb:
            row = ms.build_row({"Suburb": suburb, "Type": "h", "Rooms": 3}).iloc[0]
            distance = f"{row['Distance']:.1f}".replace(".", ",")
            info = f"REGION: {row['Regionname']} / JARAK KE CBD: {distance}\u00a0KM"
        # Always rendered with a reserved height, so choosing a suburb does not shift the layout.
        st.markdown(scramble(info, cls="mono info") if suburb else f'<p class="mono info">{info}</p>',
                    unsafe_allow_html=True)
    with st.container(key="property"):
        st.header("02 PROPERTI", anchor=False)
        st.segmented_control("Tipe", list(TYPE_LABELS), default="h", required=True,
                             format_func=TYPE_LABELS.get, key="type", bind="query-params")
        st.number_input("Jumlah kamar", *ui.LIMITS_ROOMS, 3, key="rooms", bind="query-params")
        st.number_input("Kamar mandi", *ui.LIMITS_BATHROOM, None, key="bathroom", bind="query-params", placeholder="OPSIONAL")
        st.number_input("Garasi (mobil)", *ui.LIMITS_CAR, None, key="car", bind="query-params", placeholder="OPSIONAL")
    with st.container(key="size"):
        st.header("03 UKURAN DAN USIA", anchor=False)
        st.markdown(scramble("OPSIONAL", "span", "tag"), unsafe_allow_html=True)
        # No widget min or max: Streamlit's own range error is in English and keeps the old value.
        st.number_input("Luas tanah (m2)", value=None, step=10, key="landsize", bind="query-params", placeholder="")
        limit_note("landsize")
        optional_number("Luas bangunan (m2)", "building_area", placeholder="")
        limit_note("building_area")
        optional_number("Tahun dibangun", "year_built", placeholder="")
        limit_note("year_built")

spans = "".join(scramble(html.escape(text), "span", "")
                for text in ui.hero_captions(ui.read_inputs(st.session_state)))
captions.markdown(f'<div class="caps" aria-hidden="true">{spans}</div>', unsafe_allow_html=True)

card, warnings = result_html()
with right:
    with st.container(key="result_card"):
        st.markdown(f'<div class="result" id="hasil" tabindex="-1" role="status" aria-live="polite">{card}</div>',
                    unsafe_allow_html=True)

# Mobile only (hidden on desktop by CSS): warnings in the normal page flow, above the limits.
if warnings:
    with st.container(key="flow_warnings"):
        st.markdown("".join(warnings), unsafe_allow_html=True)

with st.container(key="limits"):
    st.header("BATASAN MODEL", anchor=False)
    st.markdown("\n".join(f"- {item}" for item in LIMITS))
    rmsle = f"{meta['forward_mean_rmsle']:.4f}".replace(".", ",")
    mono(f"<span translate='no'>RMSLE</span> {rmsle} (FORWARD-IN-TIME)")

# Hidden and last, so the visible content order is unchanged.
with st.container(key="motion"):
    st.html(SCRIPT, unsafe_allow_javascript=True)
