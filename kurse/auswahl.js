(() => {
  const list = document.querySelector('#kursliste');
  const selection = document.querySelector('#vergleich-auswahl');
  const items = document.querySelector('#vergleich-auswahl-liste');
  const status = document.querySelector('#vergleich-auswahl-status');
  const open = document.querySelector('#vergleich-oeffnen');
  const dock = document.querySelector('#vergleich-direkt');
  const share = document.querySelector('#vergleich-teilen');
  const remember = document.querySelector('#vergleich-merken');
  const storageKey = 'kip-course-selection';
  const courses = new Map([...list.querySelectorAll('[data-course]')].map(card => [
    card.dataset.course, {title: card.querySelector('h2 a').textContent, button: card.querySelector('[data-compare-toggle]')}
  ]));
  const sanitize = values => Array.isArray(values) ? [...new Set(values.filter(slug => courses.has(slug)))].slice(0, 3) : [];
  let saved = null;
  let selected = [];
  let storageAvailable = true;
  try { saved = localStorage.getItem(storageKey); } catch { storageAvailable = false; }
  try { selected = sanitize(JSON.parse(saved)); } catch { /* Start with an empty selection. */ }
  const navigatorCanCopy = Boolean(navigator.clipboard?.writeText);

  function render() {
    for (const [slug, {title, button}] of courses) {
      button.hidden = false;
      const active = selected.includes(slug);
      button.setAttribute('aria-pressed', String(active));
      button.setAttribute('aria-label', (active ? 'Aus Vergleich entfernen: ' : 'Zum Vergleich auswählen: ') + title);
      button.textContent = active ? 'Im Vergleich' : 'Vergleichen';
    }
    items.replaceChildren(...selected.map(slug => {
      const item = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = courses.get(slug).title + ' ×';
      button.setAttribute('aria-label', 'Aus Vergleich entfernen: ' + courses.get(slug).title);
      button.addEventListener('click', () => toggle(slug, true));
      item.append(button);
      return item;
    }));
    selection.hidden = selected.length === 0;
    open.hidden = selected.length < 2;
    share.hidden = open.hidden || !navigatorCanCopy;
    open.href = '/kurse/vergleichen/?kurse=' + encodeURIComponent(selected.join(','));
    dock.hidden = open.hidden;
    dock.href = open.href;
    dock.textContent = selected.length + ' Kurse vergleichen';
    remember.textContent = saved === null ? 'Auf diesem Gerät merken' : 'Auf diesem Gerät löschen';
    remember.hidden = !storageAvailable || (!selected.length && saved === null);
    if (!selected.length && saved !== null) selection.hidden = false;
  }

  function persist() {
    const value = JSON.stringify(selected);
    try { localStorage.setItem(storageKey, value); } catch { return false; }
    saved = value;
    return true;
  }

  function toggle(slug, fromSelection = false) {
    const index = selected.indexOf(slug);
    if (index >= 0) selected.splice(index, 1);
    else if (selected.length >= 3) {
      status.textContent = 'Du kannst bis zu drei Kurse vergleichen. Entferne zuerst einen Kurs aus der Auswahl.';
      return;
    } else selected.push(slug);
    status.textContent = selected.length + ' von 3 Kursen ausgewählt.';
    if (saved !== null && !persist()) status.textContent += ' Die Auswahl kann gerade nur für diese Seite gespeichert werden.';
    render();
    if (fromSelection) {
      const cardButton = courses.get(slug).button;
      const next = items.querySelector('button') || (!cardButton.closest('[hidden]') && cardButton)
        || document.querySelector('#kurssuche');
      next.focus();
    }
  }

  remember.addEventListener('click', () => {
    if (saved === null) {
      status.textContent = persist() ? 'Diese Auswahl ist auf diesem Gerät gespeichert.'
        : 'Lokales Speichern ist in diesem Browser nicht verfügbar.';
    } else {
      try {
        localStorage.removeItem(storageKey);
        saved = null;
        status.textContent = 'Die gespeicherte Auswahl wurde von diesem Gerät gelöscht.';
      } catch {
        status.textContent = 'Der Browser hat das Löschen blockiert.';
      }
    }
    render();
  });
  share.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(open.href);
      status.textContent = 'Der Auswahllink wurde kopiert.';
    } catch { status.textContent = 'Du kannst die Auswahl öffnen und den Link aus der Adresszeile kopieren.'; }
  });
  for (const [slug, {button}] of courses) button.addEventListener('click', () => toggle(slug));
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(() => {
      document.documentElement.style.setProperty('--compare-dock-space', dock.offsetHeight + 24 + 'px');
    });
    observer.observe(dock);
  }
  render();
})();
