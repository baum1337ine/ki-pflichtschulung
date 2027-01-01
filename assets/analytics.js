(() => {
  const script = document.currentScript;
  const id = script.dataset.measurementId;
  if (!/^G-[A-Z0-9]+$/.test(id) || location.hostname !== 'ki-pflichtschulung.online') return;

  const qa = new URLSearchParams(location.search).getAll('analytics_test');
  if (qa.length === 1 && qa[0] === '1') {
    try { sessionStorage.setItem('kip-analytics-qa', '1'); } catch { /* Current document only. */ }
    return;
  }
  try { if (sessionStorage.getItem('kip-analytics-qa') === '1') return; } catch { /* Storage is optional. */ }

  const key = 'kip-analytics-choice-v1';
  const landingKey = 'kip-analytics-entry';
  const videoKey = 'kip-youtube-campaign';
  const campaignTimeout = 30 * 60 * 1000;
  const lastVideoNumber = 31;
  const acquisitionKey = 'kip-traffic-channel';
  const acquisitionChannels = {
    google_business: {campaign_source: 'google', campaign_medium: 'organic', campaign_name: 'unternehmensprofil'},
    chatgpt_search: {campaign_source: 'chatgpt.com', campaign_medium: 'referral', campaign_name: 'ki-suche'},
  };
  const releaseCampaigns = {
    '/praxis/excel-listen-fuehrende-nullen-abgleichen/': {
      name: 'excel-dezember-2026',
      partners: ['excel-nervt', 'dach-excel-meetup', 'excel-stammtisch', 'excel-ganster', 'herbers-excel'],
    },
    '/artikel/ki-schulungsnachweis/': {
      name: 'ki-kompetenz-dezember-2026',
      partners: ['wb-web', 'digitalzentrum-berlin', 'personalwirtschaft', 'sveb', 'wko'],
    },
  };
  const releaseSocial = [
    {source: 'youtube', medium: 'community', channel: 'youtube_community'},
    {source: 'linkedin', medium: 'organic_social', channel: 'linkedin_organic'},
  ];
  const partnerChannel = source => source.replaceAll('-', '_');
  const knownAcquisition = new Set([
    ...Object.keys(acquisitionChannels),
    ...releaseSocial.map(item => item.channel),
    ...Object.values(releaseCampaigns).flatMap(item => item.partners.map(partnerChannel)),
  ]);
  const disabled = 'ga-disable-' + id;
  const path = location.pathname.replace(/\/index\.html$/, '/');
  const page = location.origin + path;
  const arcanumEntries = new Set(['footer', 'dozent', 'chatgpt', 'codex', 'excel', 'vertrieb', 'prozesse']);
  const journey = {
    finder_open: ['open'], finder_result: ['match', 'empty'], compare_open: ['open'],
    learning_open: ['open'], learning_course: ['open'], practice_to_course: ['open', 'after_task'], resource_open: ['open'],
    resource_download: ['excel_workbook', 'training_template'], share_copy: ['open'],
    exercise_checked: ['correct', 'retry'],
    learning_feedback: ['self_solved', 'solved_with_help', 'unclear_task', 'unclear_solution'],
    course_fit_feedback: ['criteria_clear', 'level_unclear', 'tool_unclear', 'time_unclear']
  };
  const denied = {
    analytics_storage: 'denied', ad_storage: 'denied',
    ad_user_data: 'denied', ad_personalization: 'denied'
  };
  let active = false;
  let loaded = false;
  let choice;
  let entry = path;
  try { choice = localStorage.getItem(key); } catch { /* Storage is optional. */ }
  window[disabled] = true;

  let referrer = '';
  try { referrer = new URL(document.referrer).origin + '/'; } catch { /* Direct visit. */ }

  function gtag() { window.dataLayer.push(arguments); }

  function isVideoCode(value) {
    return typeof value === 'string' && /^yt-[0-9]{6}$/.test(value)
      && Number(value.slice(3)) >= 1 && Number(value.slice(3)) <= lastVideoNumber;
  }

  function videoOnCurrentPage() {
    const isCourse = /^\/kurse\/[a-z0-9-]+\/$/.test(path) && path !== '/kurse/vergleichen/';
    const isGuide = /^\/artikel\/[a-z0-9-]+\/$/.test(path);
    const isPracticeCase = /^\/praxis\/[a-z0-9-]+\/$/.test(path);
    if (!isCourse && !isPracticeCase && !isGuide) return null;
    const values = new URLSearchParams(location.search).getAll('video');
    return values.length === 1 && isVideoCode(values[0]) ? values[0] : null;
  }

  function rememberVideo(code) {
    if (!code) return;
    try {
      sessionStorage.setItem(videoKey, JSON.stringify({code, until: Date.now() + campaignTimeout}));
    } catch { /* The campaign still applies on the current page. */ }
  }

  function continuingVideo() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(videoKey));
      if (saved && isVideoCode(saved.code) && saved.until > Date.now()) return saved.code;
      sessionStorage.removeItem(videoKey);
    } catch { /* An invalid or unavailable entry has no attribution. */ }
    return null;
  }

  function acquisitionOnCurrentPage() {
    const params = new URLSearchParams(location.search);
    const exactly = (key, value) => params.getAll(key).length === 1 && params.get(key) === value;
    const known = channel => ({channel, settings: acquisitionChannels[channel]});
    if (exactly('utm_source', 'chatgpt.com')) return known('chatgpt_search');
    if (exactly('utm_source', 'google') && exactly('utm_medium', 'organic')
        && exactly('utm_campaign', 'unternehmensprofil')) return known('google_business');
    const release = releaseCampaigns[path];
    if (!release || !exactly('utm_campaign', release.name)) return null;
    const source = params.get('utm_source');
    if (!source || !exactly('utm_source', source)) return null;
    const social = releaseSocial.find(item => item.source === source && exactly('utm_medium', item.medium));
    const partner = exactly('utm_medium', 'referral') && release.partners.includes(source);
    if (!social && !partner) return null;
    return {
      channel: social ? social.channel : partnerChannel(source),
      settings: {campaign_source: source, campaign_medium: social ? social.medium : 'referral', campaign_name: release.name},
    };
  }

  let pageAcquisition;

  function rememberAcquisition(channel) {
    if (!channel) return;
    pageAcquisition = {channel, until: Date.now() + campaignTimeout};
    try {
      sessionStorage.setItem(acquisitionKey, JSON.stringify(pageAcquisition));
    } catch { /* The campaign still applies on the current page. */ }
  }

  function continuingAcquisition() {
    try {
      const saved = JSON.parse(sessionStorage.getItem(acquisitionKey));
      if (saved && knownAcquisition.has(saved.channel) && saved.until > Date.now()) return saved.channel;
      sessionStorage.removeItem(acquisitionKey);
    } catch { /* An invalid or unavailable entry has no attribution. */ }
    return pageAcquisition?.until > Date.now() ? pageAcquisition.channel : null;
  }

  function start() {
    window[disabled] = false;
    active = true;
    const arrival = videoOnCurrentPage();
    const previousVideo = continuingVideo();
    let previousEntry;
    try { previousEntry = sessionStorage.getItem(landingKey); } catch { /* Optional storage. */ }
    const firstVideoVisit = arrival && (arrival !== previousVideo || path !== previousEntry);
    rememberVideo(arrival || previousVideo);
    const acquisition = acquisitionOnCurrentPage();
    if (arrival) {
      pageAcquisition = null;
      try { sessionStorage.removeItem(acquisitionKey); } catch { /* Optional storage. */ }
    } else if (acquisition) {
      try { sessionStorage.removeItem(videoKey); } catch { /* Optional storage. */ }
      rememberAcquisition(acquisition.channel);
    }
    try {
      entry = firstVideoVisit || acquisition ? path : sessionStorage.getItem(landingKey) || path;
      sessionStorage.setItem(landingKey, entry);
    } catch { /* Report the current page if storage is unavailable. */ }
    if (loaded) {
      gtag('consent', 'update', { ...denied, analytics_storage: 'granted' });
      return;
    }
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    gtag('consent', 'default', denied);
    gtag('consent', 'update', { ...denied, analytics_storage: 'granted' });
    // Apply the same defaults before the Google tag initializes any destination.
    // A destination-level config alone can emit an extra view with the raw URL.
    const pageSettings = {
      send_page_view: false, page_location: page, page_referrer: referrer,
      allow_google_signals: false, allow_ad_personalization_signals: false, cookie_expires: 15552000
    };
    gtag('set', pageSettings);
    gtag('js', new Date());
    const campaign = arrival ? {
      campaign_source: 'youtube', campaign_medium: 'video',
      campaign_name: 'ki-kurse', campaign_content: arrival
    } : (acquisition?.settings || {});
    gtag('config', id, { ...pageSettings, ...campaign });
    const channel = continuingAcquisition();
    gtag('event', 'page_view', {page_location: page, page_referrer: referrer,
      ...(firstVideoVisit ? {youtube_video: arrival} : {}),
      ...(channel ? {traffic_channel: channel} : {})});
    if (firstVideoVisit) {
      gtag('event', 'youtube_landing', {youtube_video: arrival, entry_page: path, page_location: page, page_referrer: referrer});
    }
    const tag = document.createElement('script');
    tag.async = true;
    tag.referrerPolicy = 'no-referrer';
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
    document.head.append(tag);
  }

  function stop() {
    active = false;
    pageAcquisition = null;
    window[disabled] = true;
    try {
      sessionStorage.removeItem(landingKey);
      sessionStorage.removeItem(videoKey);
      sessionStorage.removeItem(acquisitionKey);
    } catch { /* Optional storage. */ }
    for (const item of document.cookie.split(';')) {
      const name = item.split('=')[0].trim();
      if (name !== '_ga' && name !== '_ga_' + id.slice(2)) continue;
      for (const domain of ['', '; Domain=' + location.hostname]) {
        document.cookie = name + '=; Max-Age=0; Path=/; Secure; SameSite=Lax' + domain;
      }
    }
  }

  const panel = document.createElement('section');
  panel.className = 'analytics-settings';
  panel.setAttribute('aria-labelledby', 'analytics-heading');
  panel.hidden = true;
  panel.innerHTML = '<div><h2 id="analytics-heading" tabindex="-1">Optionale Statistik</h2>'
    + '<p>Mit Einwilligung zählen wir Besuche, Kurswahl und Klicks.</p>'
    + '<details><summary>Details zur Statistik</summary><p>Wir zählen Klicks auf Downloads und auf Links zu Udemy und Arcanum Prima. Kampagnen können bis zu 30 Minuten im selben Tab zugeordnet werden. '
    + '<a href="/datenschutz.html#statistik">Datenschutz</a></p></details></div>'
    + '<div class="analytics-actions"><button type="button" value="declined">Ablehnen</button>'
    + '<button type="button" value="accepted">Erlauben</button></div>';
  const mainContent = document.querySelector('main, [role="main"]');
  // A direct link can start well below the page header. Keep the choice in
  // normal flow at the entry point, without storing anything before consent.
  const entrySection = ['#aufgabe', '#ausgangsdaten'].includes(location.hash)
    ? mainContent?.querySelector('section' + location.hash) : null;
  const intro = entrySection?.querySelector(':scope > h2 + p') ||
    entrySection?.querySelector(':scope > h2');
  if (intro) intro.after(panel);
  else if (mainContent?.before) mainContent.before(panel);
  else document.body.append(panel);
  const settings = Array.from(document.querySelectorAll('[data-analytics-settings]'));
  let returnTo;
  for (const button of settings) {
    button.hidden = false;
    button.addEventListener('click', () => {
      returnTo = button;
      panel.hidden = false;
      panel.querySelector('h2').focus();
    });
  }
  for (const button of panel.querySelectorAll('button')) {
    button.addEventListener('click', () => {
      choice = button.value;
      try { localStorage.setItem(key, choice); } catch { /* Current page only. */ }
      if (choice === 'accepted') start();
      else if (active) stop();
      panel.hidden = true;
      const target = returnTo || entrySection || mainContent || document.querySelector('h1');
      if (target) {
        if (!returnTo && !target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
        target.focus({preventScroll: true});
      }
      returnTo = undefined;
    });
  }
  if (choice === 'accepted') start();
  else if (choice !== 'declined') panel.hidden = false;

  function recordJourney(action, value, course) {
    if (!active || !Object.hasOwn(journey, action) || !journey[action].includes(value)) return false;
    const channel = continuingAcquisition();
    const video = continuingVideo();
    gtag('event', 'site_journey', {
      journey_action: action, journey_value: value, entry_page: entry, page_location: page,
      ...(/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(course || '') ? {course_slug: course} : {}),
      ...(video ? {youtube_video: video} : channel ? {traffic_channel: channel} : {})
    });
    return true;
  }

  function recordAction(event) {
    if (!active || (event.type === 'auxclick' && event.button !== 1)) return;
    const project = event.target.closest('a[data-ap-entry]');
    if (project) {
      const position = project.dataset.apEntry;
      if (!event.isTrusted || event.defaultPrevented || (event.type === 'click' && event.button !== 0)
          || !arcanumEntries.has(position) || project.origin !== 'https://arcanumprima.com'
          || project.username || project.password) return;
      const params = new URLSearchParams(project.search);
      if (params.size !== 3 || params.get('utm_source') !== 'radar' || params.get('utm_medium') !== 'other'
          || !/^AP-[A-F0-9]{10}$/.test(params.get('utm_campaign'))) return;
      // Report only a known placement. The shared campaign code belongs to the destination.
      gtag('event', 'arcanum_click', {cta_position: position, transport_type: 'beacon'});
      return;
    }
    const link = event.target.closest('a[data-udemy-course][data-cta-position]');
    if (!link) {
      const sample = event.target.closest('a[data-practice-course][data-practice-position]');
      if (sample && sample.origin === location.origin && ['hero', 'aside'].includes(sample.dataset.practicePosition)) {
        gtag('event', 'course_practice_click', {
          course_slug: sample.dataset.practiceCourse, cta_position: sample.dataset.practicePosition,
          ...(continuingVideo() ? {youtube_video: continuingVideo()} : {}),
          entry_page: entry, page_location: page, page_referrer: referrer
        });
      }
      const step = event.target.closest('a[data-journey]');
      if (step && step.origin === location.origin) {
        recordJourney(step.dataset.journey, step.dataset.journeyValue || 'open', step.dataset.journeyCourse);
        if (step.hasAttribute('download') && step.dataset.journeyDownload) {
          recordJourney('resource_download', step.dataset.journeyDownload, step.dataset.journeyCourse);
        }
      }
      return;
    }
    if (link.hostname !== 'www.udemy.com') return;
    const attributedVideo = continuingVideo();
    const channel = continuingAcquisition();
    const attribution = attributedVideo ? {youtube_video: attributedVideo}
      : channel ? {traffic_channel: channel} : {};
    rememberVideo(attributedVideo);
    if (!attributedVideo) rememberAcquisition(channel);
    gtag('event', 'udemy_click', {
      course_slug: link.dataset.udemyCourse, cta_position: link.dataset.ctaPosition,
      entry_page: entry, page_location: page, page_referrer: referrer,
      transport_type: 'beacon', ...attribution
    });
  }
  document.addEventListener('click', recordAction, true);
  document.addEventListener('auxclick', recordAction, true);
  document.addEventListener('catalog_search', ({detail}) => {
    if (!active || !['query', 'filter', 'finder', 'sort'].includes(detail.action)) return;
    gtag('event', 'catalog_search', {
      search_action: detail.action, search_result: detail.result,
      tool_filter: detail.tool, level_filter: detail.level,
      topic_filter: detail.topic, duration_filter: detail.duration,
      ...(typeof detail.setup === 'string' && ['alle', 'browser', 'lokal'].includes(detail.setup) ? {setup_filter: detail.setup} : {}),
      page_location: page, page_referrer: referrer
    });
  });
  document.addEventListener('catalog_result_click', ({detail}) => {
    if (!active || !['finder', 'search', 'browse'].includes(detail.source)
      || !/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(detail.course)) return;
    gtag('event', 'catalog_result_click', {
      course_slug: detail.course, result_source: detail.source,
      page_location: page, page_referrer: referrer, transport_type: 'beacon'
    });
  });
  document.addEventListener('site_journey', event => {
    const {action, value, course} = event.detail || {};
    if (recordJourney(action, value, course) && event.cancelable) event.preventDefault();
  });
})();
