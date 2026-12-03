const assert = require('node:assert/strict');
const {chromium, webkit} = require('playwright');

const preview = process.env.KIP_PREVIEW || 'http://127.0.0.1:8765';
const origin = 'https://ki-pflichtschulung.online';
const runtime = process.argv.includes('--webkit') ? webkit : chromium;

async function checkBrowser() {
  const browser = await runtime.launch();
  try {
    const context = await browser.newContext({viewport: {width: 360, height: 800}});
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

    await page.goto(origin + '/');
    await page.getByRole('button', {name: 'Ablehnen'}).click();
    await page.getByRole('link', {name: 'Passenden Kurs finden'}).click();
    await page.locator('#kurswahl-aufgabe').selectOption('daten');
    await page.getByRole('button', {name: 'Kurse vorschlagen'}).click();
    assert.match(await page.locator('#kurswahl-status').innerText(), /passend zu deiner Auswahl/);
    assert.match(await page.locator('#kurswahl-vorschlaege').innerText(), /Minuten Video/);
    assert.equal(await page.locator('#kurswahl-ergebnis').evaluate(node => node === document.activeElement), true);

    const search = page.getByRole('searchbox', {name: 'Kurs suchen'});
    await search.fill('NotebokLM');
    assert.match(await page.locator('#kursanzahl').innerText(), /ähnliche.*Treffer/);
    await search.fill('codex');
    const selected = page.getByRole('button', {name: /Zum Vergleich auswählen/});
    await selected.first().click();
    await selected.first().click();
    await page.getByRole('button', {name: 'Auf diesem Gerät merken'}).click();
    await page.getByRole('link', {name: 'Auswahl vergleichen'}).click();
    await page.waitForURL(/vergleichen\/\?kurse=/);
    assert.equal(await page.locator('#vergleich-liste tr').count(), 2);
    assert.ok((await page.locator('#vergleich-liste a[data-udemy-course]').first().getAttribute('href')).includes('?referralCode='));
    await page.locator('#vergleich-liste th a').first().click();
    const booking = page.locator('a[data-cta-position="hero"]');
    assert.match(await booking.getAttribute('href'), /^https:\/\/www\.udemy\.com\/course\/[^/]+\/\?referralCode=[-\w]+$/);
    assert.equal(requests.length, 0);

    await page.getByRole('link', {name: 'Lernwege', exact: true}).click();
    await page.getByRole('link', {name: 'Tabellen prüfen', exact: true}).click();
    await page.getByLabel('10 und ein offener Wert für ID 102', {exact: true}).check();
    await page.getByRole('button', {name: 'Antwort prüfen'}).click();
    assert.match(await page.locator('[data-quiz-result]').innerText(), /^Richtig/);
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

    await page.setViewportSize({width: 320, height: 720});
    await page.evaluate(() => { document.documentElement.style.fontSize = '24px'; });
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    assert.deepEqual(errors, []);

    const plain = await browser.newContext({javaScriptEnabled: false});
    const withoutScripts = await plain.newPage();
    await withoutScripts.goto(preview + '/lernwege/daten-pruefen/');
    assert.equal(await withoutScripts.getByText('Musterlösung ansehen', {exact: true}).isVisible(), true);
    assert.equal(await withoutScripts.getByRole('link', {name: 'Übungsdaten zum Listenabgleich (CSV)'}).isVisible(), true);
    console.log('Kurssuche, Vergleich, Empfehlungslink, Quiz, Einwilligung und schmale Ansicht geprüft.');
  } finally {
    await browser.close();
  }
}

checkBrowser().catch(error => { console.error(error); process.exitCode = 1; });
