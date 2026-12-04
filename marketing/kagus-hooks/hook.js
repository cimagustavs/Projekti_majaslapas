// Shared helpers for the hook reels: easing, a word-by-word reveal and the grain.
window.H = (() => {
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const seg = (t, a, b) => clamp((t - a) / (b - a));
  const expo = (k) => (k >= 1 ? 1 : 1 - Math.pow(2, -10 * k));
  const quart = (k) => 1 - Math.pow(1 - k, 4);
  const inout = (k) => (k < 0.5 ? 16 * k ** 5 : 1 - Math.pow(-2 * k + 2, 5) / 2);
  const lerp = (a, b, k) => a + (b - a) * k;
  // wrap each word of an element in a span once, then reveal them one by one from `at`
  function words(el, t, at, gap = 0.09) {
    if (!el.dataset.split) {
      el.innerHTML = el.innerHTML.split(/(\s+)/).map((w) => (/^\s+$/.test(w) || !w ? w : `<span>${w}</span>`)).join('');
      el.dataset.split = '1';
    }
    [...el.querySelectorAll(':scope > span')].forEach((w, i) => {
      const k = expo(seg(t, at + i * gap, at + i * gap + 0.35));
      w.style.opacity = k;
      w.style.transform = `translateY(${(1 - k) * 12}px)`;
      w.style.filter = k < 0.98 ? `blur(${(1 - k) * 6}px)` : 'none';
    });
  }
  function show(el, k, dy = 16) { el.style.opacity = k; el.style.transform = `translateY(${(1 - k) * dy}px)`; }
  function grain(t) {
    const n = Math.floor(t * 30), g = document.querySelector('.grain');
    if (g) g.style.transform = `translate(${((n * 73) % 120) - 60}px, ${((n * 151) % 120) - 60}px)`;
  }
  function loop(render, dur) {
    if (location.search.includes('still')) { render(0); return; }
    const t0 = performance.now();
    const f = (now) => { render(((now - t0) / 1000) % dur); requestAnimationFrame(f); };
    document.fonts.ready.then(() => requestAnimationFrame(f));
  }
  return { clamp, seg, expo, quart, inout, lerp, words, show, grain, loop };
})();
