// Dezente Bahnen um die drei Glasebenen. Nur bei Interaktion neu zeichnen.
(() => {
  const canvas = document.querySelector('.lichtfeld');
  const ctx = canvas?.getContext('2d');
  const kern = document.querySelector('.kern');
  if (!ctx || !kern) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let w, h, x, y, radius, frame, phase = 0, target = 0;
  function draw() {
    ctx.clearRect(0, 0, w, h);
    ctx.save();
    ctx.translate(x, y);
    for (let i = 0; i < 3; i++) {
      const a = radius * (1.01 + i * .16);
      const b = a * (.39 + .036 * i);
      const angle = -.32 + i * .068 + .018 * phase;
      ctx.save();
      ctx.rotate(angle);
      ctx.strokeStyle = 'rgba(238,179,136,' + (.21 - i * .05) + ')';
      ctx.lineWidth = .8;
      ctx.beginPath();
      ctx.ellipse(0, 0, a, b, 0, 0, Math.PI * 2);
      ctx.stroke();
      for (const step of [0, Math.PI]) {
        const t = step + .36 - i * .32 + phase * .33;
        ctx.fillStyle = i === 0 ? '#f3b18d' : '#d1977785';
        ctx.beginPath();
        ctx.arc(a * Math.cos(t), b * Math.sin(t), i === 0 ? 2 : 1.45, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
    }
    ctx.restore();
  }
  function resize() {
    const bounds = canvas.getBoundingClientRect();
    const art = kern.getBoundingClientRect();
    w = bounds.width;
    h = bounds.height;
    x = art.left - bounds.left + art.width / 2;
    y = art.top - bounds.top + art.height * .46;
    radius = Math.min(art.width * .52, art.height * .54);
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
  }
  function tick() {
    phase += (target - phase) * .14;
    draw();
    frame = Math.abs(phase - target) > .003 ? requestAnimationFrame(tick) : 0;
  }
  function move(to) {
    if (reduced.matches) return;
    target = to;
    if (!frame) frame = requestAnimationFrame(tick);
  }
  kern.addEventListener('pointerenter', () => move(1));
  kern.addEventListener('pointerleave', () => move(0));
  kern.addEventListener('focus', () => move(1));
  kern.addEventListener('blur', () => move(0));
  const observer = new ResizeObserver(resize);
  observer.observe(kern);
  observer.observe(canvas.parentElement);
})();
