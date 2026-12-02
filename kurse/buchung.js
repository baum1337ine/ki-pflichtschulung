(() => {
  const bar = document.querySelector('.mobile-booking');
  if (!bar || !('IntersectionObserver' in window)) return;
  const buttons = [...document.querySelectorAll('[data-inline-booking] a[data-cta-position]')];
  const visible = new Set();
  const mobile = matchMedia('(max-width: 700px)');
  let observer;

  function refresh() {
    if (!mobile.matches) {
      bar.hidden = true;
      return;
    }
    if (!bar.contains(document.activeElement)) bar.hidden = visible.size > 0;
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
  mobile.addEventListener('change', observeButtons);
  observeButtons();
})();
