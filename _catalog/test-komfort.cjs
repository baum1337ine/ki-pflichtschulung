const assert = require('node:assert/strict');

module.exports = async function checkCourseComfort(context) {
  const origin = new URL(process.env.KIP_PREVIEW || 'http://127.0.0.1:8765').origin;
  const isolated = await context.browser().newContext({viewport: {width: 320, height: 640}});
  const key = 'kip-course-bookmarks';
  const slug = 'n8n-einen-ki-freigabe-workflow-mit-testdaten-bauen';
  const path = '/kurse/' + slug + '/';
  const errors = [];
  try {
    isolated.setDefaultTimeout(10000);
    isolated.on('page', page => page.on('pageerror', error => errors.push(error.message)));
    await isolated.route('**/*', route =>
      route.request().url().startsWith(origin + '/') ? route.continue() : route.abort());
    const page = await isolated.newPage();
    const link = page.locator('[data-saved-link]');
    const save = page.locator('[data-save-course]');
    const list = page.locator('#merkliste');
    const fits = () => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth);
    const read = () => page.evaluate(name => localStorage.getItem(name), key);

    await page.goto(origin + path);
    assert.equal(await read(), null);
    assert.ok(await link.isHidden());
    assert.ok(await page.locator('#praxis-ergebnis > p').first().isHidden());
    const jump = page.locator('#mitmachbeispiel a[href="#praxis-ergebnis"]');
    for (let i = 0; i < 2; i++) {
      await jump.press('Enter');
      await page.waitForURL(origin + path + '#praxis-ergebnis');
      await page.locator('#praxis-ergebnis[open] > p').first().waitFor();
      // Simuliere die verspätete Zustellung nach dem ersten Tab in die Lösung.
      const next = page.locator('#praxis-ergebnis a[href="#nach-arbeitsprobe"]');
      assert.equal(await next.evaluate(link => {
        link.focus();
        window.dispatchEvent(new HashChangeEvent('hashchange'));
        return document.activeElement === link;
      }), true);
      await page.locator('#praxis-ergebnis summary').press('Enter');
    }
    await page.goto(origin + path + '#mitmach-ergebnis');
    await page.locator('#praxis-ergebnis[open]').waitFor();
    await page.goto(origin + '/kurse/chatgpt-fur-einsteiger-10-alltagsaufgaben-mit-mitmachheft/#mitmach-ergebnis');
    await page.locator('details#mitmach-ergebnis[open]').waitFor();

    await page.goto(origin + path);
    await save.press('Enter');
    assert.equal(await save.getAttribute('aria-pressed'), 'true');
    assert.deepEqual(JSON.parse(await read()), [slug]);
    assert.equal(await link.getAttribute('aria-label'), 'Merkliste (1)');
    assert.ok(await fits());
    const detail = await isolated.newPage();
    await detail.goto(origin + path);
    await page.goto(origin + '/');
    assert.ok(await fits());
    await link.click();
    await page.waitForURL(origin + '/kurse/#merkliste');
    await list.locator('a[href="' + path + '"]').waitFor();
    assert.ok(await fits());
    assert.equal(await list.locator('a img').getAttribute('src'), '/assets/kurscover/' + slug + '-360.jpg');
    assert.ok(await list.locator('li button').evaluateAll(buttons => buttons.length === 2 &&
      buttons.every(b => b.getBoundingClientRect().height >= 44 && b.getBoundingClientRect().left >= 0 &&
        b.getBoundingClientRect().right <= innerWidth)));
    await list.locator('summary').click();
    await link.press('Enter');
    await list.locator('a').waitFor();
    await list.getByRole('button', {name: /^Entfernen aus der Merkliste/}).click();
    assert.equal(await read(), null);
    assert.ok(await link.isHidden());
    await detail.locator('[data-save-course][aria-pressed="false"]').waitFor();

    // Ungültige und doppelte Einträge verwerfen. Ein Lesefall schreibt nie zurück.
    const mixed = JSON.stringify([slug, null, 4, '../ungültig', slug]);
    await page.evaluate(([name, raw]) => localStorage.setItem(name, raw), [key, mixed]);
    await page.reload();
    await list.locator('a').waitFor();
    assert.equal(await list.locator('a').count(), 1);
    assert.equal(await read(), mixed);
    await page.locator('#merkliste-leeren').click();
    assert.equal(await read(), null);

    await page.goto(origin + path);
    await page.evaluate(([name, value]) => {
      localStorage.setItem(name, JSON.stringify([value]));
      const event = new Event('pageshow');
      Object.defineProperty(event, 'persisted', {value: true});
      window.dispatchEvent(event);
    }, [key, slug]);
    assert.equal(await save.getAttribute('aria-pressed'), 'true');
    await save.click();
    assert.equal(await read(), null);

    const blocked = await isolated.newPage();
    await blocked.addInitScript(() => Object.defineProperty(window, 'localStorage', {
      get() { throw new DOMException('Speicher gesperrt', 'SecurityError'); },
    }));
    await blocked.goto(origin + path);
    await blocked.locator('[data-save-course]').click();
    assert.equal(await blocked.locator('[data-save-course]').getAttribute('aria-pressed'), 'false');
    assert.match(await blocked.locator('.save-status').innerText(), /nicht speichern/);
    assert.ok(await blocked.locator('[data-saved-link]').isHidden());
    assert.deepEqual(errors, []);
  } finally {
    await isolated.close();
  }
};
