(() => {
  'use strict';
  const section = document.querySelector('.werkzeugquelle');
  const source = section.querySelector('[data-wq-source]');
  const status = section.querySelector('[data-wq-status]');
  const manual = section.querySelector('[data-wq-manual]');
  // Resolve only the static link, never the current URL, file names or form content.
  const canonical = document.querySelector('link[rel="canonical"]').href;
  const link = section.querySelector('[data-wq-link]');
  const picker = section.querySelector('[data-wq-picker]');
  let destination = new URL(link.getAttribute('href'), canonical).href;
  let request = 0;
  function clearCopy() {
    manual.hidden = true;
    manual.value = '';
    status.textContent = '';
    request++;
  }
  if (picker) {
    // Only an exact match against the build's allowlist can select an exercise.
    const choices = Array.from(picker.options, option => ({hash: option.value, title: option.dataset.title}));
    function selectTarget(hash) {
      const entry = choices.find(choice => choice.hash === hash) || choices[0];
      clearCopy();
      picker.value = entry.hash;
      destination = canonical + entry.hash;
      link.setAttribute('href', new URL(canonical).pathname + entry.hash);
      source.querySelector('cite').textContent = entry.title;
      source.querySelector('[data-wq-stop]').textContent = /[.?!]$/.test(entry.title) ? '' : '.';
      source.querySelector('[data-wq-url]').textContent = destination;
    }
    picker.addEventListener('change', () => selectTarget(picker.value));
    window.addEventListener('hashchange', () => selectTarget(location.hash));
    selectTarget(location.hash);
    picker.closest('label').hidden = false;
  }
  const date = new Intl.DateTimeFormat('de-DE', {dateStyle: 'long'});
  function setDate() {
    source.querySelector('[data-wq-date]').textContent = ' · Abgerufen am ' + date.format(new Date()) + '.';
  }
  setDate();
  window.addEventListener('pageshow', setDate);
  for (const button of section.querySelectorAll('[data-wq-copy]')) {
    button.hidden = false;
    button.addEventListener('click', async () => {
      clearCopy();
      const current = request;
      setDate();
      const cite = button.dataset.wqCopy === 'source';
      const value = cite ? source.textContent : destination;
      try {
        await navigator.clipboard.writeText(value);
        if (current !== request) return;
        status.textContent = cite ? 'Quelle kopiert.' : 'Link kopiert.';
      } catch {
        if (current !== request) return;
        status.textContent = 'Der Text ist markiert. Bitte kopiere ihn über das Menü oder mit der Tastatur.';
        manual.value = value;
        manual.hidden = false;
        manual.focus();
        manual.select();
      }
    });
  }

  // Only an initial visit to the dedicated link may start the built-in sample.
  // Hash changes, history navigation and restored file selections must leave work intact.
  const start = document.querySelector('[data-csv-example]');
  if (start && !start.hidden && location.hash === '#beispiel'
      && performance.getEntriesByType('navigation')[0]?.type === 'navigate'
      && ![...document.querySelectorAll('[data-csv-tool] input[type=file]')].some(input => input.files.length)) {
    start.click();
  }
})();
