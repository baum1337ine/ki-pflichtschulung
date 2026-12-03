(async () => {
  const form = document.querySelector('#kursvergleich-auswahl');
  const table = document.querySelector('#vergleich-liste');
  const status = document.querySelector('#vergleich-status');
  const loadStatus = document.querySelector('#vergleich-ladestatus');
  const tableWrapper = table.closest('.table-wrap');
  const requested = new URLSearchParams(location.search).get('kurse')?.split(',') || [];
  const requestedSelection = requested.length >= 2 && requested.length <= 3;
  if (requestedSelection) {
    tableWrapper.hidden = true;
    loadStatus.textContent = 'Kursauswahl wird geladen.';
    loadStatus.hidden = false;
  }
  const response = await fetch(form.dataset.index).catch(() => null);
  const data = response?.ok ? await response.json().catch(() => null) : null;
  if (!data) {
    tableWrapper.hidden = false;
    if (requestedSelection) loadStatus.textContent = 'Deine Auswahl konnte nicht geladen werden. Die Tabelle zeigt drei Beispielkurse.';
    return;
  }
  const courses = new Map(Object.entries(data));
  const selectors = [...form.querySelectorAll('select')];
  const defaults = form.dataset.defaults.split(',');

  function render(selected) {
    const rows = selected.map(slug => {
      const course = courses.get(slug);
      const row = document.createElement('tr');
      row.setAttribute('role', 'row');
      const title = document.createElement('th');
      title.scope = 'row';
      title.setAttribute('role', 'rowheader');
      const titleLink = document.createElement('a');
      titleLink.href = course.path;
      titleLink.textContent = course.title;
      title.append(titleLink);
      row.append(title);
      for (const [label, value] of [['Ergebnis', course.goal], ['Für wen', course.level], ['Voraussetzungen', course.requires], ['Videolänge', course.duration]]) {
        const cell = row.insertCell();
        cell.setAttribute('role', 'cell');
        const caption = document.createElement('span');
        caption.className = 'comparison-key';
        caption.setAttribute('aria-hidden', 'true');
        caption.textContent = label;
        cell.append(caption);
        if (Array.isArray(value) && value.length) {
          const requirements = document.createElement('ul');
          requirements.className = 'compare-requirements';
          for (const requirement of value) {
            const item = document.createElement('li');
            item.textContent = requirement;
            requirements.append(item);
          }
          cell.append(requirements);
        } else {
          cell.append(Array.isArray(value) ? 'Siehe Kursseite' : value);
        }
      }
      const cell = row.insertCell();
      cell.setAttribute('role', 'cell');
      const buy = document.createElement('a');
      buy.href = course.udemy;
      buy.rel = 'sponsored';
      buy.className = 'action-link';
      buy.dataset.udemyCourse = slug;
      buy.dataset.ctaPosition = 'comparison';
      buy.textContent = 'Kurs und Preis auf Udemy ansehen';
      cell.append(buy);
      return row;
    });
    table.replaceChildren(...rows);
    status.textContent = `${selected.length} Kurse im Vergleich.`;
  }

  const valid = requestedSelection && new Set(requested).size === requested.length
    && requested.every(slug => courses.has(slug));
  const current = valid ? requested : defaults;
  selectors.forEach((select, index) => {
    for (const [slug, course] of courses) select.add(new Option(course.title, slug));
    select.value = current[index] || '';
  });
  if (valid) render(current);
  tableWrapper.hidden = false;
  loadStatus.hidden = true;
  form.hidden = false;

  form.addEventListener('submit', event => {
    event.preventDefault();
    const selected = selectors.map(select => select.value).filter(Boolean);
    if (selected.length < 2 || new Set(selected).size !== selected.length) {
      status.textContent = 'Bitte wähle unterschiedliche Kurse aus.';
      return;
    }
    const url = new URL(location.href);
    url.searchParams.set('kurse', selected.join(','));
    history.replaceState(history.state, '', url);
    render(selected);
  });
})();
