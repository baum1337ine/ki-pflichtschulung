(() => {
  const bar = document.querySelector('.mobile-booking');
  if (!bar || !('IntersectionObserver' in window)) return;
  const buttons = [...document.querySelectorAll('[data-inline-booking] a[data-cta-position]')];
  const visible = new Set();
  const mobile = matchMedia('(max-width: 700px)');
  const viewport = window.visualViewport;
  let observer;
  let topInset = 0;
  function updateScrollSpace() {
    const height = bar.hidden ? 0 : bar.getBoundingClientRect().height;
    const constrained = height > (viewport?.height || window.innerHeight) / 3 && !bar.contains(document.activeElement);
    // Keep measuring the dock while it is visually hidden so a text-size change can bring it back.
    bar.style.visibility = constrained ? 'hidden' : '';
    document.documentElement.style.setProperty('--booking-dock-space', (height && !constrained ? height + 12 : 0) + 'px');
  }

  function refresh() {
    if (!mobile.matches) {
      bar.hidden = true;
      updateScrollSpace();
      return;
    }
    if (!bar.contains(document.activeElement)) bar.hidden = visible.size > 0;
    updateScrollSpace();
  }

  function observeButtons() {
    observer?.disconnect();
    visible.clear();
    if (!mobile.matches) {
      refresh();
      return;
    }

    // The full viewport is available as soon as the fixed button is hidden.
    observer = new IntersectionObserver((entries, active) => {
      if (active !== observer) return;
      for (const entry of entries) {
        if (entry.isIntersecting && entry.intersectionRatio >= .98) visible.add(entry.target);
        else visible.delete(entry.target);
      }
      refresh();
    }, {threshold: .98, rootMargin: `-${topInset}px 0px 0px 0px`});
    for (const button of buttons) observer.observe(button);
  }

  bar.addEventListener('focusout', () => requestAnimationFrame(refresh));
  document.addEventListener('focusin', event => {
    if (!mobile.matches || bar.hidden || bar.style.visibility === 'hidden'
      || bar.contains(event.target) || !event.target.matches(':focus-visible')) return;
    requestAnimationFrame(() => {
      if (bar.hidden || bar.style.visibility === 'hidden') return;
      const overlap = event.target.getBoundingClientRect().bottom - bar.getBoundingClientRect().top;
      if (overlap >= 0) window.scrollBy({top: overlap + 14, behavior: 'instant'});
    });
  });
  if ('ResizeObserver' in window) new ResizeObserver(updateScrollSpace).observe(bar);
  // Ein Link hinter der fixierten Kursnavigation ist nicht bedienbar.
  document.querySelector('nav.course-map')?.addEventListener('kursleiste', event => {
    topInset = event.detail;
    if (mobile.matches) observeButtons();
  });
  mobile.addEventListener('change', observeButtons);
  (viewport || window).addEventListener('resize', refresh);
  observeButtons();
})();
