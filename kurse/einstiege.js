// Schnellauswahl verwendet dieselben Felder, Treffer und URLs wie die normale Suche.
(() => {
  const form = document.querySelector('form.filters');
  const picks = form.querySelector('.course-starts');
  const count = document.querySelector('#kursanzahl');
  const chips = document.querySelector('#aktive-filter');
  const pages = document.querySelector('#katalog-seiten');
  function enablePicks() {
    for (const button of picks.querySelectorAll('button')) button.disabled = !pages.hidden;
  }
  function refresh() {
    picks.hidden = [...new FormData(form).values()].some(value => value !== '');
  }
  picks.addEventListener('click', event => {
    const button = event.target.closest('button[data-pick]');
    if (!button || !pages.hidden) return;
    for (const [key, value] of new URLSearchParams(button.dataset.pick)) {
      form.elements.namedItem(key).value = value;
    }
    form.dispatchEvent(new Event('input', {bubbles: true}));
    count.focus({preventScroll: true});
    count.scrollIntoView({block: 'start'});
  });
  enablePicks();
  new MutationObserver(enablePicks).observe(pages, {attributes: true, attributeFilter: ['hidden']});
  const observer = new MutationObserver(refresh);
  observer.observe(chips, {attributes: true, attributeFilter: ['hidden'], childList: true});
  form.addEventListener('input', refresh);
  form.addEventListener('reset', refresh);
  window.addEventListener('pageshow', refresh);
  refresh();
})();
