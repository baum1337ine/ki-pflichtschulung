const assert = require('node:assert/strict');
const trials = require('./fallproben.json');
const guides = require('./ratgeberproben.json');

module.exports = async function checkExercises(context, origin) {
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.setDefaultTimeout(9000);
  const open = async path => {
    await page.goto(origin + path);
    await page.evaluate(() => document.fonts.ready);
    await fits();
  };
  const fits = async () => {
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
      'Überlauf auf ' + page.url());
  };
  const quiz = page.locator('#selbst-pruefen');
  const lab = page.locator('#falllabor');
  const output = lab.locator('[role=status]');
  const check = async (deck, index) => {
    const task = deck[index];
    const pick = async n => {
      const choice = quiz.locator('[data-antwort="' + n + '"]');
      await choice.press('Enter');
      assert.ok((await quiz.innerText()).includes(task.choices[n].feedback));
      assert.equal(await quiz.getAttribute('data-status'), task.correct === n ? 'richtig' : 'falsch');
    };
    await pick((task.correct + 1) % 3);
    await pick(task.correct);
    await fits();
  };
  const toggle = async n => lab.locator('input').nth(n).click();
  const choose = async (i, index) => lab.locator('select').nth(i).selectOption({index});
  const success = async () => {
    assert.equal(await output.evaluate(node => node.classList.contains('stimmt')), true, page.url());
    await fits();
  };
  try {
    await page.setViewportSize({width:320, height:640});
    await open('/artikel/');
    const field = page.locator('#wissen-suche');
    await field.fill('NotebookLM');
    assert.ok(await page.locator('.knowledge-section li:visible').count());
    await field.fill('keinErgebnis993');
    assert.match(await page.locator('.wissenssuche [role=status]').innerText(), /Kein Treffer/);
    await field.press('Escape');
    assert.equal(await field.inputValue(), '');
    await page.locator('.knowledge-intro a[href="#quellen"]').click();
    await page.locator('#quellen a[href*="notebooklm-quellen-pruefen"]').first().click();
    await page.locator('.probe-weg').click();
    await check(guides['notebooklm-quellen-pruefen'], 0);
    await open('/praxis/');
    const start = page.locator('[data-fall]').first();
    await start.press('Enter');
    const deck = trials[await start.getAttribute('data-fall')];
    await check(deck, 0);
    await quiz.locator('[data-weiter]').press('Enter');
    await check(deck, 1);
    await page.keyboard.press('Escape');
    assert.ok(await start.evaluate(el => el === document.activeElement));
    await open('/praxis/csv-monatsbericht-nachrechnen/#falllabor');
    await toggle(0); await toggle(1); await toggle(5);
    await success();
    assert.match(await output.innerText(), /260,00/);
    await toggle(3);
    assert.match(await output.innerText(), /Summe offen/);
    await lab.getByRole('button', {name:'Noch einmal'}).click();
    assert.equal(await lab.locator('input:checked').count(), 0);
    await open('/praxis/pdf-monatsbericht-anhand-csv-pruefen/');
    await toggle(0); await toggle(1); await toggle(2);
    assert.match(await output.innerText(), /bereits enthalten/);
    await toggle(0);
    await success();
    assert.match(await output.innerText(), /100,00/);
    await open('/praxis/lieferantenangebote-auf-100-stueck-umrechnen/');
    await toggle(0); await toggle(1);
    await success();
    assert.match(await output.innerText(), /166,60/);
    await open('/praxis/ki-generierten-python-csv-import-pruefen/');
    await toggle(0); await toggle(1);
    assert.match(await output.innerText(), /C3/);
    await toggle(1);
    await success();
    assert.equal(await lab.locator('tbody tr').last().locator('td').last().textContent(), 'leer');
    await open('/praxis/ki-einsatz-freigabe-pruefen/');
    await choose(0,1); await choose(1,2); await choose(2,3);
    await success();
    await open('/praxis/ki-antworten-mit-fundstellen-pruefen/');
    await choose(0,2); await choose(1,1); await choose(2,2);
    await success();
    assert.match(await output.innerText(), /15:30 Uhr · Raum A · B2/);
    await open('/kurse/ki-im-finanzteam-plan-ist-forecast-und-anomalien/');
    const plan = page.locator('.schrittplan').first();
    await plan.locator('input').first().check();
    assert.equal(await plan.locator('progress').evaluate(el => el.value), 1);
    await plan.locator('summary').click();
    await plan.locator('textarea').fill('Mein Testentwurf');
    await plan.getByRole('button',{name:'Häkchen entfernen'}).click();
    assert.equal(await plan.locator('textarea').inputValue(), 'Mein Testentwurf');
    const file = page.waitForEvent('download');
    await plan.locator('button').first().click();
    const download = await file;
    const contents = await require('node:fs/promises').readFile(await download.path(), 'utf8');
    assert.ok(contents.includes('Mein Testentwurf') && contents.includes('#mitmachbeispiel'));
    assert.equal(await plan.locator('progress').evaluate(el => el.value), 0);
    await fits();
    assert.deepEqual(errors, []);
    console.log('Wissenssuche, Kurztests, sechs interaktive Fälle und lokaler Lösungsentwurf geprüft.');
  } finally {
    await page.close();
  }
};
