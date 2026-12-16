const assert = require('node:assert/strict');

// Test against the preview transport only. Never send test events to Google.
module.exports = async function checkAnalyticsEntry(context, origin) {
  const cases = [
    ['/praxis/excel-listen-fuehrende-nullen-abgleichen/', 'aufgabe', 'yt-000031'],
    ['/artikel/notebooklm-quellen-pruefen/', 'ausgangsdaten', 'yt-000001'],
    ['/praxis/ki-antworten-mit-fundstellen-pruefen/', 'aufgabe', 'yt-000001']
  ];
  const page = await context.newPage();
  let loaded = 0;
  await page.route('https://www.googletagmanager.com/**', route => {
    loaded++;
    return route.fulfill({contentType:'text/javascript', body:''});
  });
  const choice = page.locator('.analytics-settings');
  const reset = () => page.evaluate(() => {
    localStorage.removeItem('kip-analytics-choice-v1');
    sessionStorage.clear();
  });
  try {
    for (const [width,height] of [[320,568],[1366,768]]) {
      await page.setViewportSize({width,height});
      for (const [path, anchor, video] of cases) {
        const before = loaded;
        const url = origin + path + '?video=' + video + '#' + anchor;
        await page.goto(url);
        await page.locator('#' + anchor + ' .analytics-settings').waitFor();
        await page.evaluate(() => document.fonts.ready);
        const geometry = await choice.evaluate(el => {
          const rect = el.getBoundingClientRect();
          return {top:rect.top, bottom:rect.bottom, viewport:innerHeight,
            overflow:document.documentElement.scrollWidth > innerWidth};
        });
        assert.ok(!geometry.overflow && geometry.top >= -1 && geometry.bottom <= geometry.viewport + 1,
          JSON.stringify({width,path,geometry}));
        assert.equal(loaded,before);
        assert.equal(await page.evaluate(() => !!window.dataLayer || !!sessionStorage.getItem('kip-youtube-campaign')),false);
        await choice.getByRole('button',{name:'Ablehnen'}).click();
        assert.equal(await page.evaluate(() => document.activeElement.id),anchor);
        await page.reload();
        assert.equal(await choice.isVisible(),false);
        assert.equal(loaded,before);
        assert.equal(await page.evaluate(() => !!window.dataLayer || !!sessionStorage.getItem('kip-youtube-campaign')),false);
        await reset();
      }
    }
    await page.goto(origin + cases[0][0] + '?video=' + cases[0][2] + '#aufgabe');
    await choice.getByRole('button',{name:'Erlauben'}).click();
    await page.waitForLoadState('networkidle');
    assert.equal(loaded,1);
    const arrivals = await page.evaluate(() => window.dataLayer.filter(e => e[1] === 'youtube_landing').map(e => e[2].youtube_video));
    assert.deepEqual(arrivals,[cases[0][2]]);
    await page.locator('[data-analytics-settings]').first().click();
    await choice.getByRole('button',{name:'Ablehnen'}).click();
    assert.equal(await page.evaluate(() => sessionStorage.getItem('kip-youtube-campaign')),null);
  } finally {
    if (page.url().startsWith(origin)) await reset();
    await page.close();
  }
};
