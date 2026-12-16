// Eine räumliche Punktwolke pro Seitenkopf. Beschriftungen und Links bleiben im HTML.
(() => {
  const canvas = document.querySelector('canvas.lernfigur');
  const ctx = canvas?.getContext('2d');
  if (!ctx || !window.IntersectionObserver || !window.ResizeObserver) return;
  canvas.parentElement.classList.add('has-figure');
  const hero = canvas.closest('.page-hero') || canvas;
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const { PI, sin, cos, abs, min, max, sqrt } = Math;
  const tau = PI * 2;
  const count = 5200;
  let seed = 8453;
  const random = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
  const grain = Float32Array.from({length: count}, random);
  const gleam = Float32Array.from({length: count}, random);

  // Runde Kanten und Profile werden in denselben Raum wie die Flächen projiziert.
  function wire(ax, ay, bx, by, z, r, u, a, light = .6) {
    const dx = bx - ax, dy = by - ay;
    const s = r * cos(a) / sqrt(dx * dx + dy * dy);
    return [ax + u * dx + dy * s, ay + u * dy - dx * s, z + r * sin(a), light * (1 + .43 * sin(a))];
  }

  function suche(u, a, p) {
    if (p > .76) return wire(10, 11, 37, 39, 1, u < .23 ? 2.5 : 4.8, u, a);
    const glass = p < .2;
    const r = glass ? 26 * sqrt(random()) : 29 + 3.45 * cos(a);
    return [-10 + r * cos(tau * u), -10 + r * sin(tau * u),
      glass ? 6 - r * r / 129 : 4 * sin(a), glass ? (p < .012 ? 1.4 : .18) : .56 + .27 * sin(a)];
  }

  function themen(u, a, p) {
    const layer = Math.floor(p * 3) - 1;
    const edge = random() < .51;
    const x = 42 * (2 * u - 1);
    const z = (42 - abs(x)) * (edge ? Math.sign(cos(a)) : 2 * random() - 1);
    const lip = z > 0 && edge;
    return [x, layer * 23 + (lip ? 5 * sin(a) : 0), z, lip ? .64 : edge ? .83 : .32];
  }

  function chatgpt(u, a, p) {
    const back = p < .42, side = back ? -1 : 1;
    const x = 11 * side, y = 12 * side, z = 11 * side;
    if (p > .85) {
      const r = 3.05;
      return [x + 11 * (Math.floor(random() * 3) - 1) + r * sin(a) * cos(tau * u),
        y + r * cos(a), z + 2 + r * sin(a) * sin(tau * u), .74];
    }
    const type = random();
    if (type < .14) {
      const tip = type < .07;
      return wire(x + side * (tip ? 23 : 11), y + (tip ? 14 : 19), x + side * 22, y + 28, z, 1.7, u, a);
    }
    const t = tau * u;
    const r = type < .33 ? sqrt(random()) : 1 + .07 * cos(a);
    return [x + 31 * r * cos(t), y + 20 * r * sin(t), z + 2 * sin(a),
      (type < .33 ? .09 : .68 + .27 * sin(a)) * (back ? .74 : 1)];
  }

  function entwicklung(u, a, p) {
    if (p < .31) return wire(-10, 33, 10, -33, 6, 3.4, u, a, .7);
    const side = p < .655 ? -1 : 1;
    return wire(41 * side, 0, 21 * side, random() < .5 ? 19 : -19, 0, 4, u, a);
  }

  function compliance(u, a, p) {
    if (p < .12) return wire(-15, -1, -5, 10, 13, 3.3, u, a, .8);
    if (p < .33) return wire(-5, 10, 17, -14, 13, 3.3, u, a, .8);
    const side = random() < .5 ? 1 : -1;
    const skin = p > .76;
    const top = u < .28;
    const t = top ? u / .28 : (u - .28) / .72;
    const radius = skin ? sqrt(random()) : 1 + .038 * cos(a);
    const x = side * 34 * (top ? t : 1 - t ** 3.7) * radius;
    const y = (top ? -42 + 12 * sin(t * PI / 2) : 42 - 72 * (1 - t) ** 1.35) * radius;
    return [x, y, 8 - x * x / 100 + 2.4 * sin(a), skin ? .18 : .66 + .25 * sin(a)];
  }

  function daten(u, a, p) {
    const layer = Math.floor(p * 3) - 1;
    const top = layer === -1 && random() < .33;
    const edge = !top && random() < .5;
    const r = 33 * (top ? sqrt(random()) : 1);
    const y = top ? -8 : edge ? (u < .5 ? -8 : 8) : 16 * u - 8;
    return [r * cos(a), 22 * layer + y, r * sin(a),
      top ? .74 : (edge ? .94 : .39) * (sin(a) < 0 ? .22 : 1)];
  }

  function teams(u, a, p) {
    const side = p < .25 ? -1 : p < .5 ? 1 : 0;
    const scale = side ? .73 : 1;
    const head = u < .44;
    const rim = random() < .36;
    const t = head ? tau * u / .44 : PI * (u - .44) / .56;
    const r = rim ? 1 : sqrt(random());
    const x = (head ? 12 : 21) * cos(t) * r;
    const y = head ? -13 + 12 * sin(t) * r : 21 - 17 * sin(t) * r;
    return [27 * side + scale * x, (side ? -12 : 7) + scale * y, (side ? -9 : 9) + 9 * sqrt(1 - r * r),
      (rim ? .91 : head ? .62 : .4) * (side ? .8 : 1)];
  }

  function gemerkt(u, a, z) {
    if (u < .5) return wire(z < .5 ? -24 : 24, -34, z < .5 ? -24 : 24, 34, 1, 3, u * 2, a);
    if (u < .68) return wire(-24, -34, 24, -34, 1, 3, (u - .5) / .18, a);
    if (u < .88) return wire(z < .5 ? -24 : 24, 34, 0, 18, 1, 3, (u - .68) * 5, a);
    const x = z * 48 - 24;
    return [x, (u - .88) / .12 * (52 + Math.abs(x) * .66) - 34, -2, .23];
  }

  const figures = {suche, themen, chatgpt, entwicklung, compliance, daten, teams, gemerkt};
  const choose = name => typeof name === 'string' && Object.hasOwn(figures, name) ? figures[name] : themen;
  let motif = choose(canvas.dataset.figur);
  const points = new Float32Array(count * 4);
  const from = points.slice(), to = points.slice();
  const duration = 850;
  let width, height, unit, visible, frame, started, last = 0;
  let x = 0, y = 0, tx = 0, ty = 0;

  function build() {
    seed = 37483;
    const pitch = motif === themen ? .49 : motif === daten ? .35 : .08;
    const yaw = motif === themen || motif === teams ? 0 : motif === daten ? .06 : -.22;
    const ca = cos(yaw), sa = sin(yaw), cb = cos(pitch), sb = sin(pitch);
    for (let i = 0, j = 0; i < count; i++, j += 4) {
      const [u, v, w, light] = motif(random(), tau * random(), random());
      const z = ca * w - sa * u;
      const spread = i % 11 ? .85 : 34 * grain[i] ** 3;
      to[j] = ca * u + sa * w + spread * (random() - .5);
      to[j + 1] = cb * v + sb * z + spread * (random() - .5);
      to[j + 2] = cb * z - sb * v;
      to[j + 3] = light;
    }
  }

  let dirty = true;
  function request() {
    if (!frame && visible && unit && !document.hidden) frame = requestAnimationFrame(draw);
  }
  function draw(now) {
    frame = 0;
    if (!visible || !unit || document.hidden) return;
    if (dirty) {
      build();
      dirty = false;
      if (started === undefined) {
        from.set(to);
        started = now;
      }
    }
    // Eine laufende Drehung auch dann stoppen, wenn das change-Ereignis spät eintrifft.
    if (reduce.matches) {
      x = y = tx = ty = 0;
      started = now - duration;
    }
    const t = min(1, max(0, (now - started) / duration));
    const mix = t * t * (3 - 2 * t), crest = sin(PI * mix);
    const ease = 1 - Math.exp(-min(50, now - last) / 86);
    last = now;
    x += (tx - x) * ease;
    y += (ty - y) * ease;
    const a = x * .34 + crest * .45, b = y * .20;
    const ca = cos(a), sa = sin(a), cb = cos(b), sb = sin(b);
    ctx.clearRect(0, 0, width, height);
    ctx.globalCompositeOperation = 'lighter';
    for (let i = 0, j = 0; i < count; i++, j += 4) {
      const f = grain[i], g = gleam[i], blend = mix + (g - .5) * .31 * crest;
      for (let k = j; k < j + 4; k++) points[k] = from[k] + blend * (to[k] - from[k]);
      const xx = points[j] * ca + points[j + 2] * sa;
      const zz = points[j + 2] * ca - points[j] * sa;
      const yy = points[j + 1] * cb + zz * sb;
      const depth = zz * cb - points[j + 1] * sb;
      const scale = unit / (1 - depth * .0027);
      const px = width / 2 + scale * (xx + (g - .5) * crest * 24);
      const py = height / 2 + scale * (yy + (f - .5) * crest * 22);
      const sheen = .5 + .5 * cos((xx - yy * .43) * .14 + depth * .05 - 3 * x + 2 * y);
      const r = scale * (.42 + .38 * f + (g > .977 ? .4 : 0));
      ctx.globalAlpha = min(1, points[j + 3] * (.28 + .6 * g + .29 * sheen) * (1 + depth * .008) * (1 - crest * .38));
      ctx.fillStyle = g > .958 || sheen * f > .59 ? '#ffeed8' : xx + yy * .36 > depth * .38 ? '#ea7954' : '#fcb080';
      ctx.fillRect(px - r / 2, py - r / 2, r, r);
    }
    if (t < 1 || abs(tx - x) + abs(ty - y) > .004) request();
  }

  canvas.addEventListener('lernfigur', event => {
    const next = choose(event.detail);
    if (next === motif) return;
    motif = next;
    from.set(points);
    dirty = true;
    started = performance.now() - (visible && !reduce.matches && !document.hidden ? 0 : duration);
    request();
  });

  function move(e) {
    if (!visible || reduce.matches || !e.isPrimary) return;
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const u = max(-1, min(1, (e.clientX - rect.left) * 2 / rect.width - 1));
    const v = max(-1, min(1, (e.clientY - rect.top) * 2 / rect.height - 1));
    if (tx === u && ty === v) return;
    tx = u;
    ty = v;
    request();
  }
  function reset() {
    tx = ty = 0;
    if (reduce.matches || !visible || document.hidden) {
      x = y = 0;
      if (started !== undefined) started = performance.now() - duration;
    }
    request();
  }
  hero.addEventListener('pointermove', move, {passive: true});
  hero.addEventListener('pointerdown', move, {passive: true});
  hero.addEventListener('pointerleave', reset);
  hero.addEventListener('pointercancel', reset);
  hero.addEventListener('pointerup', e => { if (e.pointerType === 'touch') reset(); });
  reduce.addEventListener('change', reset);
  document.addEventListener('visibilitychange', reset);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    reset();
  }).observe(canvas);
  new ResizeObserver(() => {
    const dpr = min(2, window.devicePixelRatio || 1);
    width = canvas.width = Math.round(canvas.clientWidth * dpr);
    height = canvas.height = Math.round(canvas.clientHeight * dpr);
    unit = min(width, height) / 106;
    request();
  }).observe(canvas);
})();
