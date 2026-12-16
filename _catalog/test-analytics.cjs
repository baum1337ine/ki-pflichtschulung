const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {runInNewContext} = require('node:vm');
const source = readFileSync('assets/analytics.js','utf8');
const coursePath = '/kurse/openai-codex-python-praxisprojekt-von-null-bis-release/';
const link = {hostname:'www.udemy.com', dataset:{udemyCourse:'codex',ctaPosition:'exercise'}};
const buttons = ['declined','accepted'].map(value => ({value,addEventListener(type, cb){this[type]=cb;}}));
function setup(url, session = new Map(), choice = undefined) {
  const handlers = {};
  const head=[];
  const storage = {
    getItem:key=>session.get(key)??null, setItem:(key,v)=>session.set(key,v), removeItem:key=>session.delete(key)
  };
  const dom={
    currentScript:{dataset:{measurementId:'G-TEST123'}}, referrer:'https://www.youtube.com/watch?v=testing',
    body:{append(){}},head:{append(tag){head.push(tag);}},cookie:'',
    createElement(){return {setAttribute(){},querySelectorAll(){return buttons;}};},
    querySelectorAll(){return [];},
    querySelector(){return null;},
    addEventListener(type,fn){handlers[type]=fn;}
  };
  const window={};
  runInNewContext(source,{URL, URLSearchParams, Date, JSON, location:new URL(url),
    document:dom, window,sessionStorage:storage,localStorage:{getItem(){return choice;},setItem(){}}});
  return {
    session, head, window, choose:index=>buttons[index].click(),
    click:()=>handlers.click({type:'click',target:{closest:s=>s.includes('data-udemy-course')?link:null}}),
    download:value=>handlers.click({type:'click',target:{closest:s=>s==='a[data-journey]'
      ? {origin:new URL(url).origin, hasAttribute:name=>name==='download',
          dataset:{journey:'resource_open',journeyDownload:value,journeyCourse:'codex'}} : null}}),
    practice:(url)=>handlers.click({type:'click',target:{closest:s=>s.includes('data-practice-course')?
      {origin:url,dataset:{practiceCourse:'codex',practicePosition:'hero'}}:null}}),
    event:(name,detail)=>{
      let recorded = false;
      handlers[name]?.({detail, cancelable: true, preventDefault(){recorded = true;}});
      return recorded;
    },
    fields:(name, predicate=()=>true)=>(window.dataLayer??[]).find(x=>x[0]==='event'&&x[1]===name&&predicate(x[2]))?.[2],
    settings:()=>window.dataLayer?.find(x=>x[0]==='config')?.[2]
  };
}
const origin='https://ki-pflichtschulung.online';
const tagged=origin+coursePath+'?video=yt-000001&q=fiktive-private-anfrage';
const a=setup(tagged);
a.click();
a.practice(origin);
assert.equal(a.head.length,0);
assert.equal(a.session.size,0);
a.practice('https://example.invalid');
assert.equal(a.fields('course_practice_click'),undefined);
a.choose(1);
a.practice(origin);
assert.equal(a.fields('course_practice_click').course_slug,'codex');
assert.equal(a.fields('course_practice_click').cta_position,'hero');
assert.equal(a.head.length,1);
assert.equal(a.fields('youtube_landing').youtube_video,'yt-000001');
assert.equal(a.settings().campaign_content,'yt-000001');
assert.equal(a.settings().page_location,origin+coursePath);
assert.equal(a.settings().page_referrer,'https://www.youtube.com/');
assert.equal(JSON.stringify(a.window.dataLayer).includes('fiktive-private-anfrage'),false);
const b=setup(origin+'/kurse/mit-chatgpt-zwei-datenlisten-abgleichen/',a.session,'accepted');
assert.equal(b.fields('youtube_landing'),undefined);
b.click();
assert.equal(b.fields('udemy_click').youtube_video,'yt-000001');
b.choose(0);
assert.equal(b.session.has('kip-youtube-campaign'),false);
assert.equal(b.window['ga-disable-G-TEST123'],true);
for(const fragment of ['arbitrary','yt-000000','yt-000032','yt-00000001','yt-000001&video=yt-000002']){
 const c=setup(origin+coursePath+'?video='+fragment,new Map(),'accepted');
 c.click();
 assert.equal(c.fields('youtube_landing'),undefined);
 assert.ok(!('youtube_video' in c.fields('udemy_click')));
}
const expired = new Map([['kip-youtube-campaign',JSON.stringify({code:'yt-000001',until:1})]]);
const c=setup(origin+coursePath,expired,'accepted');
c.click();
assert.equal(c.fields('udemy_click').youtube_video,undefined);
assert.equal(expired.has('kip-youtube-campaign'),false);
const catalog=setup(origin+'/kurse/vergleichen/?video=yt-000001',new Map(),'accepted');
assert.equal(catalog.fields('youtube_landing'),undefined);
const weekTwo = setup(origin+coursePath+'?video=yt-000017',new Map(),'accepted');
assert.equal(weekTwo.fields('youtube_landing').youtube_video,'yt-000017');
const excelPath = '/praxis/excel-listen-fuehrende-nullen-abgleichen/';
const excelVideo = setup(origin + excelPath + '?video=yt-000018#aufgabe');
excelVideo.click();
assert.equal(excelVideo.fields('youtube_landing'), undefined);
excelVideo.choose(1);
excelVideo.click();
assert.equal(excelVideo.fields('youtube_landing').youtube_video, 'yt-000018');
assert.equal(excelVideo.fields('youtube_landing').page_location, origin + excelPath);
assert.equal(excelVideo.fields('udemy_click').youtube_video, 'yt-000018');
assert.equal(setup(origin + '/praxis/?video=yt-000018', new Map(), 'accepted').fields('youtube_landing'), undefined);
const profileEntry = setup(origin+'/?utm_source=google&utm_medium=organic&utm_campaign=unternehmensprofil&q=private',new Map());
assert.equal(profileEntry.session.size,0);
profileEntry.choose(1);
assert.equal(profileEntry.settings().campaign_name,'unternehmensprofil');
assert.equal(profileEntry.fields('page_view').traffic_channel,'google_business');
assert.equal(JSON.stringify(profileEntry.window.dataLayer).includes('private'),false);
const profileCourse = setup(origin+coursePath,profileEntry.session,'accepted');
profileCourse.click();
assert.equal(profileCourse.fields('udemy_click').traffic_channel,'google_business');
const chat = setup(origin+coursePath+'?utm_source=chatgpt.com',profileEntry.session,'accepted');
assert.equal(chat.settings().campaign_source,'chatgpt.com');
chat.click();
assert.equal(chat.fields('udemy_click').traffic_channel,'chatgpt_search');
chat.choose(0);
assert.equal(profileEntry.session.has('kip-traffic-channel'),false);
for (const queryString of ['utm_source=chatgpt.com&utm_source=invalid', 'utm_source=x', 'utm_source=google&utm_campaign=unternehmensprofil']) {
  const invalid = setup(origin+coursePath+'?'+queryString,new Map(),'accepted');
  invalid.click();
  assert.equal(invalid.fields('udemy_click').traffic_channel,undefined);
}
const invalidStore = new Map([['kip-traffic-channel',JSON.stringify({channel:'__proto__',until:Date.now()+1000})]]);
const invalidNavigation = setup(origin+coursePath,invalidStore,'accepted');
invalidNavigation.click();
assert.equal(invalidNavigation.fields('udemy_click').traffic_channel,undefined);
const wordPath = '/artikel/ki-schulungsnachweis/';
const excelPartner = '?utm_source=excel-nervt&utm_medium=referral&utm_campaign=excel-dezember-2026';
const wordPartner = '?utm_source=wb-web&utm_medium=referral&utm_campaign=ki-kompetenz-dezember-2026';
const community = '?utm_source=youtube&utm_medium=community&utm_campaign=excel-dezember-2026';
const linkedIn = '?utm_source=linkedin&utm_medium=organic_social&utm_campaign=ki-kompetenz-dezember-2026';
const excelCampaign = setup(origin+excelPath+excelPartner+'&q=interne-eingabe#aufgabe');
excelCampaign.download('excel_workbook');
assert.equal(excelCampaign.session.size,0);
assert.equal(excelCampaign.fields('site_journey'),undefined);
excelCampaign.choose(1);
excelCampaign.download('excel_workbook');
const excelDownload = excelCampaign.fields('site_journey', e=>e.journey_action==='resource_download');
assert.equal(excelDownload.journey_value,'excel_workbook');
assert.equal(excelDownload.traffic_channel,'excel_nervt');
assert.equal(excelDownload.entry_page,excelPath);
assert.equal(excelCampaign.settings().page_location,origin+excelPath);
assert.equal(JSON.stringify(excelCampaign.window.dataLayer).includes('interne-eingabe'),false);
const referredCourse = setup(origin+coursePath,excelCampaign.session,'accepted');
referredCourse.click();
assert.equal(referredCourse.fields('udemy_click').traffic_channel,'excel_nervt');
const wordCampaign = setup(origin+wordPath+wordPartner,excelCampaign.session,'accepted');
wordCampaign.download('training_template');
assert.equal(wordCampaign.fields('site_journey', e=>e.journey_action==='resource_download').traffic_channel,'wb_web');
assert.equal(wordCampaign.settings().campaign_name,'ki-kompetenz-dezember-2026');
assert.equal(setup(origin+excelPath+community,new Map(),'accepted').fields('page_view').traffic_channel,'youtube_community');
assert.equal(setup(origin+wordPath+linkedIn,new Map(),'accepted').fields('page_view').traffic_channel,'linkedin_organic');
for (const url of [excelPath+excelPartner+'&utm_medium=referral', wordPath+excelPartner,
  excelPath+excelPartner.replace('excel-nervt','unbekannter-partner'), coursePath+excelPartner]) {
  const invalid = setup(origin+url,new Map(),'accepted');
  invalid.click();
  assert.equal(invalid.fields('udemy_click').traffic_channel,undefined);
}
const preferredVideo = setup(origin+excelPath+community+'&video=yt-000018',excelCampaign.session,'accepted');
preferredVideo.click();
assert.equal(preferredVideo.fields('udemy_click').youtube_video,'yt-000018');
assert.equal(preferredVideo.fields('udemy_click').traffic_channel,undefined);
const search = setup(origin+'/kurse/?q=fiktive-private-anfrage');
const searchResult = {course: 'beispielkurs', source: 'finder'};
search.event('catalog_result_click', searchResult);
assert.equal(search.fields('catalog_result_click'), undefined);
search.choose(1);
search.event('catalog_search', {action: 'query', topic: 'daten', duration: 'kurz', result: 'keine_treffer'});
assert.equal(search.fields('catalog_search').search_result, 'keine_treffer');
assert.equal(search.fields('catalog_search').page_location, origin+'/kurse/');
search.event('catalog_result_click', {course:'fiktiver freitext', source:'finder'});
assert.equal(search.fields('catalog_result_click'), undefined);
search.event('catalog_result_click', searchResult);
assert.equal(search.fields('catalog_result_click').course_slug, 'beispielkurs');
assert.equal(search.fields('catalog_result_click').result_source, 'finder');
assert.equal(JSON.stringify(search.window.dataLayer).includes('fiktive-private-anfrage'), false);
const noConsent = setup(origin+'/lernwege/daten-pruefen/');
assert.equal(noConsent.event('site_journey', {action:'learning_feedback',value:'self_solved'}), false);
assert.equal(noConsent.head.length, 0);
noConsent.choose(1);
assert.equal(noConsent.event('site_journey', {action:'learning_feedback',value:'private note'}), false);
assert.equal(noConsent.event('site_journey', {action:'learning_feedback',value:'self_solved'}), true);
assert.equal(noConsent.fields('site_journey').journey_value, 'self_solved');
assert.equal(noConsent.fields('site_journey').entry_page, '/lernwege/daten-pruefen/');
noConsent.choose(0);
assert.equal(noConsent.event('site_journey', {action:'exercise_checked',value:'correct'}), false);
const qa = setup(origin+'/?analytics_test=1', new Map(), 'accepted');
assert.equal(qa.head.length, 0);
const navigatingQa = setup(origin+coursePath, qa.session, 'accepted');
assert.equal(navigatingQa.head.length, 0);
assert.equal(navigatingQa.window.dataLayer, undefined);
const practicePath = '/praxis/excel-listen-fuehrende-nullen-abgleichen/';
const practiceJourney = setup(origin+practicePath, new Map(), 'accepted');
assert.equal(practiceJourney.event('site_journey', {action:'practice_to_course',value:'open',course:'beispielkurs'}), true);
assert.equal(practiceJourney.fields('site_journey').entry_page, practicePath);
assert.equal(practiceJourney.fields('site_journey').course_slug, 'beispielkurs');
console.log('Einwilligung, bereinigte URLs, Kurssuche und Klickzuordnung für YouTube, Google-Profil und ChatGPT geprüft.');

