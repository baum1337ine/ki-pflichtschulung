// Eine Merkliste für Startseite, Kursdetails und Katalog. Nur ausdrückliche
// Nutzeraktionen schreiben in den Speicher, nie ein Seitenaufruf.
const courseBookmarks = (() => {
  const key = 'kip-course-bookmarks';
  const link = document.querySelector('[data-saved-link]');
  const save = document.querySelector('[data-save-course]');
  const message = document.querySelector('.save-status');
  const valid = slug => typeof slug === 'string' && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug);

  function read() {
    let raw;
    try { raw = localStorage.getItem(key); } catch { return null; }
    try {
      const values = JSON.parse(raw);
      return new Set(Array.isArray(values) ? values.filter(valid) : []);
    } catch { return new Set(); }
  }

  function write(values) {
    try {
      if (values.size) localStorage.setItem(key, JSON.stringify([...values]));
      else localStorage.removeItem(key);
      return true;
    } catch { return false; }
  }

  function observe(update) {
    function refresh() {
      const values = read();
      if (values) update(values);
    }
    window.addEventListener('storage', event => {
      if (event.key === key || event.key === null) refresh();
    });
    window.addEventListener('pageshow', event => {
      if (event.persisted) refresh();
    });
  }

  function count(size) {
    if (!link) return;
    link.hidden = size === 0;
    link.dataset.count = String(size);
    link.textContent = 'Merkliste (' + size + ')';
    link.setAttribute('aria-label', link.textContent);
  }

  function render(values) {
    count(values.size);
    if (!save) return;
    const active = values.has(save.dataset.saveCourse);
    save.hidden = false;
    save.setAttribute('aria-pressed', String(active));
    save.textContent = active ? 'Gemerkt' : 'Kurs merken';
    if (message) message.textContent = '';
  }

  // Der Katalog kennt nach dem Laden alle verfügbaren Kurse und zählt selbst.
  if (!document.querySelector('#merkliste')) {
    render(read() || new Set());
    observe(render);
  }
  save?.addEventListener('click', () => {
    const slug = save.dataset.saveCourse;
    const values = read();
    const remove = values?.delete(slug);
    if (!remove && valid(slug)) values?.add(slug);
    if (!values || !valid(slug) || !write(values)) {
      if (message) message.textContent = 'Der Browser konnte die Merkliste nicht speichern.';
      return;
    }
    render(values);
    if (message) message.textContent = remove ? 'Aus der Merkliste entfernt.' : 'Auf diesem Gerät gemerkt.';
  });

  return {read, write, observe, count};
})();

(() => {
  const exercise = document.querySelector('#mitmachbeispiel');
  if (!exercise) return;
  function reveal(hash, fromHashChange = false) {
    if (hash !== '#praxis-ergebnis' && hash !== '#mitmach-ergebnis') return;
    const target = document.getElementById(hash.slice(1));
    // Bei überführten Übungen ist mitmach-ergebnis der alte Sprunganker.
    const solution = target?.matches('details') ? target : target?.nextElementSibling;
    if (!solution?.matches('details')) return;
    // Der Klick öffnet sofort. Ein nachgereichtes hashchange darf den Fokus
    // nicht vom bereits angesteuerten Folgelink zurück auf die Überschrift ziehen.
    if (fromHashChange && solution.contains(document.activeElement)) return;
    solution.open = true;
    solution.querySelector('summary')?.focus({preventScroll: true});
  }
  // Auch nach manuellem Zuklappen funktioniert derselbe Link ein zweites Mal.
  exercise.querySelectorAll('a[href="#praxis-ergebnis"], a[href="#mitmach-ergebnis"]').forEach(link => {
    link.addEventListener('click', event => {
      if (!event.defaultPrevented && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) reveal(link.hash);
    });
  });
  window.addEventListener('hashchange', () => reveal(location.hash, true));
  reveal(location.hash);
})();
