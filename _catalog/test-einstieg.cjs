const assert = require('node:assert/strict');

module.exports = async function checkEntryPoints(context, origin) {
  const page = await context.newPage();
  const field = page.getByRole('combobox', {name: 'Kurs oder Thema suchen'});
  const options = page.locator('#direkt-kurse [role=option]');
  const home = origin + '/?analytics_test=1';
  const index = '**/kurse/direktsuche.json*';
  let requests = 0;
  const slug = 'mit-chatgpt-zwei-datenlisten-abgleichen';
  try {
    page.on('request', req => { if (req.url().includes('/kurse/direktsuche.json')) requests++; });
    await page.setViewportSize({width: 320, height: 640});
    await page.goto(home);
    await field.fill('E');
    assert.equal(requests, 0);
    await field.fill('Excel');
    await options.first().waitFor();
    assert.equal(requests, 1);
    assert.match(await options.first().innerText(), /Mit ChatGPT zwei Datenlisten abgleichen/i);
    for (const width of [320, 768, 1024, 1280]) {
      await page.setViewportSize({width, height: 720});
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), String(width));
    }
    await field.press('ArrowDown');
    assert.equal(await field.getAttribute('aria-activedescendant'), await options.first().getAttribute('id'));
    await field.press('Escape');
    assert.equal(await field.getAttribute('aria-expanded'), 'false');
    assert.equal(await field.inputValue(), 'Excel');
    await field.fill('Excel ');
    await options.first().waitFor();
    await field.press('ArrowDown');
    await field.press('Enter');
    await page.waitForURL(origin + '/kurse/' + slug + '/');
    const nav = page.locator('nav.course-map');
    assert.ok(await nav.locator('a').count() >= 5);
    assert.ok(await nav.locator('a').evaluateAll(links => links.every(a => a.hash && document.getElementById(a.hash.slice(1)))));
    await nav.locator('a[href="#arbeitsprobe"]').click();
    await page.waitForURL(/#arbeitsprobe$/);
    await page.setViewportSize({width: 390, height: 844});
    await page.route(index, route => route.fulfill({status:503, body:''}));
    await page.goto(home);
    const answer = page.locator('[data-mini] .mini-feedback');
    const imports = page.locator('#excel-demo td:last-child code');
    const sheet = page.locator('#excel-demo');
    assert.ok((await sheet.boundingBox()).width > 300, 'Excel-Import nutzt mobil die volle Spalte');
    await page.locator('[data-import-choice]').first().click();
    assert.deepEqual(await imports.allTextContents(), ['42', '42']);
    assert.equal(await answer.getAttribute('data-correct'), 'false');
    await page.locator('[data-import-choice=text]').click();
    assert.equal(await answer.getAttribute('data-correct'), 'true');
    assert.match(await answer.innerText(), /0042 und 42/);
    assert.deepEqual(await imports.allTextContents(), ['0042', '42']);
    await page.locator('[data-import-choice=zahl]').click();
    assert.deepEqual(await imports.allTextContents(), ['42', '42']);
    const failed = page.waitForResponse(index);
    await field.fill('Excel');
    assert.equal((await failed).status(), 503);
    await field.press('Enter');
    await page.waitForURL(url => url.pathname === '/kurse/' && url.searchParams.get('q') === 'Excel');
    await page.goto(origin + '/kurse/');
    await page.evaluate(() => catalogReady);
    await page.locator('[data-pick="niveau=einstieg&dauer=kurz"]').click();
    const cards = page.locator('#kursliste .course-card:visible');
    await cards.first().waitFor();
    assert.ok(await cards.evaluateAll(items => items.length > 0 && items.every(card =>
      card.dataset.level === 'einstieg' && +card.dataset.minutes > 0 && +card.dataset.minutes <= 60 &&
      card.querySelector('img.card-cover').getAttribute('src') === '/assets/kurscover/' + card.dataset.course + '-360.jpg')));
    assert.ok(await page.locator('.course-starts').isHidden());
    assert.ok(await page.locator('#aktive-filter').isVisible());
    console.log('Einstieg geprüft · Tastatur, schmale Ansicht, Suchausfall, Excel-Aufgabe, Kursnavigation und kurze Kurse');
  } finally {
    await page.close();
  }
};
