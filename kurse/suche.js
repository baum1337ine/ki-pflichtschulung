const form = document.querySelector('.filters');
const query = form.elements.q;
const topic = form.elements.thema;
const count = document.querySelector('#kursanzahl');
const empty = document.querySelector('#keine-kurse');
const cards = [...document.querySelectorAll('.course-card')].map(element => {
  const text = element.textContent + ' ' + element.dataset.search;
  return { element, searchText: normalize(text) + ' ' + normalize(text, true) };
});

function normalize(text, spellOutUmlauts = false) {
  const decomposed = text.toLowerCase().normalize('NFD');
  const normalized = spellOutUmlauts ? decomposed.replace(/([aou])\u0308/g, '$1e') : decomposed;
  return normalized
    .replace(/\p{M}/gu, '')
    .replace(/ß/g, 'ss')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();
}

function filterCourses() {
  const tokens = normalize(query.value).split(' ').filter(Boolean);
  let visible = 0;
  for (const { element, searchText } of cards) {
    element.hidden = Boolean(topic.value && element.dataset.topic !== topic.value)
      || tokens.some(token => !searchText.includes(token));
    if (!element.hidden) visible += 1;
  }
  count.textContent = visible === 1 ? '1 Kurs' : `${visible} Kurse`;
  empty.hidden = visible !== 0;
}

const params = new URLSearchParams(location.search);
query.value = (params.get('q') ?? '').slice(0, 160);
if ([...topic.options].some(option => option.value === params.get('thema'))) {
  topic.value = params.get('thema');
}
form.addEventListener('input', filterCourses);
form.addEventListener('submit', event => {
  event.preventDefault();
  filterCourses();
});
form.hidden = false;
filterCourses();
