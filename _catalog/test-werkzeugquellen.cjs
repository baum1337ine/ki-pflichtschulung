"use strict";
const assert = require("node:assert/strict");
const {readdirSync} = require("node:fs");
const {resolve} = require("node:path");

const exercises = {
  rechenwerkstatt: ["zeit", "kosten", "lernplan", "modellvergleich", "formelcheck"],
  prueflabor: ["daten", "quellen", "prompt", "profil", "rechnung"],
};

async function exerciseCheck(page, base, slug, path, canonical) {
  const section = page.locator(".werkzeugquelle");
  const ids = exercises[slug];
  const picker = section.locator("[data-wq-picker]");
  const source = section.locator("[data-wq-source]");
  const privateField = page.locator(slug === "prueflabor" ? "#prompt textarea" : "#formelcheck textarea");
  const manual = section.locator("[data-wq-manual]");
  const title = await page.locator("h1").innerText();
  async function checkTarget(id) {
    const hash = id ? "#" + id : "";
    // Obtain titles from the displayed headings, independently of the selector data.
    const expected = id ? await page.locator(hash + " h2").evaluate(el => {
      const copy = el.cloneNode(true);
      copy.querySelector('[aria-hidden="true"]').remove();
      return copy.textContent.trim();
    }) : title;
    await page.waitForFunction(expected => document.querySelector("[data-wq-picker]").value === expected, hash);
    assert.equal(await section.locator("[data-wq-link]").getAttribute("href"), path + hash);
    assert.equal(await source.locator("cite").textContent(), expected);
    await section.locator('[data-wq-copy="link"]').press("Enter");
    assert.equal(await page.evaluate(() => window.copied), canonical + hash);
    await section.locator('[data-wq-copy="source"]').press("Enter");
    const copied = await page.evaluate(() => window.copied);
    const stop = /[.?!]$/.test(expected) ? "" : ".";
    assert(copied.startsWith("Dominik Schuller. " + expected + stop + " KI-Pflichtschulung. " + canonical + hash + " · Abgerufen am "), copied);
    assert(!copied.includes("PRIVAT"));
    assert.match(copied, /\d{4}\.$/);
  }
  await page.setViewportSize({width: 320, height: 750});
  await page.goto(base + path + "?utm_source=PRIVAT#" + ids[0]);
  assert.equal(await picker.locator("option").count(), ids.length + 1);
  await privateField.fill("PRIVAT");
  for (const id of ids) {
    await page.evaluate(id => { location.hash = id; }, id);
    await checkTarget(id);
  }
  await page.evaluate(() => { location.hash = "#PRIVAT"; });
  await checkTarget("");
  for (const id of ids) {
    await picker.selectOption("#" + id);
    await checkTarget(id);
  }
  assert.equal(await privateField.inputValue(), "PRIVAT");
  assert(await section.evaluate(el => el.scrollWidth <= el.clientWidth + 1));
  await page.evaluate(() => { window.denyCopy = true; });
  await section.locator('[data-wq-copy="source"]').click();
  assert.equal(await manual.inputValue(), await source.textContent());
  await picker.selectOption("");
  assert(await manual.isHidden());
  assert.equal(await manual.inputValue(), "");
  await page.goto(base + path + "?session=PRIVAT#" + ids[0] + "?q=PRIVAT");
  await checkTarget("");
}

