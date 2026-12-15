catalogReady.then(cardElements => {
  if (!cardElements.length) return;
  const selection = document.querySelector('#vergleich-auswahl');
  const items = document.querySelector('#vergleich-auswahl-liste');
  const status = document.querySelector('#vergleich-auswahl-status');
  const open = document.querySelector('#vergleich-oeffnen');
  const dock = document.querySelector('#vergleich-direkt');
  const share = document.querySelector('#vergleich-teilen');
  const remember = document.querySelector('#vergleich-merken');
  const bookmarks = document.querySelector('#merkliste');
  const bookmarkList = document.querySelector('#merkliste-kurse');
  const clearBookmarks = document.querySelector('#merkliste-leeren');
  const pagination = document.querySelector('#katalog-seiten');
  const savedLink = document.querySelector('[data-saved-link]');
  const store = typeof courseBookmarks === 'undefined' ? null : courseBookmarks;
  const storageKey = 'kip-course-selection';
  const courses = new Map();
  const sanitize = values => Array.isArray(values)
    ? [...new Set(values.filter(slug => typeof slug === 'string' && /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)))].slice(0, 3)
    : [];
  let saved = null;
  let selected = [];
  let marked = store?.read() || new Set();
  let storageAvailable = true;
  try { saved = localStorage.getItem(storageKey); } catch { storageAvailable = false; }
  try { selected = sanitize(JSON.parse(saved)); } catch { /* Start with an empty selection. */ }
  const navigatorCanCopy = Boolean(navigator.clipboard?.writeText);

  function render() {
    const available = selected.filter(slug => courses.has(slug));
    for (const [slug, {title, button}] of courses) {
      button.hidden = false;
      const active = selected.includes(slug);
      button.setAttribute('aria-pressed', String(active));
      button.setAttribute('aria-label', (active ? 'Aus Vergleich entfernen: ' : 'Zum Vergleich auswählen: ') + title);
      button.textContent = active ? 'Im Vergleich' : 'Vergleichen';
    }
    items.replaceChildren(...available.map(slug => {
      const item = document.createElement('li');
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = courses.get(slug).title + ' ×';
      button.setAttribute('aria-label', 'Aus Vergleich entfernen: ' + courses.get(slug).title);
      button.addEventListener('click', () => toggle(slug, true));
      item.append(button);
      return item;
    }));
    selection.hidden = available.length === 0 && saved === null;
    open.hidden = available.length < 2;
    share.hidden = open.hidden || !navigatorCanCopy;
    open.href = '/kurse/vergleichen/?kurse=' + encodeURIComponent(available.join(','));
    dock.hidden = open.hidden;
    dock.href = open.href;
    dock.textContent = available.length + ' Kurse vergleichen';
    remember.textContent = saved === null ? 'Auf diesem Gerät merken' : 'Auf diesem Gerät löschen';
    remember.hidden = !storageAvailable || (!selected.length && saved === null);
    renderBookmarks();
  }

  function renderBookmarks() {
    if (!store) return;
    const rows = [];
    for (const [slug, {title, bookmark}] of courses) {
      const active = marked.has(slug);
      bookmark.hidden = false;
      bookmark.setAttribute('aria-pressed', String(active));
      bookmark.setAttribute('aria-label', (active ? 'Aus Merkliste entfernen: ' : 'Kurs merken: ') + title);
      bookmark.textContent = active ? 'Gemerkt' : 'Merken';
      if (!active) continue;
      const row = document.createElement('li');
      const link = document.createElement('a');
      link.href = '/kurse/' + slug + '/';
      const cover = document.createElement('img');
      cover.loading = 'lazy';
      cover.alt = '';
      cover.width = 112;
      cover.height = 63;
      cover.src = '/assets/kurscover/' + slug + '-360.jpg';
      link.append(cover, title);
      const compare = document.createElement('button');
      compare.type = 'button';
      compare.className = 'reset-button';
      compare.setAttribute('aria-pressed', String(selected.includes(slug)));
      compare.textContent = selected.includes(slug) ? 'Im Vergleich' : 'Vergleichen';
      compare.addEventListener('click', () => {
        toggle(slug);
        bookmarkList.children[rows.indexOf(row)]?.querySelector('button').focus();
      });
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'reset-button';
      remove.textContent = 'Entfernen';
      remove.setAttribute('aria-label', 'Entfernen aus der Merkliste: ' + title);
      remove.addEventListener('click', () => {
        const index = rows.indexOf(row);
        marked.delete(slug);
        status.textContent = 'Kurs aus der Merkliste entfernt.';
        persistBookmarks();
        const next = bookmarkList.children[index] || bookmarkList.lastElementChild;
        (next?.querySelector('a') || document.querySelector('#kurssuche')).focus();
      });
      row.append(link, ' ', compare, ' ', remove);
      rows.push(row);
    }
    bookmarkList.replaceChildren(...rows);
    bookmarks.hidden = !rows.length;
    store.count(rows.length);
    bookmarks.querySelector('summary').textContent = 'Merkliste (' + rows.length + ')';
  }

  function persistBookmarks() {
    if (!store.write(marked)) status.textContent += ' Die Merkliste gilt für diese Seite.';
    renderBookmarks();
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
      const next = items.querySelector('button') || (cardButton.isConnected && cardButton)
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
  function registerCards(elements) {
    for (const card of elements) {
      const slug = card.dataset.course;
      const title = card.querySelector('h2 a').textContent;
      const button = card.querySelector('[data-compare-toggle]');
      const bookmark = card.querySelector('[data-bookmark]');
      courses.set(slug, {title, button, bookmark});
      button.addEventListener('click', () => toggle(slug));
      bookmark.addEventListener('click', () => {
        if (marked.delete(slug)) status.textContent = 'Kurs aus der Merkliste entfernt.';
        else {
          marked.add(slug);
          status.textContent = 'Kurs vorgemerkt.';
        }
        persistBookmarks();
      });
    }
    if (pagination.hidden) selected = selected.filter(slug => courses.has(slug));
  }
  function openBookmarks() {
    if (bookmarks.hidden) return;
    bookmarks.open = true;
    bookmarks.querySelector('summary').focus({preventScroll: true});
    bookmarks.scrollIntoView({block: 'start'});
  }
  if (savedLink) {
    // Filter und Suche bleiben beim Sprung innerhalb der Seite erhalten.
    savedLink.setAttribute('href', '#merkliste');
    savedLink.addEventListener('click', event => {
      if (!event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey) openBookmarks();
    });
  }
  window.addEventListener('hashchange', () => {
    if (location.hash === '#merkliste') openBookmarks();
  });
  store?.observe(values => {
    marked = values;
    renderBookmarks();
  });
  registerCards(cardElements);
  document.querySelector('#kursliste').addEventListener('catalog_cards_added', event => {
    registerCards(event.detail);
    render();
    if (location.hash === '#merkliste') openBookmarks();
  });
  clearBookmarks.addEventListener('click', () => {
    marked.clear();
    status.textContent = 'Merkliste geleert.';
    persistBookmarks();
    document.querySelector('#kurssuche').focus();
  });
  if ('ResizeObserver' in window) {
    const observer = new ResizeObserver(() => {
      document.documentElement.style.setProperty('--compare-dock-space', dock.offsetHeight + 24 + 'px');
    });
    observer.observe(dock);
  }
  render();
  if (location.hash === '#merkliste') openBookmarks();
});
