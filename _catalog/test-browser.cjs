const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {readFile} = require('node:fs/promises');
const {chromium, webkit} = require('playwright');
const csvTool = require('../assets/csv-abgleich-core.js');

const preview = process.env.KIP_PREVIEW || 'http://127.0.0.1:8765';
const origin = 'https://ki-pflichtschulung.online';
const runtime = process.argv.includes('--webkit') ? webkit : chromium;

function checkCsvRules() {
  const {decode, read, compare, exportRows} = csvTool;
  const windowsBytes = Uint8Array.from([73, 68, 59, 78, 97, 109, 101, 10, 52, 50, 59, 77, 252, 108, 108, 101, 114]);
  assert.deepEqual(read(decode(windowsBytes)).rows[0].values, ['42', 'Müller']);
  const quoted = read('\ufeffID,Name\r\n0042,"A, ""B""\r\nC"\r\n42,D');
  assert.deepEqual(quoted.rows, [
    {line: 2, values: ['0042', 'A, "B"\r\nC']}, {line: 4, values: ['42', 'D']},
  ]);
  assert.deepEqual(read('ID\n""\nB').rows[0].values, ['']);
  assert.throws(() => read('ID;Menge\n1;2;3'), /Trennzeichen/);
  assert.throws(() => read('ID;ID\n1;2', 'semicolon'), /eindeutigen Namen/);
  assert.throws(() => read('ID,"Name\n1,A', 'comma'), /offenes Anführungszeichen/);
  const a = read('ID;Menge\n0042;0,2\n42;0,1\n"=1+2";K.A.\nA;2\nA;3\n;4\nL;7');
  const b = read('Artikel\tZahl\n42\t0.3\n0042\t0.2\n=1+2\t4\nA\t3\nB\t-3\n');
  const settings = [{key: 0, amount: 1}, {key: 0, amount: 1}];
  const output = compare([a, b], settings);
  assert.deepEqual(output.map(row => [row.key, row.kind, row.difference]), [
    ['0042', 'equal', '0'], ['42', 'changed', '0,2'], ['=1+2', 'invalid', ''],
    ['A', 'duplicate', ''], ['L', 'left', ''], ['B', 'right', ''], ['', 'missing', ''],
  ]);
  assert.equal(output[3].leftLines, '5, 6');
  assert.match(exportRows(output), /^\ufeff"Schlüssel"/);
  assert.ok(exportRows(output).includes("\"'=1+2\";\"Menge unlesbar\""));
  assert.ok(exportRows(output).includes('"-3"'));
}

async function checkInstructorCourseIndex(page) {
  const catalog = require('./courses.json');
  const index = page.locator('#alle-kurse');
  await page.goto(preview + '/');
  await page.getByRole('navigation', {name: 'Hauptnavigation'}).locator('a[href="/dozent/"]').click();
  await page.waitForURL(preview + '/dozent/');
  await page.getByRole('link', {name: `Alle ${catalog.length} Kurse`, exact: true}).click();
  await page.waitForURL(preview + '/dozent/#alle-kurse');
  assert.equal(await index.getByRole('heading').innerText(), `Alle ${catalog.length} Kurse`);
  const actual = await index.locator('a').evaluateAll(links => links.map(link => link.getAttribute('href')));
  assert.deepEqual(actual.sort(), catalog.map(course => '/kurse/' + course.slug + '/').sort());
  for (const summary of await index.locator('summary').all()) {
    assert.ok((await summary.boundingBox()).height >= 44);
    await summary.press('Enter');
  }
  assert.equal(await index.locator('a:visible').count(), catalog.length);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);

  const byListing = [...catalog].sort((a, b) => (a.listedOn || a.updated).localeCompare(b.listedOn || b.updated));
  for (const course of [byListing[0], byListing.at(-1)]) {
    const path = `/kurse/${course.slug}/`;
    const target = index.locator(`a[href="${path}"]`);
    const group = index.locator('details').filter({has: page.locator(`a[href="${path}"]`)});
    if (await group.getAttribute('open') === null) await group.locator('summary').press('Enter');
    assert.ok(await target.isVisible(), path);
    await target.press('Enter');
    await page.waitForURL(preview + path);
    assert.equal(await page.locator('link[rel="canonical"]').getAttribute('href'), origin + path);
    await page.goBack();
    await page.waitForURL(preview + '/dozent/#alle-kurse');
  }
}

async function checkSearchCoverage(page) {
  const cases = [
    ['NotebookLM', 'notebooklm-fur-einsteiger-quellen-prufen-und-auswerten'],
    ['Lieferantenangebote vergleichen', 'mit-chatgpt-lieferantenangebote-vergleichbar-machen'],
    ['KI Schulung für Personalabteilung', 'ki-im-personalwesen-kompetenzen-und-feedback-prufen'],
    ['zwei Excel-Listen mit Artikelnummern vergleichen', 'mit-chatgpt-zwei-datenlisten-abgleichen'],
    ['PDF gegen Excel prüfen', 'mit-codex-pdf-berichte-aus-tabellen-bauen-und-prufen'],
    ['Bankumsätze mit offenen Posten abgleichen', 'bankumsatze-mit-offenen-posten-abgleichen'],
    ['E-Rechnung prüfen', 'e-rechnungen-prufen-fehler-in-xrechnung-und-zugferd'],
    ['XRechnung prüfen', 'e-rechnungen-prufen-fehler-in-xrechnung-und-zugferd'],
    ['Was muss ich bei KI im Einkauf beachten', 'mit-chatgpt-lieferantenangebote-vergleichbar-machen'],
    ['Lieferkosten und Skonto vergleichen', 'mit-chatgpt-lieferantenangebote-vergleichbar-machen'],
    ['ChatGPT Kurs für absolute Anfänger', 'chatgpt-fur-einsteiger-10-alltagsaufgaben-mit-mitmachheft'],
    ['Doppelte Artikel finden', 'mit-codex-sql-abfragen-an-einer-sqlite-datenbank-prufen'],
    ['Artikeldubletten prüfen', 'mit-chatgpt-zwei-datenlisten-abgleichen'],
    ['SVERWEIS führende Nullen', 'mit-chatgpt-zwei-datenlisten-abgleichen'],
    ['Aktuelle Dokumentversion finden', 'widerspruchliche-dokumente-mit-chatgpt-am-original-prufen'],
    ['Python CSV Spalten prüfen', 'openai-codex-python-praxisprojekt-von-null-bis-release'],
  ];
  const search = page.getByLabel('Kurse und Materialien suchen');
  for (const [query, slug] of cases) {
    await search.fill(query);
    const entries = page.locator('#kursliste:visible, #suchvorschlaege:visible');
    assert.ok(await entries.locator('a[href="/kurse/' + slug + '/"]').first().isVisible(), query);
    assert.ok(await page.locator('#suchvorschlaege:visible li').count() <= 3);
  }
  for (const [query, path] of [
    ['XVERWEIS', '/praxis/excel-listen-fuehrende-nullen-abgleichen/#methoden'],
    ['Power Query führende Nullen', '/praxis/excel-listen-fuehrende-nullen-abgleichen/#methoden'],
    ['  Powerquery führende Nullen  ', '/praxis/excel-listen-fuehrende-nullen-abgleichen/#methoden'],
    ['Dubletten erkennen', '/werkzeuge/csv-abgleich/'],
    ['Ohne Anmeldung ausprobieren', '/werkzeuge/csv-abgleich/'],
    ['CSV vergleichen', '/werkzeuge/csv-abgleich/'],
    ['Schulungsnachweis Vorlage Word', '/artikel/ki-schulungsnachweis/#vorlage'],
  ]) {
    await search.fill(query);
    assert.equal(await page.locator('#suchmaterial a').first().getAttribute('href'), path, query);
  }
  await search.fill('Ohne Anmeldung ausprobieren');
  assert.equal(await page.locator('#kursliste .course-card').count(), 0);
  assert.ok(await page.locator('#suchmaterial a').count() > 0);
  await search.fill('Quellen prüfen');
  const methods = await page.locator('#suchmaterial a').evaluateAll(links => links.map(link => link.pathname));
  assert.ok(methods.includes('/artikel/notebooklm-quellen-pruefen/'));
  assert.ok(methods.includes('/artikel/chatgpt-notebooklm-quellen-vergleich/'));
  assert.ok(methods.includes('/artikel/ollama-dokumente-lokal-quellen-version-pruefen/'));
  await search.fill('Excel');
  assert.ok(await page.getByRole('navigation', {name: 'Excel-Aufgaben'}).isVisible());
  assert.equal(await page.getByRole('link', {name: 'Führende Nullen mit Power Query erhalten'}).getAttribute('href'),
    '/praxis/excel-listen-fuehrende-nullen-abgleichen/#power-query');
  await search.fill('Power Query führende Nullen');
  assert.equal(await page.locator('#suchmaterial a').first().getAttribute('href'),
    '/praxis/excel-listen-fuehrende-nullen-abgleichen/#methoden');
  assert.ok(await page.getByRole('navigation', {name: 'Excel-Aufgaben'}).isVisible());
  for (const query of ['PDF gegen Excel prüfen', 'Excel-Formeln für ein Diagramm']) {
    await search.fill(query);
    assert.ok(await page.getByRole('navigation', {name: 'Excel-Aufgaben'}).isHidden());
  }
  await search.fill('Kartoffelpuffer Flugzeugtüren');
  assert.equal(await page.locator('#suchvorschlaege').isVisible(), false);
  assert.ok(await page.getByRole('link', {name: 'Kostenlose Praxisaufgaben mit Musterlösungen'}).isVisible());
  await search.fill('');
}

async function checkPublicFallbacks(context, page) {
  await page.goto(origin + '/kurse/?niveau=einstieg&werkzeug=unbekannt&q=Excel&q=zweites');
  await page.locator('.filters').waitFor();
  assert.deepEqual([...new URL(page.url()).searchParams], [['q', 'Excel'], ['niveau', 'einstieg']]);
  const index = '**/kurse/suchindex.json*';
  let releaseIndex;
  const heldIndex = new Promise(resolve => { releaseIndex = resolve; });
  await context.route(index, async route => {
    await heldIndex;
    await route.fulfill({json: require('../kurse/suchindex.json')});
  });
  try {
    await page.goto(origin + '/kurse/', {waitUntil: 'domcontentloaded'});
    const query = page.getByLabel('Kurse und Materialien suchen');
    await query.fill('ChatGPT');
    assert.match(await page.locator('#suche-teilbestand').innerText(), /Katalog lädt/);
    assert.ok(await page.locator('#kursliste .course-card').count() > 0);
    assert.ok(await page.locator('#katalog-seiten a[rel="next"]').isVisible());
    const last = require('./courses.json').at(-1);
    await query.fill(last.title);
    assert.ok(await page.locator('#keine-kurse').isHidden());
    releaseIndex();
    await page.locator('#kursliste a[href="/kurse/' + last.slug + '/"]').waitFor();
    assert.equal(await query.inputValue(), last.title);
    assert.ok(await page.locator('#suche-teilbestand').isHidden());
  } finally {
    releaseIndex();
    await context.unroute(index);
  }
  let indexAttempts = 0;
  await context.route(index, route => {
    indexAttempts++;
    return indexAttempts === 1 ? route.abort() : route.fulfill({json: require('../kurse/suchindex.json')});
  });
  try {
    await page.goto(origin + '/kurse/?q=XVERWEIS');
    assert.ok(await page.locator('#suche-teilbestand').isVisible());
    assert.ok(await page.locator('#katalog-seiten a[rel="next"]').isVisible());
    assert.ok(await page.locator('#suchmaterial a').first().isVisible());
    const retry = page.getByRole('button', {name: 'Weitere Kurse erneut laden', exact: true});
    await retry.click();
    await retry.waitFor({state: 'hidden'});
    assert.equal(indexAttempts, 2);
    assert.equal(await page.locator('#kurssuche').inputValue(), 'XVERWEIS');
    assert.ok(await page.locator('#katalog-seiten').isHidden());
    const last = require('./courses.json').at(-1);
    await page.locator('#kurssuche').fill(last.title);
    const delayedCard = page.locator('.course-card[data-course="' + last.slug + '"]');
    await delayedCard.getByRole('button', {name: /^Zum Vergleich auswählen/}).click();
    assert.equal(await delayedCard.getByRole('button', {name: /^Aus Vergleich entfernen/}).getAttribute('aria-pressed'), 'true');
    await delayedCard.getByRole('button', {name: /^Aus Vergleich entfernen/}).click();
  } finally {
    await context.unroute(index);
  }
  const valid = 'mit-chatgpt-zwei-datenlisten-abgleichen';
  await page.goto(origin + '/kurse/vergleichen/?kurse=' + valid + ',nicht-mehr-im-katalog');
  await page.locator('#kursvergleich-auswahl').waitFor();
  assert.equal(await page.locator('#vergleich-liste tr').count(), 1);
  assert.equal(await page.locator('#vergleich-1').inputValue(), valid);
  assert.match(await page.locator('#vergleich-ladestatus').innerText(), /Verfügbare Kurse bleiben ausgewählt/);
  await page.getByRole('button', {name: 'Auswahl leeren', exact: true}).click();
  const backToCatalog = page.getByRole('link', {name: 'Im Katalog passende Kurse auswählen', exact: true});
  assert.equal(await backToCatalog.evaluate(node => node === document.activeElement), true);
  assert.equal(await page.locator('#vergleich-liste tr').count(), 0);
  await page.reload();
  await backToCatalog.waitFor();
  assert.equal(await backToCatalog.getAttribute('href'), '/kurse/');
  await page.goto(origin + '/selbsttest/');
  const breadcrumbs = page.getByRole('navigation', {name: 'Seitenpfad'});
  assert.equal(await breadcrumbs.getByRole('link', {name: 'Startseite'}).getAttribute('href'), '/');
  assert.equal(await breadcrumbs.getByRole('link', {name: 'Wissen'}).getAttribute('href'), '/artikel/');
  assert.equal(await breadcrumbs.locator('[aria-current="page"]').innerText(), 'Selbsttest');
  for (const answer of ['unklar', 'nein', 'ja', 'ja', 'ja', 'nein', 'nein', 'nichts']) {
    await page.locator('.opt[data-v="' + answer + '"]').click();
  }
  assert.match(await page.locator('#ergebnis h2').first().innerText(), /Klärungsbedarf/);
  assert.equal(await page.locator('#ergebnis').evaluate(node => node === document.activeElement), true);
  for (const path of ['/lernwege/', '/unterrichtsmaterial/']) {
    await page.goto(origin + path);
    assert.equal(await page.locator('header a[aria-current="location"]').innerText(), 'Wissen');
  }
  const comparison = '**/kurse/vergleichsdaten.json*';
  await context.route(comparison, route => route.abort());
  try {
    await page.goto(origin + '/kurse/vergleichen/?kurse=' + valid);
    await page.locator('#vergleich-neuladen').waitFor();
    assert.match(await page.locator('#vergleich-neuladen').getAttribute('href'), new RegExp(valid));
  } finally {
    await context.unroute(comparison);
  }
}

