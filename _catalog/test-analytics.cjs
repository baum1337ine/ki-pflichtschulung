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
    practice:(url)=>handlers.click({type:'click',target:{closest:s=>s.includes('data-practice-course')?
      {origin:url,dataset:{practiceCourse:'codex',practicePosition:'hero'}}:null}}),
    event:(name,detail)=>{
      let recorded = false;
      handlers[name]?.({detail, cancelable: true, preventDefault(){recorded = true;}});
      return recorded;
    },
    fields:name=>(window.dataLayer??[]).find(x=>x[0]==='event'&&x[1]===name)?.[2],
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
for(const fragment of ['arbitrary','yt-000000','yt-000019','yt-00000001','yt-000001&video=yt-000002']){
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
