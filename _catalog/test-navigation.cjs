const assert = require('node:assert/strict');

module.exports = async function checkCourseNavigation(context, origin) {
  const page = await context.newPage();
  const nav = page.locator('nav.course-map');
  const toggle = nav.locator('.map-toggle');
  const list = nav.locator('#kursnavigation');
  async function checkAnchor(hash) {
    await page.waitForURL(url => url.hash === hash);
    await list.locator('a[href="' + hash + '"][aria-current=location]').waitFor({state: 'attached'});
    assert.equal(await list.locator('[aria-current]').count(), 1);
    const bar = await nav.boundingBox();
    const target = await page.locator(hash).boundingBox();
    assert.ok(Math.abs(bar.y) < 1 && target.y >= bar.height && target.y < page.viewportSize().height, hash);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  }
  try {
    await page.setViewportSize({width: 1280, height: 800});
    await page.goto(origin + '/kurse/mit-chatgpt-zwei-datenlisten-abgleichen/');
    await list.locator('a[href="#lernziele"]').click();
    await checkAnchor('#lernziele');
    const position = await nav.evaluate(el => Number(el.style.getPropertyValue('--map-position')));
    assert.ok(position > 0 && position < 1);
    await nav.locator('.map-top').click();
    await page.waitForURL(/#inhalt$/);
    assert.ok(await page.locator('.course-hero').evaluate(el => el.getBoundingClientRect().top >= -1));

    await page.setViewportSize({width: 360, height: 800});
    const inline = page.locator('#mitmachbeispiel [data-inline-booking] a[data-cta-position]');
    const dock = page.locator('a[data-cta-position="mobile"]');
    const placeAt = y => inline.evaluate((el, y) => {
      scrollBy({top: el.getBoundingClientRect().top - y, behavior: 'instant'});
    }, y);
    await placeAt(132);
    await dock.waitFor({state: 'hidden'});
    await placeAt(2);
    await dock.waitFor();
    assert.ok((await inline.boundingBox()).y < (await nav.boundingBox()).height);
    assert.equal(await dock.getAttribute('href'), await inline.getAttribute('href'));
    await placeAt(132);
    await dock.waitFor({state: 'hidden'});

    await page.setViewportSize({width: 320, height: 640});
    await page.goto(origin + '/kurse/datenmodelle-mit-dbt-und-duckdb-bauen-und-prufen/#lernziele');
    await checkAnchor('#lernziele');
    assert.ok((await toggle.boundingBox()).height >= 44);
    await toggle.press('Enter');
    await list.locator('a').first().focus();
    assert.ok(await list.evaluate(el => el.contains(document.activeElement)));
    await page.keyboard.press('Escape');
    assert.ok(await list.isHidden() && await toggle.evaluate(el => el === document.activeElement));
    await toggle.click();
    const menu = await list.boundingBox();
    const booking = page.locator('.mobile-booking');
    await booking.waitFor();
    assert.ok(menu.y + menu.height <= (await booking.boundingBox()).y);
    await list.locator('a[href="#fragen"]').click();
    await checkAnchor('#fragen');
    assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
    await page.evaluate(() => { document.documentElement.style.fontSize = '200%'; });
    await toggle.click();
    assert.ok(await list.evaluate(el => el.scrollWidth <= el.clientWidth && document.documentElement.scrollWidth <= innerWidth));
    await page.setViewportSize({width: 520, height: 320});
    await nav.evaluate(el => el.scrollIntoView({block: 'start'}));
    await page.waitForFunction(() => getComputedStyle(document.querySelector('nav.course-map')).position !== 'sticky');
  } finally {
    await page.close();
  }
};
