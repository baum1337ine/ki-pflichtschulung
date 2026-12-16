// Licht im Koordinatensystem des quadratischen Glaskerns. Das WebP bleibt
// das sichtbare Grundmotiv, auch wenn Canvas oder Bewegung ausfallen.
(() => {
  const hero = document.querySelector('.home-hero');
  const link = hero?.querySelector('.kern');
  const image = link?.querySelector('img');
  const canvas = link?.querySelector('canvas');
  const ctx = canvas?.getContext('2d');
  if (!ctx || !image || !window.ResizeObserver || !window.IntersectionObserver) return;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const {sin, cos, PI, abs, exp, min, max} = Math;
  const clamp = (n, lo, hi) => min(hi, max(lo, n));
  // Linke Ecke, hintere Spitze, rechte Ecke, vordere Spitze, Lichtquelle.
  const plates = [
    [139, 54, 139, 221, 149],
    [273, 190, 273, 362, 287],
    [405, 320, 405, 504, 435],
  ].map(([left, back, right, front, core]) => {
    const face = new Path2D('M106 ' + left + 'L298 ' + back + 'L486 ' + right + 'L298 ' + front + 'Z');
    const edge = new Path2D('M106 ' + left + 'L298 ' + front + 'L486 ' + right);
    return {face, edge, left, front, core};
  });
  const tau = PI * 2;
  let inView = false, first = true, frame = 0, time = 0, pulse = -3000;
  let width, height, scale, unit, x = 298, y = 288, tx = x, ty = y;
  let power = 0, aim = 0, timer;

  function glow(px, py, r, color, opacity) {
    if (opacity < .002) return;
    ctx.globalAlpha = min(1, opacity);
    const g = ctx.createRadialGradient(px, py, 0, px, py, r);
    g.addColorStop(0, color);
    g.addColorStop(.32, '#fa915d70');
    g.addColorStop(1, '#b9390700');
    ctx.fillStyle = g;
    ctx.fillRect(px - r, py - r, r * 2, r * 2);
  }

  function lightOnGlass(plate, i, sweep) {
    const {face, edge, left, front, core} = plate;
    const distance = (y - core) / 103;
    const light = power * exp(-distance * distance);
    const passing = exp(-(((sweep - core) / 92) ** 2));
    const amount = .85 * light + .75 * passing;
    if (amount < .002) return;
    const px = clamp(298 + (x - 298) * (.88 - .09 * i), 112, 482);
    const py = core + (y - core) * .39;
    ctx.save();
    ctx.clip(face);
    glow(px, py, 118, '#ffe4a6', .48 * light);
    const shine = ctx.createLinearGradient(0, sweep - 55, 0, sweep + 55);
    shine.addColorStop(0, '#db713000');
    shine.addColorStop(.5, '#ffe2b0');
    shine.addColorStop(1, '#db713000');
    ctx.fillStyle = shine;
    ctx.globalAlpha = .25 * passing;
    ctx.fillRect(105, left - 100, 382, 209);
    ctx.restore();
    // Die obere Kante und ihre Spiegelung leuchten gegenläufig auf.
    for (const offset of [0, 31]) {
      const t = clamp((sweep - core + 160) / 320, 0, 1);
      let spot = (px * light + (110 + t * 375) * passing) / (light + passing);
      if (offset) spot = 596 - spot;
      const side = spot < 298 ? 192 : 188;
      const hit = front + offset - abs(spot - 298) * (front - left) / side;
      const g = ctx.createLinearGradient(spot - 120, 0, spot + 120, 0);
      g.addColorStop(0, '#ef845800');
      g.addColorStop(.5, '#fff6d6');
      g.addColorStop(1, '#ef845800');
      ctx.save();
      ctx.translate(0, offset);
      ctx.strokeStyle = g;
      ctx.globalAlpha = min(1, amount);
      ctx.lineWidth = offset ? 1 : 1.7;
      ctx.stroke(edge);
      ctx.restore();
      glow(spot, hit, 26, '#fff6da', amount * .71);
      glow(spot, hit, 5, '#fffddd', amount);
    }
    glow(298, core, 47, '#ffcb8e', amount * .75);
  }

  function orbits(sweep) {
    const dx = power * (x - 298) / 300;
    const dy = power * (y - 288) / 300;
    const t = clamp((sweep + 100) / 800, 0, 1);
    ctx.save();
    ctx.translate(300, 300);
    for (let i = 0; i < 3; i++) {
      const a = 256 + i * 47;
      const b = a * (.39 + i * .036 + .08 * dy);
      const angle = -.32 + i * .068 + dx * .2;
      ctx.save();
      ctx.rotate(angle);
      ctx.lineWidth = .86;
      ctx.strokeStyle = '#efac86';
      ctx.globalAlpha = .21 - .05 * i + .13 * power;
      ctx.beginPath();
      ctx.ellipse(0, 0, a, b, 0, 0, tau);
      ctx.stroke();
      // Hintere Punkte verschwinden hinter dem Glas.
      for (let j = 0; j < 2; j++) {
        const r = j * PI + .36 - i * .32 + (dx + dy * .47) * (1.1 - .18 * i) + tau * t;
        const sx = a * cos(r), sy = b * sin(r);
        if (sy < 0 && abs(sx * cos(angle) - sy * sin(angle)) < 190) continue;
        const hot = power + sin(PI * t);
        glow(sx, sy, 15, '#ffcf98', hot * .64);
        ctx.globalAlpha = i ? .64 : 1;
        ctx.fillStyle = '#ffcea3';
        ctx.beginPath();
        ctx.arc(sx, sy, (i ? 1.35 : 1.9) + .9 * hot, 0, tau);
        ctx.fill();
      }
      ctx.restore();
    }
    ctx.restore();
  }

  function paint(now) {
    frame = 0;
    if (!inView || document.hidden || !scale) return;
    const k = 1 - exp(-clamp(now - time, 1, 60) / 86);
    time = now;
    x += (tx - x) * k;
    y += (ty - y) * k;
    power += (aim - power) * k;
    const t = clamp((now - pulse) / 1750, 0, 1);
    const sweep = -100 + 800 * t * t * (3 - 2 * t);
    ctx.resetTransform();
    ctx.clearRect(0, 0, width, height);
    ctx.setTransform(scale, 0, 0, scale, width / 2 - 300 * scale, height / 2 - 300 * scale);
    ctx.globalCompositeOperation = 'lighter';
    orbits(sweep);
    if (image.naturalWidth && !reduced.matches) {
      glow(x, y, 185, '#ff9b68', .15 * power);
      plates.forEach((plate, i) => lightOnGlass(plate, i, sweep));
    }
    if (t < 1 || abs(aim - power) > .003 || (aim && abs(tx - x) + abs(ty - y) > .35)) request();
  }

  function request() {
    if (inView && !document.hidden && !frame) frame = requestAnimationFrame(paint);
  }
  function resize() {
    const rect = canvas.getBoundingClientRect();
    const art = image.getBoundingClientRect();
    unit = min(art.width, art.height) / 600;
    const dpr = min(devicePixelRatio || 1, 2, 1600 / max(rect.width, rect.height));
    width = canvas.width = Math.round(rect.width * dpr);
    height = canvas.height = Math.round(rect.height * dpr);
    scale = unit * dpr;
    request();
  }
  function sweep() {
    if (reduced.matches || !inView || !image.naturalWidth) return;
    pulse = performance.now();
    first = false;
    request();
  }
  function move(e) {
    if (!inView || !unit || reduced.matches || !e.isPrimary) return;
    clearTimeout(timer);
    const b = canvas.getBoundingClientRect();
    tx = clamp(300 + (e.clientX - b.left - b.width / 2) / unit, 0, 600);
    ty = clamp(300 + (e.clientY - b.top - b.height / 2) / unit, 0, 600);
    aim = 1;
    request();
  }
  function release() {
    clearTimeout(timer);
    if (aim) { aim = 0; request(); }
  }
  function leave(e) {
    if (e.pointerType === 'touch') {
      clearTimeout(timer);
      timer = setTimeout(release, 1100);
    } else release();
  }
  function stop() {
    clearTimeout(timer);
    cancelAnimationFrame(frame);
    frame = power = aim = 0;
    pulse = -3000;
    request();
  }
  const bounds = new ResizeObserver(resize);
  bounds.observe(canvas);
  bounds.observe(image);
  new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
    if (!inView) stop();
    else {
      resize();
      if (first) sweep();
    }
  }).observe(canvas);
  image.addEventListener('load', () => { if (first) sweep(); });
  hero.addEventListener('pointermove', move, {passive:true});
  hero.addEventListener('pointerdown', move, {passive:true});
  hero.addEventListener('pointerup', e => { if (e.pointerType === 'touch') leave(e); });
  hero.addEventListener('pointerleave', leave);
  hero.addEventListener('pointercancel', release);
  hero.addEventListener('focusin', e => { if (e.target.matches(':focus-visible')) sweep(); });
  window.addEventListener('scroll', release, {passive:true});
  window.addEventListener('blur', stop);
  reduced.addEventListener('change', stop);
  document.addEventListener('visibilitychange', stop);
})();
