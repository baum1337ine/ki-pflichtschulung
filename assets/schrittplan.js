// Der sichtbare Aufgabentext bleibt die einzige Quelle für die Schritte.
(() => {
  for (const section of document.querySelectorAll('section.exercise:is(#mitmachbeispiel, #praxisbeispiel)')) {
    const list = section.querySelector(':scope > ol.goals');
    if (!list || !list.children.length) continue;
    const root = document.createElement('div');
    root.className = 'schrittplan';
    const top = document.createElement('div');
    top.className = 'plan-stand';
    const count = document.createElement('span');
    count.setAttribute('role', 'status');
    const bar = document.createElement('progress');
    bar.max = list.children.length;
    bar.setAttribute('aria-label', 'Abgehakte Schritte');
    top.append(count, bar);
    const checks = [];
    function update() {
      const n = checks.filter(el => el.checked).length;
      bar.value = n;
      count.textContent = n === checks.length ? 'Alle Schritte abgehakt' : n + ' von ' + checks.length + ' Schritten';
      root.classList.toggle('plan-voll', n === checks.length);
    }
    for (const li of list.children) {
      const box = document.createElement('input');
      box.type = 'checkbox';
      box.autocomplete = 'off';
      const label = document.createElement('label');
      const copy = document.createElement('span');
      copy.append(...li.childNodes);
      label.append(box, copy);
      li.append(label);
      checks.push(box);
      box.addEventListener('change', update);
    }
    const notes = document.createElement('details');
    const summary = document.createElement('summary');
    summary.textContent = 'Eigene Lösung notieren';
    const field = document.createElement('textarea');
    field.placeholder = 'Was hast du herausgefunden?';
    field.setAttribute('aria-label', 'Dein Entwurf für ' + section.querySelector('h2').textContent);
    field.rows = 4;
    field.maxLength = 3000;
    field.autocomplete = 'off';
    field.spellcheck = false;
    const hint = document.createElement('small');
    hint.textContent = 'Nur für diese Seite. Der Entwurf wird nicht gesendet. Verwende fiktive Daten.';
    const tools = document.createElement('div');
    const reset = document.createElement('button');
    reset.type = 'button';
    reset.textContent = 'Häkchen entfernen';
    reset.addEventListener('click', () => {
      checks.forEach(box => { box.checked = false; });
      update();
    });
    const download = document.createElement('button');
    download.type = 'button';
    download.textContent = 'Entwurf als TXT speichern';
    download.disabled = true;
    field.addEventListener('input', () => { download.disabled = !field.value.trim(); });
    download.addEventListener('click', () => {
      const text = [section.querySelector('h2').textContent, '',
        ...checks.map(box => (box.checked ? '[x] ' : '[ ] ') + box.parentElement.textContent),
        '', field.value, '', document.querySelector('[rel=canonical]').href + '#' + section.id].join('\n');
      const url = URL.createObjectURL(new Blob([text], {type: 'text/plain;charset=utf-8'}));
      const a = document.createElement('a');
      a.href = url;
      a.download = 'Arbeitsprobe-' + section.id + '.txt';
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    });
    tools.append(download, reset);
    notes.append(summary, hint, field, tools);
    list.before(root);
    root.append(top, list, notes);
    update();
  }
})();
