(() => {
  const bar = document.querySelector('.mobile-booking');
  if (!bar || !('IntersectionObserver' in window)) return;
  const buttons = [...document.querySelectorAll('[data-inline-booking] a[data-cta-position]')];
  const visible = new Set();
  const mobile = matchMedia('(max-width: 700px)');
  const viewport = window.visualViewport;
  let observer;
  function updateScrollSpace() {
    let height = bar.hidden ? 0 : bar.getBoundingClientRect().height;
    if (height > (viewport?.height || window.innerHeight) / 3 && !bar.contains(document.activeElement)) {
      bar.hidden = true;
      height = 0;
    }
    document.documentElement.style.setProperty('--booking-dock-space', (height ? height + 12 : 0) + 'px');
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
    observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        if (entry.isIntersecting && entry.intersectionRatio >= .98) visible.add(entry.target);
        else visible.delete(entry.target);
      }
      refresh();
    }, {threshold: .98});
    for (const button of buttons) observer.observe(button);
  }

  bar.addEventListener('focusout', () => requestAnimationFrame(refresh));
  document.addEventListener('focusin', event => {
    if (!mobile.matches || bar.hidden || bar.contains(event.target) || !event.target.matches(':focus-visible')) return;
    requestAnimationFrame(() => {
      if (bar.hidden) return;
      const overlap = event.target.getBoundingClientRect().bottom - bar.getBoundingClientRect().top;
      if (overlap >= 0) window.scrollBy({top: overlap + 14, behavior: 'instant'});
    });
  });
  if ('ResizeObserver' in window) new ResizeObserver(updateScrollSpace).observe(bar);
  mobile.addEventListener('change', observeButtons);
  (viewport || window).addEventListener('resize', refresh);
  observeButtons();
})();
