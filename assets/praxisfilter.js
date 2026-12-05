const practiceFilters = document.querySelector('#praxis-filter');
const practiceCount = document.querySelector('#praxis-anzahl');
const practiceGroups = [...document.querySelectorAll('[data-practice-group]')];
const searchText = value => value.toLocaleLowerCase('de-DE').normalize('NFD')
  .replace(/\p{M}/gu, '').replace(/ß/g, 'ss');

function filterPractices() {
  const {aufgabe, werkzeug, niveau} = practiceFilters.elements;
  const words = searchText(aufgabe.value).trim().split(/\s+/).filter(Boolean);
  let count = 0;
  for (const group of practiceGroups) {
    let matches = 0;
    for (const item of group.querySelectorAll('[data-practice-item]')) {
      const {tools, level} = item.dataset;
      const matchesTool = !werkzeug.value || tools.split(' ').includes(werkzeug.value);
      item.hidden = !matchesTool || (niveau.value && level !== niveau.value)
        || !words.every(word => searchText(item.textContent).includes(word));
      if (!item.hidden) matches++;
    }
    group.hidden = matches === 0;
    count += matches;
  }
  practiceCount.textContent = count
    ? count + (count === 1 ? ' Arbeitsprobe' : ' Arbeitsproben')
    : 'Keine Arbeitsprobe passt zu dieser Suche. Passe die Suche oder die Filter an.';
}

practiceFilters.addEventListener('input', filterPractices);
practiceFilters.addEventListener('submit', event => event.preventDefault());
practiceFilters.addEventListener('reset', () => requestAnimationFrame(filterPractices));
practiceFilters.hidden = false;
