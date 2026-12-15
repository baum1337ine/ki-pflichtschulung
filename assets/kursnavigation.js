// Die Leiste zeigt nur die aktuelle Position auf der geöffneten Seite.
(() => {
  const nav = document.querySelector('.course-hero + nav.course-map');
  const detail = nav?.nextElementSibling;
  if (!nav || !detail?.matches('.detail') || !window.ResizeObserver) return;

  const links = [...nav.querySelectorAll('a[href^="#"]')];
  const sections = links.map(link => document.getElementById(link.hash.slice(1)));
  if (!links.length || sections.some(section => !detail.contains(section))) return;

  const list = document.createElement('div');
  list.id = 'kursnavigation';
  list.append(...links);
  const toggle = document.createElement('button');
  toggle.type = 'button';
  toggle.className = 'map-toggle';
  toggle.setAttribute('aria-controls', list.id);
  toggle.setAttribute('aria-expanded', 'false');
  const label = document.createElement('span');
  const index = document.createElement('small');
  index.setAttribute('aria-hidden', 'true');
  toggle.append(label, index);

  const top = document.createElement('a');
  top.href = '#inhalt';
  top.className = 'map-top';
  top.setAttribute('aria-label', 'Zum Kursanfang');
  top.title = 'Zum Kursanfang';
  nav.replaceChildren(toggle, list, top);
  nav.classList.add('map-ready');

  let current = -1;
  let offset = 0;
  let covered = 0;
  let queued = false;
  function update() {
    queued = false;
    // Die kleine Vorlaufzone berücksichtigt den Abstand über den Abschnittstiteln.
    const line = offset + Math.min(110, innerHeight * .18);
    let active = 0;
    for (let i = 1; i < sections.length && sections[i].getBoundingClientRect().top <= line; i++) active = i;
    // Auf hohen Bildschirmen kann der letzte Abschnitt nicht bis zur Leiste scrollen.
    if (scrollY + innerHeight >= document.documentElement.scrollHeight - 1) active = sections.length - 1;
    const bounds = detail.getBoundingClientRect();
    // Nur die angedockte Leiste verdeckt Buchungslinks im Artikel.
    const topInset = bounds.top <= offset + 1 ? offset : 0;
    if (topInset !== covered) {
      covered = topInset;
      nav.dispatchEvent(new CustomEvent('kursleiste', {detail: covered}));
    }
    const end = innerHeight - offset;
    const distance = Math.max(bounds.height - end, 1);
    const ratio = Math.min(1, Math.max(0, (offset - bounds.top) / distance));
    if (active !== current) {
      links[current]?.removeAttribute('aria-current');
      current = active;
      const title = links[active].textContent.trim();
      links[active].setAttribute('aria-current', 'location');
      label.textContent = title;
      index.textContent = (active + 1) + ' / ' + sections.length;
      toggle.setAttribute('aria-label', 'Abschnitte anzeigen, aktuell ' + title);
    }
    nav.style.setProperty('--map-position', ratio.toFixed(4));
  }
  function schedule() {
    if (queued) return;
    queued = true;
    requestAnimationFrame(update);
  }

  function close() {
    toggle.setAttribute('aria-expanded', 'false');
  }
  function measure() {
    const height = nav.offsetHeight;
    const available = window.visualViewport?.height || innerHeight;
    // Bei sehr kleiner Höhe und starker Vergrößerung gehört der Platz dem Text.
    const pinned = available >= 400 && height <= available / 5;
    offset = pinned ? height : 0;
    nav.toggleAttribute('data-sticky', pinned);
    nav.style.setProperty('--map-height', height + 'px');
    nav.parentElement.style.setProperty('--map-offset', offset + 'px');
    if (!toggle.offsetWidth) close();
    schedule();
  }
  toggle.addEventListener('click', () => {
    if (toggle.getAttribute('aria-expanded') === 'true') return close();
    toggle.setAttribute('aria-expanded', 'true');
    list.scrollTop = 0;
    if (list.getBoundingClientRect().bottom > innerHeight - (document.querySelector('.mobile-booking')?.offsetHeight || 0)) {
      nav.scrollIntoView({block: 'start'});
    }
  });
  nav.addEventListener('click', event => {
    if (event.target.closest('a')) close();
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
      close();
      toggle.focus({preventScroll: true});
    }
  });
  document.addEventListener('pointerdown', event => {
    if (!nav.contains(event.target)) close();
  });
  document.addEventListener('focusin', event => {
    if (nav.contains(event.target) && event.target !== top) return;
    close();
    if (!offset || !detail.contains(event.target) || !event.target.matches(':focus-visible')) return;
    requestAnimationFrame(() => {
      if (event.target !== document.activeElement) return;
      const y = event.target.getBoundingClientRect().top;
      if (y < offset) scrollBy(0, y - offset - 12);
    });
  });
  addEventListener('scroll', schedule, {passive: true});
  addEventListener('resize', measure);
  window.visualViewport?.addEventListener('resize', measure);
  addEventListener('pageshow', measure);
  const observer = new ResizeObserver(measure);
  observer.observe(nav);
  observer.observe(detail);
  measure();
  update();
})();
