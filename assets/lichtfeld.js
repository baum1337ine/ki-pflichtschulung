// Die Kurven reagieren kurz auf einen Aufgabenwechsel. Kein fortlaufender Render-Loop.
(() => {
  const canvas = document.querySelector('.lichtfeld');
  const ctx = canvas.getContext('2d');
  if (!ctx) return;
  const hero = canvas.parentElement;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let w, h, frame, phase = 0, target = 0;
  const {sin, cos, PI} = Math;

  function paint() {
    const small = w < 832;
    ctx.clearRect(0, 0, w, h);
    const ink = ctx.createLinearGradient(0, 0, w, 0);
    for (const [at, color] of [
      [0,'#28459c40'], [.28,'#4564fd70'], [.43,'#28caff'], [.51,'#45fbe5'],
      [.63,'#4b8fff'], [.78,'#6753ff'], [.92,'#aa72ff'], [1,'#df9aff']
    ]) ink.addColorStop(at, color);
    ctx.globalCompositeOperation = 'lighter';
    const count = small ? 46 : 86;
    const height = small ? h * .81 : h;
    const offset = h - height;
    // Zwei aufgefächerte Bänder mit gemeinsamen Fluchtpunkten.
    for (let band = 0; band < 2; band++) {
      for (let i = 0; i < count; i++) {
        const u = i / (count - 1);
        const t = phase + u * 1.8;
        ctx.beginPath();
        const x = .485+.038*sin(t);
        const y = .61+.13*cos(t*2)+band*.23;
        const vx = .1+.05*cos(u*PI);
        const vy = -.3-.39*u+band*.91+.1*sin(t);
        ctx.moveTo(-.12*w,offset+height*(.28+u*.6));
        ctx.bezierCurveTo(.24*w,offset+height*(1.16+u*.31), (x-vx)*w,offset+height*(y-vy),
          x*w,offset+height*y);
        ctx.bezierCurveTo((x+vx)*w,offset+height*(y+vy),
          (.69+.17*sin(t))*w,offset+height*(.75-.73*u-band*.86),
          w*1.16,offset+height*(-.42+u*.3+band*1.30+.38*cos(t)));
        ctx.lineWidth = i%11===0 ? 1.3 : .76;
        ctx.globalAlpha = (.18+.36*Math.pow(sin(u*PI*2),4))*(band ? .67 : 1);
        ctx.strokeStyle = ink;
        ctx.stroke();
      }
    }
    // Gleiche Positionen bei jeder Zeichnung vermeiden Flackern.
    for (let n = 1; n <= (small ? 80 : 380); n++) {
      const x = (.35+.65*(n*.61803399%1))*w;
      const y = offset+height*((n*n*.00731)%1);
      const r = n%27 ? .82 : 1.8;
      ctx.globalAlpha = .12+.36*(.5+.5*sin(n+phase));
      ctx.fillStyle = n%4 ? '#b5d2ff' : '#72ffe0';
      ctx.beginPath();
      ctx.arc(x,y,r,0,2*PI);
      ctx.fill();
    }
  }
  function size() {
    w = canvas.clientWidth;
    h = canvas.clientHeight;
    const scale = Math.min(devicePixelRatio || 1, 1.75, 2300/w, 1800/h);
    canvas.width = Math.round(w*scale);
    canvas.height = Math.round(h*scale);
    ctx.setTransform(scale,0,0,scale,0,0);
    paint();
  }
  function shift(value) {
    if (reduced.matches) return;
    target = value * .55;
    cancelAnimationFrame(frame);
    const start = phase;
    const since = performance.now();
    function move(time) {
      const step = Math.min(1, Math.max(0, (time - since) / 600));
      phase = start + (target - start) * (1 - (1-step)**3);
      paint();
      if (step < 1 && !reduced.matches) frame = requestAnimationFrame(move);
    }
    frame = requestAnimationFrame(move);
  }
  if (window.ResizeObserver) new ResizeObserver(size).observe(canvas);
  else { size(); window.addEventListener('resize', size); }
  hero.querySelector('.ki-check').addEventListener('aufgabe', event => shift(event.detail));
})();
