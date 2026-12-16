// Ein räumliches Punktmodell je Aufgabe. Die Aufgabe selbst bleibt im HTML.
(() => {
  const box = document.querySelector('#ki-check');
  const canvas = box?.querySelector('.fallbild');
  const ctx = canvas?.getContext('2d');
  if (!ctx || !window.IntersectionObserver || !window.ResizeObserver) return;

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const { PI, sin, cos, min, max } = Math;
  const count = 5400;
  const points = new Float32Array(4 * count);
  const start = points.slice();
  const forms = [];
  let seed = 8765;
  const random = () => ((seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296);
  const grain = Float32Array.from({length: count}, random);
  const gleam = Float32Array.from({length: count}, random);

  // Die drei sichtbaren Flächen, Falze und das Klebeband des Pakets.
  function parcel(u, v, p, edge) {
    const x = 62 * (u - .5), y = 49 * (v - .5);
    if (p < .08) return [(u - .5) * 12, -24.5, y, 1.22];
    if (p < .11) return [(u - .5) * 12, -24.5 + 13 * v, 24.5, 1.2];
    if (p < .17) return [-24 + 19 * u, 2 + 14 * v, 24.5, edge || v < .35 || (u * 6) % 1 < .4 ? 1.1 : .12];
    if (p < .44) return [x, -24.5, y, edge ? 1.6 : .54];
    if (p < .75) return [x, y, 24.5, edge ? 1.5 : .39];
    return [31, y, 49 * (u - .5), edge ? 1.25 : .24];
  }

  // Versetzte, leicht gewölbte Blätter mit Kopfzeile und Falte.
  function protocol(u, v, p, edge) {
    const back = p < .29;
    const text = p > .78;
    const line = Math.floor(random() * 6);
    const x = text ? -18 + u * (line === 0 ? 22 : line === 5 ? 25 : 36) : (u - .5) * 55;
    const y = text ? (line === 0 ? -24 + v * 4 : -19 + line * 7 + v * 1.8) : (v - .5) * 68;
    const turn = back ? -.22 : .095;
    const crease = max(0, x - y - 49);
    return [
      x * cos(turn) - y * sin(turn) + (back ? -9 : 9) - crease,
      y * cos(turn) + x * sin(turn) + (back ? -6 : 6) + crease,
      (back ? -11 : 9) + x * x / 310 + crease / 3,
      (edge ? 1.6 : crease ? .69 : text ? 1.16 : .21) * (back ? .59 : 1),
    ];
  }

  function bars(u, v, p, edge) {
    const n = p < .22 ? 0 : p < .55 ? 1 : 2;
    const h = 26 + 23 * n, x = (n - 1) * 31;
    const face = random() * (h * 2 + 19);
    const top = face < 19;
    const side = face > h + 19;
    return [
      x + (side ? 10 : 20 * (u - .5)),
      34 - h * (top ? 1 : v),
      top ? 20 * (v - .5) : side ? 20 * (u - .5) : 10,
      edge ? 1.4 : top ? 1.1 : side ? .26 : .72 - v * .34,
    ];
  }

  // Ringe, Haken und Griff sind aus runden Profilen aufgebaut.
  function result(u, v, p, check) {
    const angle = u * PI * 2;
    const c = cos(v * PI * 2), s = sin(v * PI * 2);
    if (p < (check ? .53 : .7)) {
      const offset = check ? 0 : -10;
      const radius = check ? 40 + 2.1 * c : 28 + 3.9 * c;
      return [offset + radius * cos(angle), offset + radius * sin(angle), 4 * s, .44 + .22 * s];
    }
    if (!check) {
      const d = 11 + u * 27;
      const r = u < .26 ? 2 : 3.7;
      return [d + c * r, d - c * r, s * r * 1.41, u < .33 ? .95 : .49];
    }
    const short = p < .71;
    const x = short ? -21 + u * 16 : -5 + u * 28;
    const y = short ? u * 16 : 16 - u * 32;
    return [x + c * 3, y + (short ? -1 : 1) * c * 3, 8 + s * 4, .74 + .2 * s];
  }

  function build(index) {
    const shape = new Float32Array(points.length);
    const yaw = [-.64, -.27, -.42, -.22, -.28][index];
    const pitch = [.46, .12, .32, .21, .07][index];
    const sample = [parcel, protocol, bars][index];
    for (let i = 0; i < count; i++) {
      const edge = i % 5 === 0;
      let u = random(), v = random();
      if (edge && index < 3) {
        if (i % 2) u = Math.round(u);
        else v = Math.round(v);
      }
      const p = random();
      const [x, y, z, light] = sample
        ? sample(u, v, p, edge)
        : result(u, v, p, index === 3);
      const depth = z * cos(yaw) - x * sin(yaw);
      const dust = i % 11 ? .55 : 38 * grain[i] ** 3;
      shape[4 * i] = x * cos(yaw) + z * sin(yaw) + dust * (random() - .5);
      shape[4 * i + 1] = y * cos(pitch) + depth * sin(pitch) + dust * (random() - .5);
      shape[4 * i + 2] = depth * cos(pitch) - y * sin(pitch);
      shape[4 * i + 3] = light;
    }
    return shape;
  }

  let width, height, unit, frame, visible, begun = 0, mode = 0;
  let x = 0, y = 0, targetX = 0, targetY = 0;
  function request() {
    if (visible && unit && !document.hidden && !frame) frame = requestAnimationFrame(draw);
  }

  function draw(now) {
    frame = 0;
    if (!visible || document.hidden || !unit) return;
    const goal = forms[mode] ??= build(mode);
    if (!begun) {
      begun = now - (reduced.matches ? 1000 : 0);
      start.set(goal);
    }
    const t = reduced.matches ? 1 : min(1, max(0, (now - begun) / 940));
    const mix = t * t * (3 - 2 * t);
    const crest = sin(PI * mix);
    x += (targetX - x) * .15;
    y += (targetY - y) * .15;
    const a = x * .33 + crest * .48, b = y * .25;
    const ca = cos(a), sa = sin(a), cb = cos(b), sb = sin(b);
    ctx.clearRect(0, 0, width, height);
    ctx.globalCompositeOperation = 'lighter';
    for (let i = 0, j = 0; i < count; i++, j += 4) {
      const f = grain[i], g = gleam[i];
      const blend = mix + (g - .5) * .29 * crest;
      for (let n = j; n < j + 4; n++) points[n] = start[n] + blend * (goal[n] - start[n]);
      const xx = points[j] * ca + points[j + 2] * sa;
      const zz = points[j + 2] * ca - points[j] * sa;
      const yy = points[j + 1] * cb + zz * sb;
      const depth = zz * cb - points[j + 1] * sb;
      const scale = unit / (1 - depth * .0029);
      const px = width / 2 + scale * (xx + (g - .5) * crest * 24);
      const py = height / 2 + scale * (yy + (f - .5) * crest * 27);
      const sheen = .5 + .5 * cos((xx - yy * .43) * .14 + depth * .05 - 3 * x + 2 * y);
      const radius = scale * (.39 + .38 * f + (g > .977 ? .37 : 0));
      const lit = points[j + 3];
      ctx.globalAlpha = min(1, lit * (.28 + .6 * g + .29 * sheen) * (1 + depth * .008) * (1 - crest * .38));
      ctx.fillStyle = g > .958 || sheen * f > .59 ? '#ffeed8' : xx + yy * .36 > depth * .38 ? '#ea7954' : '#fcb080';
      ctx.fillRect(px - radius / 2, py - radius / 2, radius, radius);
      if (g > .98) {
        ctx.globalAlpha *= .068;
        ctx.fillRect(px - radius * 2, py - radius * 2, radius * 4, radius * 4);
      }
    }
    if (t < 1 || Math.abs(targetX - x) + Math.abs(targetY - y) > .004) request();
  }

  box.addEventListener('aufgabe', ({detail}) => {
    if (![0, .5, 1, 1.5, 2, 2.5].includes(detail)) return;
    start.set(points);
    mode = Number.isInteger(detail) ? detail : box.querySelector('.feedback')?.dataset.correct === 'true' ? 3 : 4;
    begun = performance.now() - (visible && !reduced.matches ? 0 : 1000);
    request();
  });

  function move(event) {
    if (!visible || reduced.matches) return;
    const rect = canvas.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const tx = max(-1, min(1, (event.clientX - rect.left) / rect.width * 2 - 1));
    const ty = max(-1, min(1, (event.clientY - rect.top) / rect.height * 2 - 1));
    if (tx === targetX && ty === targetY) return;
    targetX = tx;
    targetY = ty;
    request();
  }
  function reset() {
    targetX = targetY = 0;
    if (reduced.matches) {
      x = y = 0;
      if (begun) begun = performance.now() - 1000;
    }
    request();
  }
  box.addEventListener('pointermove', move, {passive: true});
  box.addEventListener('pointerdown', move, {passive: true});
  box.addEventListener('pointerleave', reset);
  box.addEventListener('pointercancel', reset);
  box.addEventListener('pointerup', event => { if (event.pointerType === 'touch') reset(); });
  reduced.addEventListener('change', reset);
  document.addEventListener('visibilitychange', reset);
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    reset();
  }).observe(canvas);
  new ResizeObserver(() => {
    const rect = canvas.getBoundingClientRect();
    const dpr = min(2, window.devicePixelRatio || 1);
    width = canvas.width = Math.round(rect.width * dpr);
    height = canvas.height = Math.round(rect.height * dpr);
    unit = min(width, height) / 106;
    request();
  }).observe(canvas);
})();