for (let i = 19; i <= 31; i++) {
  const code = 'yt-' + String(i).padStart(6,'0');
  const visit = setup(origin+excelPath+'?video='+code+'&privat=nichtmitsenden',new Map(),'accepted');
  assert.equal(visit.fields('youtube_landing').entry_page,excelPath);
  assert.equal(visit.fields('youtube_landing').youtube_video, code);
  assert.equal(visit.event('site_journey',{action:'practice_to_course',value:'after_task',course:'beispielkurs'}), true);
  assert.equal(visit.fields('site_journey').youtube_video,code);
  assert.equal(visit.fields('site_journey').journey_value,'after_task');
  assert.equal(JSON.stringify(visit.window.dataLayer).includes('nichtmitsenden'),false);
  const second = setup(origin+coursePath,visit.session,'accepted');
  second.practice(origin);
  assert.equal(second.fields('course_practice_click').youtube_video,code);
  second.click();
  assert.equal(second.fields('udemy_click').entry_page,excelPath);
  assert.equal(second.fields('udemy_click').youtube_video,code);
  const guide = '/artikel/notebooklm-quellen-pruefen/';
  const other = setup(origin+guide+'?video='+code,visit.session,'accepted');
  assert.equal(other.fields('youtube_landing').entry_page,guide);
  other.click();
  assert.equal(other.fields('udemy_click').entry_page,guide);
  assert.equal(setup(origin+guide+'?video='+code,visit.session,'accepted').fields('youtube_landing'),undefined);
}
console.log('Videokennungen, getrennte Zielseiten und frühe Kursverweise geprüft.');

