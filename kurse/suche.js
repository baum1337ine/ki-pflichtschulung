const form = document.querySelector('.filters');
const query = form.elements.q;
const topic = form.elements.thema;
const duration = form.elements.dauer;
const tool = form.elements.werkzeug;
const level = form.elements.niveau;
const selectors = [topic, duration, tool, level];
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

function synonyms(text) {
  return text.replace(/\bchat gpt\b/g, 'chatgpt')
    .replace(/\bgemini notebook\b|\bnotebook lm\b/g, 'notebooklm')
    .replace(/\bki verordnung\b/g, 'eu ai act')
    .replace(/\btabellendatei\b/g, 'csv');
}

const cards = [...document.querySelectorAll('.course-card')].map(element => {
  const text = element.textContent + ' ' + element.dataset.search;
  const searchText = synonyms(normalize(text) + ' ' + normalize(text, true));
  return { element, searchText, words: new Set(searchText.split(' ')) };
});

function matchesDuration(minutes) {
  if (!duration.value) return true;
  if (!minutes) return false;
  return duration.value === 'kurz' ? minutes <= 60 : minutes > 60;
}

function oneEdit(a, b) {
  if (Math.abs(a.length - b.length) > 1) return false;
  let index = 0;
  while (index < a.length && a[index] === b[index]) index += 1;
  if (a.length > b.length) return a.slice(index + 1) === b.slice(index);
  if (a.length < b.length) return a.slice(index) === b.slice(index + 1);
  return a.slice(index + 1) === b.slice(index + 1)
    || (a[index] === b[index + 1] && a[index + 1] === b[index]
      && a.slice(index + 2) === b.slice(index + 2));
}

let lastResult = 0;

function filterCourses() {
  const tokens = synonyms(normalize(query.value)).split(' ').filter(Boolean);
  const candidates = cards.filter(({element}) =>
    (!topic.value || element.dataset.topic === topic.value)
    && (!tool.value || element.dataset.tools.split(' ').includes(tool.value))
    && (!level.value || element.dataset.level === level.value)
    && matchesDuration(Number(element.dataset.minutes))
  );
  let matches = candidates.filter(({searchText}) => tokens.every(token => searchText.includes(token)));
  let approximate = false;
  if (!matches.length && tokens.some(token => token.length >= 5)) {
    matches = candidates.filter(({searchText, words}) => tokens.every(token =>
      searchText.includes(token) || (token.length >= 5 && [...words].some(word => oneEdit(token, word)))
    ));
    approximate = matches.length > 0;
  }
  const visible = new Set(matches.map(({element}) => element));
  for (const {element} of cards) element.hidden = !visible.has(element);
  lastResult = matches.length;
  count.textContent = approximate
    ? (lastResult === 1 ? '1 ähnlicher Treffer' : lastResult + ' ähnliche Treffer')
    : (lastResult === 1 ? '1 Kurs' : lastResult + ' Kurse');
  empty.hidden = lastResult !== 0;
}

let reportTimer;
let lastReport = '';

function reportSearch() {
  if (!query.value.trim() && selectors.every(select => !select.value)) return;
  const detail = {
    tool: tool.value || 'alle',
    level: level.value || 'alle',
    result: lastResult ? 'treffer' : 'keine_treffer'
  };
  const signature = JSON.stringify(detail);
  if (signature === lastReport) return;
  lastReport = signature;
  document.dispatchEvent(new CustomEvent('catalog_search', {detail}));
}

const params = new URLSearchParams(location.search);
query.value = (params.get('q') ?? '').slice(0, 160);
for (const select of selectors) {
  const value = params.get(select.name);
  if ([...select.options].some(option => option.value === value)) select.value = value;
}
form.addEventListener('input', () => {
  filterCourses();
  clearTimeout(reportTimer);
  reportTimer = setTimeout(reportSearch, 700);
});
form.addEventListener('reset', event => {
  event.preventDefault();
  clearTimeout(reportTimer);
  lastReport = '';
  for (const control of [query, ...selectors]) control.value = '';
  filterCourses();
  const url = new URL(location.href);
  for (const field of [query, ...selectors]) url.searchParams.delete(field.name);
  history.replaceState(null, '', url.pathname + url.search + url.hash);
});
form.addEventListener('submit', event => {
  event.preventDefault();
  filterCourses();
  reportSearch();
});
form.hidden = false;
filterCourses();
