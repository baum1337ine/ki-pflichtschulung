// Single-use release verification, never part of the daily suite or the site.
const assert = require('node:assert/strict');
const {webkit} = require('playwright');

module.exports = async function checkGuestVisit() {
  const path = '/artikel/wissensuebergabe-chatgpt-belege/';
  const host = 'https://ki-pflichtschulung.online';
  const url = host + path;
  const now = () => new Date().toISOString();
  const log = data => console.log('GUEST-CHECK ' + JSON.stringify({utc: now(), ...data}));
  const browser = await webkit.launch();
  try {
    const guest = await browser.newContext({locale:'de-DE'});
    assert.equal((await guest.cookies()).length,0);
    const page = await guest.newPage();
    let consent = false;
    const hits = [];
    const statuses = [];
    const isHit = u => /(^|\.)google-analytics\.com$/.test(u.hostname) && u.pathname.endsWith('/collect');
    page.on('request', req => {
      const u = new URL(req.url());
      if (!isHit(u) || req.method()==='OPTIONS') return;
      for (const entry of (req.postData() || '').split('\n').filter((s,i)=>s||i===0)) {
        const fields = new URLSearchParams(u.search);
        for (const [k,v] of new URLSearchParams(entry)) fields.set(k,v);
        const event = fields.get('en');
        const hit = {
          consent,
          view: event === 'page_view',
          expectedStream: fields.get('tid') === 'G-8NJ1G3HX2R',
          cleanPage: fields.get('dl') === url,
          titleMatches: fields.get('dt') === 'Wissensübergabe mit ChatGPT: Beschlüsse und offene Punkte'
        };
        hits.push(hit);
        log({hit});
      }
    });
    page.on('response', res => {
      const u = new URL(res.url());
      if (isHit(u) && res.request().method()!=='OPTIONS') {
        statuses.push(res.status());
        log({response:res.status()});
      } else if (u.hostname === 'www.googletagmanager.com' && u.pathname==='/gtag/js') {
        log({library:res.status()});
      }
    });
    page.on('requestfailed', req=>{
      const u=new URL(req.url());
      if (isHit(u) || u.hostname==='www.googletagmanager.com') log({failed: u.hostname});
    });
    const landing = await page.goto(url+'#ausgangsdaten', {waitUntil:'load',timeout:25000});
    assert.equal(landing.status(),200);
    assert.equal(page.url(),url+'#ausgangsdaten');
    assert.equal(await page.title(),'Wissensübergabe mit ChatGPT: Beschlüsse und offene Punkte');
    const choice = page.getByRole('button',{name:'Erlauben',exact:true});
    await choice.waitFor({state:'visible',timeout:6000});
    assert.equal(await page.locator('script[src*="googletagmanager.com"]').count(),0);
    assert.equal(hits.length,0);
    assert.equal(await page.locator('script[src="/assets/analytics.js?v=05b28721af"]').count(),1);
    log({newContext:true,priorHits:0,consentControl:true});
    consent = true;
    await choice.click({timeout:5000});
    await choice.waitFor({state:'hidden',timeout:5000});
    // Observe the actual website event and its response, without replaying it.
    const until=Date.now()+17000;
    while (Date.now()<until && !statuses.length) await new Promise(resolve=>setTimeout(resolve,250));
    await new Promise(resolve=>setTimeout(resolve,4400));
    const views = hits.filter(x=>x.view);
    log({views:views.length,statuses});
    assert.equal(views.length,1);
    assert.ok(views[0].consent && views[0].expectedStream && views[0].cleanPage);
    assert.ok(statuses.length && statuses.every(status => status>=200 && status<300));
    await guest.close();
  } finally {
    await browser.close();
  }
};
