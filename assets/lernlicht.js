// Die Oberfläche folgt dem vorhandenen Katalog und der lokalen Merkliste.
(() => {
  const canvas = document.querySelector('canvas.lernfigur');
  if (!canvas) return;
  const initial = canvas.dataset.figur;
  let current = initial;
  function show(motif = initial) {
    if (current === motif) return;
    current = motif;
    canvas.dataset.figur = motif;
    canvas.dispatchEvent(new CustomEvent('lernfigur', {detail: motif}));
  }

  const results = document.querySelector('#kursliste');
  const form = document.querySelector('.catalog .filters');
  if (results && form) {
    const jump = form.querySelector('.to-results');
    // Erst nach dem Rendern der Treffer reagieren, auch nach Zurück/Vorwärts.
    const update = () => {
      const active = form.elements.q.value.trim() || form.querySelector('select:not([name=sort]) option:checked:not([value=""])');
      show(active && results.firstElementChild ? results.firstElementChild.dataset.topic : initial);
      // Die passende Arbeitsprobe soll beim Sprung zu den Treffern sichtbar bleiben.
      const first = document.querySelector('[data-search-practice]:not([hidden]), #suchmaterial:not([hidden])');
      jump.setAttribute('href', '#' + (first?.id || first?.querySelector('h2')?.id || 'kursanzahl'));
    };
    new MutationObserver(update).observe(results, {childList: true});
    update();
  }

  const topics = document.querySelector('.topic-directory');
  if (topics) {
    let focused, pointed;
    const refresh = () => show(pointed || focused);
    for (const link of document.querySelectorAll('.topic-jumps a, .topic-directory .theme-card a')) {
      const motif = link.dataset.motiv || link.querySelector('[data-motiv]')?.dataset.motiv;
      link.addEventListener('focus', () => { focused = motif; pointed = null; refresh(); });
      link.addEventListener('blur', () => { focused = null; refresh(); });
      link.addEventListener('pointerenter', e => {
        if (e.pointerType !== 'touch') { pointed = motif; refresh(); }
      });
      link.addEventListener('pointerleave', () => { pointed = null; refresh(); });
    }
  }

  const save = document.querySelector('.course-save [data-save-course]');
  if (save) {
    const reflect = () => show(save.getAttribute('aria-pressed') === 'true' ? 'gemerkt' : initial);
    new MutationObserver(reflect).observe(save, {attributes: true, attributeFilter: ['aria-pressed']});
    reflect();
  }

  // Nur die gerade berührte Oberfläche erhält einen Lichtreflex.
  const motion = matchMedia('(prefers-reduced-motion: no-preference)');
  const surfaces = '.page-hero, .theme-card a, .course-cover, #kursliste .course-card, .topic-path li';
  let target, x, y, frame;
  function clear() {
    if (frame) cancelAnimationFrame(frame);
    frame = 0;
    if (!target) return;
    target.style.removeProperty('--licht-x');
    target.style.removeProperty('--licht-y');
    target = null;
  }
  function draw() {
    frame = 0;
    const rect = target.getBoundingClientRect();
    target.style.setProperty('--licht-x', Math.round(x - rect.left) + 'px');
    target.style.setProperty('--licht-y', Math.round(y - rect.top) + 'px');
  }
  function move(e) {
    if (!motion.matches || !e.isPrimary || e.pointerType === 'touch') return;
    const next = e.target.closest(surfaces);
    if (next !== target) clear();
    if (!next) return;
    target = next;
    x = e.clientX;
    y = e.clientY;
    if (!frame) frame = requestAnimationFrame(draw);
  }
  document.addEventListener('pointermove', move, {passive: true});
  document.addEventListener('pointerleave', clear);
  document.addEventListener('pointercancel', clear);
  motion.addEventListener('change', clear);
})();
