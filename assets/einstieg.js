// Die Eingabe bleibt bis zum Absenden im Browser. Enter ohne Auswahl nutzt immer die reguläre Suche.
(() => {
  const form = document.querySelector('form[data-hints]');
  const field = form.elements.q;
  const panel = form.querySelector('.course-hints');
  const list = panel.querySelector('[role="listbox"]');
  const status = form.querySelector('.hint-status');
  const normalize = text => text.toLowerCase().replaceAll('ß', 'ss').normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  let data;
  let active = -1;
  let matches = [];
  let revision = 0;

  function courses() {
    if (!data) {
      data = fetch(form.dataset.hints).then(response => {
        if (!response.ok) throw new Error('Vorschläge nicht verfügbar');
        return response.json();
      }).then(rows => rows.filter(row => /^[a-z0-9-]+$/.test(row.slug))
        .map(row => ({...row, subject: normalize(row.title), terms: normalize(row.keywords)})));
    }
    return data;
  }
  function close() {
    revision++;
    active = -1;
    field.removeAttribute('aria-activedescendant');
    field.setAttribute('aria-expanded', 'false');
    status.textContent = '';
    panel.hidden = true;
  }
  function choose(i) {
    if (matches[i]) window.location.assign('/kurse/' + matches[i].slug + '/');
  }
  function node(tag, text) {
    const n = document.createElement(tag);
    n.textContent = text;
    return n;
  }
  async function render() {
    close();
    const token = revision;
    const term = normalize(field.value);
    if (term.length < 2) return;
    let rows;
    try { rows = await courses(); } catch { data = null; return; }
    if (token !== revision || document.activeElement !== field) return;
    const words = term.split(' ').filter(word => !['fur', 'mit', 'ich', 'und', 'in'].includes(word));
    if (!words.length) return;
    function score(course) {
      let points = 0;
      for (const word of words) {
        if (course.subject.includes(word)) points += 4;
        else if (course.terms.includes(word)) points += 2;
        else return 0;
      }
      return points + (course.subject.startsWith(term) ? 3 : 0) +
        (course.subject === term ? 20 : 0) + (course.level === 'Einstieg' ? 2 : 0) +
        (course.terms.split(' ').includes(term) ? 1 : 0);
    }
    matches = rows.map(course => ({course, priority: score(course)})).filter(row => row.priority > 0)
      .sort((a, b) => b.priority - a.priority).slice(0, 3).map(row => row.course);
    if (!matches.length) return;
    list.replaceChildren(...matches.map(({title, duration, level}, i) => {
      const option = document.createElement('div');
      option.id = 'kurstipp-' + i;
      option.setAttribute('role', 'option');
      option.setAttribute('aria-selected', 'false');
      option.append(node('strong', title), node('small', [level, duration].filter(Boolean).join(' · ')));
      option.addEventListener('click', () => choose(i));
      return option;
    }));
    panel.hidden = false;
    field.setAttribute('aria-expanded', 'true');
    status.textContent = (matches.length === 1 ? 'Ein Kurstipp.' : matches.length + ' Kurstipps.') +
      ' Mit den Pfeiltasten auswählen oder mit Enter alle Ergebnisse anzeigen.';
  }
  field.autocomplete = 'off';
  field.setAttribute('role', 'combobox');
  field.setAttribute('aria-controls', list.id);
  field.setAttribute('aria-autocomplete', 'list');
  field.setAttribute('aria-expanded', 'false');
  field.addEventListener('focus', render);
  field.addEventListener('input', render);
  field.addEventListener('keydown', event => {
    if (event.isComposing || panel.hidden) return;
    if (event.key === 'Escape') {
      event.preventDefault();
      close();
    } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      active = event.key === 'ArrowDown' ? (active + 1) % matches.length :
        active < 1 ? matches.length - 1 : active - 1;
      [...list.children].forEach((item, i) => item.setAttribute('aria-selected', String(i === active)));
      const item = list.children[active];
      field.setAttribute('aria-activedescendant', item.id);
      item.scrollIntoView({block: 'nearest'});
    } else if (event.key === 'Enter' && active >= 0) {
      event.preventDefault();
      choose(active);
    }
  });
  list.addEventListener('mousedown', event => event.preventDefault());
  form.addEventListener('focusout', event => {
    if (event.relatedTarget && !form.contains(event.relatedTarget)) close();
  });
  document.addEventListener('pointerdown', event => {
    if (!form.contains(event.target)) close();
  });
  form.addEventListener('submit', close);
  window.addEventListener('pagehide', close);

  const mini = document.querySelector('[data-mini]');
  const feedback = mini.querySelector('.mini-feedback');
  const choices = mini.querySelectorAll('[data-import-choice]');
  const ids = [...document.querySelectorAll('.sample-sheet tbody tr')].map(row => row.querySelector('code').textContent);
  if (ids.length !== 2 || ids[0] === ids[1] || Number(ids[0]) !== Number(ids[1])) return;
  const sheet = mini.closest('.sample-sheet');
  const cells = [...sheet.querySelectorAll('td:last-child code')];
  const caption = sheet.querySelector('caption');
  mini.hidden = false;
  for (const button of choices) button.addEventListener('click', () => {
    for (const other of choices) other.setAttribute('aria-pressed', String(button === other));
    const correct = button.dataset.importChoice === 'text';
    sheet.dataset.format = button.dataset.importChoice;
    cells.forEach((cell, i) => {
      cell.textContent = correct ? ids[i] : String(Number(ids[i]));
    });
    caption.textContent = 'Artikelnummern vor und nach dem Import als ' + (correct ? 'Text' : 'Zahl');
    feedback.dataset.correct = String(correct);
    feedback.textContent = correct
      ? 'Genau. Als Text bleiben ' + ids[0] + ' und ' + ids[1] + ' zwei verschiedene Artikelnummern. Teste das jetzt mit der ganzen Lieferung.'
      : 'Dabei gehen die führenden Nullen verloren. Beide Zeilen hätten die Nummer ' + Number(ids[0]) + '. Probiere die andere Variante.';
  });
})();
