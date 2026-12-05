(async () => {
  const form = document.querySelector('#kursvergleich-auswahl');
  const table = document.querySelector('#vergleich-liste');
  const status = document.querySelector('#vergleich-status');
  const loadStatus = document.querySelector('#vergleich-ladestatus');
  const differences = document.querySelector('#vergleich-unterschiede');
  const differenceStatus = document.querySelector('#vergleich-unterschiede-status');
  const search = document.querySelector('#vergleich-suche');
  const retry = document.querySelector('#vergleich-neuladen');
  const empty = document.querySelector('#vergleich-leer');
  const clear = document.querySelector('#vergleich-leeren');
  const overview = document.querySelector('#vergleich-ueberblick');
  const shortList = document.querySelector('#vergleich-kurzliste');
  const shortCard = document.querySelector('#vergleich-kurzkarte');
  const choices = document.querySelector('#vergleich-kurse-waehlen');
  const columns = [['Ergebnis', 'goal'], ['Für wen', 'level'], ['Werkzeuge', 'tools'], ['Voraussetzungen', 'requires'],
    ['Videolänge', 'duration'], ['Arbeitsprobe', 'trial'], ['Zugang zur Probe', 'sampleAccess']];
  const tableWrapper = table.closest('.table-wrap');
  const selection = new URLSearchParams(location.search).get('kurse');
  const requested = selection?.split(',').filter(Boolean) || [];
  const blankSelection = selection === '';
  const requestedSelection = requested.length > 0;
  if (requestedSelection || blankSelection) {
    tableWrapper.hidden = true;
    if (overview) overview.hidden = true;
    loadStatus.textContent = 'Kursauswahl wird geladen.';
    loadStatus.hidden = false;
  }
  const response = await fetch(form.dataset.index).catch(() => null);
  const data = response?.ok ? await response.json().catch(() => null) : null;
  if (!data) {
    tableWrapper.hidden = blankSelection;
    if (overview) overview.hidden = blankSelection;
    empty.hidden = !blankSelection;
    loadStatus.textContent = blankSelection ? 'Die Kursdaten konnten nicht geladen werden. Der Vergleich bleibt leer.'
      : 'Die Kursdaten konnten nicht geladen werden. Die Tabelle zeigt drei Beispielkurse.';
    loadStatus.hidden = false;
    retry.href = location.href;
    retry.hidden = false;
    return;
  }
  const courses = new Map(Object.entries(data));
  const selectors = [...form.querySelectorAll('select')];
  const defaults = form.dataset.defaults.split(',');

  function showDifferences(selected) {
    const comparison = selected.map(slug => courses.get(slug));
    let hiddenCount = 0;
    for (const [, key] of columns) {
      const values = comparison.map(course => JSON.stringify(course[key]));
      const shared = values[0] && values.every(value => value === values[0]);
      const hide = differences.checked && shared;
      if (hide) hiddenCount++;
      tableWrapper.querySelectorAll('[data-compare-field="' + key + '"]').forEach(cell => { cell.hidden = hide; });
    }
    differenceStatus.textContent = differences.checked
      ? (hiddenCount ? hiddenCount + (hiddenCount === 1 ? ' gemeinsame Angabe ausgeblendet.' : ' gemeinsame Angaben ausgeblendet.')
        : 'Alle sichtbaren Angaben unterscheiden sich.')
      : '';
  }

  function render(selected) {
    if (shortList && shortCard && overview) {
      shortList.replaceChildren(...selected.map(slug => {
        const course = courses.get(slug);
        const card = shortCard.content.firstElementChild.cloneNode(true);
        const title = card.querySelector('h3 a');
        title.href = course.path;
        title.textContent = course.title;
        card.querySelector('[data-compare-brief-meta]').textContent = course.level + ' · ' + course.duration;
        card.querySelector('[data-compare-brief-goal]').textContent = course.goal;
        card.querySelector('[data-compare-brief-tools]').textContent = course.tools;
        card.querySelector('[data-compare-brief-sample]').href = course.sample;
        const access = card.querySelector('[data-compare-brief-access]');
        if (access) access.textContent = course.sampleAccess || '';
        return card;
      }));
      overview.hidden = !selected.length;
    }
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
      for (const [label, key] of columns) {
        const value = course[key];
        const cell = row.insertCell();
        cell.dataset.compareField = key;
        cell.setAttribute('role', 'cell');
        const caption = document.createElement('span');
        caption.className = 'comparison-key';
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
          cell.append(Array.isArray(value) || !value ? 'Siehe Kursseite' : value);
        }
        if (key === 'requires' && value.length) {
          const details = document.createElement('a');
          details.href = course.path + '#voraussetzungen';
          details.className = 'action-link';
          details.textContent = 'Voraussetzungen auf der Kursseite';
          details.setAttribute('aria-label', details.textContent + ' · ' + course.title);
          cell.append(details);
        }
      }
      const sampleCell = row.insertCell();
      sampleCell.setAttribute('role', 'cell');
      const sampleLink = document.createElement('a');
      sampleLink.href = course.sample;
      sampleLink.className = 'action-link';
      sampleLink.textContent = 'Arbeitsprobe';
      sampleCell.append(sampleLink);
      if (course.watch) {
        const watch = document.createElement('a');
        watch.href = course.watch;
        watch.className = 'action-link';
        watch.textContent = 'Video';
        sampleCell.append(' · ', watch);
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
      buy.setAttribute('aria-label', buy.textContent + ' · ' + course.title);
      cell.append(buy);
      return row;
    });
    table.replaceChildren(...rows);
    tableWrapper.hidden = selected.length === 0;
    empty.hidden = selected.length !== 0;
    clear.hidden = selected.length === 0;
    differences.disabled = selected.length < 2;
    if (differences.disabled) differences.checked = false;
    showDifferences(selected);
    status.textContent = selected.length === 0 ? 'Der Vergleich ist leer. Wähle zwei Kurse aus.'
      : selected.length === 1 ? 'Ein Kurs ausgewählt. Wähle einen zweiten Kurs zum Vergleichen.'
      : selected.length + ' Kurse im Vergleich.';
  }

  const available = [...new Set(requested)].filter(slug => courses.has(slug)).slice(0, 3);
  const revised = requestedSelection && available.length !== requested.length;
  let current = blankSelection ? [] : available.length ? available : defaults;
  differences.addEventListener('change', () => showDifferences(current));
  const normalized = value => value.toLocaleLowerCase('de-DE').normalize('NFD').replace(/\p{M}/gu, '');
  const labels = new Map([...courses].map(([slug, course]) => [slug, normalized(course.title + ' ' + course.tools)]));
  function updateOptions(selected) {
    const words = normalized(search.value.trim()).split(/\s+/).filter(Boolean);
    for (const [index, select] of selectors.entries()) {
      const value = selected[index] || '';
      const options = [new Option('Kurs auswählen', '')];
      for (const [slug, course] of courses) {
        if (slug !== value && !words.every(word => labels.get(slug).includes(word))) continue;
        const option = new Option(course.title, slug);
        option.disabled = slug !== value && selected.includes(slug);
        options.push(option);
      }
      select.replaceChildren(...options);
      select.value = value;
    }
  }
  updateOptions(current);
  search.addEventListener('input', () => updateOptions(selectors.map(select => select.value)));
  form.addEventListener('change', event => {
    if (selectors.includes(event.target)) updateOptions(selectors.map(select => select.value));
  });
  if (available.length || blankSelection) render(current);
  else tableWrapper.hidden = false;
  loadStatus.hidden = !revised;
  if (revised) loadStatus.textContent = available.length
    ? 'Die geteilte Auswahl war unvollständig. Verfügbare Kurse bleiben ausgewählt.'
    : 'Die geteilte Auswahl enthält keine verfügbaren Kurse. Die Tabelle zeigt drei Beispiele.';
  form.hidden = false;
  if (choices) choices.open = !requestedSelection || current.length < 2;
  showDifferences(current);
  clear.addEventListener('click', () => {
    const url = new URL(location.href);
    url.searchParams.set('kurse', '');
    history.replaceState(history.state, '', url);
    current = [];
    if (choices) choices.open = true;
    search.value = '';
    updateOptions(current);
    loadStatus.hidden = true;
    render(current);
    empty.querySelector('a').focus();
  });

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
    current = selected;
    loadStatus.hidden = true;
    render(current);
  });
})();
