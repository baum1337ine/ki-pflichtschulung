const assert = require('node:assert/strict');
const {chromium, webkit} = require('playwright');

const preview = process.env.KIP_PREVIEW || 'http://127.0.0.1:8765';
const origin = 'https://ki-pflichtschulung.online';
const runtime = process.argv.includes('--webkit') ? webkit : chromium;

async function checkBrowser() {
  const browser = await runtime.launch();
  try {
    const context = await browser.newContext({viewport: {width: 360, height: 800}});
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

    await page.goto(origin + '/');
    await page.getByRole('button', {name: 'Ablehnen'}).click();
    const launch = page.locator('#kurs .resource-card').filter({hasText: 'Excel-Listen abgleichen'});
    await launch.getByRole('link', {name: 'Kostenlose Arbeitsprobe starten'}).click();
    await page.waitForURL(/excel-listen-fuehrende-nullen-abgleichen\/#aufgabe$/);
    assert.equal(await page.getByRole('heading', {name: 'Prüfprotokoll für Excel und KI-Ausgaben'}).count(), 1);
    assert.match(await page.locator('[data-cta-position="practice_end"]').getAttribute('href'),
      /^https:\/\/www\.udemy\.com\/course\/mit-chatgpt-zwei-datenlisten-abgleichen\/\?referralCode=/);
    await page.goBack();
    await page.getByRole('link', {name: 'Passenden Kurs finden'}).click();
    await page.locator('#kurswahl-aufgabe').selectOption('listen-abgleichen');
    await page.getByRole('button', {name: 'Kurse vorschlagen'}).click();
    assert.match(await page.locator('#kurswahl-status').innerText(), /passend zu deiner Auswahl/);
    assert.match(await page.locator('#kurswahl-vorschlaege').innerText(), /Minuten Video/);
    assert.match(await page.locator('#kurswahl-vorschlaege li').first().innerText(), /zwei Inventurlisten/);
    assert.match(await page.locator('#kurswahl-vorschlaege li a').first().getAttribute('href'), /mit-chatgpt-zwei-datenlisten-abgleichen/);
    assert.equal(await page.locator('#kurswahl-ergebnis').evaluate(node => node === document.activeElement), true);

    const search = page.getByRole('searchbox', {name: 'Kurs suchen'});
    const lastCourse = require('./courses.json').at(-1);
    const lastCard = page.locator(`#kursliste .course-card[data-course="${lastCourse.slug}"]`);
    const extra = page.getByRole('button', {name: /Weitere \d+ Kurse anzeigen/});
    assert.ok(await extra.isVisible());
    await search.fill(lastCourse.title);
    await lastCard.waitFor({state: 'visible'});
    await search.fill('NotebokLM');
    assert.match(await page.locator('#kursanzahl').innerText(), /ähnliche.*Treffer/);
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
    assert.match(await page.locator('.compare-requirements').nth(1).innerText(), /unabhängigen Kontrollrechnung/);
    assert.ok((await page.locator('#vergleich-liste a[data-udemy-course]').first().getAttribute('href')).includes('?referralCode='));
    await page.locator('#vergleich-liste th a').first().click();
    const booking = page.locator('a[data-cta-position="hero"]');
    assert.match(await booking.getAttribute('href'), /^https:\/\/www\.udemy\.com\/course\/[^/]+\/\?referralCode=[-\w]+$/);
    await page.getByRole('link', {name: 'Arbeitsprobe starten', exact: true}).click();
    assert.match(page.url(), /#praxisbeispiel$/);
    assert.equal(requests.length, 0);

    await page.getByRole('link', {name: 'Lernwege', exact: true}).click();
    await page.getByRole('link', {name: 'Tabellen prüfen', exact: true}).click();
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
    await page.getByRole('link', {name: 'Zwei Excel-Listen mit uneinheitlichen IDs abgleichen', exact: true}).click();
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
    const workbookResponse = await context.request.get(preview + '/assets/uebungen/Excel-Listenabgleich.xlsx');
    assert.ok(workbookResponse.ok());
    assert.equal((await workbookResponse.body()).subarray(0, 4).toString('hex'), '504b0304');
    await page.getByText('Arbeitsprobe teilen', {exact: true}).click();
    await page.getByRole('button', {name: 'Link kopieren', exact: true}).click();
    await page.getByText('Link kopiert.', {exact: true}).waitFor();
    assert.equal(await page.evaluate(() => window.copiedForTest),
      origin + '/praxis/excel-listen-fuehrende-nullen-abgleichen/#aufgabe');
    await page.getByRole('link', {name: 'Zur Musterlösung', exact: true}).click();
    await page.waitForURL(/#loesung$/);
    assert.match(await page.getByRole('row', {name: /0042/}).innerText(), /jeweils 8/);
    assert.match(await page.getByRole('row', {name: /7A/}).innerText(), /Offen, zwei Lieferzeilen/);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    await page.getByRole('link', {name: 'Passenden Udemy-Kurs ansehen', exact: true}).click();
    await page.waitForURL(/\/kurse\/mit-chatgpt-zwei-datenlisten-abgleichen\/$/);
    assert.match(await page.locator('a[data-cta-position="hero"]').getAttribute('href'), /referralCode=/);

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

    const plain = await browser.newContext({javaScriptEnabled: false});
    const withoutScripts = await plain.newPage();
    await withoutScripts.goto(preview + '/kurse/');
    await withoutScripts.getByRole('link', {name: 'Nächste Kursseite'}).click();
    assert.equal(await withoutScripts.getByRole('heading', {name: 'KI-Kurskatalog · Seite 2', exact: true}).count(), 1);
    assert.ok(await withoutScripts.locator('.course-card h2 a').count());
    await withoutScripts.goto(preview + '/lernwege/daten-pruefen/');
    assert.equal(await withoutScripts.getByText('Musterlösung ansehen', {exact: true}).isVisible(), true);
    assert.equal(await withoutScripts.getByRole('link', {name: 'Übungsdaten zum Listenabgleich (CSV)'}).isVisible(), true);
    await withoutScripts.goto(preview + '/kurse/vergleichen/');
    assert.match(await withoutScripts.locator('.compare-requirements').first().innerText(), /Google-Konto mit Zugriff/);
    await withoutScripts.goto(preview + '/praxis/csv-monatsbericht-nachrechnen/');
    assert.match(await withoutScripts.getByRole('row', {name: /Summe 260,00/}).innerText(), /260,00/);
    assert.equal(await withoutScripts.getByRole('link', {name: 'Sechs Belege als CSV laden', exact: true}).isVisible(), true);
    console.log('Kurssuche, Vergleich, Empfehlungslink, Quiz, Einwilligung und schmale Ansicht geprüft.');
  } finally {
    await browser.close();
  }
}

checkBrowser().catch(error => { console.error(error); process.exitCode = 1; });
