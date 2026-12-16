// Single release check for this draft only. No synthetic analytics events.
const assert = require('node:assert/strict');
const {webkit} = require('playwright');

module.exports = async function checkGuestHandoff() {
  const slug = 'mit-chatgpt-zwei-datenlisten-abgleichen';
  const origin = 'https://ki-pflichtschulung.online';
  const url = origin + '/kurse/' + slug + '/';
  const intended = 'https://www.udemy.com/course/' + slug + '/';
  const stream = 'G-8NJ1G3HX2R';
  const log = result => console.log('KLICKPROBE ' + JSON.stringify({utc:new Date().toISOString(), ...result}));
  const browser = await webkit.launch();
  try {
    const guest = await browser.newContext({locale:'de-DE', viewport:{width:1280,height:850}});
    assert.equal((await guest.cookies()).length,0);
    const page = await guest.newPage();
    const hits = [], nav = [], responses = [];
    const measure = u => /(^|\.)google-analytics\.com$/.test(u.hostname) && u.pathname.endsWith('/collect');
    let consent = false, clicked = false, title = '';
    guest.on('request', req => {
      const u = new URL(req.url());
      if (req.isNavigationRequest() && u.origin+u.pathname === intended) {
        nav.push(true); log({udemyNavigation:true,referral:u.searchParams.has('referralCode')});
      }
      if (req.method()==='OPTIONS'||!measure(u)) return;
      for(const part of (req.postData() || '').split('\n').filter((v,i)=>v||i===0)){
        const p = new URLSearchParams(u.search);
        for (const [k,v] of new URLSearchParams(part)) p.set(k,v);
        if (p.get('tid') !== stream) continue;
        const name = p.get('en');
        const hit = {consent, clicked, stream:true, event:['page_view','udemy_click','user_engagement','click'].includes(name)?name:'other',
          clean:p.get('dl')===url, title:p.get('dt')===title};
        if(name==='udemy_click')Object.assign(hit,{slug:p.get('ep.course_slug')===slug, hero:p.get('ep.cta_position')==='hero', entry:p.get('ep.entry_page')===new URL(url).pathname});
        hits.push(hit);log({hit});
      }
    });
    guest.on('response', res => {
      const u = new URL(res.url());
      if(measure(u)&&res.request().method()!=='OPTIONS'&&u.searchParams.get('tid')===stream){responses.push(res.status());log({googleStatus:res.status()})}
      if(res.request().isNavigationRequest()&&u.origin+u.pathname===intended)log({udemyStatus:res.status()});
    });
    guest.on('requestfailed',req=>{const u=new URL(req.url());if(measure(u)&&u.searchParams.get('tid')===stream)log({googleRequestFailed:true})});
    const landing=await page.goto(url,{waitUntil:'load',timeout:25000});
    assert.equal(landing.status(),200);
    assert.equal(page.url(),url);
    title=await page.title();
    assert.equal(title,'Excel- und CSV-Listen mit ChatGPT abgleichen | KI-Pflichtschulung');
    const button=page.getByRole('button',{name:'Erlauben',exact:true});
    await button.waitFor({state:'visible',timeout:6500});
    const link=page.locator('a[data-udemy-course="'+slug+'"][data-cta-position="hero"]');
    assert.equal(await link.count(),1);
    const target=new URL(await link.getAttribute('href'));
    assert.ok(target.origin+target.pathname===intended&&target.searchParams.has('referralCode'));
    assert.equal(hits.length,0);
    assert.equal(await page.locator('script[src*="googletagmanager.com"]').count(),0);
    log({fresh:true,before:0,link:true});
    consent=true;
    await button.click({timeout:6000});
    await button.waitFor({state:'hidden',timeout:6000});
    const until=Date.now()+16000;
    while(Date.now()<until&&!responses.length) await new Promise(resolve=>setTimeout(resolve,250));
    assert.ok(hits.some(h=>h.event==='page_view'&&h.title&&h.clean)&&responses.some(x=>x>=200&&x<300));
    assert.equal(hits.filter(h=>h.event==='udemy_click').length,0);
    await link.scrollIntoViewIfNeeded({timeout:5000});
    clicked=true;
    log({action:'one_normal_link_click'});
    await link.click({timeout:12000,noWaitAfter:true}).catch(e=>log({navigationError:e.name}));
    await new Promise(resolve=>setTimeout(resolve,5600));
    const v=hits.filter(h=>h.event==='page_view'),k=hits.filter(h=>h.event==='udemy_click');
    log({views:v.length,clicks:k.length,udemyRequests:nav.length,responses});
    assert.equal(nav.length>=1,true);
    assert.equal(v.length,1);
    assert.equal(k.length,1);
    assert.ok(k[0].clicked&&k[0].consent&&k[0].clean&&k[0].slug&&k[0].hero);
    log({checked:true});
    await guest.close();
  } finally {await browser.close()}
};

