"""Intro screen, entrance and ASCII hover effect. Everything visual is created by the script."""


def scramble(inner_html, tag="p", cls="mono"):
    """Wrap already-escaped HTML in an element that carries data-scramble."""
    attrs = f' class="{cls}"' if cls else ""
    return f"<{tag}{attrs} data-scramble>{inner_html}</{tag}>"


# Keep "<" + letter or "/" out of the JavaScript: st.html's sanitizer silently drops such a script.
SCRIPT = r"""<script>
(() => {
  if (window.paperEffects) return;                 // reruns never install twice
  window.paperEffects = true;
  const root = document.documentElement;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const glyphs = "▒░#%@/|+=-:.";
  const mix = (text, done) => [...text].map((c, i) =>
    i < done || /\s/.test(c) ? c : glyphs[Math.random() * glyphs.length | 0]).join("");

  const style = document.createElement("style");
  style.textContent = `
    [data-scrambling]{position:relative}
    [data-scrambling],[data-scrambling] *:not(.scr-copy){color:transparent!important}
    .scr-copy{position:absolute!important;inset:0;box-sizing:border-box;overflow:hidden;pointer-events:none;
      padding:inherit!important;margin:0!important;border:0!important;background:none!important;box-shadow:none!important}
    @media (hover:none){[data-scramble]{cursor:pointer}}
    #intro{position:fixed;inset:0;z-index:2000000;background:var(--paper,#F2F0EB);color:var(--ink,#2A2723);
      display:grid;place-items:center;font:500 clamp(16px,4.5vw,28px)/1.4 'JetBrains Mono',monospace}
    #intro b{font-weight:500;white-space:pre-wrap;text-align:center;padding:0 16px}
    #intro i{position:absolute;left:24px;bottom:24px;font:400 12px 'JetBrains Mono',monospace;color:var(--caption,#5C594B)}
    html.intro-lock,html.intro-lock body,html.intro-lock [data-testid="stMain"]{overflow:hidden!important}`;
  document.head.append(style);

  // Native Streamlit headings and widget labels cannot take attributes from Python.
  const tag = () => {
    document.querySelectorAll('[data-testid="stMain"] :is(h1,h2):not([data-scramble])').forEach(el => {
      el.setAttribute("data-scramble", "");
    });
    document.querySelectorAll('[data-testid="stWidgetLabel"] p:not([data-scramble])').forEach(el => {
      if (!el.closest('[data-testid="stCheckbox"]')) el.setAttribute("data-scramble", "");
    });
  };
  new MutationObserver(tag).observe(document.body, { subtree: true, childList: true });
  tag();

  // Hover effect. The real text is never edited: it turns transparent under an aria-hidden copy.
  const running = new WeakMap(), rested = new WeakMap();
  const start = el => {
    if (reduced.matches || running.has(el) || performance.now() - (rested.get(el) ?? -600) < 600) return;
    const text = el.textContent, box = el.getBoundingClientRect(), copy = document.createElement("span");
    copy.className = "scr-copy";
    copy.setAttribute("aria-hidden", "true");
    copy.style.setProperty("color", getComputedStyle(el).color, "important");
    copy.textContent = mix(text, 0);
    Object.assign(el.style, { boxSizing: "border-box", width: box.width + "px", height: box.height + "px" });
    el.append(copy);
    el.setAttribute("data-scrambling", "");
    const job = { from: 0, done: 0, at: performance.now() + 100, ms: 350 };
    running.set(el, job);
    const step = () => {
      const t = Math.min(Math.max((performance.now() - job.at) / job.ms, 0), 1);
      job.done = job.from + (text.length - job.from) * t;
      if (t < 1 && el.isConnected && copy.isConnected && !reduced.matches) {
        copy.textContent = mix(text, job.done);
        return requestAnimationFrame(step);
      }
      copy.remove();
      el.removeAttribute("data-scrambling");
      Object.assign(el.style, { boxSizing: "", width: "", height: "" });
      running.delete(el);
      rested.set(el, performance.now());
    };
    requestAnimationFrame(step);
  };
  const hurry = el => {                            // pointer left: finish within 150 ms
    const job = running.get(el), now = performance.now();
    if (job && job.at + job.ms > now + 130) Object.assign(job, { from: job.done, at: now, ms: 130 });
  };
  const on = (type, handle) => document.addEventListener(type, event => {
    const el = event.target.closest?.("[data-scramble]");
    if (el) handle(el, event);
  });
  const crossed = (el, e) => e.pointerType !== "touch" && !el.contains(e.relatedTarget);
  on("pointerover", (el, e) => crossed(el, e) && start(el));
  on("pointerout", (el, e) => crossed(el, e) && hurry(el));
  on("click", start);                              // tap on touch devices

  // Intro screen, once per tab session.
  if (reduced.matches) return;
  try {
    if (sessionStorage.getItem("introSeen")) return;
    sessionStorage.setItem("introSeen", "1");
  } catch {}                                       // storage blocked: the window flag still guards reruns
  const title = "HARGA RUMAH MELBOURNE";
  const intro = document.createElement("div");
  intro.id = "intro";
  intro.setAttribute("aria-hidden", "true");
  intro.append(document.createElement("b"), document.createElement("i"));
  const [name, counter] = intro.children;
  counter.textContent = "000";
  name.textContent = mix(title, 0);
  document.body.append(intro);
  root.classList.add("intro-lock");
  let leaving = false, begin;
  const leave = (ms = 700) => {
    if (leaving) return;
    leaving = true;
    removeEventListener("keydown", skip, true);
    intro.animate({ transform: ["translateY(0)", "translateY(-100%)"] },
      { duration: ms, easing: "cubic-bezier(0.7, 0, 0.2, 1)", fill: "forwards" })
      .onfinish = () => { intro.remove(); root.classList.remove("intro-lock"); };
    document.querySelectorAll(".caps span, .st-key-location, .st-key-property, .st-key-size, .st-key-result_card, .st-key-limits")
      .forEach((el, i) => el.animate({ opacity: [0, 1], translate: ["0 12px", "0 0"] },
        { duration: 500, delay: i * 80, easing: "ease-out", fill: "backwards" }));
  };
  const skip = () => leave(300);
  addEventListener("keydown", skip, true);
  intro.addEventListener("click", skip);
  const tick = now => {
    if (leaving) return;
    begin ??= now;
    const t = now - begin;
    name.textContent = mix(title, title.length * Math.min(t / 1000, 1));
    counter.textContent = String(Math.min(Math.round(t / 15), 100)).padStart(3, "0");
    t < 1500 ? requestAnimationFrame(tick) : leave();
  };
  requestAnimationFrame(tick);
})();
</script>"""
