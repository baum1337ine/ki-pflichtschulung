const assert = require('node:assert/strict');

module.exports = async function checkQuestions(context, origin) {
  const page = await context.newPage();
  const card = page.locator('#ki-check');
  const feedback = card.locator('.feedback');
  const indicator = card.locator('.fall-seiten span');
  const cases = [['menge', 0, /roter Ordner/], ['beschluss', 1, /Vorschlag/], ['anteil', 0, /30 Eingeladenen/]];
  const fits = () => card.evaluate(el => {
    const r = el.getBoundingClientRect();
    return r.left >= 0 && r.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1 &&
      [...el.querySelectorAll('a,button')].every(item => {
        const b = item.getBoundingClientRect();
        return !b.width || (b.width >= 44 && b.height >= 44 && b.left >= 0 && b.right <= innerWidth + 1);
      });
  });
  try {
    await page.emulateMedia({reducedMotion: 'reduce'});
    await page.goto(origin + '/#ki-check');
    await card.getByRole('button', {name: 'Vorherige Aufgabe'}).press('Enter');
    assert.equal(await indicator.innerText(), '3 / 3');
    await card.getByRole('button', {name: 'Nächste Aufgabe'}).press('Enter');
    for (const [width, zoom, correct] of [[390, 100, true], [320, 200, false], [1280, 100, true]]) {
      await page.setViewportSize({width, height: 680});
      await page.evaluate(async z => {
        document.documentElement.style.fontSize = z + '%';
        await document.fonts.ready;
      }, zoom);
      for (const [i, [anchor, choice, text]] of cases.entries()) {
        assert.equal(await indicator.innerText(), (i + 1) + ' / 3');
        assert.equal(await card.locator('.fall:visible').count(), 1);
        assert.ok(await fits(), 'Aufgabe ' + anchor + ' bei ' + width);
        await card.locator('[data-wahl="' + (correct ? choice : 1 - choice) + '"]').press('Enter');
        assert.equal(await feedback.getAttribute('data-correct'), String(correct));
        assert.ok(await feedback.locator('h3:focus').isVisible());
        assert.match(await feedback.locator('p').innerText(), text);
        assert.equal(await feedback.locator('a').evaluate(a => a.href),
          origin + '/unterrichtsmaterial/arbeitsblaetter/#' + anchor);
        assert.ok(await fits(), 'Lösung ' + anchor + ' bei ' + width);
        await feedback.locator('button').press('Enter');
        assert.ok(await card.locator('.fall h3:focus').isVisible());
      }
    }
    assert.equal(await indicator.innerText(), '1 / 3');
    await card.locator('[data-wahl="0"]').click();
    await feedback.locator('a').click();
    await page.locator('#menge').waitFor({state: 'attached'});
  } finally {
    await page.close();
  }
};
