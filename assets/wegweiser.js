// Direkte Links bleiben sichtbar und unabhängig von der lokalen Suche erreichbar.
(() => {
  const canvas = document.querySelector('.lernfigur');
  let base = canvas?.dataset.figur;
  function show(key) {
    if (!canvas || canvas.dataset.figur === key) return;
    canvas.dataset.figur = key;
    canvas.dispatchEvent(new CustomEvent('lernfigur', {detail: key}));
  }

  const finder = document.querySelector('.wissenssuche');
  if (finder) {
    const input = finder.querySelector('input');
    const status = finder.querySelector('[role=status]');
    const reset = finder.querySelector('button');
    const normalize = str => str.toLocaleLowerCase('de-DE').replace(/ß/g, 'ss')
      .replace(/ä/g, 'ae').replace(/ö/g, 'oe').replace(/ü/g, 'ue')
      .normalize('NFD').replace(/\p{M}/gu, '').replace(/[^a-z0-9]+/g, ' ').trim();
    const sections = [...document.querySelectorAll('.knowledge-section, #eu-ai-act')].map(section => ({
      section, rows: [...section.querySelectorAll('.course-grid > li')].map(item => {
        const link = item.querySelector('a');
        const terms = normalize([link.textContent, item.querySelector('p')?.textContent, link.pathname,
          section.id === 'eu-ai-act' ? 'EU AI Act KI Verordnung' : ''].join(' '));
        return {item, terms};
      })
    }));
    const themes = {'daten-pruefen':'daten', quellen:'chatgpt', 'eu-ai-act':'compliance', praxisanleitungen:'themen'};
    function filter() {
      const parts = normalize(input.value).split(' ').filter(Boolean);
      let total = 0, first;
      for (const {section, rows} of sections) {
        let count = 0;
        for (const {item, terms} of rows) {
          item.hidden = !parts.every(word => terms.includes(word));
          if (!item.hidden) count++;
        }
        section.hidden = !count;
        if (count && !first) first = section.id;
        total += count;
      }
      reset.hidden = !input.value;
      status.textContent = !parts.length ? '' : total ? total + ' Treffer' :
        'Kein Treffer. Versuche „Excel“, „AI Act“ oder „Python“.';
      base = parts.length ? (themes[first] || 'suche') : 'chatgpt';
      show(base);
    }
    const clear = () => { input.value = ''; filter(); };
    reset.addEventListener('click', () => { clear(); input.focus(); });
    input.addEventListener('input', filter);
    input.addEventListener('keydown', event => {
      if (event.key === 'Escape') clear();
      if (event.key === 'Enter' && !event.isComposing) {
        document.querySelector(':is(.knowledge-section, #eu-ai-act):not([hidden]) .course-grid > li:not([hidden]) a')?.focus();
      }
    });
    for (const a of document.querySelectorAll('.knowledge-intro nav a')) a.addEventListener('click', clear);
    window.addEventListener('pageshow', filter);
    window.addEventListener('hashchange', () => {
      if (document.getElementById(location.hash.slice(1))?.closest('[hidden]')) clear();
    });
    finder.hidden = false;
    filter();
  }

  const count = document.querySelector('#praxis-anzahl');
  if (count) {
    document.querySelector('a[href="#weitere-werkzeuge"]').addEventListener('click', () => {
      document.getElementById('praxis-filter').reset();
      document.getElementById('praxisfaelle').hidden = false;
    });
    const update = () => {
      const active = document.getElementById('praxisfaelle').hidden;
      const first = document.querySelector('[data-practice-group]:not([hidden])');
      base = active ? first?.dataset.motiv || 'suche' : 'daten';
      show(base);
    };
    new MutationObserver(update).observe(count, {childList: true});
    update();
  }
  let focused, pointed;
  const refresh = () => show(pointed || focused || base);
  for (const link of document.querySelectorAll('.knowledge-intro a[data-motiv], .example-grid li')) {
    const key = link.dataset.motiv || link.querySelector('[data-motiv]')?.dataset.motiv;
    if (!key) continue;
    link.addEventListener('focusin', () => { focused = key; pointed = null; refresh(); });
    link.addEventListener('focusout', () => { focused = null; refresh(); });
    link.addEventListener('pointerenter', e => { if (e.pointerType !== 'touch') { pointed = key; refresh(); } });
    link.addEventListener('pointerleave', () => { pointed = null; refresh(); });
  }
})();