async function checkCatalogNavigation(context, page) {
  const viewport = page.viewportSize();
  await page.setViewportSize({width: 1000, height: 800});
  await page.goto(origin + '/kurse/');
  await page.getByLabel('Werkzeug', {exact: true}).selectOption('chatgpt');
  await page.getByLabel('Sortierung', {exact: true}).selectOption('kurz');
  const search = page.getByLabel('Kurse und Materialien suchen');
  await search.fill('Datenlisten');
  const result = page.locator('#kursliste a[href="/kurse/mit-chatgpt-zwei-datenlisten-abgleichen/"]');
  await page.waitForURL(url =>
    url.searchParams.get('q') === 'Datenlisten'
    && url.searchParams.get('werkzeug') === 'chatgpt'
    && url.searchParams.get('sort') === 'kurz');
  const searchUrl = page.url();
  await Promise.all([
    page.waitForURL(origin + '/kurse/mit-chatgpt-zwei-datenlisten-abgleichen/'),
    result.click(),
  ]);
  await page.goBack();
  await page.waitForURL(searchUrl);
  await page.evaluate(() => catalogReady);
  await result.waitFor();
  assert.equal(await search.inputValue(), 'Datenlisten');
  assert.equal(await page.locator('#werkzeug').inputValue(), 'chatgpt');
  assert.equal(await page.locator('#sortierung').inputValue(), 'kurz');

  const entries = require('../kurse/suchindex.json');
  const later = entries[0];
  await page.evaluate(() => localStorage.removeItem('kip-course-selection'));
  await page.goto(origin + '/kurse/');
  await search.fill(later.title);
  const laterCard = page.locator('#kursliste [data-course="' + later.course + '"]');
  await laterCard.getByRole('button', {name: /^Zum Vergleich auswählen/}).click();
  await page.getByRole('button', {name: 'Auf diesem Gerät merken', exact: true}).click();

  const index = '**/kurse/suchindex.json*';
  let restored = false;
  await context.route(index, route => restored ? route.fulfill({json: entries}) : route.abort());
  try {
    await page.goto(origin + '/kurse/');
    const early = page.locator('#kursliste .course-card').first();
    const earlySlug = await early.getAttribute('data-course');
    await early.getByRole('button', {name: /^Zum Vergleich auswählen/}).click();
    await page.locator('#katalog-seiten a[rel="next"]').click();
    await page.waitForURL(/\/kurse\/seite\/2\/$/);
    await page.getByRole('link', {name: 'Zur Kurssuche und den Filtern'}).click();
    const retry = page.getByRole('button', {name: 'Weitere Kurse erneut laden', exact: true});
    await retry.waitFor();
    restored = true;
    await retry.click();
    const compare = page.locator('#vergleich-oeffnen');
    await compare.waitFor();
    const selection = new URL(await compare.getAttribute('href'), origin).searchParams.get('kurse');
    assert.deepEqual(selection.split(','), [later.course, earlySlug]);
    await page.getByRole('button', {name: 'Auf diesem Gerät löschen', exact: true}).click();
  } finally {
    await context.unroute(index);
    await page.setViewportSize(viewport);
  }
}

async function checkExpandedCatalog(context, page) {
  const courses = require('./courses.json');
  await page.goto(origin + '/kurse/');
  const query = page.getByLabel('Kurse und Materialien suchen');
  for (const course of courses) {
    await query.fill(course.title);
    const result = page.locator('#kursliste [data-course="' + course.slug + '"] h2 a');
    await result.waitFor();
    assert.equal(await result.getAttribute('href'), '/kurse/' + course.slug + '/');
  }
  const rows = require('../kurse/suchindex.json');
  const index = '**/kurse/suchindex.json*';
  for (const total of [250, 500, 1000]) {
    await context.route(index, route => route.fulfill({json: Array.from({length: total - 24}, (_, index) => {
      const sample = rows[index % rows.length];
      const slug = 'test-kurs-' + index;
      const label = 'Testkennung-' + index;
      return {...sample, course: slug, path: '/kurse/' + slug + '/', title: label, search: label};
    })}));
    try {
      await page.goto(origin + '/kurse/');
      await query.waitFor();
      assert.match(await page.locator('#kursanzahl').innerText(), new RegExp('^' + total + ' Kurse'));
      await query.fill('Testkennung-' + (total - 25));
      await page.locator('#kursliste [data-course="test-kurs-' + (total - 25) + '"]').waitFor();
    } finally {
      await context.unroute(index);
    }
  }
}

async function checkNewPracticeJourneys(context, page) {
  await page.setViewportSize({width: 320, height: 720});
  await page.goto(origin + '/lernwege/csv-fehler-markieren/');
  const remember = page.locator('[data-remember-learning]');
  await remember.click();
  for (const value of ['b', 'c', 'd', 'e']) await page.locator('input[value="' + value + '"]').check();
  await page.getByRole('button', {name: 'Antwort prüfen'}).click();
  assert.match(await page.locator('[data-quiz-result]').innerText(), /A ist auswertbar/);
  await page.reload();
  assert.match(await page.locator('[data-learning-status]').innerText(), /abgeschlossen/);
  await page.locator('[data-reset-learning]').click();
  await page.goto(origin + '/lernwege/fundstelle-markieren/');
  await page.locator('input[value="b"]').check();
  await page.getByRole('button', {name: 'Antwort prüfen'}).click();
  assert.match(await page.locator('[data-quiz-result]').innerText(), /16 Uhr/);
  await page.goto(origin + '/vorschauen/');
  assert.match(await page.locator('#video-liste li').first().innerText(), /\d+:\d{2} Min\./);
  await page.getByLabel('Kurze Videos nach Aufgabe oder Werkzeug suchen').fill('SQLite');
  assert.ok(await page.locator('#video-liste a[href*="sqlite"]:visible').count());
  const output = await context.request.get(preview + '/kurse.atom');
  assert.ok(output.ok());
  assert.match(await output.text(), /<feed xmlns="http:\/\/www.w3.org\/2005\/Atom"/);
  for (const width of [320, 390, 1280]) {
    await page.setViewportSize({width, height: 800});
    for (const path of ['/', '/kurse/', '/kurse/vergleichen/', '/vorschauen/id-pruefung-demo/', '/praxis/']) {
      await page.goto(origin + path);
      const overflow = await page.evaluate(() => {
        if (document.documentElement.scrollWidth <= innerWidth) return [];
        const elements = [...document.querySelectorAll('main *')].filter(node => node.getBoundingClientRect().right > innerWidth)
          .slice(0, 6).map(node => node.id || node.className || node.tagName);
        return [document.documentElement.scrollWidth, ...elements];
      });
      assert.deepEqual(overflow, [], width + ' ' + path);
      if (process.env.KIP_SHOT_DIR) {
        await page.screenshot({path: process.env.KIP_SHOT_DIR + '/' + width + '-' + (path.replaceAll('/', '-') || 'start') + '.png'});
      }
    }
  }
  const media = '**/assets/vorschauen/id-pruefung-demo.mp4*';
  await context.route(media, route => route.abort());
  try {
    await page.goto(origin + '/vorschauen/id-pruefung-demo/');
    assert.ok(await page.locator('#transkript').isVisible());
    await page.locator('#video-ladefehler').waitFor();
    const retry = page.getByRole('button', {name: 'Video erneut laden'});
    await Promise.all([
      page.waitForRequest(request => request.url().includes('/assets/vorschauen/id-pruefung-demo.mp4')),
      retry.click(),
    ]);
    assert.equal(await page.getByRole('link', {name: 'Transkript lesen', exact: true}).getAttribute('href'), '#transkript');
    assert.ok(await page.getByRole('link', {name: 'Mit den Daten aus dem Video üben'}).isVisible());
  } finally {
    await context.unroute(media);
  }
  const test = await context.newPage();
  try {
    await test.addInitScript(() => Object.defineProperty(window, 'localStorage', {
      get() { throw new DOMException('Speicher blockiert', 'SecurityError'); },
    }));
    await test.goto(origin + '/kurse/');
    await test.getByRole('button', {name: /^Kurs merken/}).first().click();
    assert.match(await test.locator('#vergleich-auswahl-status').textContent(), /für diese Seite/);
  } finally {
    await test.close();
  }
}

async function checkWorkAreas(context, page) {
  const areas = require('./arbeitsbereiche.json');
  for (const [slug, area] of Object.entries(areas)) {
    await page.goto(origin + '/themen/' + slug + '/');
    assert.equal(await page.getByRole('heading', {name: area.title, exact: true}).count(), 1);
    assert.equal(await page.locator('.page-hero .wrap > p').innerText(), area.scenario);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, slug);
    const first = Object.keys(area.courses)[0];
    assert.equal(await page.locator('#kurse h3 a').first().getAttribute('href'), '/kurse/' + first + '/');
    const solutionLink = page.getByRole('link', {name: 'Musterlösung ansehen', exact: true});
    await solutionLink.press('Enter');
    await page.waitForURL(origin + '/themen/' + slug + '/#loesung');
    assert.equal(await page.locator('#loesung').getByRole('link', {name: /^Mit „.*“ weiterüben$/}).getAttribute('href'),
      '/kurse/' + first + '/');
    assert.match(await page.locator('#loesung').innerText(), /Musterlösung/);
    const data = await context.request.get(preview + '/assets/uebungen/' + area.file);
    assert.ok(data.ok());
  }
  const trip = await context.newPage();
  try {
    await trip.goto(origin + '/themen/ki-im-einkauf/');
    const consent = trip.getByRole('button', {name: 'Erlauben', exact: true});
    if (await consent.isVisible()) await consent.click();
    await trip.locator('#kurse h3 a').first().click();
    // The link can be visible before deferred click handlers have registered.
    const courseSlug = 'mit-chatgpt-lieferantenangebote-vergleichbar-machen';
    await trip.waitForURL(origin + '/kurse/' + courseSlug + '/', {waitUntil: 'domcontentloaded'});
    const button = trip.locator('[data-cta-position="hero"]');
    await button.evaluate(link => link.addEventListener('click', event => event.preventDefault(), {once: true}));
    await button.click();
    const booking = await trip.evaluate(() => Array.from(window.dataLayer || []).find(item =>
      item[0] === 'event' && item[1] === 'udemy_click'
    )?.[2]);
    assert.equal(booking?.entry_page, '/themen/ki-im-einkauf/');
    assert.equal(booking?.course_slug, courseSlug);
  } finally {
    await trip.close();
  }
  const bank = areas['ki-in-der-buchhaltung'];
  const slug = Object.keys(bank.courses)[0];
  const course = require('./courses.json').find(item => item.slug === slug);
  const target = 'https://www.udemy.com/course/' + (course.udemySlug || slug)
    + '/?referralCode=' + course.referralCode;
  await page.goto(origin + '/kurse/?q=' + encodeURIComponent('KI in der Buchhaltung'));
  const bankExercise = page.locator('[data-search-practice="ki-in-der-buchhaltung"]')
    .getByRole('link', {name: 'Kostenlose Arbeitsprobe starten'});
  await bankExercise.click();
  await page.waitForURL(origin + '/themen/ki-in-der-buchhaltung/#aufgabe');
  await page.getByRole('link', {name: 'Zur Musterlösung', exact: true}).click();
  await page.waitForURL(/#loesung$/);
  assert.match(await page.locator('#loesung').innerText(), /570,00 €.*Doppelt gebucht.*Zuordnung offen/s);
  await page.locator('#loesung').getByRole('link', {name: /^Mit „.*“ weiterüben$/}).click();
  await page.waitForURL(origin + '/kurse/' + slug + '/');
  assert.equal(await page.locator('[data-cta-position="hero"]').getAttribute('href'), target);
}

async function checkFinderPracticeLinks(page) {
  const practiceByCourse = new Map(require('../kurse/suchindex.json').map(course => [course.path, course.practiceHref]));
  const recommendations = page.locator('#kurswahl-vorschlaege li');
  assert.ok(await recommendations.count() > 0);
  for (const recommendation of await recommendations.all()) {
    const course = await recommendation.locator('a').first().getAttribute('href');
    const practice = recommendation.getByRole('link', {name: /^Kostenlose Arbeitsprobe starten/});
    assert.ok(await practice.isVisible());
    assert.equal(await practice.getAttribute('href'), practiceByCourse.get(course), course);
  }
}

