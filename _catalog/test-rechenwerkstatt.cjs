"use strict";
const assert = require("node:assert/strict");
const { readValue, zeit, kosten, lernplan, modellvergleich, formelcheck } = require("../assets/rechenwerkstatt.js");

for (const invalid of ["", "-1", "1,2", "1.5", "1e2", "1001", "1 000", "1.000", "1\n2"]) {
  assert.equal(readValue(invalid, 0, 1000, false), null);
}
for (const invalid of ["1.333", "1,2.0", "-0,01", "100000,01", "1.000,10", "1e2", "=5"]) {
  assert.equal(readValue(invalid, 0, 100000, true), null);
}
assert.equal(readValue(" 8,09 ", 0, 100000, true), 809);
assert.equal(readValue("8.1", 0, 100000, true), 810);
assert.equal(readValue("0", 1, 100000, false), null);
const times = { count: 10, manual: 30, assisted: 12, review: 6 };
assert.match(zeit(times).title, /^2 Stunden gespart/);
assert.match(zeit({ ...times, review: 18 }).title, /Gleicher Zeitaufwand/);
assert.match(zeit({ ...times, review: 24 }).title, /^1 Stunde mehr/);
const prices = { requests: 1500, baseA: 800, baseB: 2300, rateA: 900, rateB: 300 };
assert.deepEqual(kosten(prices).bars.map(b => b[1]), [2150, 2750]);
assert.match(kosten({ ...prices, requests: 2500 }).title, /gleich/);
assert.match(kosten({ ...prices, requests: 2501 }).title, /Tarif B/);
assert.deepEqual(kosten({ ...prices, requests: 0 }).bars.map(b => b[1]), [800, 2300]);
assert.equal(kosten({ ...prices, requests: 500, rateA: 1 }).bars[0][1], 801);
assert.match(lernplan({ weeks: 4, sessions: 3, minutes: 30 }).title, /12 Termine mit insgesamt 6 Stunden/);
for (let minutes = 5; minutes <= 480; minutes++) {
  const plan = lernplan({ weeks: 1, sessions: 1, minutes });
  assert.equal(plan.bars.reduce((sum, [, n]) => sum + n, 0), minutes);
  assert(plan.bars.every(([, n]) => n > 0 && Number.isInteger(n)));
}
const ratings = { qualityWeight: 6, speedWeight: 2, costWeight: 2,
  qualityA: 5, speedA: 3, costA: 3, qualityB: 4, speedB: 4, costB: 4 };
assert.deepEqual(modellvergleich(ratings).bars.map(b => b[1]), [4.2, 4]);
assert.match(modellvergleich({ ...ratings, qualityWeight: 4 }).title, /Gleichstand/);
assert.match(modellvergleich({ ...ratings, qualityWeight: 0 }).title, /Modell B/);
assert(modellvergleich({ ...ratings, qualityWeight: 0, speedWeight: 0, costWeight: 0 }).error);
for (const formula of ['=WENN(A2>0;"Ja";"Nein")', '=SUMME(A1;ABS(B2))', '=WENN(A1;"#REF!";"("")")',
  "='Alex'' Tabelle (1'!B2", '=1+2', '=")"', '=A1*10%']) {
  assert(!formelcheck({ formula }).error, formula);
}
for (const [formula, issue] of [
  ["", /Gleichheitszeichen/], ["=", /Ausdruck/], ["SUMME(A1)", /Gleichheitszeichen/],
  ["=SUMME(A1", /schließende/], ["=)(", /öffnende/], ['="(', /doppelte/], ["='Test", /einfache/],
  ["=#bezug!+1", /Zellbezug/], ["=#REF!", /Zellbezug/], ["=A1+", /unvollständig/], ["=".repeat(4097), /4.096/],
]) assert.match(formelcheck({ formula }).error, issue, formula);
console.log("Rechenwerkstatt · Zeit, Centbeträge, Wochenplan, Gewichtung und Formeltexte geprüft.");

