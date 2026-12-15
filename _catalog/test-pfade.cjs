const assert = require('node:assert/strict');
const ways = require('./lernwege.json');
const cases = require('./praxisfaelle.json');
const catalog = require('./courses.json');

module.exports = async function checkLearningPaths(context, origin) {
  const page = await context.newPage();
  try {
    await page.setViewportSize({width: 390, height: 844});
    await page.goto(origin + '/lernwege/#einstieg');
    const root = page.locator('#einstieg');
    const links = await root.locator('a[href^="/lernwege/"]').evaluateAll(items =>
      items.map(item => item.getAttribute('href')));
    assert.deepEqual(links.sort(), ways.map(way => '/lernwege/' + way.slug + '/').sort());
    const paths = ways.filter(way => cases.some(item => item.learning === way.slug));
    assert.ok(paths.length >= 3, 'Lernwege mit Praxisfall fehlen');
    assert.equal(await root.locator('.pfad').count(), paths.length);
    for (const way of paths) {
      const target = '#ziel-' + way.slug;
      const card = root.locator(target);
      await root.locator('nav a[href="' + target + '"]').press('Enter');
      await page.waitForURL(origin + '/lernwege/' + target);
      const sample = await card.locator('ol a').nth(1).getAttribute('href');
      const exercise = cases.find(item => item.learning === way.slug && '/praxis/' + item.slug + '/#aufgabe' === sample);
      assert.ok(exercise && way.courses.includes(exercise.course), way.slug);
      const course = catalog.find(item => item.slug === exercise.course);
      const courseLink = card.locator('.pfad-kurs');
      assert.equal(await courseLink.getAttribute('href'), '/kurse/' + course.slug + '/');
      assert.ok((await courseLink.innerText()).includes(course.title));
      assert.equal(await card.locator('ol a').first().getAttribute('href'), '/lernwege/' + way.slug + '/');
    }
    for (const [width, zoom] of [[1280, 100], [320, 100], [320, 200]]) {
      await page.setViewportSize({width, height: 800});
      await page.evaluate(async size => {
        document.documentElement.style.fontSize = size + '%';
        await document.fonts.ready;
      }, zoom);
      assert.ok(await root.locator('a:visible').evaluateAll(items => items.every(item => {
        const rect = item.getBoundingClientRect();
        return rect.height >= 44 && rect.left >= 0 && rect.right <= innerWidth + 1;
      })), 'Lernwege bei ' + width + ' px und ' + zoom + ' % Schrift');
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
  } finally {
    await page.close();
  }
};