async function checkCsvTool(context, page) {
  const destination = origin + '/werkzeuge/csv-abgleich/';
  const traffic = [];
  const ownAssets = request => traffic.push(request.url());
  context.on('request', ownAssets);
  try {
    await page.goto(destination);
    assert.match(await page.locator('meta[http-equiv="Content-Security-Policy"]').getAttribute('content'), /connect-src 'none'/);
    await page.locator('#csv-separator-a').selectOption('comma');
    await page.getByRole('button', {name: 'Beispiel mit zwei Listen starten'}).click();
    assert.equal(await page.locator('#csv-separator-a').inputValue(), 'semicolon');
    assert.match(await page.locator('[data-csv-message]').innerText(), /Beispiel mit fiktiven Daten/);
    assert.match(await page.locator('[data-csv-totals]').innerText(), /Menge geändert.*Doppelter Schlüssel/);
    assert.equal(await page.locator('#csv-results').evaluate(node => node === document.activeElement), true);
    assert.ok(await page.getByRole('link', {name: 'Dubletten und fehlende Schlüssel am Original prüfen'}).isVisible());
    assert.equal(await page.getByRole('link', {name: 'Musterlösung ansehen und mit dem passenden Kurs weiterüben'}).getAttribute('href'),
      '/praxis/excel-listen-fuehrende-nullen-abgleichen/#loesung');
    const viewport = page.viewportSize();
    await page.setViewportSize({width: 940, height: 850});
    await page.evaluate(() => { document.documentElement.style.fontSize = '175%'; });
    await page.locator('#csv-tabellenhinweis').waitFor({state: 'visible'});
    assert.equal(await page.getByRole('region', {name: 'Ergebnistabelle'}).getAttribute('tabindex'), '0');
    await page.evaluate(() => { document.documentElement.style.fontSize = ''; });
    await page.setViewportSize(viewport);
    await page.locator('#csv-tabellenhinweis').waitFor({state: 'hidden'});

    const invalidFile = {name: 'defekt.csv', mimeType: 'text/csv', buffer: Buffer.from('ID;Menge\n"offen;2')};
    await page.locator('#csv-file-a').setInputFiles(invalidFile);
    await page.locator('#csv-file-a[aria-invalid="true"]').waitFor();
    assert.equal(await page.locator('#csv-file-a').getAttribute('aria-describedby'), 'csv-file-a-feedback');
    assert.match(await page.locator('#csv-file-a-feedback').innerText(), /Korrigiere die Datei/);
    assert.equal(await page.locator('#csv-file-b').getAttribute('aria-invalid'), null);
    const files = [
      {name: 'bestand.csv', mimeType: 'text/csv', buffer: Buffer.from('ID;Menge\n0042;8\n42;2\nA;1\nA;2\n;4')},
      {name: 'lieferung.tsv', mimeType: 'text/tab-separated-values', buffer: Buffer.from('Artikel\tZahl\n0042\t8\n42\t4\nB\t2')},
    ];
    await page.locator('#csv-file-a').setInputFiles(files[0]);
    await page.locator('#csv-file-b').setInputFiles(files[1]);
    assert.equal(await page.locator('#csv-separator-a').inputValue(), 'auto');
    await page.locator('#csv-key-a').selectOption({label: 'ID'});
    await page.locator('#csv-key-b').selectOption({label: 'Artikel'});
    await page.locator('#csv-amount-a').selectOption({label: 'Menge'});
    await page.getByRole('button', {name: 'Listen abgleichen'}).click();
    assert.match(await page.locator('[data-csv-message]').innerText(), /beiden Dateien eine Mengenspalte/);
    assert.equal(await page.locator('#csv-amount-b').getAttribute('aria-invalid'), 'true');
    assert.equal(await page.locator('#csv-amount-b').evaluate(node => node === document.activeElement), true);
    await page.locator('#csv-amount-b').selectOption({label: 'Zahl'});
    assert.equal(await page.locator('#csv-amount-b').getAttribute('aria-invalid'), null);
    await page.getByRole('button', {name: 'Listen abgleichen'}).click();
    assert.match(await page.locator('[data-csv-totals]').innerText(), /Doppelter Schlüssel.*Schlüssel fehlt/);
    assert.deepEqual(await page.locator('[data-csv-preview] tr').filter({hasText: 'Menge geändert'}).locator('td').allTextContents(),
      ['42', 'Menge geändert', '3', '3', '2', '4', '2']);
    assert.ok(await page.locator('[data-csv-cards] li').filter({hasText: 'Differenz 2'}).first().isVisible());
    assert.equal(await page.locator('#csv-results').evaluate(node => node === document.activeElement), true);
    await page.locator('#csv-filter').selectOption('duplicate');
    assert.equal(await page.locator('[data-csv-cards] li').count(), 1);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    const [download] = await Promise.all([
      page.waitForEvent('download'), page.getByRole('button', {name: 'Ergebnis als CSV speichern'}).click(),
    ]);
    assert.equal(download.suggestedFilename(), 'csv-abgleich-ergebnis.csv');
    const exported = await readFile(await download.path(), 'utf8');
    assert.match(exported, /"0042";"Gleich"/);
    const xlsx = require('../assets/vendor/sheetjs-0.20.3.mini.js');
    const book = xlsx.utils.book_new();
    const exampleSheet = xlsx.utils.aoa_to_sheet([['ID', 'Menge'], [42, 8], ['42', 2]]);
    exampleSheet.A2.z = '0000';
    xlsx.utils.book_append_sheet(book, xlsx.utils.aoa_to_sheet([['Andere'], ['X']]), 'Start');
    xlsx.utils.book_append_sheet(book, exampleSheet, 'Abgleich');
    const excelFile = {name: 'bestand.xlsx', mimeType: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
      buffer: Buffer.from(xlsx.write(book, {type: 'array', bookType: 'xlsx', compression: true}))};
    await page.locator('#csv-file-a').setInputFiles(excelFile);
    await page.locator('#csv-sheets-a').selectOption('Abgleich');
    await page.locator('#csv-key-a').selectOption({label: 'ID'});
    await page.locator('#csv-amount-a').selectOption({label: 'Menge'});
    await page.getByRole('button', {name: 'Listen abgleichen'}).click();
    assert.match(await page.locator('[data-csv-cards] li').filter({hasText: '0042'}).innerText(), /Gleich/);
    await page.locator('#csv-file-a').setInputFiles([]);
    assert.equal(await page.locator('[data-csv-output]').isVisible(), false);
    assert.ok(await page.getByRole('button', {name: 'Listen abgleichen'}).isDisabled());
    assert.ok(traffic.every(url => url.startsWith(origin + '/')), traffic.join('\n'));
    assert.equal(await page.evaluate(() => window.dataLayer), undefined);
  } finally {
    context.off('request', ownAssets);
  }
}

async function checkMobileTextZoom(context) {
  const page = await context.newPage();
  try {
    await page.setViewportSize({width: 320, height: 800});
    for (const path of ['/', '/kurse/', '/kurse/vergleichen/', '/artikel/', '/praxis/',
      '/kurse/mit-chatgpt-zwei-datenlisten-abgleichen/', '/vorschauen/id-pruefung-demo/']) {
      await page.goto(origin + path);
      const bounds = await page.evaluate(async () => {
        document.documentElement.style.fontSize = '200%';
        await document.fonts.ready;
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        const width = document.documentElement.scrollWidth;
        if (width <= 320) return {width, viewport: innerWidth};
        const items = [...document.querySelectorAll('body *')].map(element => {
          const box = element.getBoundingClientRect();
          const style = getComputedStyle(element);
          const right = Math.round(box.right);
          const contentRight = Math.round(box.left) + element.scrollWidth;
          return {tag: element.tagName, id: element.id, css: element.className, right,
            contentRight, overflow: style.overflowX};
        }).filter(item => item.right > innerWidth || (item.contentRight > innerWidth && item.overflow === 'visible'));
        return {width, viewport: innerWidth, items: items.slice(0, 12)};
      });
      assert.ok(bounds.width <= 320, '200 % Schriftgröße und 320 px: ' + path + ' · ' + JSON.stringify(bounds));
    }
  } finally {
    await page.close();
  }
}

async function checkLearningNavigation(context) {
  const page = await context.newPage();
  const expectFigure = async motif => {
    await page.waitForSelector('canvas.lernfigur[data-figur="' + motif + '"]', {timeout: 5000});
    assert.equal(await page.locator('.orbit').getAttribute('aria-hidden'), 'true');
  };
  try {
    await page.emulateMedia({reducedMotion: 'reduce'});
    await page.setViewportSize({width: 1280, height: 850});
    await page.goto(origin + '/kurse/');
    await expectFigure('suche');
    // Beim Umschalten während einer Drehung darf kein Restschwung bleiben.
    const figure = page.locator('.lernfigur');
    const pixels = () => figure.evaluate(canvas => canvas.toDataURL());
    await page.waitForFunction(() => {
      const c = document.querySelector('canvas.lernfigur');
      return c.width && c.height && c.getContext('2d').getImageData(0, 0, c.width, c.height).data.some(v => v);
    });
    const atRest = await pixels();
    await page.emulateMedia({reducedMotion: 'no-preference'});
    const rect = await figure.boundingBox();
    await page.mouse.move(rect.x + rect.width * .2, rect.y + rect.height * .6);
    await page.waitForFunction(start => document.querySelector('.lernfigur').toDataURL() !== start, atRest, {timeout: 5000});
    await page.emulateMedia({reducedMotion: 'reduce'});
    await page.waitForFunction(() => matchMedia('(prefers-reduced-motion: reduce)').matches);
    await page.evaluate(async () => {
      for (let i = 0; i < 3; i++) await new Promise(requestAnimationFrame);
    });
    const afterStop = await pixels();
    await page.mouse.move(rect.x + rect.width * .8, rect.y + rect.height * .3, {steps: 5});
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    assert.ok(await pixels() === afterStop, 'Motiv bei reduzierter Bewegung auch nach Zeigerwechsel stabil');
    await page.selectOption('#thema', 'daten');
    await expectFigure('daten');
    await page.selectOption('#thema', '');
    await expectFigure('suche');
    await page.fill('#kurssuche', 'Excel');
    await page.waitForSelector('#excel-suchaufgaben', {timeout: 5000});
    await page.locator('.to-results').click();
    await page.waitForURL(url => url.hash === '#excel-suchaufgaben' && url.searchParams.get('q') === 'Excel', {timeout: 5000});
    assert.equal(await page.inputValue('#kurssuche'), 'Excel');
    await page.goto(origin + '/themen/');
    await expectFigure('themen');
    await page.locator('.topic-jumps a[href="#arbeitsbereiche"]').focus();
    await expectFigure('teams');
    await page.locator('.theme-card a:has(.theme-icon.daten)').focus();
    await expectFigure('daten');
    await page.setViewportSize({width: 390, height: 844});
    await page.goto(origin + '/kurse/mit-chatgpt-zwei-datenlisten-abgleichen/');
    await expectFigure('daten');
    const save = page.locator('.course-save [data-save-course]');
    await save.click();
    await expectFigure('gemerkt');
    await page.reload();
    await expectFigure('gemerkt');
    await save.click();
    await expectFigure('daten');
    await page.goto(origin + '/kurse/vergleichen/');
    const inside = await page.locator('.comparison-hero').evaluate(hero =>
      hero.querySelector('.lernfigur').getBoundingClientRect().bottom <= hero.getBoundingClientRect().bottom + 1);
    assert.ok(inside, 'Das Motiv bleibt über dem mobilen Vergleich');
  } finally {
    await page.close();
  }
}

