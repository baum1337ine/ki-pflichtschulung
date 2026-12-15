const assert = require('node:assert/strict');

module.exports = async function checkFinderIndex(context, origin) {
  const page = await context.newPage();
  const index = '**/kurse/suchindex.json*';
  const rows = require('../kurse/suchindex.json');
  const quick = page.locator('.course-starts [data-pick]').first();
  const task = page.locator('#kurswahl-aufgabe');
  const submit = page.locator('#kurswahl-form button[type="submit"]');
  const status = page.locator('#kurswahl-status');
  const list = page.locator('#kurswahl-vorschlaege');
  const retry = page.locator('#suche-erneut-laden');
  const open = async () => {
    await page.goto(origin + '/kurse/#kurswahl', {waitUntil: 'domcontentloaded'});
    await task.selectOption('listen-abgleichen');
    await submit.click();
  };
  const checkResult = async () => {
    await list.locator('li').first().waitFor();
    assert.match(await status.innerText(), /passend zu deiner Auswahl/);
    assert.match(await list.locator('a').first().getAttribute('href'), /mit-chatgpt-zwei-datenlisten-abgleichen/);
    assert.equal(await task.inputValue(), 'listen-abgleichen');
    assert.ok(await retry.isHidden());
  };

  let release;
  try {
    await page.setViewportSize({width: 320, height: 640});
    const held = new Promise(resolve => { release = resolve; });
    await page.route(index, async route => {
      await held;
      await route.fulfill({json: rows});
    });
    await open();
    assert.match(await status.innerText(), /Katalog lädt/);
    assert.ok(await quick.isDisabled());
    assert.equal(await list.locator('li').count(), 0);
    release();
    await checkResult();
    await page.unroute(index);

    await page.goto('about:blank');
    // Erneutes Laden kann ebenfalls scheitern oder nur einen Teil der Kurse liefern.
    let attempts = 0;
    await page.route(index, route => {
      switch (++attempts) {
        case 1: return route.abort();
        case 2: return route.fulfill({contentType: 'application/json', body: '['});
        case 3: return route.fulfill({json: rows.slice(1)});
        default: return route.fulfill({json: rows});
      }
    });
    await open();
    for (let attempt = 1; attempt <= 3; attempt++) {
      await status.filter({hasText: /Weitere Kurse erneut laden/}).waitFor();
      assert.equal(attempts, attempt);
      assert.ok(await quick.isDisabled());
      assert.equal(await list.locator('li').count(), 0);
      assert.equal(await task.inputValue(), 'listen-abgleichen');
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
      await retry.press('Enter');
    }
    await checkResult();
    assert.ok(await quick.isEnabled());
    assert.equal(attempts, 4);
    assert.equal(await page.locator('#kurswahl-ergebnis').evaluate(node => node === document.activeElement), true);
    await page.unroute(index);
  } finally {
    release?.();
    await page.close();
  }
};
