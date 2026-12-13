"use strict";
const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");
const { amount, price, match, csv } = require("../assets/belegabgleich.js");

const read = path => readFileSync(resolve(__dirname, "..", path), "utf8");
const html = read("werkzeuge/belegabgleich/index.html");
const source = read("assets/uebungen/bestellung-wareneingang-rechnung.csv").trim().split(/\r?\n/).slice(1);
const data = JSON.parse(html.match(/id="belegdaten">([^<]+)</)[1]);
assert(html.includes("connect-src 'none'"));
assert(!html.includes("analytics.js"));
assert.equal(source.length, 13);
assert.equal(source.filter(row => row === "Wareneingang;WE3/20;B80/20;6;").length, 2);
assert.deepEqual(source.filter(row => row.startsWith("Wareneingang;")).map(row => {
  const [, id, ref, quantity] = row.split(";");
  return [id, ref, amount(quantity)];
}), data.receipts);

const invoices = new Map();
for (const line of source) {
  const [type, , key, quantity, rate] = line.split(";");
  if (type === "Rechnung") invoices.set(key.split("/")[1], [amount(quantity), price(rate)]);
}
assert.equal(invoices.size, data.order.length);
const original = match(data, invoices, false);
assert.deepEqual(original.map(row => row.delivered), [8, 6, 4, null]);
assert.deepEqual(original.map(row => row.ok), [true, false, false, false]);
assert.equal(original.reduce((sum, row) => sum + row.quantity * row.charged, 0), 22000);
assert.equal(original.reduce((sum, row) => sum + row.ordered * row.rate, 0), 22000);
assert.match(original[1].results, /2 Stück mehr/);
assert.match(original[1].results, /1,00 € mehr/);
assert.match(original[2].results, /4,00 € mehr/);
assert.match(original[3].results, /B81\/40/);
assert(!original[3].results.includes("0 Stück"));
const more = match(data, invoices, true);
assert.equal(more[1].delivered, 8);
assert(!more[1].results.includes("Stück mehr"));
assert(more[1].results.includes("1,00 € mehr"));
assert.equal(data.receipts.length, 5);
invoices.set("30", [4, price("8.00")]);
assert(match(data, invoices, false)[2].ok);
invoices.set("20", [12, price("12,00")]);
assert.match(match(data, invoices, false)[1].results, /überschreitet die Bestellung um 2/);
const sheet = csv(original).trim().split("\r\n");
assert.equal(sheet.length, 5);
assert(sheet.every(row => row.split(";").length === 9));
assert(sheet[4].includes(";offen;"));
for (const invalid of ["", "-2", "0.5", "2e3", "=4", "100000", "1\n2"]) assert.equal(amount(invalid), null);
for (const invalid of ["1,001", "-2", "", "+3", "=99", "∞", "1000000", "1.000,10"]) assert.equal(price(invalid), null);
assert.equal(price("0,09"), 9);
assert.equal(price("1.2"), 120);
assert.equal(price("999999,99"), 99999999);
assert.equal(amount("0"), 0);
console.log("Belegabgleich · CSV, Beträge, Dublette, falsche Bestellnummer, Gegenprobe und Grenzwerte geprüft.");

async function browserCheck(base = process.env.KIP_PREVIEW) {
  const { chromium, webkit } = require("playwright-core");
  assert.match(base, /^http:\/\/127\.0\.0\.1:\d+$/);
  const engine = process.argv.includes("--webkit") ? webkit : chromium;
  const browser = await engine.launch(engine === chromium && process.platform === "darwin" ?
    {executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"} : {});
  try {
    const outgoing = [];
    for (const [width, height, js] of [[320, 640, true], [390, 844, true], [1280, 900, true], [320, 640, false]]) {
      const page = await browser.newPage({viewport: {width, height}, javaScriptEnabled: js});
      page.setDefaultTimeout(5000);
      await page.route("**/*", route => {
        const url = new URL(route.request().url());
        if (url.origin === base) return route.continue();
        outgoing.push(url.href);
        return route.abort();
      });
      if (js && process.argv.includes("--axe")) await page.addInitScript({path: require.resolve("axe-core/axe.min.js")});
      await page.goto(base + "/werkzeuge/belegabgleich/");
      const fit = async () => assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await fit();
      if (js) {
        await page.locator("[data-interactive] button[type=submit]").click();
        assert.match(await page.locator("[data-count]").textContent(), /3 von 4/);
        assert(await page.locator("#befund").isVisible());
        await fit();
        if (process.argv.includes("--axe")) {
          const errors = await page.evaluate(async () => (await window.axe.run(document,
            {runOnly:{type:"tag",values:["wcag2a","wcag2aa","wcag21a","wcag21aa"]}})).violations
            .map(v=>[v.id,v.nodes[0].target,v.nodes[0].failureSummary]));
          assert.deepEqual(errors, []);
        }
        const [file] = await Promise.all([page.waitForEvent("download"), page.locator("[data-export]").click()]);
        assert.equal(file.suggestedFilename(), "Differenzliste-B80.csv");
        assert.equal(readFileSync(await file.path(), "utf8"), csv(original));
        await page.locator("#nachtrag").check();
        assert(await page.locator("#befund").isHidden());
        await page.locator("[data-check]").click();
        assert.match(await page.locator('[data-pos="20"] .beleg-note').textContent(), /WE4\/20/);
        const rate = page.locator('[data-pos="30"] [data-rate]');
        await rate.fill("1,001");
        await page.locator("[data-check]").click();
        assert(await page.locator("#befund").isHidden());
        assert.equal(await rate.getAttribute("aria-invalid"), "true");
        await rate.fill("8,00");
        await page.locator("[data-check]").click();
        assert.match(await page.locator("[data-count]").textContent(), /2 von 4/);
        await page.locator("button[type=reset]").click();
        assert(!(await page.locator("#nachtrag").isChecked()));
        assert.equal(await rate.inputValue(), "12,00");
        await page.locator("#muster summary").click();
        await page.locator(".beleg-solution").waitFor({state:"visible"});
      } else {
        assert(await page.locator("[data-interactive]").isHidden());
        await page.locator(".beleg-solution").waitFor({state:"visible"});
        assert(await page.locator(".beleg-hero [download]").isVisible());
      }
      await fit();
      console.log(engine.name(), width, js ? "Interaktion und CSV-Download" : "Ohne Skript", "geprüft.");
      await page.close();
    }
    assert.deepEqual(outgoing, []);
  } finally {
    await browser.close();
  }
}
module.exports = browserCheck;
if (require.main === module && process.argv.includes("--browser")) browserCheck().catch(error => { console.error(error); process.exitCode = 1; });