async function checkHomeNavigation(context) {
  const page = await context.newPage();
  try {
    await page.emulateMedia({reducedMotion: 'reduce'});
    await page.goto(origin + '/');
    const links = page.getByRole('navigation', {name: 'Direkt zum Thema'}).getByRole('link');
    assert.deepEqual(await links.evaluateAll(items => items.map(item => item.getAttribute('href'))),
      ['#excel-demo', '/themen/chatgpt-und-notebooklm/', '/themen/codex-und-python/']);
    for (const width of [320, 390, 768, 1024, 1280, 1440]) {
      await page.setViewportSize({width, height: 720});
      await page.waitForFunction(w => innerWidth === w, width);
      await page.evaluate(() => document.fonts.ready);
      const title = page.locator('.hero-copy h1');
      assert.ok(await title.evaluate(el => el.offsetHeight < 2.4 * parseFloat(getComputedStyle(el).lineHeight)),
        'Zweizeiliger Einstieg bei ' + width + ' px');
      const fits = await links.evaluateAll(items => items.every(item => {
        const box = item.getBoundingClientRect();
        return box.width >= 44 && box.height >= 44 && box.left >= 0 && box.right <= innerWidth &&
          box.top >= item.closest('nav').getBoundingClientRect().top;
      }));
      assert.ok(fits, 'Direkteinstiege bei ' + width + ' px');
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    const exercise = page.getByRole('link', {name: 'KI-Check starten', exact: true});
    await exercise.locator('img').evaluate(img => img.decode());
    await exercise.press('Enter');
    await page.waitForURL(origin + '/#ki-check');
    assert.ok(await page.locator('#ki-check .antworten').isVisible());
    await links.first().press('Enter');
    await page.waitForURL(origin + '/#excel-demo');
    await page.locator('#excel-demo').waitFor();
    await page.goto(origin + '/artikel/ist-ki-schulung-pflicht/');
    const brand = page.locator('.site-header .brand, .site-footer .brand');
    assert.equal(await brand.count(), 2);
    assert.ok(await brand.evaluateAll(items => items.every(item =>
      getComputedStyle(item).color === getComputedStyle(item.querySelector('strong')).color
    )), 'Auch ältere Artikel zeigen den vollständigen Schriftzug in der Navigationsfarbe');
    await page.goto(origin + '/kurse/');
    const open = page.getByRole('link', {name: 'Kurs finden', exact: true});
    const finder = page.locator('#kurswahl-assistent');
    await finder.waitFor();
    await open.click();
    await finder.locator('form').waitFor();
    await finder.locator('summary').click();
    await open.press('Enter');
    await finder.locator('form').waitFor();
  } finally {
    await page.close();
  }
}

async function checkCourseHero(context) {
  const page = await context.newPage();
  try {
    await page.setViewportSize({width: 320, height: 640});
    for (const slug of ['mit-chatgpt-zwei-datenlisten-abgleichen', 'claude-code-eine-web-app-mit-regressionstests-umbauen']) {
      await page.goto(origin + '/kurse/' + slug + '/');
      const cover = page.locator('.course-cover');
      assert.equal(await cover.getAttribute('href'), '#vorschau');
      const image = cover.locator('img');
      await image.evaluate(img => img.decode());
      assert.match(await image.evaluate(img => img.currentSrc), /\/assets\/kurscover\//);
      assert.match(await page.locator('.hero-outcome').textContent(), /Ergebnis der Arbeitsprobe/);
      for (const selector of ['[data-practice-position="hero"]', '[data-cta-position="hero"]']) {
        const bounds = await page.locator(selector).boundingBox();
        assert.ok(bounds && bounds.y >= 0 && bounds.y + bounds.height <= 640,
          slug + ' · ' + selector + ' · ' + JSON.stringify(bounds));
      }
      await cover.click();
      await page.waitForURL(/#vorschau$/);
      assert.ok(await page.locator('#vorschau video').isVisible());
    }
    const ratings = require('./udemy-ratings.json');
    for (const [slug, rating] of Object.entries(ratings)) {
      await page.goto(origin + '/kurse/' + slug + '/');
      const source = page.locator('[data-udemy-rating]');
      const score = (rating.ratingTenths / 10).toFixed(1).replace('.', ',');
      assert.match(await source.innerText(), new RegExp(score + ' von 5 aus ' + rating.count + ' Bewertung'));
      assert.equal(await source.locator('a').getAttribute('href'), rating.source);
      assert.equal(await source.locator('time').getAttribute('datetime'), rating.checkedOn);
      const result = page.locator('#arbeitsprobe figure img');
      await result.scrollIntoViewIfNeeded();
      await result.evaluate(img => img.decode());
      assert.ok(await result.isVisible());
      const plain = page.getByText('Ergebnis als Text lesen', {exact: true});
      await plain.click();
      assert.ok(await page.locator('#arbeitsprobe details[open] dd').first().isVisible());
    }
    await page.goto(origin + '/kurse/vergleichen/');
    await page.getByText('Vergleich nach Arbeitsaufgabe wählen', {exact: true}).click();
    await page.locator('.comparison-presets a').first().click();
    await page.locator('#kursvergleich-auswahl').waitFor();
    assert.equal(await page.locator('#vergleich-liste tr').count(), 2);
  } finally {
    await page.close();
  }
}

async function checkExcelBookingJourney(context, viewport = {width: 320, height: 640}) {
  const page = await context.newPage();
  const practice = origin + '/praxis/excel-listen-fuehrende-nullen-abgleichen/';
  const slug = 'mit-chatgpt-zwei-datenlisten-abgleichen';
  const course = require('./courses.json').find(record => record.slug === slug);
  const destination = 'https://www.udemy.com/course/' + (course.udemySlug || slug) + '/?referralCode=' + course.referralCode;
  const handoffs = [];
  await page.route('https://www.udemy.com/**', route => {
    handoffs.push(route.request().url());
    return route.fulfill({contentType: 'text/html', body: '<h1>Udemy-Testziel</h1>'});
  });
  try {
    await page.setViewportSize(viewport);
    await page.goto(origin + '/?analytics_test=1');
    const search = page.getByRole('combobox', {name: 'Kurs oder Thema suchen'});
    await search.fill('Zwei Excel-Listen mit Artikelnummern vergleichen');
    await search.press('Enter');
    const exercise = page.getByRole('link', {name: 'Kostenlose Excel-Arbeitsprobe starten', exact: true});
    await exercise.press('Enter');
    await page.waitForURL(practice + '#import-test');
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const demo = page.locator('#import-test');
    const rows = demo.locator('[data-import-results] tr');
    assert.equal(await rows.count(), 5);
    await demo.getByLabel('Als Text', {exact: true}).press('ArrowRight');
    assert.equal(await rows.count(), 4);
    await demo.getByLabel('Mit Zahlenerkennung').press('ArrowLeft');
    assert.equal(await rows.count(), 5);
    await page.getByRole('link', {name: 'Fünf Prüffälle mit der Musterlösung abgleichen'}).press('Enter');
    await page.waitForURL(practice + '#loesung');
    assert.match(await page.locator('#loesung').innerText(), /0042.*jeweils 8.*42.*\+1/s);
    await page.getByRole('link', {name: 'Im passenden Kurs weiterüben', exact: true}).press('Enter');
    await page.waitForURL(practice + '#weiterlernen');
    const next = page.locator('#weiterlernen');
    const booking = next.locator('[data-cta-position="practice_end"]');
    assert.match(await next.innerText(), /Prüfprotokoll/);
    assert.equal(await next.getByRole('link', {name: 'Kursinhalt und Voraussetzungen'}).getAttribute('href'), '/kurse/' + slug + '/');
    assert.equal(await booking.getAttribute('href'), destination);
    await booking.press('Enter');
    await page.waitForURL(destination);
    assert.deepEqual(handoffs, [destination]);
  } finally {
    await page.close();
  }
}

async function checkPurchaseDecisionJourneys(context) {
  const examples = [
    ['Import selbst testen', '#import-test', /0042 und 42/, /zwei verschiedene Artikel/, /in beiden Listen Menge 8/,
      'mit-chatgpt-zwei-datenlisten-abgleichen', /Prüfprotokoll/],
    ['Quellen vergleichen', '#aufgabe', /Fünf Leute\. Falscher Raum\./, /Die Freigabe fehlt/, /B2 bestätigt Freitag, 15:30 Uhr und Raum A/,
      'widerspruchliche-dokumente-mit-chatgpt-am-original-prufen', /Belegregister/],
  ];
  const page = await context.newPage();
  const courses = require('./courses.json');
  try {
    await page.setViewportSize({width: 320, height: 640});
    for (const [label, fragment, title, wrongAnswer, rightAnswer, slug, outcome] of examples) {
      await page.goto(origin + '/?analytics_test=1');
      assert.match(await page.locator('.hero-benefit').innerText(), /kostenlose Übung/);
      const sheet = page.locator('.sample-sheet');
      assert.deepEqual(await sheet.locator('tbody code').allTextContents(), ['0042', '42', '42', '42']);
      await sheet.locator('summary').press('Enter');
      assert.match(await sheet.locator('details p').innerText(), /Spalte als Text/);
      const action = page.getByRole('link', {name: label, exact: true});
      const practice = await action.getAttribute('href');
      await action.press('Enter');
      await page.waitForURL(origin + practice);
      const quiz = page.locator(fragment + ' [data-quick-check]');
      assert.match(await quiz.innerText(), title);
      assert.equal(await quiz.locator('details[open]').count(), 0);
      const answers = quiz.locator('details');
      await answers.first().locator('summary').press('Enter');
      assert.match(await answers.first().locator('p').innerText(), wrongAnswer);
      await answers.last().locator('summary').press('Enter');
      assert.match(await answers.last().locator('p').innerText(), rightAnswer);
      await page.getByRole('link', {name: 'Im passenden Kurs weiterüben', exact: true}).press('Enter');
      await page.waitForURL(/#weiterlernen$/);
      const section = page.locator('#weiterlernen');
      assert.match(await section.innerText(), outcome);
      assert.equal(await section.locator('[data-instructor-note] a').getAttribute('href'), '/dozent/');
      assert.ok(await section.locator('figure img').getAttribute('alt'));
      const course = courses.find(item => item.slug === slug);
      const target = `https://www.udemy.com/course/${course.udemySlug || slug}/?referralCode=${course.referralCode}`;
      assert.equal(await section.locator('[data-cta-position="practice_end"]').getAttribute('href'), target);
      await section.getByRole('link', {name: 'Kursinhalt und Voraussetzungen'}).press('Enter');
      await page.waitForURL(origin + '/kurse/' + slug + '/');
      assert.ok(await page.locator('[data-purchase-lead]').isVisible());
      assert.equal(await page.locator('[data-cta-position="hero"]').getAttribute('href'), target);
      for (const selector of ['[data-practice-position="hero"]', '[data-cta-position="hero"]']) {
        const bounds = await page.locator(selector).boundingBox();
        assert.ok(bounds && bounds.y >= 0 && bounds.y + bounds.height <= 640, slug + ' · ' + selector);
      }
      await page.getByRole('link', {name: 'Ergebnisansicht ansehen', exact: true}).press('Enter');
      await page.waitForURL(/#arbeitsprobe$/);
      assert.ok(await page.locator('#arbeitsprobe figure img').getAttribute('alt'));
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
  } finally {
    await page.close();
  }
}

async function checkPracticeBookingJourneys(context, viewport = {width: 320, height: 640}) {
  const cases = [
    ['NotebookLM Quellen prüfen', 'artikel/notebooklm-quellen-pruefen',
      'notebooklm-fur-einsteiger-quellen-prufen-und-auswerten', /Runde zwei.*Werkraum B/s],
    ['ChatGPT Kurs für absolute Anfänger', 'artikel/chatgpt-im-buero-lernen',
      'chatgpt-fur-einsteiger-10-alltagsaufgaben-mit-mitmachheft', /88 EUR/],
    ['KI-Einsatz freigeben', 'praxis/ki-einsatz-freigabe-pruefen',
      'eu-ai-act-ki-schulung-pflichtwissen-praxis', /T2.*Eingabe pausieren/s],
    ['Python CSV Spalten prüfen', 'praxis/ki-generierten-python-csv-import-pruefen',
      'openai-codex-python-praxisprojekt-von-null-bis-release', /Griff, rot/],
    ['Aktuelle Dokumentversion finden', 'praxis/ki-antworten-mit-fundstellen-pruefen',
      'widerspruchliche-dokumente-mit-chatgpt-am-original-prufen', /15:30 Uhr/],
    ['Lieferantenangebote vergleichen', 'praxis/lieferantenangebote-auf-100-stueck-umrechnen',
      'mit-chatgpt-lieferantenangebote-vergleichbar-machen', /172,00 €.*166,60 €/s],
    ['PDF gegen Excel prüfen', 'praxis/pdf-monatsbericht-anhand-csv-pruefen',
      'mit-codex-pdf-berichte-aus-tabellen-bauen-und-prufen', /20,00 € zu hoch/],
    ['CSV-Monatsbericht nachrechnen', 'praxis/csv-monatsbericht-nachrechnen',
      'daten-mit-chatgpt-prufen-von-der-csv-zum-monatsbericht', /260,00 €/],
  ];
  const page = await context.newPage();
  await page.setViewportSize(viewport);
  const handoffs = [];
  await page.route('https://www.udemy.com/**', route => {
    handoffs.push(route.request().url());
    return route.fulfill({contentType: 'text/html', body: '<h1>Udemy-Testziel</h1>'});
  });
  try {
    for (const [query, path, slug, expected] of cases) {
      const course = require('./courses.json').find(record => record.slug === slug);
      const destination = 'https://www.udemy.com/course/' + (course.udemySlug || slug) + '/?referralCode=' + course.referralCode;
      const practice = origin + '/' + path + '/';
      const article = path.startsWith('artikel/');
      const start = article ? '#ausgangsdaten' : '#aufgabe';
      const solution = article ? '#soll-ergebnis' : '#loesung';
      await page.goto(origin + '/kurse/?' + new URLSearchParams({q: query}));
      const searchCard = page.locator('[data-search-practice]:visible');
      const taskLink = searchCard.getByRole('link', {name: 'Kostenlose Arbeitsprobe starten'});
      assert.equal(await taskLink.getAttribute('href'), '/' + path + '/' + start, query);
      await taskLink.press('Enter');
      await page.waitForURL(practice + start);
      if (article) {
        await page.getByRole('link', {name: 'Aufgabe Schritt für Schritt bearbeiten'}).press('Enter');
        await page.waitForURL(practice + '#durchfuehrung');
      }
      await page.getByRole('link', {name: 'Ergebnis mit der Musterlösung vergleichen'}).press('Enter');
      await page.waitForURL(practice + solution);
      assert.match(await page.locator(solution).innerText(), expected, query);
      await page.getByRole('link', {name: 'Im passenden Kurs weiterüben'}).press('Enter');
      await page.waitForURL(practice + '#weiterlernen');
      const offer = page.locator('#weiterlernen');
      const position = article ? 'guide_result' : 'practice_end';
      const booking = offer.locator('[data-cta-position="' + position + '"]');
      assert.equal(await offer.locator('a[href="/kurse/' + slug + '/"]').count(), 1, query);
      assert.equal(await booking.getAttribute('href'), destination, query);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, query);
      await booking.press('Enter');
      await page.waitForURL(destination);
      assert.equal(handoffs.at(-1), destination, query);
    }
    assert.equal(handoffs.length, cases.length);

    await page.goto(origin + '/kurse/');
    const search = page.getByLabel('Kurse und Materialien suchen');
    const cards = page.locator('[data-search-practice]:visible');
    for (const query of ['NotebookLM und ChatGPT vergleichen', 'Excel-Formeln für ein Diagramm',
      'KI-Schulungsnachweis Vorlage Word', 'n8n KI-Freigabe', '']) {
      await search.fill(query);
      assert.equal(await cards.count(), 0, query);
    }
    await search.fill('NotebookLM Quellen prüfen');
    assert.equal(await cards.count(), 1);
    await page.getByRole('button', {name: 'Filter öffnen', exact: true}).click();
    await page.locator('#werkzeug').selectOption('codex');
    assert.equal(await cards.count(), 0, 'Werkzeugfilter muss zur Arbeitsprobe passen');
  } finally {
    await page.close();
  }
}

async function checkInlinePracticeBookingJourneys(context, viewport = {width: 320, height: 640}, newCourses) {
  const examples = newCourses ?? [
    ['n8n Freigabe Workflow Testdaten', 'n8n-einen-ki-freigabe-workflow-mit-testdaten-bauen', /30 Minuten/],
    ['Digitaler Selbstschutz', 'digitaler-selbstschutz-konten-geld-identitat-sichern', /pausieren/i],
    ['Bankumsätze mit offenen Posten abgleichen', 'bankumsatze-mit-offenen-posten-abgleichen',
      /800,00 € = 710,00 €.*940,00 € = 710,00 €.*230,00 €/s],
  ];
  const page = await context.newPage();
  await page.setViewportSize(viewport);
  const handoffs = [];
  await page.route('https://www.udemy.com/**', route => {
    handoffs.push(route.request().url());
    return route.fulfill({contentType: 'text/html', body: '<h1>Udemy-Testziel</h1>'});
  });
  try {
    for (const [query, slug, expected] of examples) {
      const course = require('./courses.json').find(record => record.slug === slug);
      const destination = 'https://www.udemy.com/course/' + (course.udemySlug || slug) + '/?referralCode=' + course.referralCode;
      const path = '/kurse/' + slug + '/';
      if (newCourses) {
        await page.goto(origin + path + '?analytics_test=1');
        assert.equal(await page.locator('[data-cta-position="hero"]').getAttribute('href'), destination, slug);
        for (const selector of ['[data-practice-position="hero"]', '[data-cta-position="hero"]']) {
          const bounds = await page.locator(selector).boundingBox();
          assert.ok(bounds && bounds.y >= 0 && bounds.y + bounds.height <= viewport.height,
            slug + ' · ' + selector + ' beim ersten Aufruf · ' + JSON.stringify(bounds));
        }
      }
      await page.goto(origin + '/kurse/?' + new URLSearchParams({q: query}));
      const result = page.locator('#kursliste [data-course="' + slug + '"]');
      const taskLink = result.locator('[data-catalog-practice]');
      assert.equal(await taskLink.getAttribute('href'), path + '#mitmachbeispiel', query);
      const taskTitle = (await result.locator('.card-outcome').innerText()).replace(/^Praxisaufgabe\.\s+/, '');
      await taskLink.press('Enter');
      await page.waitForURL(origin + path + '#mitmachbeispiel');
      const exercise = page.locator('#mitmachbeispiel');
      assert.equal(await exercise.getByRole('heading', {level: 2}).innerText(), taskTitle, query);
      await exercise.getByRole('link', {name: 'Zur Musterlösung', exact: true}).press('Enter');
      await page.waitForURL(origin + path + '#praxis-ergebnis');
      const solution = exercise.locator('#praxis-ergebnis');
      if (await solution.getAttribute('open') === null) {
        await solution.locator('summary').press('Enter');
      }
      if (typeof expected === 'string') {
        assert.equal(await solution.locator('p').first().innerText(), expected, query);
      } else {
        assert.match(await solution.innerText(), expected, query);
      }
      await solution.getByRole('link', {name: 'Im passenden Kurs weiterüben'}).press('Enter');
      await page.waitForURL(origin + path + '#nach-arbeitsprobe');
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, query);
      await page.locator('#nach-arbeitsprobe [data-cta-position="exercise"]').press('Enter');
      await page.waitForURL(destination);
      assert.equal(handoffs.at(-1), destination, query);
    }
    assert.equal(handoffs.length, examples.length);

    if (!newCourses) {
      await page.goto(origin + '/kurse/');
      await page.getByLabel('Kurse und Materialien suchen').fill('Python CSV Spalten Prüfklops');
      await page.locator('#suchvorschlaege [data-catalog-practice]').first().waitFor();
      assert.ok(await page.locator('#suchvorschlaege [data-suggested-courses] li').count() <= 2);
    }
  } finally {
    await page.close();
  }
}

async function checkPrioritySearchAndPracticeLinks(context) {
  const compliance = 'eu-ai-act-ki-schulung-pflichtwissen-praxis';
  const excel = 'mit-chatgpt-zwei-datenlisten-abgleichen';
  const chatgpt = 'chatgpt-fur-einsteiger-10-alltagsaufgaben-mit-mitmachheft';
  const page = await context.newPage();
  await page.setViewportSize({width: 320, height: 640});
  try {
    await page.goto(origin + '/kurse/');
    await page.evaluate(() => catalogReady);
    const search = page.getByLabel('Kurse und Materialien suchen');
    const matches = page.locator('#kursliste .course-card');
    for (const [phrase, slug] of [
      ['KI Pflichtschulung online', compliance],
      ['KI-Schulung für Mitarbeiter', compliance],
      ['KI-Schulung für Mitarbeitende', compliance],
      ['KI Schulung Artikel 4', compliance],
      ['KI-Schulung ohne Vorkenntnisse', compliance],
      ['Excel Dateien vergleichen', excel],
      ['Zwei Excel-Dateien miteinander abgleichen', excel],
      ['ChatGPT Kurs deutsch', chatgpt],
      ['KI in der Buchhaltung', 'belege-mit-chatgpt-fur-die-buchhaltung-vorbereiten'],
    ]) {
      await search.fill(phrase);
      assert.equal(await matches.first().getAttribute('data-course'), slug, phrase);
      assert.ok(await page.locator('#suchvorschlaege').isHidden(), phrase);
    }
    const bookkeeping = 'belege-mit-chatgpt-fur-die-buchhaltung-vorbereiten';
    const practicePath = '/kurse/' + bookkeeping + '/#mitmachbeispiel';
    assert.equal(await matches.first().locator('[data-catalog-practice]').getAttribute('href'), practicePath);
    assert.ok(await page.locator('[data-search-practice="ki-in-der-buchhaltung"]').isVisible());
    const genericPractice = page.locator('#suchtreffer-arbeitsprobe [data-result-practice]');
    await search.fill('Belege mit ChatGPT für die Buchhaltung vorbereiten');
    assert.equal(await matches.count(), 1);
    assert.ok(await page.locator('[data-search-practice="ki-in-der-buchhaltung"]').isHidden());
    assert.equal(await genericPractice.getAttribute('href'), practicePath);
    await search.fill('MS Copilot im Büro');
    assert.equal(await matches.count(), 0);
    assert.equal(await page.locator('[data-search-practice]:visible, #suchtreffer-arbeitsprobe:visible').count(), 0);
    for (const phrase of ['Mitarbeiter mit KI überwachen', 'Deutsch lernen mit ChatGPT']) {
      await search.fill(phrase);
      assert.equal(await page.locator('[data-search-practice]:visible').count(), 0, phrase);
    }
    await search.fill('');
    assert.ok(await page.locator('.catalog-hero').evaluate(hero => !hero.classList.contains('search-active')));
    for (const [width, height] of [[320, 640], [390, 844]]) {
      await page.setViewportSize({width, height});
      await page.goto(origin + '/kurse/?q=NotebookLM');
      await page.evaluate(() => catalogReady);
      const bounds = await page.locator('[data-search-practice]:visible .button').boundingBox();
      assert.ok(bounds && bounds.y >= 0 && bounds.y + bounds.height <= height, JSON.stringify({width, height, bounds}));
      assert.ok(bounds.height >= 44, JSON.stringify({width, height, bounds}));
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      const filters = page.getByRole('button', {name: 'Filter öffnen', exact: true});
      await filters.press('Enter');
      await page.locator('#werkzeug').selectOption('codex');
      assert.equal(await page.locator('[data-search-practice]:visible, #suchtreffer-arbeitsprobe:visible').count(), 0);
    }
    for (const [slug, phrase] of [
      [excel, 'Excel Dateien vergleichen'],
      [chatgpt, 'ChatGPT Kurs deutsch'],
      ['openai-codex-python-praxisprojekt-von-null-bis-release', 'Python CSV Import testen'],
      ['softwaretests-mit-codex-vom-fehler-zum-regressionstest', 'Softwaretests mit Codex'],
    ]) {
      await page.goto(origin + '/kurse/?' + new URLSearchParams({q: phrase}));
      await page.evaluate(() => catalogReady);
      const link = page.locator('#kursliste [data-catalog-practice="' + slug + '"]');
      const expected = await link.getAttribute('href');
      await page.goto(origin + '/kurse/' + slug + '/');
      const hero = page.locator('[data-practice-position="hero"]');
      assert.equal(new URL(await hero.getAttribute('href'), page.url()).href, origin + expected, slug);
      await hero.press('Enter');
      await page.waitForURL(origin + expected);
    }
    for (const [topic, solution] of [
      ['chatgpt-und-notebooklm', '/artikel/chatgpt-im-buero-lernen/#soll-ergebnis'],
      ['codex-und-python', '/praxis/ki-generierten-python-csv-import-pruefen/#loesung'],
    ]) {
      await page.goto(origin + '/themen/' + topic + '/');
      const link = page.getByRole('link', {name: 'Musterlösung und Prüfweg', exact: true});
      assert.equal(await link.getAttribute('href'), solution);
    }
    const record = require('./courses.json').find(course => course.slug === compliance);
    const destination = 'https://www.udemy.com/course/' + (record.udemySlug || compliance) + '/?referralCode=' + record.referralCode;
    await page.route(destination, route => route.fulfill({contentType: 'text/html', body: '<h1>Udemy-Testziel</h1>'}));
    await page.goto(origin + '/artikel/ki-schulungsnachweis/#vorlage');
    await page.getByRole('link', {name: 'KI-Freigabe an drei Fällen üben', exact: true}).press('Enter');
    const practice = origin + '/praxis/ki-einsatz-freigabe-pruefen/';
    await page.waitForURL(practice + '#aufgabe');
    await page.getByRole('link', {name: 'Ergebnis mit der Musterlösung vergleichen', exact: true}).press('Enter');
    await page.waitForURL(practice + '#loesung');
    await page.getByRole('link', {name: 'Im passenden Kurs weiterüben', exact: true}).press('Enter');
    await page.waitForURL(practice + '#weiterlernen');
    const booking = page.locator('#weiterlernen [data-cta-position="practice_end"]');
    assert.equal(await booking.getAttribute('href'), destination);
    await booking.press('Enter');
    await page.waitForURL(destination);
    await page.goto(origin + '/artikel/ist-ki-schulung-pflicht/');
    assert.equal(await page.getByRole('link', {name: 'Arbeitsprobe zur KI-Freigabe', exact: true}).getAttribute('href'),
      '/praxis/ki-einsatz-freigabe-pruefen/#aufgabe');
  } finally {
    await page.close();
  }
}

async function checkDiamondJourneys(context) {
  const notebook = 'notebooklm-fur-einsteiger-quellen-prufen-und-auswerten';
  const compliance = 'eu-ai-act-ki-schulung-pflichtwissen-praxis';
  const selfProtection = 'digitaler-selbstschutz-konten-geld-identitat-sichern';
  const page = await context.newPage();
  await page.setViewportSize({width: 320, height: 640});
  try {
    await page.goto(origin + '/kurse/vergleichen/?kurse=' + notebook + ',widerspruchliche-dokumente-mit-chatgpt-am-original-prufen');
    const cards = page.locator('#vergleich-kurzliste .compare-brief');
    await cards.nth(1).waitFor();
    assert.equal(await cards.count(), 2);
    for (const card of await cards.all()) {
      const bounds = await card.locator('h3').boundingBox();
      assert.ok(bounds && bounds.y >= 0 && bounds.y + bounds.height <= 640, JSON.stringify(bounds));
    }
    assert.equal(await page.locator('#vergleich-kurse-waehlen').getAttribute('open'), null);
    await page.getByText('Kursauswahl ändern', {exact: true}).press('Enter');
    assert.ok(await page.locator('#vergleich-1').isVisible());
    await page.getByText('Kursauswahl ändern', {exact: true}).press('Enter');
    assert.match(await cards.first().locator('[data-compare-brief-access]').innerText(), /Google-Konto/);
    assert.match(await page.locator('#vergleich-liste [data-compare-field="sampleAccess"]').first().innerText(), /Google-Konto/);
    const notice = page.locator('.analytics-settings');
    const noticeBounds = await notice.boundingBox();
    assert.ok(noticeBounds && noticeBounds.height <= 174, JSON.stringify(noticeBounds));
    await notice.getByText('Details zur Statistik', {exact: true}).press('Enter');
    assert.match(await notice.locator('details[open]').innerText(), /30 Minuten/);
    assert.equal(await notice.getByRole('link', {name: 'Datenschutz'}).getAttribute('href'), '/datenschutz.html#statistik');
    await notice.getByText('Details zur Statistik', {exact: true}).press('Enter');

    await page.goto(origin + '/kurse/');
    await page.evaluate(() => catalogReady);
    const query = page.getByLabel('Kurse und Materialien suchen');
    const results = page.locator('#kursliste .course-card');
    for (const phrase of ['Kurs mit Zertifikat', 'EU AI Act Zertifikat', 'KI-Schulung mit Zertifikat']) {
      await query.fill(phrase);
      assert.equal(await results.first().getAttribute('data-course'), compliance, phrase);
    }
    await query.fill('Excel Übungen');
    assert.equal(await results.first().getAttribute('data-course'), 'mit-chatgpt-zwei-datenlisten-abgleichen');
    assert.equal(await page.getByRole('navigation', {name: 'Excel-Aufgaben'}).locator('.button').getAttribute('href'),
      '/praxis/excel-listen-fuehrende-nullen-abgleichen/#import-test');
    await query.fill('DSGVO ChatGPT Kundendaten');
    assert.equal(await page.locator('#suchmaterial a').first().getAttribute('href'), '/artikel/kundendaten-in-chatgpt/');
    await query.fill('NotebookLM');
    assert.match(await page.locator('[data-search-practice]:visible small').innerText(), /Google-Konto/);
    const sampleNote = results.filter({has: page.locator('[data-catalog-practice="' + notebook + '"]')}).locator('[data-sample-access]');
    assert.match(await sampleNote.innerText(), /Google-Konto/);

    await page.goto(origin + '/praxis/');
    const library = page.locator('[data-practice-library-course]');
    assert.equal(await library.count(), require('./courses.json').length);
    const examples = page.locator('#praxisfaelle a');
    assert.equal(await examples.count(), require('./praxisfaelle.json').length);
    const taskQuery = page.getByLabel('Aufgabe suchen', {exact: true});
    for (const term of ['führende Nullen', '0042', 'XVERWEIS', 'Power Query', 'fuehrende Nullen', 'Excel-Listen']) {
      await taskQuery.fill(term);
      assert.ok(await page.locator('[data-practice-library-course="mit-chatgpt-zwei-datenlisten-abgleichen"]').isVisible(), term);
    }
    await taskQuery.fill('Fundstellen');
    assert.ok(await page.locator('[data-practice-library-course="widerspruchliche-dokumente-mit-chatgpt-am-original-prufen"]').isVisible());
    await taskQuery.fill('zzqqqqxxx');
    assert.match(await page.locator('#praxis-anzahl').innerText(), /Keine passende/);
    await page.locator('a[href="#praxisfaelle"]').click();
    await examples.first().waitFor();
    assert.equal(await taskQuery.inputValue(), '');
    await page.getByLabel('Werkzeug', {exact: true}).selectOption('gemini-notebook');
    await page.getByLabel('Niveau', {exact: true}).selectOption('einstieg');
    await page.getByLabel('Aufgabe suchen', {exact: true}).fill('NotebookLM');
    const match = page.locator('[data-practice-library-course="' + notebook + '"]');
    assert.ok(await match.isVisible());
    await match.press('Enter');
    await page.waitForURL(/notebooklm-quellen-pruefen\/#ausgangsdaten$/);
    assert.match(await page.locator('#ausgangsdaten .sample-access').innerText(), /eigenen NotebookLM-Lauf.*Google-Konto/);

    await page.goto(origin + '/kurse/' + selfProtection + '/#mitmachbeispiel');
    const dock = page.locator('.mobile-booking');
    await dock.waitFor();
    const dockBounds = await dock.boundingBox();
    assert.ok(dockBounds && dockBounds.height <= 112, JSON.stringify(dockBounds));
    assert.ok((await dock.locator('a').boundingBox()).height >= 44);
    const share = page.getByText('Arbeitsprobe teilen', {exact: true});
    await share.press('Enter');
    await page.getByRole('button', {name: 'Link kopieren', exact: true}).press('Enter');
    await page.getByText('Link kopiert.', {exact: true}).waitFor();
    assert.equal(await page.evaluate(() => window.copiedForTest), origin + '/kurse/' + selfProtection + '/#mitmachbeispiel');
    assert.match(await page.locator('meta[property="og:image"]').getAttribute('content'), /\/arbeitsprobe-digitaler-selbstschutz/);

    for (const video of require('./demo-videos.json').filter(record => record.visualOnly)) {
      await page.goto(origin + '/vorschauen/' + video.slug + '/');
      assert.ok(video.durationSeconds >= 180 && video.durationSeconds <= 300);
      assert.equal(await page.locator('#video track').getAttribute('src'), '/assets/vorschauen/' + video.captions);
      assert.equal(await page.getByRole('link', {name: 'Mit den Daten aus dem Video üben'}).getAttribute('href'), video.exercise);
      assert.equal(await page.locator('[data-video-start]').count(), video.chapters.length);
      assert.ok(await page.locator('#transkript h3').last().isVisible());
    }
  } finally {
    await page.close();
  }
}

async function checkTopicDesign(context) {
  const topics = require('./topics.json');
  const areas = require('./arbeitsbereiche.json');
  const page = await context.newPage();
  const fits = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
  const textContrast = locator => locator.evaluate(node => {
    function luminance(css) {
      const channels = css.match(/[0-9.]+/g).slice(0, 3).map(value => value / 255);
      const linear = channels.map(value => value <= .04045 ? value / 12.92 : ((value + .055) / 1.055) ** 2.4);
      return linear[0] * .2126 + linear[1] * .7152 + linear[2] * .0722;
    }

    const text = luminance(getComputedStyle(node).color);
    for (let parent = node; parent; parent = parent.parentElement) {
      const background = getComputedStyle(parent).backgroundColor;
      if (background.startsWith('rgb(')) {
        const fill = luminance(background);
        return (Math.max(text, fill) + .05) / (Math.min(text, fill) + .05);
      }
    }
    return 0;
  });

  try {
    await page.setViewportSize({width: 390, height: 844});
    await page.goto(origin + '/themen/');
    const cards = page.locator('.topic-directory .theme-card');
    assert.equal(await cards.count(), Object.keys(topics).length);
    assert.equal(await cards.locator('.theme-icon[aria-hidden="true"]').count(), Object.keys(topics).length);
    const firstTwo = await cards.nth(1).locator('h3').boundingBox();
    assert.ok(firstTwo && firstTwo.y + firstTwo.height <= 844, 'Zwei Themen beim ersten mobilen Aufruf sichtbar');
    assert.ok(await fits());
    assert.ok(await textContrast(cards.first().locator('.theme-count')) >= 4.5);

    const firstCardLink = cards.first().getByRole('link');
    await firstCardLink.focus();
    const focus = await firstCardLink.evaluate(node => {
      const style = getComputedStyle(node);
      return node.matches(':focus-visible') && parseFloat(style.outlineWidth) >= 2 &&
        parseFloat(style.outlineOffset) <= -parseFloat(style.outlineWidth) &&
        getComputedStyle(node.querySelector('h3')).textDecorationLine.includes('underline');
    });
    assert.ok(focus, 'Tastaturfokus bleibt im sichtbaren Kartenrand');
    await firstCardLink.press('Enter');
    await page.waitForURL(/\/themen\/chatgpt-und-notebooklm\/$/);

    for (const [key, topic] of Object.entries(topics)) {
      await page.goto(origin + '/themen/' + topic.slug + '/');
      const primary = page.getByRole('link', {name: 'Arbeitsprobe starten', exact: true});
      const secondary = page.getByRole('link', {name: 'Passende Kurse ansehen', exact: true});
      assert.equal(await page.locator('.topic-actions .button').count(), 1);
      assert.ok(await textContrast(primary) >= 4.5, topic.slug);
      assert.ok(await textContrast(secondary) >= 4.5, topic.slug);
      assert.ok((await primary.boundingBox()).height >= 44, topic.slug);
      assert.equal(await page.locator('.crumbs .topic-label.' + key).innerText(), topic.label);
      assert.equal(await primary.getAttribute('href'), await page.locator('.topic-path .topic-task a').getAttribute('href'));
      assert.equal(await secondary.getAttribute('href'), '#themen-kurse');
      assert.ok(await page.locator('#themen-kurse h2').isVisible());
      const extra = page.locator('.topic-more');
      if (await extra.count()) {
        await extra.locator('summary').press('Enter');
        assert.ok(await extra.getByRole('link').last().isVisible(), topic.slug);
      }
      const allLinks = await page.locator('#alle-themenkurse .course-card h3 a, .topic-more a')
        .evaluateAll(links => links.map(a => a.getAttribute('href')));
      const coursePaths = require('./courses.json').filter(course => course.topic === key)
        .map(course => '/kurse/' + course.slug + '/');
      assert.deepEqual(allLinks.sort(), coursePaths.sort(), topic.slug);
      assert.ok(await fits(), topic.slug);
    }

    for (const slug of Object.keys(areas)) {
      await page.goto(origin + '/themen/' + slug + '/');
      const start = page.getByRole('link', {name: 'Kostenlose Arbeitsprobe starten', exact: true});
      assert.equal(await page.locator('.topic-actions .button').count(), 1);
      assert.equal(await start.getAttribute('href'), '#aufgabe');
      assert.ok(await textContrast(start) >= 4.5, slug);
      assert.ok((await start.boundingBox()).height >= 44, slug);
      assert.ok(await fits(), slug);
    }

    await page.goto(origin + '/themen/');
    const areaLinks = page.locator('#arbeitsbereiche .topic-area-links a');
    assert.deepEqual(await areaLinks.evaluateAll(links => links.map(link => link.getAttribute('href'))),
      Object.keys(areas).map(slug => '/themen/' + slug + '/#aufgabe'));
    await page.getByRole('link', {name: /^Einkauf Drei Lieferangebote/}).press('Enter');
    await page.waitForURL(/\/themen\/ki-im-einkauf\/#aufgabe$/);
    assert.equal(await page.locator('#aufgabe').getAttribute('class'), 'topic-task');
    assert.equal(await page.locator('#loesung').getAttribute('class'), 'topic-solution');
    const labels = await page.locator('#loesung .area-status').allTextContents();
    assert.deepEqual(labels, ['Ankunft bestätigt', 'Ankunft bestätigt', 'Ankunft offen']);
    for (const status of await page.locator('#loesung .area-status').all()) {
      assert.ok(await textContrast(status) >= 4.5);
    }

    await page.setViewportSize({width: 320, height: 720});
    for (const route of ['/themen/', '/themen/datenanalyse-mit-ki/', '/themen/ki-im-einkauf/']) {
      await page.goto(origin + route);
      assert.ok(await fits(), route);
      await page.addStyleTag({content: 'html { font-size: 200% !important; }'});
      const layout = await page.evaluate(() => ({
        viewport: document.documentElement.clientWidth,
        document: document.documentElement.scrollWidth,
        overflowing: [...document.querySelectorAll('body *')].filter(node =>
          !node.parentElement.closest('.area-table, pre') &&
          node.getBoundingClientRect().right > document.documentElement.clientWidth + 1
        ).slice(0, 8).map(node => node.tagName + '.' + [...node.classList].join('.')),
      }));
      assert.equal(layout.document, layout.viewport, route + ' mit 200 Prozent Schriftgröße · ' + JSON.stringify(layout));
    }
  } finally {
    await page.close();
  }
}

async function checkBrowser() {
  checkCsvRules();
  await require('./test-belegabgleich.cjs')(preview);
  await require('./test-rechenwerkstatt.cjs')(preview);
  await require('./test-prueflabor.cjs')(preview);
  await require('./test-werkzeugquellen.cjs')(preview);
  await require('./test-lernmaterial.cjs')(preview);
  const browser = await runtime.launch();
  const context = await browser.newContext({viewport: {width: 360, height: 800}});
  try {
    await context.addInitScript(() => Object.defineProperty(navigator, 'clipboard', {
      configurable: true, value: {writeText: async value => { window.copiedForTest = value; }}
    }));
    const requests = [];
    const errors = [];
    await context.route('https://www.googletagmanager.com/**', route => {
      requests.push(route.request().url());
      return route.fulfill({contentType: 'text/javascript', body: ''});
    });
    await context.route(origin + '/**', async route => {
      const requestURL = new URL(route.request().url());
      const response = await route.fetch({url: preview + requestURL.pathname + requestURL.search});
      await route.fulfill({response});
    });
    const page = await context.newPage();
    page.on('pageerror', error => errors.push(error.message));
    await require('./test-statistik-einstieg.cjs')(context, origin);
    await checkMobileTextZoom(context);
    await checkHomeNavigation(context);
    await checkLearningNavigation(context);
    await require("./test-arbeitsproben.cjs")(context, origin);
    await require("./test-ki-check.cjs")(context, origin);
    await require("./test-ansicht.cjs")(context, origin);
    await require("./test-navigation.cjs")(context, origin);
    await require("./test-einstieg.cjs")(context, origin);
    await require("./test-pfade.cjs")(context, origin);
    await require("./test-komfort.cjs")(context, origin);
    await require("./test-finder.cjs")(context, origin);
    await checkCourseHero(context);
    await checkExcelBookingJourney(context);
    await checkPurchaseDecisionJourneys(context);
    await checkPracticeBookingJourneys(context);
    await checkInlinePracticeBookingJourneys(context);
    await checkPrioritySearchAndPracticeLinks(context);
    await checkDiamondJourneys(context);
    await checkTopicDesign(context);

    await page.goto(origin + '/');
    const banner = page.locator('.analytics-settings');
    const main = page.locator('main');
    assert.ok((await banner.boundingBox()).y + (await banner.boundingBox()).height <= (await main.boundingBox()).y);
    await page.getByRole('button', {name: 'Ablehnen'}).click();
    const narrow = await context.newPage();
    try {
      await narrow.setViewportSize({width: 320, height: 720});
      await narrow.goto(origin + '/kurse/vergleichen/');
      await narrow.locator('#kursvergleich-auswahl').waitFor();
      const bounds = await narrow.evaluate(() => ({
        document: document.documentElement.scrollWidth,
        form: document.querySelector('.compare-picker').clientWidth,
        fields: document.querySelector('.compare-fields').scrollWidth,
      }));
      assert.equal(bounds.document, 320, 'Kursvergleich bei 320 Pixeln: ' + JSON.stringify(bounds));
      assert.equal(bounds.form, bounds.fields, 'Auswahlfelder bei 320 Pixeln: ' + JSON.stringify(bounds));
      await narrow.locator('#vergleich-suche').fill('Datenlisten');
      await narrow.locator('#vergleich-1').selectOption('mit-chatgpt-zwei-datenlisten-abgleichen');
      await narrow.getByRole('button', {name: 'Auswahl vergleichen'}).click();
      assert.match(await narrow.locator('#vergleich-liste tr').first().textContent(), /Datenlisten/);
      for (const width of [390, 1280]) {
        await narrow.setViewportSize({width, height: 800});
        await narrow.goto(origin + '/kurse/vergleichen/');
        await narrow.locator('#kursvergleich-auswahl').waitFor();
        assert.ok(await narrow.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
          'Vergleichsseite bei ' + width + ' Pixeln');
      }
    } finally {
      await narrow.close();
    }
    const launch = page.locator('#kurs .resource-card').filter({hasText: 'Excel-Listen abgleichen'});
    await launch.getByRole('link', {name: 'Excel-Listen abgleichen'}).click();
    await page.waitForURL(/excel-listen-fuehrende-nullen-abgleichen\/#aufgabe$/);
    assert.equal(await page.getByRole('heading', {name: 'Prüfprotokoll für Excel und KI-Ausgaben'}).count(), 1);
    const importTest = page.locator('#import-test');
    const importRows = importTest.locator('[data-import-results] tr');
    assert.equal(await importRows.count(), 5);
    assert.deepEqual(await importRows.allTextContents(), [
      '004288Gleiche Menge', '4234+1 in der Lieferung', '7A62 ZeilenOffen: Mehrfachtreffer prüfen',
      '9B2FehltNur im Bestand', '11CFehlt1Nur in der Lieferung'
    ]);
    await importTest.getByLabel('Als Text', {exact: true}).focus();
    await page.keyboard.press('ArrowRight');
    assert.equal(await importTest.getByLabel('Mit Zahlenerkennung').isChecked(), true);
    assert.equal(await importRows.count(), 4);
    assert.match(await importRows.first().innerText(), /zwei Artikel mit demselben Schlüssel/);
    await importTest.getByText('Neun Originalzeilen ansehen').click();
    assert.equal(await importTest.locator('[data-import-source] tr').count(), 9);
    await importTest.getByLabel('Als Text', {exact: true}).check();
    assert.equal(await importRows.count(), 5);
    await page.setViewportSize({width: 320, height: 720});
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    await page.setViewportSize({width: 360, height: 800});
    assert.match(await page.locator('[data-cta-position="practice_end"]').getAttribute('href'),
      /^https:\/\/www\.udemy\.com\/course\/mit-chatgpt-zwei-datenlisten-abgleichen\/\?referralCode=/);
    await page.goBack();
    await page.getByRole('link', {name: 'Kurs finden', exact: true}).click();
    await page.locator('#kurswahl-aufgabe').selectOption('listen-abgleichen');
    await page.getByRole('button', {name: 'Kurse vorschlagen'}).click();
    assert.match(await page.locator('#kurswahl-status').innerText(), /passend zu deiner Auswahl/);
    assert.match(await page.locator('#kurswahl-vorschlaege').innerText(), /Minuten Video/);
    assert.match(await page.locator('#kurswahl-vorschlaege li').first().innerText(), /zwei Inventurlisten/);
    assert.match(await page.locator('#kurswahl-vorschlaege li a').first().getAttribute('href'), /mit-chatgpt-zwei-datenlisten-abgleichen/);
    assert.equal(await page.locator('#kurswahl-ergebnis').evaluate(node => node === document.activeElement), true);
    await checkFinderPracticeLinks(page);

    await page.locator('#kurswahl-aufgabe').selectOption('angebote-vergleichen');
    await page.getByRole('button', {name: 'Kurse vorschlagen'}).click();
    assert.match(await page.locator('#kurswahl-vorschlaege a').first().getAttribute('href'),
      /mit-chatgpt-lieferantenangebote-vergleichbar-machen/);
    await checkFinderPracticeLinks(page);
    await page.setViewportSize({width: 320, height: 720});
    await page.locator('#kurswahl-aufgabe').selectOption('schulung-erstellen');
    await page.getByRole('button', {name: 'Kurse vorschlagen'}).click();
    const finderLayout = await page.evaluate(() => ({
      viewport: innerWidth,
      document: document.documentElement.scrollWidth,
      overflow: [...document.querySelectorAll('main *')]
        .filter(node => node.clientWidth && node.scrollWidth > node.clientWidth + 1)
        .slice(0, 10).map(node => [node.id || node.tagName, node.clientWidth, node.scrollWidth]),
    }));
    assert.equal(finderLayout.document, finderLayout.viewport, 'Kurswahl bei 320 Pixeln · ' + JSON.stringify(finderLayout));
    await checkFinderPracticeLinks(page);
    await page.setViewportSize({width: 360, height: 800});

    const search = page.getByLabel('Kurse und Materialien suchen');
    await checkSearchCoverage(page);
    const lastCourse = require('./courses.json').at(-1);
    const lastCard = page.locator(`#kursliste .course-card[data-course="${lastCourse.slug}"]`);
    const extra = page.getByRole('button', {name: /Weitere \d+ Kurse anzeigen/});
    assert.ok(await extra.isVisible());
    await search.fill(lastCourse.title);
    await lastCard.waitFor({state: 'visible'});
    await search.fill('NotebokLM');
    assert.match(await page.locator('#kursanzahl').innerText(), /ähnliche.*Treffer/);
    await page.getByRole('button', {name: 'Filter öffnen', exact: true}).click();
    const tool = page.locator('#werkzeug');
    const label = await tool.locator('option[value="gemini-notebook"]').innerText();
    const total = Number(label.match(/\((\d+)\)$/)?.[1]);
    assert.ok(total > 0);
    await tool.selectOption('gemini-notebook');
    assert.equal(await page.locator('#kursliste .course-card').count(), total);
    await page.getByRole('button', {name: /Werkzeugfilter entfernen/}).click();
    assert.equal(await tool.inputValue(), '');
    await tool.press('Escape');
    assert.equal(await page.getByRole('button', {name: 'Filter öffnen', exact: true})
      .evaluate(node => node === document.activeElement), true);
    await search.fill('Ich habe zwei Excel-Listen und will Abweichungen finden');
    assert.match(await page.locator('#kursliste .course-card:visible h2 a').first().getAttribute('href'), /mit-chatgpt-zwei-datenlisten-abgleichen/);
    const selected = page.getByRole('button', {name: /Zum Vergleich auswählen/});
    await selected.first().click();
    await selected.first().click();
    const mobileCompare = page.getByRole('link', {name: '2 Kurse vergleichen'});
    const bounds = await mobileCompare.boundingBox();
    assert.ok(bounds && bounds.y >= 0 && bounds.y + bounds.height <= 800);
    await page.getByRole('button', {name: 'Auf diesem Gerät merken'}).click();
    await mobileCompare.click();
    await page.waitForURL(/vergleichen\/\?kurse=/);
    await page.locator('#kursvergleich-auswahl').waitFor({state: 'visible'});
    assert.equal(await page.locator('#vergleich-liste tr').count(), 2);
    assert.match(await page.locator('#vergleich-liste [data-compare-field="tools"]').first().innerText(), /Werkzeuge.*ChatGPT/s);
    assert.match(await page.locator('.compare-requirements').nth(1).innerText(), /unabhängigen Kontrollrechnung/);
    assert.ok((await page.locator('#vergleich-liste a[data-udemy-course]').first().getAttribute('href')).includes('?referralCode='));
    for (const row of await page.locator('#vergleich-liste tr').all()) {
      const course = await row.locator('th').innerText();
      const buy = row.getByRole('link', {name: 'Kurs und Preis auf Udemy ansehen · ' + course, exact: true});
      assert.ok(await buy.isVisible());
      const detail = row.getByRole('link', {name: 'Voraussetzungen auf der Kursseite · ' + course, exact: true});
      assert.equal(await detail.getAttribute('href'), await row.locator('th a').getAttribute('href') + '#voraussetzungen');
    }
    const differences = page.getByRole('checkbox', {name: 'Nur Unterschiede anzeigen'});
    await differences.check();
    assert.equal(await page.locator('#vergleich-liste [data-compare-field="level"]').first().isVisible(), false);
    assert.match(await page.locator('#vergleich-unterschiede-status').innerText(), /gemeinsame Angabe/);
    assert.ok(await page.locator('#vergleich-liste a[data-udemy-course]').first().isVisible());
    await differences.uncheck();
    assert.ok(await page.locator('#vergleich-liste [data-compare-field="level"]').first().isVisible());
    await page.locator('#vergleich-liste th a').first().click();
    const booking = page.locator('a[data-cta-position="hero"]');
    assert.match(await booking.getAttribute('href'), /^https:\/\/www\.udemy\.com\/course\/[^/]+\/\?referralCode=[-\w]+$/);
    await page.getByRole('link', {name: 'Arbeitsprobe starten', exact: true}).click();
    await page.waitForURL(/\/praxis\/excel-listen-fuehrende-nullen-abgleichen\/#import-test$/);
    assert.equal(requests.length, 0);

    await page.getByRole('link', {name: 'Lernwege', exact: true}).click();
    await page.getByRole('link', {name: 'Einstiegsfrage lösen – Tabellen prüfen', exact: true}).click();
    await page.waitForURL(origin + '/lernwege/daten-pruefen/');
    assert.equal(await page.locator('[data-feedback="learning_feedback"]').isVisible(), false);
    await page.getByLabel('14, inklusive beider Zeilen für ID 101', {exact: true}).check();
    await page.getByRole('button', {name: 'Antwort prüfen'}).click();
    assert.match(await page.locator('[data-quiz-result]').innerText(), /Dublette/);
    await page.getByRole('button', {name: 'Erneut versuchen', exact: true}).click();
    assert.equal(await page.locator('input[name="answer"]').first().evaluate(node => node === document.activeElement), true);
    await page.getByLabel('10 und ein offener Wert für ID 102', {exact: true}).check();
    await page.getByRole('button', {name: 'Antwort prüfen'}).click();
    assert.match(await page.locator('[data-quiz-result]').innerText(), /^Richtig/);
    assert.match(await page.getByRole('link', {name: 'Zum passenden Kurs', exact: true}).getAttribute('href'), /mit-chatgpt-zwei-datenlisten-abgleichen/);
    await page.locator('#learning_feedback').selectOption('self_solved');
    await page.getByRole('button', {name: 'Antwort senden'}).click();
    assert.match(await page.locator('[data-feedback-status]').innerText(), /nicht übertragen/);
    assert.equal(requests.length, 0);

    await page.getByRole('button', {name: 'Statistik-Einstellungen'}).click();
    await page.getByRole('button', {name: 'Erlauben', exact: true}).click();
    await page.getByRole('button', {name: 'Antwort senden'}).click();
    await page.getByText('Danke für deine Rückmeldung.').waitFor();
    const event = await page.evaluate(() => Array.from(window.dataLayer).find(item =>
      item[0] === 'event' && item[1] === 'site_journey'
    )?.[2]);
    assert.equal(event.journey_value, 'self_solved');

    await page.goto(origin + '/praxis/excel-listen-fuehrende-nullen-abgleichen/?video=yt-000018#weiterlernen');
    const practiceBooking = page.locator('[data-cta-position="practice_end"]');
    await practiceBooking.evaluate(link => link.addEventListener('click', event => event.preventDefault(), {once: true}));
    await practiceBooking.click();
    const bookingEvent = await page.evaluate(() => Array.from(window.dataLayer).find(item =>
      item[0] === 'event' && item[1] === 'udemy_click'
    )?.[2]);
    assert.equal(bookingEvent.cta_position, 'practice_end');
    assert.equal(bookingEvent.youtube_video, 'yt-000018');
    assert.equal(bookingEvent.course_slug, 'mit-chatgpt-zwei-datenlisten-abgleichen');

    await page.setViewportSize({width: 320, height: 720});
    await page.evaluate(() => { document.documentElement.style.fontSize = '24px'; });
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    for (const slug of ['notebooklm-fur-einsteiger-quellen-prufen-und-auswerten', 'mit-chatgpt-zwei-datenlisten-abgleichen',
      'openai-codex-python-praxisprojekt-von-null-bis-release']) {
      await page.goto(origin + '/vorschauen/' + slug + '/');
      const video = page.locator('main video');
      const player = await video.boundingBox();
      assert.ok(player && player.y < 360);
      assert.equal(await video.getAttribute('preload'), 'metadata');
      assert.match(await video.getAttribute('poster'), /\/assets\/vorschauen\/.+\.jpg$/);
    }
    await page.goto(origin + '/praxis/');
    assert.ok(await page.locator('#praxisfaelle').isVisible());
    await page.locator('#praxisfaelle').getByRole('link', {name: 'Zwei Excel-Listen abgleichen und führende Nullen erhalten', exact: true}).click();
    const [download] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('link', {name: 'Beide Excel-Listen als CSV laden', exact: true}).click()
    ]);
    assert.equal(download.suggestedFilename(), 'excel-schluesselvergleich.csv');
    const [workbook] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('link', {name: 'Excel-Arbeitsmappe mit Formeln herunterladen', exact: true}).click()
    ]);
    assert.equal(workbook.suggestedFilename(), 'Excel-Listenabgleich.xlsx');
    const [excelPackage] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('link', {name: 'Excel-Paket herunterladen (ZIP)', exact: true}).click(),
    ]);
    assert.equal(excelPackage.suggestedFilename(), 'Excel-Listenabgleich-Paket.zip');
    await page.getByRole('button', {name: 'Formel kopieren', exact: true}).click();
    await page.getByText('Formel kopiert.', {exact: true}).waitFor();
    assert.match(await page.evaluate(() => window.copiedForTest), /^=WENN\(ANZAHL\(/);
    assert.ok(await page.locator('#power-query a[download]').isVisible());
    assert.equal(await page.locator('#csv-werkzeug a[download]').count(), 2);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    const workbookResponse = await context.request.get(preview + '/assets/uebungen/Excel-Listenabgleich.xlsx');
    assert.ok(workbookResponse.ok());
    assert.equal((await workbookResponse.body()).subarray(0, 4).toString('hex'), '504b0304');
    await page.getByText('Arbeitsprobe teilen', {exact: true}).click();
    await page.getByRole('button', {name: 'Link kopieren', exact: true}).click();
    await page.getByText('Link kopiert.', {exact: true}).waitFor();
    assert.equal(await page.evaluate(() => window.copiedForTest),
      origin + '/praxis/excel-listen-fuehrende-nullen-abgleichen/#import-test');
    await page.getByRole('link', {name: 'Zur Musterlösung', exact: true}).click();
    await page.waitForURL(/#loesung$/);
    const staticSolution = page.locator('#loesung');
    assert.match(await staticSolution.getByRole('row', {name: /0042/}).innerText(), /jeweils 8/);
    assert.match(await staticSolution.getByRole('row', {name: /7A/}).innerText(), /Offen, zwei Lieferzeilen/);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    await page.getByRole('link', {name: 'Kursinhalt und Voraussetzungen', exact: true}).click();
    await page.waitForURL(/\/kurse\/mit-chatgpt-zwei-datenlisten-abgleichen\/$/);
    assert.match(await page.locator('a[data-cta-position="hero"]').getAttribute('href'), /referralCode=/);

    await page.goto(origin + '/praxis/');
    await page.getByRole('link', {name: 'Arbeitsblätter für Unterricht und Weiterbildung', exact: true}).click();
    await page.waitForURL(/\/unterrichtsmaterial\/$/);
    const [materialPackage] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('link', {name: 'Alle vier Materialien als ZIP laden', exact: true}).click()
    ]);
    assert.equal(materialPackage.suggestedFilename(), 'KI-Unterrichtsmaterial.zip');
    assert.equal(await page.getByRole('link', {name: 'Aufgabe und Lösung öffnen', exact: true}).count(), 4);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);

    await page.goto(origin + '/artikel/ist-ki-schulung-pflicht/');
    await page.getByRole('link', {name: 'Zu den drei Rollenbeispielen', exact: true}).click();
    await page.waitForURL(/#mitarbeitende-schulen$/);
    await page.getByRole('link', {name: 'Word-Vorlage mit ausgefülltem Muster', exact: true}).click();
    await page.waitForURL(/\/artikel\/ki-schulungsnachweis\/#vorlage$/);
    const [template] = await Promise.all([
      page.waitForEvent('download'),
      page.getByRole('link', {name: 'Word-Vorlage und Muster herunterladen', exact: true}).click()
    ]);
    assert.equal(template.suggestedFilename(), 'KI-Schulungsnachweis-Vorlage-und-Muster.docx');
    const templateResponse = await context.request.get(preview + '/assets/uebungen/KI-Schulungsnachweis-Vorlage-und-Muster.docx');
    assert.ok(templateResponse.ok());
    assert.equal((await templateResponse.body()).subarray(0, 4).toString('hex'), '504b0304');
    await page.getByText('Vorlage teilen', {exact: true}).click();
    await page.getByRole('button', {name: 'Link kopieren', exact: true}).click();
    await page.getByText('Link kopiert.', {exact: true}).waitFor();
    assert.equal(await page.evaluate(() => window.copiedForTest),
      origin + '/artikel/ki-schulungsnachweis/#vorlage');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);

    await page.goto(origin + '/artikel/');
    const knowledgeLinks = page.getByRole('navigation', {name: 'Wissenseinstiege'}).getByRole('link');
    assert.ok(await knowledgeLinks.count() > 0, 'Wissenseinstiege fehlen');
    const contrast = await knowledgeLinks.evaluateAll(links => {
      const channels = color => color.match(/[\d.]+/g).map(Number);
      const blend = ([r, g, b, alpha = 1], background) =>
        [r, g, b].map((value, i) => value * alpha + background[i] * (1 - alpha));
      const luminance = color => color.map(value => value / 255)
        .map(value => value <= .04045 ? value / 12.92 : ((value + .055) / 1.055) ** 2.4)
        .reduce((sum, value, i) => sum + value * [.2126, .7152, .0722][i], 0);

      const hero = getComputedStyle(links[0].closest('.page-hero'));
      const base = channels(hero.backgroundColor);
      const stops = hero.backgroundImage.match(/rgba?\([^)]+\)/g) || [];
      const backgrounds = [base, ...stops.map(color => blend(channels(color), base))];
      return links.map(link => {
        const style = getComputedStyle(link);
        const ratios = backgrounds.map(background => {
          const surface = blend(channels(style.backgroundColor), background);
          const text = luminance(blend(channels(style.color), surface));
          const behind = luminance(surface);
          return (Math.max(text, behind) + .05) / (Math.min(text, behind) + .05);
        });
        return { label: link.textContent.trim(), ratio: Math.min(...ratios) };
      });
    });
    for (const {label, ratio} of contrast) assert.ok(ratio >= 4.5, `${label}: Kontrast ${ratio}`);

    assert.deepEqual(errors, []);

    const mobileContext = await browser.newContext({
      viewport: {width: 360, height: 800}, isMobile: true, hasTouch: true,
    });
    await mobileContext.route(origin + '/**', async route => {
      const requestURL = new URL(route.request().url());
      await route.fulfill({response: await route.fetch({url: preview + requestURL.pathname + requestURL.search})});
    });
    const handoff = [];
    await mobileContext.route('https://www.udemy.com/**', route => {
      handoff.push(route.request().url());
      return route.fulfill({contentType: 'text/html', body: '<title>Udemy-Testziel</title>'});
    });
    const mobilePage = await mobileContext.newPage();
    const checkoutCourses = require('./courses.json');
    // #praxisbeispiel ist beim Excel-Kurs nur ein leerer Kompatibilitätsanker.
    // Die Überschrift bietet bei allen drei Kursen einen sichtbaren Einstieg.
    async function showExample() {
      const heading = mobilePage.locator('#praxisbeispiel > h2, #praxisbeispiel + h2');
      await mobilePage.evaluate(() => document.fonts.ready);
      await mobilePage.locator('nav.course-map[data-sticky]').waitFor();
      await heading.evaluate(el => el.scrollIntoView({block: 'start', behavior: 'instant'}));
      await heading.waitFor();
      const bounds = await heading.boundingBox();
      const map = await mobilePage.locator('nav.course-map').boundingBox();
      assert.ok(bounds.y >= map.height - 1 && bounds.y < mobilePage.viewportSize().height,
        'Die Überschrift muss unter der Kursnavigation zu sehen sein. ' + JSON.stringify({bounds, map}));
    }
    for (const slug of ['mit-chatgpt-zwei-datenlisten-abgleichen', 'openai-codex-python-praxisprojekt-von-null-bis-release',
      'eu-ai-act-ki-schulung-pflichtwissen-praxis']) {
      const course = checkoutCourses.find(item => item.slug === slug);
      const expected = `https://www.udemy.com/course/${course.udemySlug || slug}/?referralCode=${course.referralCode}`;
      await mobilePage.goto(origin + '/kurse/' + slug + '/');
      const reject = mobilePage.getByRole('button', {name: 'Ablehnen'});
      if (await reject.isVisible()) await reject.tap();
      const buttons = mobilePage.locator('a[data-udemy-course]');
      assert.ok(await buttons.count() >= 3);
      assert.ok((await buttons.evaluateAll(links => links.map(link => link.href))).every(url => url === expected));
      await showExample();
      const mobileBooking = mobilePage.locator('a[data-cta-position="mobile"]');
      await mobileBooking.waitFor({state: 'visible'});
      if (slug === 'mit-chatgpt-zwei-datenlisten-abgleichen') {
        await mobilePage.evaluate(() => { document.documentElement.style.fontSize = '200%'; });
        await mobilePage.waitForFunction(() => {
          const dock = document.querySelector('.mobile-booking');
          const height = window.visualViewport?.height || innerHeight;
          return dock.hidden || getComputedStyle(dock).visibility === 'hidden'
            || dock.getBoundingClientRect().height <= height / 3;
        });
        await mobilePage.setViewportSize({width: 360, height: 240});
        await mobileBooking.waitFor({state: 'hidden'});
        assert.ok(await mobilePage.locator('a[data-cta-position="hero"]').isVisible());
        assert.ok(await mobilePage.locator('a[data-cta-position="course_end"]').isVisible());
        await mobilePage.evaluate(() => { document.documentElement.style.fontSize = ''; });
        await mobilePage.setViewportSize({width: 360, height: 800});
        await showExample();
        await mobileBooking.waitFor({state: 'visible'});
      }
      await Promise.all([
        mobilePage.waitForURL(expected),
        mobileBooking.tap(),
      ]);
      assert.equal(handoff.at(-1), expected);
    }
    await mobileContext.unrouteAll({behavior: 'wait'});
    await mobileContext.close();

    await page.setViewportSize({width: 320, height: 720});
    await checkPublicFallbacks(context, page);
    await checkCatalogNavigation(context, page);
    await checkCsvTool(context, page);
    for (const [slug, evidence] of Object.entries(require('./course-evidence.json'))) {
      await page.goto(origin + '/kurse/' + slug + '/');
      const trial = page.locator('#arbeitsprobe');
      assert.match(await trial.innerText(), /Video auf Udemy/);
      assert.equal(await trial.locator('[data-journey="resource_open"]').getAttribute('href'), evidence.url);
      assert.match(await page.locator('[data-cta-position="hero"]').getAttribute('href'), /referralCode=/);
      if (slug.startsWith('eu-ai-act-')) {
        assert.match(await page.locator('[data-completion-note]').innerText(), /Abschlusstest und ein Udemy-Kurszertifikat/);
      }
    }
    const bankCourse = 'bankumsatze-mit-offenen-posten-abgleichen';
    await page.goto(origin + '/kurse/' + bankCourse + '/#mitmachbeispiel');
    const bankPractice = page.locator('#mitmachbeispiel');
    const bankDownload = bankPractice.getByRole('link', {name: 'Testdaten und Prüfblatt herunterladen (TXT)'});
    assert.ok(await bankDownload.isVisible());
    const bankWorksheet = await context.request.get(preview + await bankDownload.getAttribute('href'));
    assert.ok(bankWorksheet.ok());
    assert.match(await bankWorksheet.text(), /B03 \| 90,00 \| kein Belegverweis/);
    await page.goto(origin + '/praxis/lieferantenangebote-auf-100-stueck-umrechnen/#loesung');
    assert.match(await page.locator('#loesung').innerText(), /172,00 €.*170,00 €.*166,60 €/s);
    assert.match(await page.locator('#weiterlernen [data-cta-position="practice_end"]').getAttribute('href'),
      /mit-chatgpt-lieferantenangebote-vergleichbar-machen.*referralCode=/);
    assert.match(await page.locator('#pruefweg').innerText(), /geprüft von der Redaktion/);
    await page.goto(origin + '/praxis/pdf-monatsbericht-anhand-csv-pruefen/#loesung');
    assert.match(await page.locator('#loesung').innerText(), /100,00 €.*20,00 € zu hoch/s);
    assert.match(await page.locator('#weiterlernen [data-cta-position="practice_end"]').getAttribute('href'),
      /mit-codex-pdf-berichte-aus-tabellen-bauen-und-prufen.*referralCode=/);
    await checkWorkAreas(context, page);
    await page.goto(origin + '/artikel/ki-kompetenzplan/');
    const templateLink = page.getByRole('link', {name: 'KI-Kompetenzplan als Word-Datei herunterladen'});
    const document = await context.request.get(preview + await templateLink.getAttribute('href'));
    assert.ok(document.ok());
    assert.equal((await document.body()).subarray(0, 4).toString('hex'), '504b0304');
    await checkExpandedCatalog(context, page);
    await checkNewPracticeJourneys(context, page);
    assert.deepEqual(errors, []);

    const plain = await browser.newContext({javaScriptEnabled: false, viewport: {width: 390, height: 800}});
    const withoutScripts = await plain.newPage();
    await withoutScripts.goto(preview + '/');
    await withoutScripts.locator('#ki-check summary:visible').press('Enter');
    assert.ok(await withoutScripts.locator('#ki-check details[open] a[href$="#menge"]').isVisible());
    await checkInstructorCourseIndex(withoutScripts);
    await withoutScripts.goto(preview + '/praxis/');
    for (const entry of require('./praxisfaelle.json')) {
      const path = '/praxis/' + entry.slug + '/';
      await withoutScripts.locator('#praxisfaelle a[href="' + path + '"]').press('Enter');
      await withoutScripts.waitForURL(preview + path);
      const choices = withoutScripts.locator('[data-quick-check] details');
      assert.equal(await choices.count(), 2, path);
      for (const choice of await choices.all()) {
        await choice.locator('summary').press('Enter');
        assert.ok(await choice.locator('p').isVisible(), path);
      }
      await withoutScripts.goBack();
    }
    await withoutScripts.goto(preview + '/artikel/');
    const finderLink = withoutScripts.getByRole('link', {name: 'Wie finde ich einen passenden Kurs?'});
    await finderLink.focus();
    await finderLink.press('Enter');
    assert.equal(new URL(withoutScripts.url()).hash, '#kurswahl');
    assert.equal(await withoutScripts.locator('#kurswahl').getByRole('link', {name: 'die Themenübersicht'}).isVisible(), true);
    assert.equal(await withoutScripts.locator('#kurswahl-assistent').isVisible(), false);
    await withoutScripts.getByRole('link', {name: 'Nächste Kursseite'}).click();
    assert.equal(await withoutScripts.getByRole('heading', {name: 'KI-Kurskatalog · Seite 2', exact: true}).count(), 1);
    assert.ok(await withoutScripts.locator('.course-card h2 a').count());
    await withoutScripts.goto(preview + '/lernwege/daten-pruefen/');
    assert.equal(await withoutScripts.getByText('Musterlösung ansehen', {exact: true}).isVisible(), true);
    assert.equal(await withoutScripts.getByRole('link', {name: 'Übungsdaten zum Listenabgleich (CSV)'}).isVisible(), true);
    await withoutScripts.goto(preview + '/artikel/notebooklm-quellen-pruefen/');
    const guideNav = withoutScripts.getByRole('navigation', {name: 'Abschnitte der Praxisanleitung'});
    await guideNav.getByRole('link', {name: 'Prüfweg'}).click();
    assert.equal(new URL(withoutScripts.url()).hash, '#durchfuehrung');
    assert.ok(await withoutScripts.locator('#durchfuehrung').isVisible());
    const checklistLink = withoutScripts.getByRole('link', {name: 'Checkliste zum Prüfen von KI-Antworten anhand der Originalquelle'});
    await checklistLink.click();
    await withoutScripts.waitForURL('**/praxis/ki-antworten-mit-fundstellen-pruefen/#checkliste');
    const checklist = withoutScripts.locator('#checkliste');
    assert.equal(await checklist.locator('ol li').count(), 5);
    const checklistFile = await checklist.getByRole('link', {name: /Checkliste zur Quellenprüfung herunterladen/}).getAttribute('href');
    const checklistResponse = await context.request.get(preview + checklistFile);
    assert.ok(checklistResponse.ok());
    assert.match(await checklistResponse.text(), /Fundstelle und Originalsatz/);
    assert.match(await withoutScripts.locator('#weiterlernen a[href*="udemy.com"]').getAttribute('href'), /[?&]referralCode=/);

    await withoutScripts.goto(preview + '/artikel/kundendaten-in-chatgpt/');
    await withoutScripts.getByRole('link', {name: 'Reklamation mit fiktiven Daten üben'}).click();
    assert.equal(new URL(withoutScripts.url()).hash, '#uebung-fiktive-daten');
    assert.match(await withoutScripts.locator('section[aria-labelledby="uebung-fiktive-daten"]').innerText(), /Soll-Ergebnis/);
    assert.equal(await withoutScripts.getByRole('link', {name: 'Sicheren KI-Einsatz im passenden Kurs vertiefen', exact: true}).count(), 1);
    assert.equal(await withoutScripts.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);

    await withoutScripts.goto(preview + '/kurse/vergleichen/');
    assert.match(await withoutScripts.locator('.compare-requirements').first().innerText(), /Google-Konto mit Zugriff/);
    assert.ok(await withoutScripts.getByRole('link', {name: 'Mit einem Einstiegskurs beginnen'}).isHidden());
    assert.ok(await withoutScripts.locator('#vergleich-liste [data-compare-field="tools"]').first().isVisible());
    await withoutScripts.goto(preview + '/vorschauen/');
    assert.equal(await withoutScripts.getByRole('link', {name: 'Video zu Kundendaten in ChatGPT'}).getAttribute('href'),
      '/videos/kundendaten-in-chatgpt/');
    await withoutScripts.goto(preview + '/vorschauen/id-pruefung-demo/');
    const chapter = withoutScripts.getByRole('link', {name: /^Kapitel lesen ·/}).first();
    const textTarget = await chapter.getAttribute('href');
    await chapter.press('Enter');
    assert.equal(new URL(withoutScripts.url()).hash, textTarget);
    assert.ok(await withoutScripts.locator(textTarget).isVisible());
    await withoutScripts.goto(preview + '/praxis/csv-monatsbericht-nachrechnen/');
    assert.match(await withoutScripts.getByRole('row', {name: /Summe 260,00/}).innerText(), /260,00/);
    const csv = withoutScripts.getByRole('link', {name: 'Sechs Belege als CSV laden', exact: true});
    assert.ok(await csv.isVisible());
    const downloadDescription = await csv.getAttribute('aria-describedby');
    assert.match(await withoutScripts.locator('#' + downloadDescription).innerText(), /^\d+(?:,\d)? (?:Byte|kB)$/);
    await withoutScripts.goto(preview + '/praxis/excel-listen-fuehrende-nullen-abgleichen/');
    assert.equal(await withoutScripts.locator('[data-import-options]').isVisible(), false);
    assert.match(await withoutScripts.locator('#loesung').innerText(), /jeweils 8/);
    await withoutScripts.getByRole('link', {name: 'Excel-Datei mit fünf Soll-Ergebnissen'}).click();
    assert.equal(new URL(withoutScripts.url()).hash, '#uebungsdateien');
    assert.equal(await withoutScripts.locator('#uebungsdateien a[href$=".xlsx"][download]').count(), 1);
    assert.equal(await withoutScripts.getByText('Neun Originalzeilen ansehen').isVisible(), true);
    console.log('Kurssuche, Excel-Test, Unterrichtsdownload, Empfehlungslink, Einwilligung und mobile Ansichten geprüft.');
  } finally {
    await context.unrouteAll({behavior: 'ignoreErrors'});
    await browser.close();
  }
}

async function checkLiveBookingJourneys() {
  const base = process.env.KIP_RELEASE_BASE;
  const details = require('./course-details.json');
  const previousIds = base
    ? new Set(JSON.parse(execFileSync('git', ['show', base + ':_catalog/courses.json'], {encoding: 'utf8'}))
      .map(course => String(course.id)))
    : null;
  const newCourses = previousIds ? require('./courses.json').filter(course => !previousIds.has(String(course.id))) : [];
  const newExamples = newCourses.map(course => {
    const result = details[course.slug]?.practice?.result;
    assert.ok(result, course.slug + ' · Neue Kursseite braucht eine überprüfbare Arbeitsprobe');
    return [course.title, course.slug, result];
  });

  const browser = await runtime.launch();
  try {
    for (const viewport of [{width: 320, height: 640}, {width: 390, height: 844}]) {
      const context = await browser.newContext({viewport, isMobile: true, hasTouch: true});
      context.setDefaultTimeout(15000);
      try {
        // Real site only. Page-specific Udemy routes intercept the final click.
        await context.route('**/*', async route => {
          const url = new URL(route.request().url());
          if (url.origin !== origin) return route.abort();
          if (!process.env.KIP_PREVIEW) return route.continue();
          const response = await route.fetch({url: preview + url.pathname + url.search});
          await route.fulfill({response});
        });
        await checkExcelBookingJourney(context, viewport);
        await checkPracticeBookingJourneys(context, viewport);
        await checkInlinePracticeBookingJourneys(context, viewport);
        if (newExamples.length) await checkInlinePracticeBookingJourneys(context, viewport, newExamples);
        console.log(`Mobiler Buchungsweg · ${viewport.width} × ${viewport.height} · 12 Referenzwege und ${newExamples.length} neue Kurse geprüft`);
      } finally {
        await context.close();
      }
    }
  } finally {
    await browser.close();
  }
}

const run = process.argv.includes('--live-booking') ? checkLiveBookingJourneys : checkBrowser;
run().catch(error => { console.error(error); process.exitCode = 1; });
