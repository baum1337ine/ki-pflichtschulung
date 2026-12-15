const assert = require('node:assert/strict');

module.exports = async function checkCatalogViews(context, origin) {
  const page = await context.newPage();
  const views = page.getByRole('group', {name: 'Kursansicht'});
  const rows = views.getByRole('button', {name: 'Liste'});
  const tiles = views.getByRole('button', {name: 'Kacheln'});
  const courses = page.locator('#kursliste .course-card');
  const first = courses.first();
  const titles = () => courses.locator('h2 a').allTextContents();
  try {
    await page.goto(origin + '/kurse/');
    await page.evaluate(() => catalogReady);
    await page.setViewportSize({width: 390, height: 844});
    const initial = await titles();
    assert.equal(await tiles.getAttribute('aria-pressed'), 'true');
    const height = (await first.boundingBox()).height;
    await rows.press('Enter');
    assert.equal(await rows.getAttribute('aria-pressed'), 'true');
    assert.deepEqual(await titles(), initial);
    assert.ok((await first.boundingBox()).height < height);
    for (const [width, zoom] of [[1280, 100], [768, 100], [320, 100], [320, 200]]) {
      await page.setViewportSize({width, height: 800});
      await page.evaluate(async zoom => {
        document.documentElement.style.fontSize = zoom + '%';
        await document.fonts.ready;
      }, zoom);
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
        'Überbreite bei ' + width + ' px und ' + zoom + ' % Schriftgröße');
      const controls = page.locator('.course-views button, #kursliste [data-catalog-practice], #kursliste button');
      assert.ok(await controls.evaluateAll(items => items.every(item => {
        const box = item.getBoundingClientRect();
        return box.left >= 0 && box.right <= innerWidth + 1 && box.width >= 44 && box.height >= 44;
      })), 'Kursaktionen bei ' + width + ' px und ' + zoom + ' % Schriftgröße');
    }
    await page.evaluate(() => document.documentElement.style.removeProperty('font-size'));
    await page.locator('[data-pick="niveau=einstieg"]').click();
    const filtered = await titles();
    const url = page.url();
    const sample = first.locator('[data-catalog-practice]');
    const target = await sample.getAttribute('href');
    const compare = first.locator('[data-compare-toggle]');
    const save = first.locator('[data-bookmark]');
    await compare.click();
    await save.click();
    await tiles.click();
    assert.equal(page.url(), url);
    assert.deepEqual(await titles(), filtered);
    assert.equal(await sample.getAttribute('href'), target);
    assert.equal(await compare.getAttribute('aria-pressed'), 'true');
    assert.equal(await save.getAttribute('aria-pressed'), 'true');
    await save.click();
    await compare.click();
  } finally {
    await page.close();
  }
};