async function browserCheck(base = process.env.KIP_PREVIEW) {
  assert.match(base, /^http:\/\/127\.0\.0\.1:\d+$/);
  const {chromium, webkit} = require("playwright-core");
  const engine = process.argv.includes("--webkit") ? webkit : chromium;
  const browser = await engine.launch(engine === chromium && process.platform === "darwin"
    ? {executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"} : {});
  const anchors = {"csv-abgleich": "#beispiel", belegabgleich: "#abgleich",
    "n8n-wiederanlauf": "#form", projektuebergabe: "#demo"};
  const slugs = readdirSync(resolve(__dirname, "../werkzeuge"), {withFileTypes: true})
    .filter(entry => entry.isDirectory()).map(entry => entry.name);
  for (const slug of Object.keys({...anchors, ...exercises})) assert(slugs.includes(slug), slug);
  const errors = [];
  try {
    const context = await browser.newContext({viewport: {width: 390, height: 820}});
    await context.route("**/*", route => {
      const url = new URL(route.request().url());
      if (url.origin === base && !url.pathname.includes("analytics")) return route.continue();
      errors.push(url.href);
      return route.abort();
    });
    await context.addInitScript(() => {
      Object.defineProperty(navigator, "clipboard", {value: {async writeText(value) {
        if (window.denyCopy) throw new Error("blocked");
        window.copied = value;
      }}});
    });
    for (const slug of slugs) {
      const page = await context.newPage();
      page.setDefaultTimeout(5000);
      page.on("pageerror", err => errors.push(slug + " " + err.message));
      const path = "/werkzeuge/" + slug + "/";
      const canonical = "https://ki-pflichtschulung.online" + path;
      const hash = anchors[slug] || "";
      const response = await page.goto(base + path + "?session=PRIVAT" + hash);
      assert.equal(response.status(), 200, slug);
      const html = await response.text();
      assert(html.includes('data-wq-source>Dominik Schuller.'), slug);
      assert(!html.includes("analytics.js") && html.includes("connect-src 'none'"), slug);
      const section = page.locator(".werkzeugquelle");
      assert.equal(await section.count(), 1, slug);
      const href = await section.locator("[data-wq-link]").getAttribute("href");
      assert.equal(href, path + (hash || (html.includes('id="beispiel"') ? "#beispiel" : "")));
      if (hash) assert(await page.locator(hash).isVisible(), slug);
      if (slug === "csv-abgleich") {
        assert.match(await page.locator("[data-csv-message]").textContent(), /fiktiven Daten/);
        const file = page.locator("#csv-file-a");
        await file.setInputFiles({name: "PRIVAT.csv", mimeType: "text/csv", buffer: Buffer.from("ID;Menge\nPRIVAT;4\n")});
        await page.evaluate(() => { location.hash = "#andere"; location.hash = "#beispiel"; });
        const [sample] = await Promise.all([
          context.waitForEvent("page", {timeout: 5000}),
          section.locator("[data-wq-link]").click(),
        ]);
        await sample.waitForLoadState();
        assert.equal(sample.url(), base + href);
        assert.equal(await sample.evaluate(() => document.referrer), "");
        assert.match(await sample.locator("[data-csv-message]").textContent(), /fiktiven Daten/);
        await sample.close();
        assert.equal(await file.evaluate(input => input.files[0]?.name), "PRIVAT.csv");
      }
      if (slug === "projektuebergabe") {
        await page.locator("#write").click();
        await page.locator("#project").fill("PRIVAT");
        await page.evaluate(() => { location.hash = "#andere"; location.hash = "#demo"; });
      }
      const source = await section.locator("[data-wq-source]").textContent();
      const title = (await page.locator("h1").textContent()).replace(/\s+/g, " ").trim();
      assert(source.startsWith("Dominik Schuller. " + title + ". KI-Pflichtschulung. " + canonical + " · Abgerufen am "), slug);
      assert.match(source, /\d{4}\.$/);
      assert(!source.includes("PRIVAT"));
      for (const [kind, value] of [["link", "https://ki-pflichtschulung.online" + href], ["source", source]]) {
        const button = section.locator('[data-wq-copy="' + kind + '"]');
        await button.press("Enter");
        assert.equal(await page.evaluate(() => window.copied), value);
      }
      await page.evaluate(() => { window.denyCopy = true; });
      await section.locator('[data-wq-copy="source"]').click();
      const manual = section.locator("[data-wq-manual]");
      assert.equal(await manual.inputValue(), source);
      assert(await manual.evaluate(el => el.readOnly && !el.hidden && el.selectionStart === 0 && el.selectionEnd === el.value.length));
      for (const width of [320, 390, 1280]) {
        await page.setViewportSize({width, height: 820});
        assert(await section.evaluate(el => el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().right <= window.innerWidth + 1), slug + " " + width);
      }
      if (slug === "projektuebergabe") assert.equal(await page.locator("#project").inputValue(), "PRIVAT");
      if (exercises[slug]) await exerciseCheck(page, base, slug, path, canonical);
      await page.close();
    }
    assert.deepEqual(errors, []);
    console.log("Werkzeugquellen OK", engine.name(), slugs.length, "Seiten");
  } finally {
    await browser.close();
  }
}
module.exports = browserCheck;
if (require.main === module) browserCheck().catch(err => {console.error(err); process.exitCode = 1;});
