const catalogReady = initializeCatalog();

async function initializeCatalog() {
  const form = document.querySelector('.filters');
  const query = form.elements.q;
  const sorting = form.elements.sort;
  const list = document.querySelector('#kursliste');
  const count = document.querySelector('#kursanzahl');
  const spokenCount = document.querySelector('#kursanzahl-live');
  const empty = document.querySelector('#keine-kurse');
  const chips = document.querySelector('#aktive-filter');
  const relax = document.querySelector('#filter-lockern');
  const suggestions = document.querySelector('#suchvorschlaege');
  const searchOptions = document.querySelector('#suchaufgaben');
  const share = document.querySelector('#suche-teilen');
  const shareStatus = document.querySelector('#suche-teilen-status');
  const material = document.querySelector('#suchmaterial');
  const catalogHero = document.querySelector('.catalog-hero');
  const resultPractice = document.querySelector('#suchtreffer-arbeitsprobe');
  const practiceCards = new Map([...document.querySelectorAll('[data-search-practice]')]
    .map(card => [card.dataset.searchPractice, card]));
  const materialList = material.querySelector('ul');
  const resourceData = JSON.parse(document.querySelector('#suchmaterial-daten').textContent);
  const suggestedCourses = suggestions.querySelector('[data-suggested-courses]');
  const suggestedResources = suggestions.querySelector('[data-suggested-resources]');
  const intents = JSON.parse(document.querySelector('#suchvorschlag-daten').textContent);
  const pages = document.querySelector('#katalog-seiten');
  const indexStatus = document.querySelector('#suche-teilbestand');
  const partialMessage = indexStatus.textContent;
  const retryIndex = document.querySelector('#suche-erneut-laden');
  const hasIndex = Boolean(pages.querySelector('a[rel="next"]'));
  const more = document.querySelector('#katalog-mehr button');
  const pageSize = Number(list.dataset.pageSize);
  const panel = document.querySelector('#kursfilter');
  const toggle = form.querySelector('.filter-toggle');
  const mobile = matchMedia('(max-width: 650px)');
  const tasks = new Map(Object.entries(JSON.parse(document.querySelector('#kurswahl-daten').textContent)));
  const fillerWords = new Set([
    'ich', 'habe', 'will', 'mochte', 'wie', 'kann', 'und', 'mit', 'in', 'eine', 'einen',
    'die', 'der', 'das', 'was', 'muss', 'bei', 'im', 'am', 'gegen', 'fur', 'zu', 'kurs', 'bitte',
  ]);
  const practiceTypes = new Set(['Arbeitsprobe', 'Werkzeug', 'Selbsttest', 'Praxisanleitung']);

  const filters = [
    { select: form.elements.thema, label: 'Themenfilter', matches: (data, value) => data.topic === value },
    { select: form.elements.aufgabe, label: 'Aufgabe', matches: (data, value) => data.tasks.split(' ').includes(value) },
    { select: form.elements.werkzeug, label: 'Werkzeugfilter', matches: (data, value) => data.tools.split(' ').includes(value) },
    { select: form.elements.niveau, label: 'Niveau', matches: (data, value) => data.level === value },
    { select: form.elements.einrichtung, label: 'Einrichtung', matches: (data, value) => data.setup === value },
    { select: form.elements.zugang, label: 'Zugang', matches: (data, value) => data.access.split(' ').includes(value) },
    {
      select: form.elements.dauer, label: 'Videolänge',
      matches: (data, value) => Number(data.minutes) > 0
        && (value === 'kurz' ? Number(data.minutes) <= 60 : Number(data.minutes) > 60)
    }
  ];
  const optionLabels = new Map(filters.flatMap(({select}) => [...select.options].map(option => [
    option, option.textContent.replace(/ \(\d+\)$/, ''),
  ])));
  const exampleQueries = [...new Set(intents.flatMap(intent => intent.queries || []))];
  searchOptions.replaceChildren(...exampleQueries.map(phrase => new Option(phrase, phrase)));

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
      .replace(/\bki verordnung\b|\bki vo\b/g, 'eu ai act')
      .replace(/\btabellendatei(?:en)?\b|\btabellenkalkulation\b/g, 'csv')
      .replace(/\bexcel datei(?:en)?\b/g, 'excel')
      .replace(/\bregression test\b/g, 'regressionstest')
      .replace(/\be rechnung(en)?\b/g, 'erechnung$1')
      .replace(/\bpdf bericht\b/g, 'pdfbericht')
      .replace(/\bartikeldubletten\b|\bdoppelte artikelnummern\b/g, 'doppelte artikel')
      .replace(/\bs verweis\b/g, 'sverweis')
      .replace(/\bpower ?query\b/g, 'powerquery')
      .replace(/\bdatei version\b|\bdokument version\b/g, 'dokumentversion')
      .replace(/\bplan ist\b/g, 'planist');
  }

  function searchable(text) {
    return synonyms(normalize(text) + ' ' + normalize(text, true));
  }

  const cardElements = [...list.querySelectorAll('.course-card')];
  const cardTemplate = document.querySelector('#suchkarte');
  function makeCard(row) {
    const card = cardTemplate.content.firstElementChild.cloneNode(true);
    for (const key of ['topic', 'tools', 'level', 'search', 'intent', 'access', 'minutes', 'listed', 'setup', 'course', 'tasks']) {
      card.dataset[key] = row[key];
    }
    const topic = card.querySelector('.topic-label');
    topic.href = row.topicHref;
    topic.textContent = row.topicLabel;
    topic.classList.add(row.topic);
    const title = card.querySelector('h2 a');
    title.href = row.path;
    title.textContent = row.title;
    const duration = card.querySelector('[data-duration]');
    duration.textContent = row.duration;
    duration.hidden = !row.duration;
    card.querySelector('[data-level]').textContent = row.levelLabel;
    card.querySelector('[data-description]').textContent = row.description;
    card.querySelector('[data-outcome]').textContent = row.outcome;
    const access = card.querySelector('[data-sample-access]');
    if (access && row.sampleAccess) {
      access.textContent = row.sampleAccess;
      access.hidden = false;
    }
    const practice = card.querySelector('[data-catalog-practice]');
    if (practice) {
      practice.dataset.catalogPractice = row.course;
      practice.href = row.practiceHref || row.path + '#mitmachbeispiel';
      practice.setAttribute('aria-label', 'Arbeitsprobe starten: ' + row.title);
    }
    return card;
  }
  async function loadMoreCards(retry = false) {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 4000);
    const response = await fetch(list.dataset.index, {
      signal: controller.signal, cache: retry ? 'reload' : 'default'
    }).catch(() => null);
    const additional = response?.ok ? await response.json().catch(() => null) : null;
    clearTimeout(timer);
    if (!Array.isArray(additional) || !additional.every(row => row && typeof row.course === 'string')) return null;
    const slugs = new Set(cardElements.map(card => card.dataset.course));
    const missing = additional.filter(row => {
      if (slugs.has(row.course)) return false;
      slugs.add(row.course);
      return true;
    });
    return missing.map(makeCard);
  }
  const pendingIndex = hasIndex ? loadMoreCards() : null;
  let loading = Boolean(pendingIndex);
  const prepareCard = element => {
    const rawTitle = element.querySelector('h2').textContent;
    const body = [...element.querySelectorAll('.card-content > p')]
      .filter(paragraph => !paragraph.querySelector('[data-catalog-practice]'))
      .map(paragraph => paragraph.textContent);
    const searchText = searchable([rawTitle, element.querySelector('.card-meta').textContent,
      ...body, element.dataset.search].join(' '));
    const title = searchable(rawTitle);
    const intent = searchable(element.dataset.intent);
    const tools = searchable(element.dataset.tools);
    return { element, searchText, title, intent, tools, words: new Set(searchText.split(' ')) };
  };
  const cards = cardElements.map(prepareCard);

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

  function eligibleCards(ignore = null) {
    return cards.filter(({element}) => filters.every(filter =>
      filter === ignore || !filter.select.value || filter.matches(element.dataset, filter.select.value)
    ));
  }

  function matchQuery(tokens) {
    const strict = new Set(cards.filter(({searchText}) => tokens.every(token => searchText.includes(token))));
    const canApproximate = tokens.some(token => token.length >= 5);
    const approximateByCard = new Map();
    return eligible => {
      const exact = eligible.filter(card => strict.has(card));
      if (exact.length || !canApproximate) return { matches: exact, approximate: false };
      const matches = eligible.filter(card => {
        if (!approximateByCard.has(card)) {
          approximateByCard.set(card, tokens.every(token => card.searchText.includes(token)
            || (token.length >= 5 && [...card.words].some(word => oneEdit(token, word)))));
        }
        return approximateByCard.get(card);
      });
      return { matches, approximate: matches.length > 0 };
    };
  }

  function hitLabel(total, approximate = false) {
    if (approximate) return total === 1 ? '1 ähnlicher Treffer zur Schreibweise' : total + ' ähnliche Treffer zur Schreibweise';
    return total === 1 ? '1 Kurs' : total + ' Kurse';
  }

  let lastResult = 0;
  let expanded = false;
  let recommendation;
  let reportTimer;
  let lastReport = '';
  let delayedReport;
  let urlTimer;
  let spokenTimer;
  let visibleLimit = pageSize;

  function renderFilters() {
    chips.replaceChildren();
    filters.filter(({select}) => select.value).forEach(({select, label}, index) => {
      const item = document.createElement('li');
      const button = document.createElement('button');
      const value = optionLabels.get(select.selectedOptions[0]);
      button.type = 'button';
      button.textContent = value + ' ×';
      button.setAttribute('aria-label', label + ' entfernen · ' + value);
      button.addEventListener('click', () => {
        select.value = '';
        update();
        const others = chips.querySelectorAll('button');
        (others[Math.min(index, others.length - 1)] || query).focus({preventScroll: true});
      });
      item.append(button);
      chips.append(item);
    });
    chips.hidden = !chips.childElementCount;
  }

  function updateFilterCounts(matchesFor) {
    for (const filter of filters) {
      const options = [...filter.select.options].filter(option => option.value);
      const pool = eligibleCards(filter);
      for (const option of options) {
        const total = matchesFor(pool.filter(({element}) => filter.matches(element.dataset, option.value))).matches.length;
        const label = optionLabels.get(option) + ' (' + total + ')';
        if (option.textContent !== label) option.textContent = label;
      }
    }
  }

  function matchesIntent({terms, exclude = []}, words) {
    return !exclude.some(word => words.has(word)) && terms.every(group => group.some(word => words.has(word)));
  }

  let visiblePractice;
  function showPractice(tokens, words, eligible) {
    const matchesFilters = filters.some(({select}) => select.value)
      ? new Set(eligible.map(({element}) => element.dataset.course))
      : null;
    const excelPractice = 'excel-listen-fuehrende-nullen-abgleichen';
    const intent = intents.find(candidate => candidate.practice
      && (!matchesFilters || matchesFilters.has(candidate.courses[0]))
      && !candidate.practiceExclude?.some(word => words.has(word))
      && (matchesIntent(candidate, words)
        || (candidate.practice === excelPractice && tokens.length === 1 && tokens[0] === 'excel')));
    const card = practiceCards.get(intent?.practice);
    if (card !== visiblePractice) {
      if (visiblePractice) visiblePractice.hidden = true;
      if (card) card.hidden = false;
      visiblePractice = card;
    }
    return card?.querySelector('a').getAttribute('href');
  }

  function showSuggestions(words, practiceHref) {
    const intent = lastResult ? null : intents.find(candidate => matchesIntent(candidate, words));
    suggestedCourses.replaceChildren();
    suggestedResources.replaceChildren();
    if (intent) {
      const eligible = new Map(eligibleCards().map(card => [card.element.dataset.course, card]));
      for (const slug of intent.courses) {
        const card = eligible.get(slug);
        if (!card || suggestedCourses.childElementCount >= (intent.resources.length ? 2 : 3)) continue;
        const item = document.createElement('li');
        const practice = card.element.querySelector('[data-catalog-practice]');
        item.append(card.element.querySelector('h2 a').cloneNode(true));
        if (practice && practice.getAttribute('href') !== practiceHref) {
          item.append(' · ', practice.cloneNode(true));
        }
        suggestedCourses.append(item);
      }
      const resources = intent.resources.filter(([, href]) => href !== practiceHref);
      for (const [label, url] of resources.slice(0, 3 - suggestedCourses.childElementCount)) {
        const item = document.createElement('li');
        const link = document.createElement('a');
        link.href = url;
        link.textContent = label;
        item.append(link);
        suggestedResources.append(item);
      }
    }
    suggestedCourses.hidden = !suggestedCourses.childElementCount;
    suggestedResources.hidden = !suggestedResources.childElementCount;
    suggestions.hidden = suggestedCourses.hidden && suggestedResources.hidden;
    return suggestedCourses.childElementCount + suggestedResources.childElementCount;
  }

  function showMaterials(raw, practiceOnly, practiceHref) {
    const ignored = new Set(['ki', 'mit', 'und', 'fuer', 'kurs', 'ohne', 'anmeldung', 'ausprobieren', 'kostenlos']);
    const tokens = [...new Set(raw.split(' ')
      .filter(word => word.length >= 3 && !ignored.has(word) && !fillerWords.has(word)))];
    const found = [];
    for (const [type, title, href, words] of resourceData) {
      if (href === practiceHref) continue;
      const label = synonyms(normalize(title, true));
      const haystack = synonyms(normalize(words, true)) + ' ' + label;
      if ((!tokens.length && !practiceOnly) || !tokens.every(word => haystack.includes(word))) continue;
      if (practiceOnly && !practiceTypes.has(type)) continue;
      const weight = tokens.filter(word => label.includes(word)).length;
      found.push({type, title, href, weight});
    }
    found.sort((a, b) => b.weight - a.weight);
    materialList.replaceChildren(...found.slice(0, 3).map(({type, title, href}) => {
      const item = document.createElement('li');
      const link = document.createElement('a');
      link.href = href;
      link.textContent = title;
      item.append(type + ' · ', link);
      return item;
    }));
    material.hidden = !materialList.childElementCount;
    return materialList.childElementCount;
  }

  function showResultPractice(card) {
    if (!resultPractice) return;
    const practice = card?.element.querySelector('[data-catalog-practice]');
    resultPractice.hidden = !practice;
    if (!practice) return;
    const link = resultPractice.firstElementChild;
    const href = practice.getAttribute('href');
    link.href = href;
    link.textContent = 'Arbeitsprobe starten · ' + card.element.querySelector('h2').textContent;
    return href;
  }

  function filterCourses() {
    const tokens = synonyms(normalize(query.value)).split(' ').filter(token => token && !fillerWords.has(token));
    catalogHero?.classList.toggle('search-active', Boolean(query.value.trim()));
    const materialQuery = synonyms(normalize(query.value, true));
    const words = new Set(materialQuery.split(' '));
    const practiceOnly = /\bohne anmeldung\b/.test(materialQuery);
    const eligible = eligibleCards();
    const selectedPractice = showPractice(tokens, words, eligible);
    const matchesFor = practiceOnly ? () => ({matches: [], approximate: false}) : matchQuery(tokens);
    const {matches, approximate} = matchesFor(eligible);
    const weight = card => tokens.reduce((score, token) => score
      + (card.title.includes(token) ? 5 : 0)
      + (card.intent.includes(token) ? 4 : 0)
      + (card.tools.includes(token) ? 2 : 0), 0);
    const compare = {
      neu: (a, b) => b.element.dataset.listed.localeCompare(a.element.dataset.listed),
      kurz: (a, b) => (Number(a.element.dataset.minutes) || Infinity) - (Number(b.element.dataset.minutes) || Infinity),
    };
    const taskOrder = Object.keys(tasks.get(form.elements.aufgabe.value)?.courses || {});
    const taskRank = new Map(taskOrder.map((slug, index) => [slug, index]));
    matches.sort(compare[sorting.value] || ((a, b) => weight(b) - weight(a)
      || (taskRank.get(a.element.dataset.course) ?? cards.length)
      - (taskRank.get(b.element.dataset.course) ?? cards.length)));
    const highlight = mobile.matches && !loading && tokens.length && !selectedPractice && !practiceOnly
      && !approximate && matches.length === 1;
    const resultHref = showResultPractice(highlight ? matches[0] : null);
    const practiceHref = selectedPractice || resultHref;
    lastResult = matches.length;
    const shown = matches.slice(0, visibleLimit);
    list.replaceChildren(...shown.map(card => card.element));
    const remaining = lastResult - shown.length;
    const nearby = practiceOnly || loading ? 0 : showSuggestions(words, practiceHref);
    const resources = showMaterials(materialQuery, practiceOnly, practiceHref);
    count.textContent = (practiceOnly ? 'Ohne Anmeldung ausprobieren' : hitLabel(lastResult, approximate))
      + (remaining > 0 ? ' · ' + shown.length + ' angezeigt' : '')
      + (nearby ? ' · ' + nearby + (nearby === 1 ? ' Vorschlag' : ' Vorschläge') + ' zur Aufgabe' : '')
      + (resources ? ' · ' + resources + ' Materialtreffer' : '');
    clearTimeout(spokenTimer);
    spokenTimer = setTimeout(() => { spokenCount.textContent = count.textContent; }, 250);
    more.parentElement.hidden = remaining === 0;
    more.textContent = 'Weitere ' + Math.min(pageSize, remaining) + ' Kurse anzeigen';
    empty.hidden = loading || lastResult !== 0 || (practiceOnly && resources > 0);
    updateFilterCounts(matchesFor);
    renderFilters();
    share.hidden = !navigator.clipboard?.writeText || ![query, sorting, ...filters.map(({select}) => select)]
      .some(control => control.value.trim());

    recommendation = null;
    let best = 0;
    let suggestedApproximate = false;
    if (!loading && !lastResult && !practiceOnly) {
      for (const filter of filters) {
        if (!filter.select.value) continue;
        const alternative = matchesFor(eligibleCards(filter));
        if (alternative.matches.length <= best) continue;
        best = alternative.matches.length;
        suggestedApproximate = alternative.approximate;
        recommendation = filter;
      }
    }
    relax.hidden = !recommendation;
    relax.textContent = recommendation
      ? 'Ohne „' + optionLabels.get(recommendation.select.selectedOptions[0])
        + '“ suchen · ' + hitLabel(best, suggestedApproximate)
      : '';
    return matches;
  }

  function reportSearch(action) {
    if (!query.value.trim() && filters.every(({select}) => !select.value)) return;
    if (loading) {
      delayedReport = action;
      return;
    }
    const detail = {
      action,
      tool: form.elements.werkzeug.value || 'alle',
      level: form.elements.niveau.value || 'alle',
      topic: form.elements.thema.value || 'alle',
      duration: form.elements.dauer.value || 'alle',
      setup: form.elements.einrichtung.value || 'alle',
      result: lastResult ? 'treffer' : 'keine_treffer'
    };
    const signature = JSON.stringify([detail, query.value.trim()]);
    if (signature === lastReport) return;
    lastReport = signature;
    document.dispatchEvent(new CustomEvent('catalog_search', {detail}));
  }

  function writeFilterParameters(url) {
    const controls = [query, sorting, ...filters.map(({select}) => select)];
    for (const {name} of controls) url.searchParams.delete(name);
    for (const control of controls) {
      const value = control.value.trim();
      if (value) url.searchParams.append(control.name, value);
    }
    return url;
  }

  function saveState() {
    clearTimeout(urlTimer);
    const url = writeFilterParameters(new URL(location.href));
    history.replaceState({...history.state, catalog: {expanded, scroll: window.scrollY, visibleLimit}}, '', url);
  }

  function update(debounce = false, action = 'filter') {
    visibleLimit = pageSize;
    filterCourses();
    clearTimeout(urlTimer);
    if (debounce) urlTimer = setTimeout(saveState, 220);
    else saveState();
    clearTimeout(reportTimer);
    if (debounce) reportTimer = setTimeout(() => reportSearch(action), 700);
    else reportSearch(action);
  }

  function reportResult(event, source) {
    if (event.type === 'auxclick' && event.button !== 1) return;
    const link = event.target.closest('a');
    if (!link || link.origin !== location.origin) return;
    const course = link.pathname.match(/^\/kurse\/([a-z0-9]+(?:-[a-z0-9]+)*)\/$/)?.[1];
    if (course) document.dispatchEvent(new CustomEvent('catalog_result_click', {detail: {course, source}}));
  }

  function showFilterPanel() {
    panel.hidden = mobile.matches && !expanded;
    toggle.setAttribute('aria-expanded', String(expanded));
    toggle.textContent = expanded ? 'Filter schließen' : 'Filter öffnen';
  }

  const finder = document.querySelector('#kurswahl-assistent');
  const finderForm = document.querySelector('#kurswahl-form');
  const finderResults = document.querySelector('#kurswahl-ergebnis');
  const finderStatus = document.querySelector('#kurswahl-status');
  const finderList = document.querySelector('#kurswahl-vorschlaege');
  const finderFilter = document.querySelector('#kurswahl-filter');
  let finderChoices = {};

  finderForm.addEventListener('submit', event => {
    event.preventDefault();
    finderChoices = Object.fromEntries(new FormData(finderForm));
    const task = tasks.get(finderChoices.aufgabe);
    if (!task) return;
    const ordered = Object.keys(task.courses);
    const matching = cards.filter(({element}) => filters.every(({select, matches}) =>
      !finderChoices[select.name] || matches(element.dataset, finderChoices[select.name])
    ));
    matching.sort((a, b) => ordered.indexOf(a.element.dataset.course) - ordered.indexOf(b.element.dataset.course));
    const suggestions = matching.slice(0, 3).map(({element}) => {
      const item = document.createElement('li');
      const link = element.querySelector('h2 a').cloneNode(true);
      const reason = document.createElement('p');
      const practice = element.querySelector('[data-catalog-practice]').cloneNode();
      practice.textContent = 'Kostenlose Arbeitsprobe starten';
      practice.setAttribute('aria-label', practice.textContent + ': ' + link.textContent);
      const level = element.dataset.level === 'praxis' ? 'Mit Vorkenntnissen' : 'Einstieg';
      const duration = Number(element.dataset.minutes);
      reason.textContent = (duration ? level + ' · ' + duration + ' Minuten Video. ' : level + '. ') + task.courses[element.dataset.course];
      item.append(link, reason, practice);
      return item;
    });
    finderList.replaceChildren(...suggestions);
    finderStatus.textContent = suggestions.length
      ? hitLabel(matching.length) + ' passend zu deiner Auswahl.'
      : 'Kein Kurs für diese Auswahl. Ändere die Videozeit oder das Niveau.';
    finderFilter.hidden = matching.length <= suggestions.length;
    finderResults.hidden = false;
    document.dispatchEvent(new CustomEvent('site_journey', {detail: {action: 'finder_result', value: matching.length ? 'match' : 'empty'}}));
    finderResults.focus();
  });

  finderForm.addEventListener('change', () => { finderResults.hidden = true; });
  finderFilter.addEventListener('click', () => {
    query.value = '';
    sorting.value = '';
    for (const {select} of filters) select.value = finderChoices[select.name] || '';
    update(false, 'finder');
    count.focus();
  });
  for (const event of ['click', 'auxclick']) {
    finderList.addEventListener(event, clickEvent => {
      if (!clickEvent.target.closest('[data-catalog-practice]')) reportResult(clickEvent, 'finder');
    });
    suggestedCourses.addEventListener(event, clickEvent => reportResult(clickEvent, 'search'));
  }
  if (location.hash === '#kurswahl') finder.open = true;
  document.querySelector('.find-course')?.addEventListener('click', () => { finder.open = true; });
  finder.hidden = false;

  const params = new URLSearchParams(location.search);
  const saved = history.state?.catalog;
  if (Number.isSafeInteger(saved?.visibleLimit) && saved.visibleLimit >= pageSize) {
    visibleLimit = hasIndex ? saved.visibleLimit : Math.min(saved.visibleLimit, cards.length);
  }
  query.value = (params.get('q') ?? saved?.q ?? '').slice(0, 160);
  for (const {select} of filters) {
    const value = params.get(select.name) ?? saved?.[select.name];
    if ([...select.options].some(option => option.value === value)) select.value = value;
  }
  finderForm.elements.aufgabe.value = form.elements.aufgabe.value;
  sorting.value = params.get('sort') || '';
  expanded = Boolean(saved?.expanded);
  showFilterPanel();
  mobile.addEventListener('change', () => {
    showFilterPanel();
    filterCourses();
  });
  toggle.addEventListener('click', () => {
    expanded = !expanded;
    showFilterPanel();
    saveState();
  });
  panel.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !mobile.matches || !expanded) return;
    event.preventDefault();
    expanded = false;
    showFilterPanel();
    toggle.focus();
    saveState();
  });
  relax.addEventListener('click', () => {
    if (!recommendation) return;
    recommendation.select.value = '';
    update();
    count.focus();
  });
  share.addEventListener('click', async () => {
    const url = writeFilterParameters(new URL(location.pathname, location.origin));
    try {
      await navigator.clipboard.writeText(url.href);
      shareStatus.textContent = 'Suchlink kopiert.';
    } catch {
      saveState();
      shareStatus.textContent = 'Kopiere den Suchlink aus der Adresszeile.';
    }
  });
  form.addEventListener('input', event => {
    if (event.target === query) update(true, 'query');
    else if (event.target === sorting) update(false, 'sort');
    else update();
  });
  form.addEventListener('reset', event => {
    event.preventDefault();
    clearTimeout(reportTimer);
    lastReport = '';
    query.value = '';
    sorting.value = '';
    for (const {select} of filters) select.value = '';
    update();
  });
  form.addEventListener('submit', event => {
    event.preventDefault();
    update(false, 'query');
  });
  more.addEventListener('click', () => {
    const next = visibleLimit;
    visibleLimit += pageSize;
    const matches = filterCourses();
    matches[next]?.element.querySelector('h2 a').focus();
    saveState();
  });
  for (const event of ['click', 'auxclick']) {
    list.addEventListener(event, clickEvent => {
      if (clickEvent.target.closest('a')) saveState();
      const filtered = query.value.trim() || filters.some(({select}) => select.value);
      reportResult(clickEvent, filtered ? 'search' : 'browse');
    });
  }
  window.addEventListener('pagehide', saveState);
  if (Number.isFinite(saved?.scroll) && saved.scroll > 0) {
    window.addEventListener('pageshow', event => {
      if (!event.persisted) requestAnimationFrame(() => window.scrollTo(0, saved.scroll));
    }, {once: true});
  }
  form.hidden = false;
  pages.hidden = !hasIndex;
  if (loading) {
    indexStatus.hidden = false;
    indexStatus.textContent = 'Der Katalog lädt. Du kannst bereits auf der ersten Seite suchen.';
  }
  filterCourses();
  const canonicalSelection = writeFilterParameters(new URL(location.href));
  if (canonicalSelection.href !== location.href) history.replaceState(history.state, '', canonicalSelection);
  async function finishIndex(request) {
    const extra = await request;
    loading = false;
    if (extra) {
      cardElements.push(...extra);
      cards.push(...extra.map(prepareCard));
      pages.hidden = true;
      indexStatus.hidden = true;
      list.dispatchEvent(new CustomEvent('catalog_cards_added', {detail: extra}));
    } else {
      indexStatus.textContent = partialMessage;
    }
    visibleLimit = Math.min(visibleLimit, cards.length);
    const focused = document.activeElement;
    filterCourses();
    if (focused && list.contains(focused)) focused.focus({preventScroll: true});
    if (delayedReport) {
      reportSearch(delayedReport);
      delayedReport = undefined;
    }
    return extra !== null;
  }
  retryIndex.addEventListener('click', async () => {
    if (loading) return;
    loading = true;
    retryIndex.setAttribute('aria-disabled', 'true');
    indexStatus.textContent = 'Die übrigen Kurse werden erneut geladen.';
    filterCourses();
    const success = await finishIndex(loadMoreCards(true));
    retryIndex.removeAttribute('aria-disabled');
    if (!success) return;
    if (document.activeElement === retryIndex) count.focus();
    retryIndex.hidden = true;
  });
  if (pendingIndex && !await finishIndex(pendingIndex)) retryIndex.hidden = false;
  return cardElements;
}
