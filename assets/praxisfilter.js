const practiceFilters = document.querySelector('#praxis-filter');
const practiceCount = document.querySelector('#praxis-anzahl');
const examples = document.querySelector('#praxisfaelle');
const searchText = value => value.toLocaleLowerCase('de-DE').replace(/ä/g, 'ae')
  .replace(/ö/g, 'oe').replace(/ü/g, 'ue').replace(/ß/g, 'ss')
  .normalize('NFD').replace(/\p{M}/gu, '').replace(/[^a-z0-9]+/g, ' ').trim();
const practiceGroups = [...document.querySelectorAll('[data-practice-group]')].map(group => ({
  group,
  rows: [...group.querySelectorAll('[data-practice-item]')].map(item => ({
    item, tools: item.dataset.tools.split(' '), level: item.dataset.level,
    terms: searchText([...item.children].map(node => node.textContent).join(' ') + ' ' + (item.dataset.terms || '')),
  })),
}));

function filterPractices() {
  const {aufgabe, werkzeug, niveau} = practiceFilters.elements;
  const words = searchText(aufgabe.value).split(' ').filter(Boolean);
  let count = 0;
  for (const {group, rows} of practiceGroups) {
    let matches = 0;
    for (const {item, tools, level, terms} of rows) {
      item.hidden = (werkzeug.value && !tools.includes(werkzeug.value)) || (niveau.value && level !== niveau.value)
        || !words.every(word => terms.includes(word));
      if (!item.hidden) matches++;
    }
    group.hidden = matches === 0;
    count += matches;
  }
  examples.hidden = Boolean(words.length || werkzeug.value || niveau.value);
  practiceCount.textContent = count
    ? count + (count === 1 ? ' Arbeitsprobe' : ' Arbeitsproben')
    : 'Keine passende Übung. Probiere einen kürzeren Suchbegriff oder setze die Filter zurück.';
}

practiceFilters.addEventListener('input', filterPractices);
practiceFilters.addEventListener('submit', event => event.preventDefault());
practiceFilters.addEventListener('reset', () => requestAnimationFrame(filterPractices));
document.querySelector('a[href="#praxisfaelle"]').addEventListener('click', () => {
  practiceFilters.reset();
  examples.hidden = false;
});
window.addEventListener('pageshow', filterPractices);
practiceFilters.hidden = false;
filterPractices();
