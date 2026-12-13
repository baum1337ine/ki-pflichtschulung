"use strict";
const assert = require("node:assert/strict");

async function browserCheck(base = process.env.KIP_PREVIEW) {
  assert.match(base, /^http:\/\/127\.0\.0\.1:\d+$/);
  const {chromium, webkit} = require("playwright-core");
  const engine = process.argv.includes("--webkit") ? webkit : chromium;
  const browser = await engine.launch(engine === chromium && process.platform === "darwin"
    ? {executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"} : {});
  const errors = [];
  try {
    for (const js of [true, false]) {
      const page = await browser.newPage({viewport: {width: 320, height: 690}, javaScriptEnabled: js});
      page.setDefaultTimeout(5000);
      page.on("pageerror", error => errors.push(error.message));
      await page.route("**/*", route => {
        const url = new URL(route.request().url());
        if (url.origin === base && !url.href.includes("analytics")) return route.continue();
        errors.push(url.href);
        return route.abort();
      });
      if (js && process.argv.includes("--axe")) await page.addInitScript({path: require.resolve("axe-core/axe.min.js")});
      const html = await (await page.goto(base + "/werkzeuge/prueflabor/")).text();
      assert(html.includes("connect-src 'none'") && !html.includes("analytics.js"));
      assert.equal(await page.locator("h1").count(), 1);
      assert.equal(await page.locator(".pl-menu a").count(), 5);
      for (const id of ["daten", "quellen", "prompt", "profil", "rechnung"]) {
        assert(await page.locator('#' + id + ' details').isVisible());
        assert.equal(await page.locator('#' + id + ' [data-check]').isVisible(), js);
      }
      const fit = async () => {
        for (const width of [320, 390, 1280]) {
          await page.setViewportSize({width, height: 810});
          assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), "Breite " + width);
        }
      };
      if (!js) {
        await page.locator("#rechnung summary").click();
        assert.match(await page.locator("#rechnung .pl-solution").innerText(), /24 € zu viel/);
        await fit();
        await page.close();
        continue;
      }
      const checked = async id => {
        await page.locator("#" + id + " [data-check]").click();
        return page.locator("#" + id + " .pl-result").textContent();
      };
      const select = async (id, answers) => {
        const fields = page.locator("#" + id + " select");
        for (const [i, value] of answers.entries()) await fields.nth(i).selectOption(value);
      };

      const sample = await checked("daten");
      for (const check of ["6 Datenzeilen mit je 3 Spalten", "Leere Felder · 2",
        "Vollständige Wiederholungen · 1", "Wiederholte Kennungen · 2", "führender Null · 5"]) {
        assert(sample.includes(check), check);
      }
      const input = page.locator("#daten textarea");
      await input.fill("ID;B\n1;2;3");
      assert.equal(await page.locator("#daten .pl-result").textContent(), "");
      await checked("daten");
      assert.match(await page.locator("#daten .pl-error").textContent(), /Zeile 2.*Spaltenzahl/);
      await input.fill('ID,Text\n001,"A,B"\n1,<b>PRIVAT</b>');
      await select("daten", ["comma"]);
      const clean = await checked("daten");
      assert(clean.includes("Wiederholte Kennungen · 0") && clean.includes("führender Null · 1"));
      assert(!clean.includes("PRIVAT"));
      await page.locator("#daten [data-reset]").click();
      assert.equal(await checked("daten"), sample);
      await checked("quellen");
      assert.equal(await page.locator("#quellen select").first().getAttribute("aria-invalid"), "true");
      await select("quellen", ["belegt", "widerspruch", "offen", "belegt"]);
      assert.match(await checked("quellen"), /4 von 4 richtig/);
      await select("quellen", ["offen"]);
      assert.match(await checked("quellen"), /3 von 4 richtig/);
      assert.match(await checked("prompt"), /3 von 4/);
      await page.locator("#prompt textarea").fill("Prüfe das Protokoll als Liste. Markiere fehlende Angaben als offen.");
      assert.match(await checked("prompt"), /4 von 4/);
      await page.locator("#prompt textarea").fill("Tabellenkalkulation");
      assert.match(await checked("prompt"), /0 von 4/);
      await select("profil", ["2", "1", "0", "1"]);
      await checked("profil");
      const recommendations = () => page.locator("#profil .pl-result a").evaluateAll(items => items.map(el => el.getAttribute("href")));
      assert.deepEqual(await recommendations(), ["#prompt", "#quellen"]);
      await select("profil", ["2", "2", "2", "2"]);
      await checked("profil");
      assert.deepEqual(await recommendations(), ["/praxis/pdf-monatsbericht-anhand-csv-pruefen/"]);
      await select("rechnung", ["menge", "preis", "passt", "doppelt"]);
      assert.match(await checked("rechnung"), /4 von 4 richtig.*66 €.*90 €.*24 €/);
      await fit();
      assert(!page.url().includes("?"));
      if (process.argv.includes("--axe")) {
        const issues = await page.evaluate(async () => (await window.axe.run("main", {
          runOnly: {type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]},
        })).violations.map(item => [item.id, item.nodes[0].target, item.nodes[0].failureSummary]));
        assert.deepEqual(issues, []);
      }
      await page.close();
    }
    assert.deepEqual(errors, []);
    console.log("Prüflabor OK", engine.name(), "5 Übungen, mit und ohne JavaScript");
  } finally {
    await browser.close();
  }
}
module.exports = browserCheck;
if (require.main === module) browserCheck().catch(err => {console.error(err); process.exitCode = 1;});
