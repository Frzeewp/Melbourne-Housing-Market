"""Price count-up. Runs once and watches for result cards that Streamlit renders later."""
SCRIPT = """<script>
(() => {
  if (window.priceMotion) return;
  window.priceMotion = true;
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const format = value => "AUD " + String(Math.round(value / 1000) * 1000).replace(/\\B(?=(\\d{3})+$)/g, ".");
  const run = node => {
    const { seq, from, to } = node.dataset;
    const key = seq + ":" + from + ":" + to;
    if (node.motionKey === key) return;
    node.motionKey = key;
    cancelAnimationFrame(node.frame);
    node.removeAttribute("data-running");
    const copy = node.querySelector(".anim");
    if (!copy || from === to || reduced.matches) return;
    let start;
    const step = now => {
      start ??= now;
      const t = Math.min((now - start) / 400, 1);
      if (t === 1 || reduced.matches) return node.removeAttribute("data-running");
      copy.textContent = format(+from + (to - from) * (1 - (1 - t) ** 3));
      node.frame = requestAnimationFrame(step);
    };
    copy.textContent = format(+from);
    node.setAttribute("data-running", "");
    node.frame = requestAnimationFrame(step);
  };
  const scan = () => document.querySelectorAll(".price[data-seq]").forEach(run);
  new MutationObserver(scan).observe(document.body,
    { subtree: true, childList: true, attributes: true, attributeFilter: ["data-seq"] });
  scan();
})();
</script>"""
