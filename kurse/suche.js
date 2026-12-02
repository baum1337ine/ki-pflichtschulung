const form = document.querySelector('.filters');
const query = form.elements.q;
const topic = form.elements.thema;
const duration = form.elements.dauer;
const count = document.querySelector('#kursanzahl');
const empty = document.querySelector('#keine-kurse');

function normalize(text, spellOutUmlauts = false) {
  const decomposed = text.toLowerCase().normalize('NFD');
  const normalized = spellOutUmlauts ? decomposed.replace(/([aou])\u0308/g, '$1e') : decomposed;
  return normalized.replace(/\p{M}/gu, '')
    .replace(/ß/g, 'ss')
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();
}

const cards = [...document.querySelectorAll('.course-card')].map(element => {
  const text = element.textContent + ' ' + element.dataset.search;
  return { element, searchText: normalize(text) + ' ' + normalize(text, true) };
});

function matchesDuration(minutes) {
  if (!duration.value) return true;
  if (!minutes) return false;
  return duration.value === 'kurz' ? minutes <= 60 : minutes > 60;
}

function filterCourses() {
  const tokens = normalize(query.value).split(' ').filter(Boolean);
  let visible = 0;
  for (const { element, searchText } of cards) {
    element.hidden = Boolean(topic.value && element.dataset.topic !== topic.value)
      || !matchesDuration(Number(element.dataset.minutes))
      || tokens.some(token => !searchText.includes(token));
    if (!element.hidden) visible += 1;
  }
  count.textContent = visible === 1 ? '1 Kurs' : `${visible} Kurse`;
  empty.hidden = visible !== 0;
}

const params = new URLSearchParams(location.search);
query.value = (params.get('q') ?? '').slice(0, 160);
for (const select of [topic, duration]) {
  const value = params.get(select.name);
  if ([...select.options].some(option => option.value === value)) select.value = value;
}
form.addEventListener('input', filterCourses);
form.addEventListener('reset', () => {
  for (const control of [query, topic, duration]) control.value = '';
  filterCourses();
  const url = new URL(location.href);
  for (const field of ['q', 'thema', 'dauer']) url.searchParams.delete(field);
  history.replaceState(null, '', url.pathname + url.search + url.hash);
});
form.addEventListener('submit', event => {
  event.preventDefault();
  filterCourses();
});
form.hidden = false;
filterCourses();
