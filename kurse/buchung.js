(() => {
  const bar = document.querySelector('.mobile-booking');
  if (!bar || !('IntersectionObserver' in window)) return;
  const offers = [...document.querySelectorAll('[data-inline-booking]')];
  const visible = new Set(offers);
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) visible.add(entry.target);
      else visible.delete(entry.target);
    }
    bar.hidden = visible.size > 0;
  });
  for (const offer of offers) observer.observe(offer);
})();
