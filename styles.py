"""The single injected CSS block. Streamlit-internal selectors can break between versions."""
import base64
import logging
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"
HERO_MAX_BYTES = 400 * 1024


def _hero_css():
    """CSS for the hero background. The photo is read once, when this module is imported."""
    for ext in ("jpg", "jpeg", "png", "webp"):
        path = ASSETS / f"hero.{ext}"
        if path.is_file():
            if path.stat().st_size > HERO_MAX_BYTES:
                logging.warning("%s is larger than 400 KB; compress it for faster loading.", path.name)
            mime = "jpeg" if ext == "jpg" else ext
            data = base64.b64encode(path.read_bytes()).decode("ascii")
            # A solid paper plate keeps the title readable over any photo.
            return (f".st-key-header::before{{background:var(--sepia-light) url(data:image/{mime};base64,{data}) "
                    "center/cover;filter:grayscale(1) sepia(.45) contrast(1.05)}"
                    ".st-key-header h1,.st-key-header p.mono{background:var(--paper);width:fit-content;"
                    "border-radius:8px;padding:8px 12px!important}")
    return ""


_BASE = """
@import url('https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;500&family=Inter:wght@400;500&family=JetBrains+Mono:wght@400;500&display=swap');
:root{color-scheme:light;--paper:#F2F0EB;--surface:#FAFAFA;--ink:#2A2723;--caption:#5C594B;--sepia-light:#DBD0BC;
--sepia-mid:#B9AF9A;--dark:#2F2C28;--dark-track:#4A4640;--warn-bg:#E8D9B5;--error:#9A3B2E;--control:#8C8473;
--shadow:0 10px 28px rgba(42,39,35,.10);--display:'Inter Tight',system-ui,sans-serif;--body:'Inter',system-ui,sans-serif;
--mono:'JetBrains Mono',monospace}
/* stMain: page body and scroll container; stMarkdownContainer: all markdown text */
[data-testid="stMain"],[data-testid="stMarkdownContainer"] p,[data-testid="stMarkdownContainer"] li{font-family:var(--body);font-size:16px}
[data-testid="stMain"]{overflow-x:hidden}
/* stHeader: Streamlit toolbar, laid over the hero */
[data-testid="stHeader"]{background:transparent}
/* stMainBlockContainer: centered page wrapper */
[data-testid="stMainBlockContainer"]{max-width:1200px;padding:0 24px 48px}
/* stElementContainer: the one holding this style block takes no room */
[data-testid="stElementContainer"]:has(style){display:none}
[data-testid="stLayoutWrapper"]:has(>.st-key-skip){position:absolute;left:0;top:0;width:auto!important;z-index:1000000}
.st-key-header{position:relative;isolation:isolate;box-sizing:border-box;min-height:240px;flex:none!important;padding-top:56px;gap:20px}
.st-key-header::before{content:"";position:absolute;z-index:-1;top:0;bottom:0;left:50%;width:100vw;margin-left:-50vw;background:var(--sepia-light)}
.st-key-header h1{font:300 clamp(30px,4.2vw,52px)/1.1 var(--display)!important;color:var(--ink);padding:0;text-wrap:balance}
.st-key-header [data-testid="stElementContainer"]:has(.caps){position:absolute;right:0;top:64px;width:auto}
.caps{display:flex;flex-direction:column;align-items:flex-end;gap:8px}
.caps span{background:var(--surface);color:var(--caption);border:1px solid var(--sepia-light);border-radius:8px;padding:2px 10px;box-shadow:var(--shadow);font:400 12px/1.6 var(--mono);text-transform:uppercase}
.caps span:nth-child(2){margin-right:32px}
h2{font:500 20px/1.3 var(--display)!important;padding:0!important}
.price,p.mono{font-variant-numeric:tabular-nums}
button,input,label{touch-action:manipulation;-webkit-tap-highlight-color:transparent}
/* stWidgetLabel: label above each widget */
[data-testid="stWidgetLabel"] p,[data-testid="stMarkdownContainer"] p.mono,.tag{font:500 12px/1.6 var(--mono);text-transform:uppercase;letter-spacing:.03em;color:var(--caption)}
.tag{border:1px solid var(--sepia-light);border-radius:4px;padding:0 8px;display:inline-block}
.st-key-location,.st-key-property,.st-key-size,.st-key-result_card,.st-key-limits{background:var(--surface);border:1px solid var(--sepia-light)!important;border-radius:12px;box-shadow:var(--shadow);padding:24px;transition:transform .12s ease,box-shadow .12s ease}
.st-key-result_card{background:var(--dark);border-color:var(--dark)!important}
.st-key-result_card [data-testid="stMarkdownContainer"] p{color:var(--paper)}
.st-key-result_card [data-testid="stMarkdownContainer"] p.mono{color:var(--sepia-mid)}
.st-key-result_card .tag{background:var(--warn-bg);color:var(--ink);border-color:var(--sepia-mid)}
/* stButtonGroup: segmented control */
[data-testid="stButtonGroup"] button{border:1px solid var(--control)!important;background:var(--surface)}
[data-testid="stButtonGroup"] button[aria-checked="true"]{background:var(--ink)!important}
[data-testid="stButtonGroup"] button p{color:var(--ink)!important}
[data-testid="stButtonGroup"] button[aria-checked="true"] p{color:var(--paper)!important}
/* stNumberInputContainer and the select box group (the select nests two groups) */
[data-testid="stNumberInputContainer"],[data-testid="stSelectbox"] [role="group"]{border:1px solid var(--control)!important;border-radius:8px;background:var(--surface)}
[data-testid="stSelectbox"] [role="group"] [role="group"]{border:0!important;outline:0!important}
[data-testid="stNumberInput"] button:hover,[data-testid="stNumberInput"] button:active,[data-testid="stNumberInput"] button:focus{background:var(--sepia-light)!important;color:var(--ink)!important}
[data-testid="stNumberInputField"],[data-testid="stSelectbox"] input{font:400 16px var(--body)!important}
input::placeholder{color:var(--caption)!important;opacity:1}
/* stCheckbox first div: the toggle track, outlined so the off state is visible */
[data-testid="stCheckbox"] label>div:first-of-type{box-shadow:0 0 0 1px var(--control)}
/* 44px touch targets */
[data-testid="stButtonGroup"] button,[data-testid="stNumberInput"] button,[data-testid="stNumberInput"] input,[data-testid="stCheckbox"] label,[data-testid="stSelectbox"] [role="group"],[data-testid="stSelectbox"] input,[data-testid="stSelectbox"] button,[data-baseweb="select"]>div{min-height:44px;min-width:44px}
[data-testid="stCheckbox"] label{align-items:center}
/* keyboard focus, including wrappers around hidden or nested inputs */
:focus-visible,[data-testid="stCheckbox"] label:has(input:focus-visible),[data-testid="stNumberInputContainer"]:has(input:focus-visible),[data-testid="stSelectbox"] [role="group"]:focus-within{outline:2px solid var(--ink)!important;outline-offset:2px}
[data-testid="stNumberInputField"]:focus-visible,[data-testid="stSelectbox"] input:focus-visible{outline:0!important}
/* ink would be invisible on the dark card */
.result:focus-visible{outline-color:var(--paper)!important}
.result{container-type:inline-size}
.result p.price{font:500 clamp(36px,12cqi,68px)/1.1 var(--display)!important;letter-spacing:-.02em;margin:0}
.price:not(.empty){white-space:nowrap}
.result p.price.empty{font-size:28px!important}
/* visual copy for the count-up; the real text stays in the accessibility tree */
.price[data-running] .real{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.price:not([data-running]) .anim{display:none}
.bar{position:relative;height:12px;border-radius:6px;background:var(--dark-track);margin:16px 0 12px}
.bar i{position:absolute;top:0;bottom:0;left:var(--l);right:var(--r);border-radius:6px;background:var(--sepia-light);animation:fill-a .35s ease-out}
/* the dark halo separates the paper tick from the light fill */
.bar b{position:absolute;top:-6px;bottom:-6px;left:var(--t);width:4px;margin-left:-2px;background:var(--paper);box-shadow:0 0 0 2px var(--dark);animation:tick-a .35s ease-out}
/* two identical names, swapped on each change, restart the animation even if the node is reused */
.bar.odd i{animation-name:fill-b}
.bar.odd b{animation-name:tick-b}
@keyframes fill-a{from{left:var(--l0);right:var(--r0)}}
@keyframes fill-b{from{left:var(--l0);right:var(--r0)}}
@keyframes tick-a{from{left:var(--t0)}}
@keyframes tick-b{from{left:var(--t0)}}
.ends{display:flex;justify-content:space-between;flex-wrap:wrap;gap:0 16px}
.warn,.err{font:400 16px/1.6 var(--body);color:var(--ink);border-radius:8px;padding:12px 16px;margin:8px 0}
.warn{background:var(--warn-bg);border:1px solid var(--sepia-mid)}
.err{background:var(--surface);border-left:3px solid var(--error)}
p.mono.range{margin-top:16px}
.m,.st-key-flow_warnings,.st-key-motion,.st-key-effects,[data-testid="stLayoutWrapper"]:has(>.st-key-effects){display:none}
.info{min-height:3.2em}
.st-key-skip{position:absolute;top:8px;left:8px;width:auto!important;z-index:1000000}
.skip{position:absolute;left:-9999px;white-space:nowrap;background:var(--surface);color:var(--ink)!important;border:1px solid var(--ink);border-radius:8px;padding:10px 16px}
.skip:focus{position:static}
@media (min-width:769px){
 /* stHorizontalBlock: the two page columns, floating over the hero edge */
 [data-testid="stHorizontalBlock"]:has(.st-key-result_card){margin-top:-64px;position:relative;z-index:1}
 /* stColumn: keeps the result column in view while scrolling */
 [data-testid="stColumn"]:has(.st-key-result_card){position:sticky;top:64px;align-self:flex-start}
}
@media (min-width:769px) and (max-width:1020px){.st-key-header [data-testid="stElementContainer"]:has(.caps){display:none}}
@media (min-width:769px) and (hover:hover){
 .st-key-location:hover,.st-key-property:hover,.st-key-size:hover,.st-key-result_card:hover,.st-key-limits:hover{transform:translateY(-2px);box-shadow:0 14px 34px rgba(42,39,35,.15)}
}
@media (max-width:768px){
 [data-testid="stMainBlockContainer"]{padding:0 16px 160px}
 .st-key-header{min-height:160px;padding:48px 0 12px}
 .st-key-header [data-testid="stElementContainer"]:has(.caps){display:none}
 [data-testid="stHorizontalBlock"]{flex-direction:column;gap:0!important}
 [data-testid="stColumn"]{width:100%!important;min-width:0!important}
 .st-key-result_card{position:fixed;left:0;right:0;bottom:0;z-index:100;width:100%!important;border-radius:12px 12px 0 0;padding:12px 16px calc(12px + env(safe-area-inset-bottom))}
 /* show only the price in the compact bar */
 .st-key-result_card [data-testid="stElementContainer"]:not(:has(.result)){display:none}
 .result .d{display:none}
 .result .m{display:block}
 .st-key-flow_warnings{display:flex}
 .top{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px}
 .top .price,.top .tag{white-space:nowrap}
 .result p.price{font-size:clamp(28px,8.5vw,36px)!important}
 /* stMain: keep focused elements above the fixed bar */
 [data-testid="stMain"]{scroll-padding-bottom:144px}
 .result .err{margin:0}
 .result p.price.empty{font-size:20px!important}
 .st-key-result_card [data-testid="stMarkdownContainer"]{margin-bottom:0}
 [data-testid="stButtonGroup"] button{padding:4px 8px}
}
@media (prefers-reduced-motion:reduce){*{transition:none!important;animation:none!important}}
"""

CSS = f"<style>{_BASE}{_hero_css()}</style>"