async function browserCheck(base = process.env.KIP_PREVIEW) {
  const { chromium, webkit } = require("playwright-core");
  assert.match(base, /^http:\/\/127\.0\.0\.1:\d+$/);
  const engine = process.argv.includes("--webkit") ? webkit : chromium;
  const browser = await engine.launch(engine === chromium && process.platform === "darwin" ?
    { executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" } : {});
  try {
    const errors = [];
    for (const [width, height, js] of [[320, 640, true], [390, 844, true], [1280, 900, true], [320, 640, false]]) {
      const page = await browser.newPage({ viewport: { width, height }, javaScriptEnabled: js });
      page.setDefaultTimeout(5000);
      page.on("pageerror", err => errors.push(err.message));
      await page.route("**/*", route => {
        if (new URL(route.request().url()).origin === base) return route.continue();
        errors.push(route.request().url());
        return route.abort();
      });
      if (js && process.argv.includes("--axe")) await page.addInitScript({ path: require.resolve("axe-core/axe.min.js") });
      await page.goto(base + "/werkzeuge/rechenwerkstatt/");
      const html = await page.content();
      assert(html.includes("connect-src 'none'"));
      assert(!html.includes("analytics.js"));
      const fit = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await fit();
      const field = key => page.locator('[data-key="' + key + '"]');
      const result = id => page.locator("#" + id + "-ergebnis strong").textContent();
      assert.equal(await page.locator(".rw-block").count(), 5);
      assert.equal(await page.locator(".rw-menu a").count(), 5);
      if (js) {
        await page.locator('.rw-menu a[href="#zeit"]').click();
        assert(page.url().endsWith("#zeit"));
        await field("review").fill("24");
        assert.match(await result("zeit"), /1 Stunde mehr/);
        await field("manual").fill("");
        assert.equal(await field("manual").getAttribute("aria-invalid"), "true");
        assert.equal(await page.locator("#zeit progress").count(), 0);
        await page.locator("#zeit .rw-reset").click();
        assert.match(await result("zeit"), /2 Stunden gespart/);
        await field("requests").fill("2500");
        assert.match(await result("kosten"), /gleich/);
        await field("baseA").fill("8,01");
        assert.match(await result("kosten"), /Tarif B ist 0,01/);
        await field("minutes").fill("5");
        assert.match(await result("lernplan"), /1 Stunde$/);
        for (const key of ["qualityWeight", "speedWeight", "costWeight"]) await field(key).fill("0");
        assert.match(await result("modellvergleich"), /mindestens/);
        await field("speedWeight").fill("1");
        assert.match(await result("modellvergleich"), /Modell B/);
        const formula = field("formula");
        assert.match(await result("formelcheck"), /schließende/);
        await formula.fill(await formula.inputValue() + ")");
        assert.match(await result("formelcheck"), /Keine der geprüften/);
        await formula.fill('="<b>nur-text-123</b>"');
        assert.equal(await page.locator("#formelcheck-ergebnis b").count(), 0);
        assert(page.url().endsWith("#zeit"));
        assert(!(await page.evaluate(() => JSON.stringify([localStorage, sessionStorage]))).includes("nur-text-123"));
        await page.locator("#formelcheck .rw-reset").click();
        assert.match(await result("formelcheck"), /schließende/);
        if (process.argv.includes("--axe")) {
          const issues = await page.evaluate(async () => (await window.axe.run(document,
            { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] } })).violations
            .map(v => [v.id, v.nodes[0].target, v.nodes[0].failureSummary]));
          assert.deepEqual(issues, []);
        }
      } else {
        assert(await field("manual").isDisabled());
        assert(await page.locator("#zeit .rw-reset").isHidden());
        assert.match(await result("zeit"), /2 Stunden gespart/);
        assert.equal(await page.locator(".rw-output [role=status] p").count(), 5);
      }
      await fit();
      console.log(engine.name(), width, js ? "Fünf Werkzeuge mit Eingaben geprüft." : "Fünf Beispiele ohne Skript geprüft.");
      await page.close();
    }
    assert.deepEqual(errors, []);
  } finally {
    await browser.close();
  }
}
module.exports = browserCheck;
if (require.main === module && process.argv.includes("--browser")) browserCheck().catch(error => { console.error(error); process.exitCode = 1; });
