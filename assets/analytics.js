(() => {
  const script = document.currentScript;
  const id = script.dataset.measurementId;
  if (!/^G-[A-Z0-9]+$/.test(id) || location.hostname !== 'ki-pflichtschulung.online') return;

  const key = 'kip-analytics-choice-v1';
  const landingKey = 'kip-analytics-entry';
  const disabled = 'ga-disable-' + id;
  const path = location.pathname.replace(/\/index\.html$/, '/');
  const page = location.origin + path;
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

  function start() {
    window[disabled] = false;
    active = true;
    try {
      entry = sessionStorage.getItem(landingKey) || path;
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
    gtag('js', new Date());
    gtag('config', id, {
      send_page_view: false, page_location: page, page_referrer: referrer,
      allow_google_signals: false, allow_ad_personalization_signals: false, cookie_expires: 15552000
    });
    gtag('event', 'page_view', {page_location: page, page_referrer: referrer});
    const tag = document.createElement('script');
    tag.async = true;
    tag.referrerPolicy = 'no-referrer';
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
    document.head.append(tag);
  }

  function stop() {
    active = false;
    window[disabled] = true;
    try { sessionStorage.removeItem(landingKey); } catch { /* Optional storage. */ }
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
    + '<p>Wenn du zustimmst, messen wir mit Google Analytics Seitenaufrufe und Klicks zu Udemy. '
    + '<a href="/datenschutz.html#statistik">Datenschutz</a></p></div>'
    + '<div class="analytics-actions"><button type="button" value="declined">Ablehnen</button>'
    + '<button type="button" value="accepted">Erlauben</button></div>';
  document.body.append(panel);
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
      (returnTo || settings[0])?.focus({preventScroll: true});
    });
  }
  if (choice === 'accepted') start();
  else if (choice !== 'declined') panel.hidden = false;

  function recordBooking(event) {
    if (!active || (event.type === 'auxclick' && event.button !== 1)) return;
    const link = event.target.closest('a[data-udemy-course][data-cta-position]');
    if (!link || link.hostname !== 'www.udemy.com') return;
    gtag('event', 'udemy_click', {
      course_slug: link.dataset.udemyCourse, cta_position: link.dataset.ctaPosition,
      entry_page: entry, page_location: page, page_referrer: referrer,
      transport_type: 'beacon'
    });
  }
  document.addEventListener('click', recordBooking, true);
  document.addEventListener('auxclick', recordBooking, true);
  document.addEventListener('catalog_search', ({detail}) => {
    if (!active) return;
    gtag('event', 'catalog_search', {
      tool_filter: detail.tool, level_filter: detail.level, search_result: detail.result
    });
  });
})();
