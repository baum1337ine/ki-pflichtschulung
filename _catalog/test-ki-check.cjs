const assert = require('node:assert/strict');

module.exports = async function checkQuestions(context, origin) {
  const page = await context.newPage();
  const card = page.locator('#ki-check');
  const feedback = card.locator('.feedback');
  const indicator = card.locator('.fall-seiten span');
  const cases = [['menge', 0, /roter Ordner/], ['beschluss', 1, /Vorschlag/], ['anteil', 0, /30 Eingeladenen/]];
  async function checkFit(label, width) {
    const problems = await card.evaluate((el, expected) => {
      const result = [];
      const r = el.getBoundingClientRect();
      if (innerWidth !== expected || r.left < 0 || r.right > innerWidth + 1 || el.scrollWidth > el.clientWidth + 1) {
        result.push({viewport: innerWidth, left: r.left, right: r.right, scroll: el.scrollWidth, client: el.clientWidth});
      }
      for (const item of el.querySelectorAll('a,button')) {
        const b = item.getBoundingClientRect();
        if (b.width && (b.width < 44 || b.height < 44 || b.left < 0 || b.right > innerWidth + 1)) {
          result.push({control: item.getAttribute('aria-label') || item.textContent.trim(),
            left: b.left, right: b.right, width: b.width, height: b.height, viewport: innerWidth});
        }
      }
      return result;
    }, width);
    assert.deepEqual(problems, [], label + ' bei ' + width + ' px · ' + JSON.stringify(problems));
  }
  try {
    await page.emulateMedia({reducedMotion: 'reduce'});
    await page.goto(origin + '/#ki-check');
    const options = card.locator('.fall-wahl button');
    await options.first().press('ArrowDown');
    assert.equal(await indicator.innerText(), '2 / 3');
    assert.equal(await options.nth(1).getAttribute('aria-pressed'), 'true');
    assert.ok(await options.nth(1).evaluate(el => el === document.activeElement));
    await options.nth(1).press('End');
    assert.equal(await indicator.innerText(), '3 / 3');
    await options.last().press('Home');
    assert.equal(await indicator.innerText(), '1 / 3');
    await card.getByRole('button', {name: 'Vorherige Aufgabe'}).press('Enter');
    assert.equal(await indicator.innerText(), '3 / 3');
    await card.getByRole('button', {name: 'Nächste Aufgabe'}).press('Enter');
    for (const [width, zoom, correct] of [[390, 100, true], [320, 200, false], [1280, 100, true]]) {
      await page.setViewportSize({width, height: 680});
      // Beim Wechsel von 200 % auf Desktop erst den neuen Viewport und den
      // Schriftwechsel abwarten. Die Geometrie danach genau einmal beurteilen.
      await page.waitForFunction(w => innerWidth === w, width);
      await page.evaluate(async z => {
        document.documentElement.style.fontSize = z + '%';
        await new Promise(requestAnimationFrame);
        await document.fonts.ready;
        await new Promise(requestAnimationFrame);
      }, zoom);
      for (const [i, [anchor, choice, text]] of cases.entries()) {
        assert.equal(await indicator.innerText(), (i + 1) + ' / 3');
        assert.equal(await card.locator('.fall:visible').count(), 1);
        assert.equal(await card.locator('.fall-wahl [aria-pressed=true]').count(), 1);
        assert.equal(await options.nth(i).getAttribute('aria-pressed'), 'true');
        await checkFit('Aufgabe ' + anchor, width);
        await card.locator('[data-wahl="' + (correct ? choice : 1 - choice) + '"]').press('Enter');
        assert.equal(await feedback.getAttribute('data-correct'), String(correct));
        assert.ok(await feedback.locator('h3:focus').isVisible());
        assert.match(await feedback.locator('p').innerText(), text);
        assert.equal(await feedback.locator('a').evaluate(a => a.href),
          origin + '/unterrichtsmaterial/arbeitsblaetter/#' + anchor);
        await checkFit('Lösung ' + anchor, width);
        await feedback.locator('button').press('Enter');
        assert.ok(await card.locator('.fall h3:focus').isVisible());
      }
    }
    assert.equal(await indicator.innerText(), '1 / 3');
    await options.last().click();
    assert.match(await card.locator('.fall:visible h3').innerText(), /Schulung/);
    await options.first().click();
    await card.locator('[data-wahl="0"]').click();
    await feedback.locator('a').click();
    await page.locator('#menge').waitFor({state: 'attached'});
  } finally {
    await page.close();
  }
};