// Direkter Aufruf aus der Excel-Langdemo zur Eindeutigkeitsprüfung
const listDemo = setup(origin + excelPath + '?video=yt-000031#aufgabe');
assert.equal(listDemo.head.length, 0);
assert.equal(listDemo.fields('youtube_landing'), undefined);
listDemo.choose(1);
assert.equal(listDemo.settings().campaign_content, 'yt-000031');
assert.equal(listDemo.fields('youtube_landing').entry_page, excelPath);
listDemo.download('excel_workbook');
assert.equal(listDemo.fields('site_journey', e=>e.journey_action==='resource_download').youtube_video, 'yt-000031');
listDemo.choose(0);
assert.equal(listDemo.session.has('kip-youtube-campaign'), false);
const listDemoQA = setup(origin + excelPath + '?video=yt-000031&analytics_test=1#aufgabe', new Map(), 'accepted');
assert.equal(listDemoQA.head.length, 0);
assert.equal(listDemoQA.fields('youtube_landing'), undefined);
console.log('Excel-Langdemo mit Zustimmung, Download, Widerruf und Testausschluss geprüft.');

// A destination config runs too late for a view emitted during initialization.
for (const mode of ['fresh', 'saved']) {
  const visit = setup(origin + excelPath + '?video=yt-000031&private=eigene-probe#aufgabe',
    new Map(), mode === 'saved' ? 'accepted' : undefined);
  if (mode === 'fresh') visit.choose(1);
  const calls = visit.window.dataLayer;
  const defaults = calls.findIndex(x => x[0] === 'set');
  const init = calls.findIndex(x => x[0] === 'js');
  const config = calls.findIndex(x => x[0] === 'config');
  assert.ok(defaults >= 0 && defaults < init && init < config);
  assert.equal(calls.filter(x => x[0] === 'event' && x[1] === 'page_view').length, 1);
  for (const settings of [calls[defaults][1], calls[config][2]]) {
    assert.equal(settings.send_page_view, false);
    assert.equal(settings.page_location, origin + excelPath);
    assert.equal(settings.page_referrer, 'https://www.youtube.com/');
    assert.equal(settings.allow_google_signals, false);
    assert.equal(settings.allow_ad_personalization_signals, false);
  }
  assert.equal(JSON.stringify(calls).includes('eigene-probe'), false);
  assert.equal(visit.fields('page_view').youtube_video, 'yt-000031');
  const next = setup(origin + coursePath, visit.session, 'accepted');
  assert.equal(next.fields('page_view').youtube_video, undefined);
  assert.equal(next.fields('youtube_landing'), undefined);
  assert.equal(visit.fields('youtube_landing').youtube_video, 'yt-000031');
}
console.log('Einmaliger Seitenaufruf und bereinigte Adressen vor der Tag-Initialisierung geprüft.');
