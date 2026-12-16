// Ausschließlich die fiktiven Belege der Arbeitsprobe. Die Daten kommen beim Build aus dem Download.
(() => {
  const work = document.getElementById('falllabor');
  if (!work) return;
  const data = JSON.parse(document.getElementById('falldaten').textContent);
  const controls = document.createElement('div');
  const answer = document.createElement('div');
  answer.setAttribute('role', 'status');
  answer.setAttribute('aria-atomic', 'true');
  const reset = document.createElement('button');
  reset.type = 'button';
  reset.textContent = 'Noch einmal';
  const euro = cents => (cents / 100).toLocaleString('de-DE', {style:'currency', currency:'EUR'});
  function text(tag, copy) {
    const el = document.createElement(tag);
    el.textContent = copy;
    return el;
  }
  function intro(title, task) {
    work.append(text('h3', title), text('p', task), controls, answer, reset);
    work.hidden = false;
  }
  function result(title, message, ok = false) {
    answer.replaceChildren(text('strong', title), text('span', message));
    answer.classList.toggle('stimmt', ok);
  }
  function box(name) {
    const label = document.createElement('label');
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.autocomplete = 'off';
    label.append(input, text('span', name));
    controls.append(label);
    return input;
  }
  function menu(name, values) {
    const label = text('label', name);
    const select = document.createElement('select');
    select.autocomplete = 'off';
    for (const choice of values) select.add(new Option(choice));
    label.append(select);
    controls.append(label);
    return select;
  }
  function table(rows, headings) {
    const t = document.createElement('table');
    const head = t.createTHead().insertRow();
    headings.forEach(title => head.append(text('th', title)));
    const body = t.createTBody();
    rows.forEach(values => {
      const row = body.insertRow();
      values.forEach(value => row.append(text('td',value)));
    });
    return t;
  }
  function ledger(rows) {
    const pdf = 'netto_cent' in rows[0];
    const rule = pdf ? 'freigegeben' : 'verbucht';
    const items = rows.map(row => {
      const value = pdf ? row.netto_cent : row.betrag;
      const cents = value === '' ? null : pdf ? Number(value) : Math.round(Number(value) * 100);
      const name = [row.beleg, row.datum.split('-').reverse().join('.'), row.status].join(' · ');
      const input = box(name);
      input.parentElement.append(text('b', cents === null ? 'Betrag fehlt' : euro(cents)));
      return {input, cents, id: row.beleg, problem: row.status !== rule ? row.status :
        !row.datum.startsWith('2026-11-') ? 'anderer Monat' : cents === null ? 'Betrag fehlt' : ''};
    });
    const valid = new Set(items.filter(item => !item.problem).map(item => item.id));
    intro('Welche Belege zählen?', 'Stelle den Novemberbericht zusammen. Wähle alle Belege mit dem Status „' + rule + '“ aus. Jeder Beleg zählt einmal. Achte auf das Vorzeichen.');
    return () => {
      const selected = items.filter(item => item.input.checked);
      const ids = new Set();
      let issue = '';
      for (const item of selected) {
        const reason = item.problem || (ids.has(item.id) ? 'bereits enthalten' : '');
        if (!issue && reason) issue = item.id + ' · ' + reason + '. ';
        ids.add(item.id);
      }
      const unknown = selected.some(item => item.cents === null);
      const total = unknown ? 'Summe offen' : euro(selected.reduce((sum,item) => sum + item.cents, 0));
      const ok = !issue && ids.size === valid.size;
      result(total + ' · ' + selected.length + (selected.length === 1 ? ' Zeile' : ' Zeilen'),
        ok ? 'Richtig zusammengestellt. Alle passenden Novemberbelege sind genau einmal enthalten.' :
        issue ? issue + (unknown ? 'Eine leere Zelle ist kein Betrag von null Euro.' : 'Nimm die betreffende Zeile aus deiner Auswahl.') :
        selected.length ? 'Es fehlt noch mindestens ein passender Beleg.' : 'Wähle eine Zeile, um die Summe zu verändern.', ok);
    };
  }
  function offers([a,b]) {
    const freight = box('Angebot A mit Fracht berechnen');
    const discount = box('Angebot B innerhalb von ' + b.skonto_tage + ' Tagen bezahlen');
    const toCents = n => Math.round(Number(n.replace(',', '.')) * 100);
    const packs = Math.ceil(100 / Number(a.stueck_pro_einheit));
    intro('Was verändert den Preis?', '100 Mappen kosten bei A ' + packs + ' × ' + a.preis_netto_eur + ' € zuzüglich ' + a.fracht_eur +
      ' € Fracht. B bietet das Los für ' + b.preis_netto_eur + ' € inklusive Fracht und ' + b.skonto_prozent + ' % Skonto bei schneller Zahlung.');
    return () => {
      const x = packs * toCents(a.preis_netto_eur) + (freight.checked ? toCents(a.fracht_eur) : 0);
      const y = Math.round(toCents(b.preis_netto_eur) * (100 - (discount.checked ? Number(b.skonto_prozent) : 0)) / 100);
      result('A ' + euro(x) + ' · B ' + euro(y), !freight.checked ?
        'A sieht günstiger aus. Was passiert, wenn du die Fracht hinzurechnest?' :
        'B ist ' + euro(x-y) + ' günstiger. Die rechtzeitige Ankunft ist bei B noch offen. Das Versanddatum allein reicht als Zusage nicht aus.', freight.checked);
    };
  }
  function csv(rows) {
    const quote = box('Text in Anführungszeichen als ein Feld lesen');
    const blank = box('Leere Mengen durch null ersetzen');
    const lines = rows.trim().split(/\r?\n/);
    const source = text('pre', rows.trim());
    controls.prepend(source);
    intro('Teste zwei Importregeln', 'Verändere die Regeln für diese Beispieldatei. Beobachte besonders den Hinweis bei A1 und die Mengen von B2 und C3.');
    const preview = document.createElement('div');
    preview.className = 'labor-tabelle';
    controls.append(preview);
    return () => {
      // Vergleich für diese festen drei Beispielzeilen, kein Parser für freie Eingaben.
      const cells = lines.slice(1).map(line => {
        const values = quote.checked ? line.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).map(v => v.replace(/^"|"$/g,'')) : line.split(',');
        return values.map((v,i) => v || (blank.checked && i===2 ? '0' : 'leer'));
      });
      const heads = ['Artikel','Hinweis','Menge'];
      if (!quote.checked) heads.push('Rest');
      preview.replaceChildren(table(cells,heads));
      result(quote.checked && !blank.checked ? 'Import stimmt' : 'Import prüfen', !quote.checked ?
        'Bei A1 verrutscht die Menge in die vierte Spalte. Das Komma gehört zum Hinweis.' :
        blank.checked ? 'Bei C3 fehlt die Angabe. Die Null würde eine bekannte Menge vortäuschen.' :
        '„Griff, rot“ bleibt zusammen. B2 hat die Menge null und C3 bleibt offen.', quote.checked && !blank.checked);
    };
  }
  function workshop(file) {
    controls.append(text('pre',file.split('Prüfauftrag')[0].trim()));
    const time = menu('Beginn', ['Zeit wählen','14:00 Uhr', '15:30 Uhr']);
    const room = menu('Raum', ['Raum wählen','Raum A','Raum C']);
    const proof = menu('Beleg', ['Quelle wählen','A1','B2','C3']);
    intro('Baue den Aushang', 'Wähle Zeit, Raum und den Beleg, der beides bestätigt. Dein Aushang ändert sich direkt.');
    return () => {
      const ok = time.selectedIndex === 2 && room.selectedIndex === 1 && proof.selectedIndex === 2;
      const line = [time, room, proof].map(field => field.selectedIndex ? field.value : '…').join(' · ');
      result('Freitag · ' + line, time.selectedIndex === 1 ? 'A1 wurde geändert. Prüfe den Vermerk vom 4. November.' :
        room.selectedIndex === 2 ? 'Raum C wurde erst angefragt. Welche Freigabe gilt?' :
        proof.selectedIndex && proof.selectedIndex !== 2 ? 'Diese Quelle belegt den aktuellen Stand nicht. Schau auf Datum und Status.' :
        ok ? 'Der Aushang stimmt mit B2 überein. Die Anfrage zu Raum C bleibt separat offen.' : 'Ergänze die offenen Angaben.', ok);
    };
  }
  function pilot(file) {
    const [rules, examples] = file.split('\nT1 | ');
    controls.append(text('pre',rules.slice(rules.indexOf('R1:')).trim()));
    const fields = ('T1 | ' + examples).split('Prüfauftrag')[0].trim().split(/\r?\n/).map(row =>
      menu(row, ['Entscheidung wählen','Intern testen','Dateneingabe anhalten','Versand stoppen']));
    intro('Was gibst du frei?', 'Entscheide für jeden Entwurf anhand der drei Regeln dieses fiktiven Teams.');
    return () => {
      const correct = fields.filter((field,i) => field.selectedIndex === i+1).length;
      const wrong = fields.findIndex((field,i) => field.selectedIndex && field.selectedIndex !== i+1);
      const hints = ['T1 bleibt intern. Eine Person übernimmt die Prüfung.', 'T2 enthält eine echte Kundennummer. Prüfe R1.', 'T3 würde die menschliche Freigabe umgehen. Prüfe R3.'];
      result(correct + ' von 3 richtig', hints[wrong] || (correct === 3 ? 'Die drei Entscheidungen passen zu den Regeln des Teams.' : 'Ordne die verbleibenden Fälle zu.'), correct === 3);
    };
  }
  const run = {ledger, offers, csv, workshop, pilot}[data.kind](data.rows);
  controls.addEventListener('change', run);
  reset.addEventListener('click', () => {
    for (const field of controls.querySelectorAll('input, select')) {
      if (field.tagName === 'SELECT') field.selectedIndex = 0;
      else field.checked = false;
    }
    run();
    controls.querySelector('input, select').focus();
  });
  run();
})();
