"use strict";
const assert = require("node:assert/strict");
const {chromium, webkit} = require("playwright-core");

module.exports = async function testMaterial(base) {
  const engine = process.argv.includes("--webkit") ? webkit : chromium;
  const browser = await engine.launch(engine === chromium && process.platform === "darwin"
    ? {executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"} : {});
  const bad = [];
  const routes = ["/werkzeuge/", "/studien/ki-datenpruefung/",
    "/unterrichtsmaterial/arbeitsblaetter/", "/unterrichtsmaterial/messdaten-mit-excel/"];
  try {
    const context = await browser.newContext();
    await context.route("**/*", route => {
      const url = new URL(route.request().url());
      if (url.origin === base && !url.pathname.includes("analytics")) return route.continue();
      bad.push(url.href);
      return route.abort();
    });
    const page = await context.newPage();
    page.on("pageerror", err => bad.push(err.message));
    page.on("response", res => {if (res.status() >= 400) bad.push(res.url());});
    if (process.argv.includes("--axe")) await page.addInitScript({path: require.resolve("axe-core/axe.min.js")});
    for (const route of routes) {
      await page.goto(base + route);
      for (const width of [320, 390, 1280]) {
        await page.setViewportSize({width, height: 840});
        await page.evaluate(() => document.querySelectorAll("main details").forEach(d => d.open = true));
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), route + " " + width);
      }
      if (route === routes[0]) {
        const links = await page.locator(".lm-grid a").evaluateAll(items => items.map(a => a.href));
        assert.equal(new Set(links).size, 14);
      } else if (route === routes[1]) {
        assert.equal(await page.locator("main table").count(), 2);
        assert.match(await page.locator(".lm-finding").textContent(), /127 von 128/);
      } else if (route === routes[2]) {
        assert.equal(await page.locator(".lm-sheet").count(), 20);
        assert.equal(await page.locator(".bildraster a[download]").count(), 15);
        await page.evaluate(() => Promise.all([...document.querySelectorAll(".bildraster img")].map(img => {
          img.loading = "eager";
          return img.decode();
        })));
      } else {
        assert.match(await page.locator("#loesung").textContent(), /\+0,15/);
      }
      if (process.argv.includes("--axe")) {
        const issues = await page.evaluate(async () => (await window.axe.run("main", {
          runOnly: {type: "tag", values: ["wcag2a", "wcag2aa", "wcag21aa"]}
        })).violations.map(v => [v.id, v.nodes.slice(0, 2).map(n => n.target)]));
        assert.deepEqual(issues, [], route + " " + JSON.stringify(issues));
      }
    }
    assert.deepEqual(bad, []);
    console.log("Studie, Materialien, Schaubilder und Werkzeugübersicht OK",engine.name());
  } finally {
    await browser.close();
  }
};
if (require.main === module) module.exports(process.env.KIP_PREVIEW).catch(e => {console.error(e); process.exitCode = 1;});
