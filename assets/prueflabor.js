(() => {
  'use strict';

  function node(tag, value) {
    const element = document.createElement(tag);
    element.textContent = value;
    return element;
  }

  function findData(text, delimiter) {
    if (text.length > 50000) throw new Error('Kürze den Auszug auf höchstens 50.000 Zeichen.');
    const {headers, rows} = window.csvAbgleich.read(text, delimiter);
    if (headers.length < 2) throw new Error('Nur eine Spalte erkannt. Prüfe das Trennzeichen oder ergänze eine zweite Spalte.');
    const fields = {empty: [], duplicate: [], repeated: [], zeros: []};
    const seen = new Map();
    const keys = new Map();
    for (const {line, values} of rows) {
      const key = values[0];
      const record = JSON.stringify(values);
      if (seen.has(record)) fields.duplicate.push('Z. ' + line + ' wie ' + seen.get(record));
      else seen.set(record, line);
      if (key.trim()) {
        if (keys.has(key)) fields.repeated.push('Z. ' + line + ' wie ' + keys.get(key));
        else keys.set(key, line);
      }
      values.forEach((value, index) => {
        const position = 'Z. ' + line + ' Sp. ' + (index + 1);
        if (!value.trim()) fields.empty.push(position);
        if (/^0\d+$/.test(value.trim())) fields.zeros.push(position);
      });
    }
    const summary = (label, values) => label + ' · ' + values.length +
      (values.length ? ' (' + values.slice(0, 4).join(', ') + (values.length > 4 ? ', …' : '') + ')' : '');
    return {
      title: rows.length + (rows.length === 1 ? ' Datenzeile' : ' Datenzeilen') +
        ' mit je ' + headers.length + ' Spalten',
      lines: [
        summary('Leere Felder', fields.empty),
        summary('Vollständige Wiederholungen', fields.duplicate),
        summary('Wiederholte Kennungen', fields.repeated),
        summary('Ziffernfolgen mit führender Null', fields.zeros),
      ],
      hint: 'Die Kopfzeile zählt als Zeile 1. Kennungen werden exakt verglichen. Prüfe Wiederholungen vor dem Löschen. Importiere Kennungen mit Nullen als Text.',
    };
  }

  const criteria = [
    ['Aufgabe', ['fasse', 'vergleiche', 'prüfe', 'nenne', 'ordne', 'schreibe', 'erstelle', 'analysiere'], 'Welche Handlung soll die KI ausführen?'],
    ['Material', ['notizen', 'notiz', 'protokoll', 'dokument', 'quelle', 'quellen', 'auszug', 'datei'], 'Auf welches Material darf sie sich stützen?'],
    ['Ausgabeform', ['tabelle', 'liste', 'stichpunkte', 'spalten', 'absatz', 'json', 'csv'], 'Wie soll die Antwort aussehen?'],
    ['Unsicherheit', ['offen', 'unklar', 'fehlende', 'fehlt', 'unbekannt', 'unbelegt', 'rückfrage'], 'Was soll bei fehlenden Angaben passieren?'],
  ];
  function findWords(text) {
    if (!text.trim()) throw new Error('Gib eine kurze Anweisung für die Übung ein.');
    if (text.length > 5000) throw new Error('Kürze den Übungsprompt auf höchstens 5.000 Zeichen.');
    const words = new Set(text.normalize('NFC').toLowerCase().match(/\p{L}+/gu) || []);
    let found = 0;
    const lines = criteria.map(([label, signals, question]) => {
      const match = signals.find(term => words.has(term));
      if (match) found++;
      return label + ' · ' + (match ? '„' + match + '“ gefunden.' :
        'Kein Treffer. ' + question + ' Beispiele sind „' + signals.slice(0, 2).join('“ und „') + '“.');
    });
    return {title: 'Signalwörter in ' + found + ' von 4 Bereichen', lines,
      hint: 'Der Check sucht einzelne Wörter aus einer festen Liste. Andere Formulierungen können genauso gut funktionieren.'};
  }

  function quiz(block, fields) {
    const reasons = block.querySelectorAll('.pl-solution li');
    let correct = 0;
    const lines = fields.map((field, i) => {
      const ok = field.value === field.dataset.answer;
      if (ok) correct++;
      return (i + 1) + (ok ? ' · Richtig. ' : ' · Prüfe noch einmal. ') + reasons[i].textContent;
    });
    const math = block.querySelector('.pl-solution p');
    return {title: correct + ' von ' + fields.length + ' richtig', lines, hint: math?.textContent};
  }

  function profile(block, fields) {
    const links = fields.filter(field => field.value !== '2')
      .sort((a, b) => Number(a.value) - Number(b.value)).slice(0, 2)
      .map(field => {
        const link = node('a', field.dataset.title);
        link.href = '#' + field.dataset.skill;
        return link;
      });
    if (!links.length) links.push(block.querySelector('.action-link').cloneNode(true));
    return {title: 'Dein nächster Schritt', lines: links, hint: 'Versuche zuerst die Aufgabe ohne Hilfe. Vergleiche dann deinen Weg mit der Lösung.'};
  }

  for (const block of document.querySelectorAll('.pl-block')) {
    const controls = block.querySelector('fieldset');
    const fields = [...controls.querySelectorAll('textarea, select')];
    const output = block.querySelector('.pl-result');
    const actions = block.querySelector('.pl-actions');
    const details = block.querySelector('details');
    const feedback = node('span', '');
    feedback.className = 'pl-error';
    feedback.id = 'pl-error-' + block.id;
    const clear = () => {
      feedback.remove();
      output.replaceChildren();
      for (const field of fields) {
        field.removeAttribute('aria-invalid');
        field.removeAttribute('aria-describedby');
      }
    };
    function show({title, lines, hint}) {
      const list = document.createElement('ul');
      for (const line of lines) {
        const item = document.createElement('li');
        item.append(line);
        list.append(item);
      }
      output.replaceChildren(node('strong', title), list);
      if (hint) output.append(node('p', hint));
      output.focus();
    }
    function warn(field, message) {
      field.setAttribute('aria-invalid', 'true');
      feedback.textContent = message;
      field.after(feedback);
      field.setAttribute('aria-describedby', feedback.id);
      field.focus();
    }
    controls.addEventListener('input', clear);
    controls.addEventListener('change', clear);
    actions.querySelector('[data-reset]').addEventListener('click', () => {
      clear();
      details.open = false;
      for (const field of fields) {
        if (field.tagName === 'TEXTAREA') field.value = field.defaultValue;
        else field.selectedIndex = 0;
      }
      fields[0].focus();
    });
    actions.querySelector('[data-check]').addEventListener('click', () => {
      clear();
      const empty = fields.find(field => field.tagName === 'SELECT' && !field.value);
      if (empty) return warn(empty, 'Bitte triff für jede Zeile eine Auswahl.');
      if (block.id === 'daten' || block.id === 'prompt') {
        try {
          show(block.id === 'daten' ? findData(fields[0].value, fields[1].value) : findWords(fields[0].value));
        } catch (error) {
          warn(fields[0], error.message);
        }
      } else {
        show(block.id === 'profil' ? profile(block, fields) : quiz(block, fields));
      }
    });
    controls.disabled = false;
    actions.hidden = false;
  }
})();
