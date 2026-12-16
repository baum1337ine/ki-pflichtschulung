// Der Build setzt hier nur die Fragen des jeweiligen Bereichs ein.
(() => {
  const sets = /* FRAGEN */ {};
  const area = document.getElementById('selbst-pruefen');
  if (!area) return;
  const slug = new URL(document.querySelector('link[rel="canonical"]').href).pathname.split('/')[2];
  const starts = [...document.querySelectorAll('button[data-fall]')];
  let trigger;
  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (cls) el.className = cls;
    if (tag === 'button') el.type = 'button';
    return el;
  }
  function focusRound() {
    area.focus({preventScroll: true});
    area.scrollIntoView({block: 'start'});
  }
  function hideRound() {
    area.hidden = true;
    trigger.setAttribute('aria-expanded', 'false');
    trigger.focus();
    trigger = null;
  }
  function round(key, step, focus) {
    const tasks = sets[key];
    const task = tasks[step];
    const final = step + 1 === tasks.length;
    area.hidden = false;
    area.tabIndex = -1;
    area.setAttribute('role', 'region');
    area.setAttribute('aria-labelledby', 'probe-titel');
    area.dataset.status = 'offen';
    const head = node('div', '', 'probe-kopf');
    const info = node('div', '', 'probe-info');
    info.append(node('span', tasks.length > 1 ? 'Frage ' + (step + 1) + ' von ' + tasks.length : 'Kurztest'));
    if (trigger) {
      const close = node('button', 'Schließen');
      close.addEventListener('click', hideRound);
      info.append(close);
    }
    const title = node('h3', task.title);
    title.id = 'probe-titel';
    head.append(info, title, node('p', task.evidence));
    const body = node('div', '', 'probe-antworten');
    const question = node('strong', task.question);
    question.id = 'probe-frage';
    const choices = node('div', '', 'probe-auswahl');
    choices.setAttribute('role', 'group');
    choices.setAttribute('aria-labelledby', question.id);
    const feedback = node('div', '', 'probe-feedback');
    feedback.setAttribute('role', 'status');
    feedback.setAttribute('aria-atomic', 'true');
    const bottom = node('div', '', 'probe-fuss');
    const restart = node('button', 'Neu versuchen');
    restart.addEventListener('click', () => round(key, 0, true));
    const next = node('button', 'Nächste Frage →');
    next.dataset.weiter = '';
    next.addEventListener('click', () => round(key, step + 1, true));
    const link = node('a');
    if (trigger) {
      const target = trigger.closest('li').querySelector('a');
      link.href = target.href + '#aufgabe';
      link.textContent = 'Mit den Testdaten weiter →';
    } else {
      const target = document.querySelector('#loesung, #durchfuehrung, #plan');
      if (target) {
        link.href = '#' + target.id;
        link.textContent = ({loesung: 'Musterlösung ansehen', durchfuehrung: 'Prüfweg ansehen', plan: 'Zum Plan'})[target.id] + ' →';
      }
    }
    bottom.hidden = true;
    if (!final) bottom.append(next);
    else if (link.hasAttribute('href')) bottom.append(link);
    bottom.append(restart);

    task.choices.forEach(({label, feedback: explanation}, i) => {
      const option = node('button');
      option.dataset.antwort = i;
      const mark = node('span', String.fromCharCode(65 + i));
      mark.setAttribute('aria-hidden', 'true');
      option.append(mark, document.createTextNode(label));
      option.setAttribute('aria-pressed', 'false');
      option.addEventListener('click', () => {
        const ok = i === task.correct;
        area.dataset.status = ok ? 'richtig' : 'falsch';
        for (const btn of choices.children) {
          btn.setAttribute('aria-pressed', String(btn === option));
          btn.firstElementChild.textContent = btn === option ? (ok ? '✓' : '×') : String.fromCharCode(65 + Number(btn.dataset.antwort));
        }
        feedback.replaceChildren(node('strong', ok ? 'Richtig.' : 'Noch nicht ganz.'), document.createTextNode(' ' + explanation));
        if (!ok) feedback.append(node('span', 'Wähle eine andere Antwort.'));
        bottom.hidden = !ok;
        // Auf kleinen Bildschirmen bleibt der Bezug zur gewählten Antwort erhalten.
        const rect = feedback.getBoundingClientRect();
        if (rect.bottom > innerHeight - 14) feedback.scrollIntoView({block: 'nearest'});
      });
      choices.append(option);
    });
    body.append(question, choices, feedback, bottom);
    area.replaceChildren(head, body);
    if (focus) focusRound();
  }

  for (const button of starts) {
    if (!sets[button.dataset.fall]) continue;
    button.hidden = false;
    button.setAttribute('aria-label', 'Kurztest starten · ' + button.closest('li').querySelector('a').textContent);
    button.addEventListener('click', () => {
      if (trigger === button) return hideRound();
      trigger?.setAttribute('aria-expanded', 'false');
      trigger = button;
      trigger.setAttribute('aria-expanded', 'true');
      round(button.dataset.fall, 0, true);
    });
  }
  if (starts.length) {
    area.addEventListener('keydown', e => {
      if (e.key === 'Escape' && trigger) hideRound();
    });
  } else if (Object.hasOwn(sets, slug)) {
    round(slug, 0, false);
    const jump = document.querySelector('.probe-weg');
    if (jump) jump.hidden = false;
  }
})();
