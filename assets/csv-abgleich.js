(() => {
  'use strict';

  const tool = document.querySelector('[data-csv-tool]');
  const {decode, read, compare, exportRows, status, maxBytes} = window.csvAbgleich;
  const message = tool.querySelector('[data-csv-message]');
  const output = tool.querySelector('[data-csv-output]');
  const preview = tool.querySelector('[data-csv-preview]');
  const previewNote = tool.querySelector('[data-csv-preview-note]');
  const resultTable = tool.querySelector('.csv-table');
  const scrollHint = tool.querySelector('#csv-tabellenhinweis');
  const cards = tool.querySelector('[data-csv-cards]');
  const resultFilter = tool.querySelector('[data-csv-filter]');
  const nextResults = tool.querySelector('[data-csv-more]');
  const totals = tool.querySelector('[data-csv-totals]');
  const submit = tool.querySelector('[type=submit]');
  const download = tool.querySelector('[data-csv-download]');
  const example = document.querySelector('[data-csv-example]');
  const samples = JSON.parse(document.querySelector('#csv-beispieldaten').textContent);
  const nextSteps = [...tool.querySelectorAll('[data-csv-next]')];
  const sources = [...tool.querySelectorAll('[data-csv-source]')].map(group => ({
    file: group.querySelector('input'),
    separator: group.querySelector('[data-separator]'),
    sheets: group.querySelector('[data-sheets]'),
    key: group.querySelector('[data-key]'),
    amount: group.querySelector('[data-amount]'),
    feedback: group.querySelector('[data-file-feedback]'),
    table: null,
    revision: 0,
  }));
  const filesReady = () => sources.every(source => source.table);
  let results = [];
  let usingExample = false;
  let visibleRows = 100;

  function clearResult() {
    output.hidden = true;
    results = [];
    preview.replaceChildren();
    cards.replaceChildren();
    totals.textContent = '';
    message.textContent = '';
    for (const source of sources) {
      source.key.removeAttribute('aria-invalid');
      source.amount.removeAttribute('aria-invalid');
    }
  }

  function fill(select, headers, label) {
    select.replaceChildren(new Option(label, ''), ...headers.map((header, i) => new Option(header, i)));
  }

  function resetSource(source) {
    source.revision++;
    source.table = null;
    source.separator.disabled = false;
    source.sheets.parentElement.hidden = true;
    source.book = null;
    source.key.disabled = source.amount.disabled = true;
    source.feedback.textContent = '';
    source.file.removeAttribute('aria-invalid');
    source.sheets.removeAttribute('aria-invalid');
    submit.disabled = true;
    fill(source.key, [], 'Spalte auswählen');
    fill(source.amount, [], 'Keine Mengenprüfung');
  }

  function showSource(source, table, sample = false) {
    source.table = table;
    fill(source.key, table.headers, 'Spalte auswählen');
    fill(source.amount, table.headers, 'Keine Mengenprüfung');
    if (sample || table.headers.length === 1) source.key.value = '0';
    if (sample) {
      source.amount.value = '1';
      source.separator.value = 'semicolon';
    }
    source.key.disabled = source.amount.disabled = false;
    source.separator.disabled = sample || Boolean(source.book);
    source.file.removeAttribute('aria-invalid');
    source.sheets.removeAttribute('aria-invalid');
    const label = sample ? 'Beispieldaten geladen. ' : '';
    source.feedback.textContent = label + table.rows.length.toLocaleString('de-DE') + ' Datenzeilen erkannt.';
  }

  function showSheet(source) {
    try {
      showSource(source, window.csvXlsx.rows(source.book, source.sheets.value));
    } catch (error) {
      source.table = null;
      source.key.disabled = source.amount.disabled = true;
      const field = source.sheets.parentElement.hidden ? source.file : source.sheets;
      field.setAttribute('aria-invalid', 'true');
      source.feedback.textContent = (error.message || 'Das Blatt konnte nicht gelesen werden.')
        + ' Wähle ein anderes Tabellenblatt oder prüfe die Überschriften in der ersten Zeile.';
    }
    submit.disabled = !filesReady();
  }

  async function load(source) {
    clearResult();
    resetSource(source);
    const revision = source.revision;
    const file = source.file.files[0];
    if (!file) return;
    try {
      if (file.size > maxBytes) throw new Error('Die Datei ist größer als 2 MB.');
      const buffer = await file.arrayBuffer();
      if (source.revision !== revision) return;
      if (/\.xlsx$/i.test(file.name)) {
        source.separator.disabled = true;
        const workbook = await window.csvXlsx.open(buffer);
        if (source.revision !== revision) return;
        const names = workbook.SheetNames.filter((name, index) => !workbook.Workbook?.Sheets?.[index]?.Hidden);
        if (!names.length) throw new Error('Das Arbeitsbuch enthält keine sichtbaren Tabellenblätter.');
        source.book = workbook;
        source.sheets.replaceChildren(...names.map(name => new Option(name, name)));
        source.sheets.parentElement.hidden = names.length < 2;
        showSheet(source);
      } else {
        showSource(source, read(decode(buffer), source.separator.value));
      }
    } catch (error) {
      if (source.revision !== revision) return;
      source.file.setAttribute('aria-invalid', 'true');
      source.feedback.textContent = (error.message || 'Die Datei konnte nicht gelesen werden.')
        + ' Korrigiere die Datei oder wähle eine andere aus.';
    }
    submit.disabled = !filesReady();
  }

  for (const source of sources) {
    source.file.addEventListener('change', () => {
      if (usingExample) {
        usingExample = false;
        for (const previous of sources) {
          previous.separator.value = 'auto';
          resetSource(previous);
        }
      }
      load(source);
    });
    source.separator.addEventListener('change', () => load(source));
    source.sheets.addEventListener('change', () => { clearResult(); showSheet(source); });
    source.key.addEventListener('change', clearResult);
    source.amount.addEventListener('change', clearResult);
  }

  example.addEventListener('click', () => {
    usingExample = true;
    sources.forEach((source, index) => {
      source.file.value = '';
      resetSource(source);
      showSource(source, read(samples[index], 'semicolon'), true);
    });
    submit.disabled = false;
    tool.requestSubmit();
  });

  tool.addEventListener('submit', event => {
    event.preventDefault();
    clearResult();
    if (!filesReady()) return;
    if (sources.some(source => source.key.value === '')) {
      message.textContent = 'Wähle für beide Dateien eine Schlüsselspalte.';
      const field = sources.find(source => source.key.value === '').key;
      field.setAttribute('aria-invalid', 'true');
      field.focus();
      return;
    }
    if (sources.filter(source => source.amount.value !== '').length === 1) {
      message.textContent = 'Wähle für die Mengenprüfung in beiden Dateien eine Mengenspalte.';
      const field = sources.find(source => source.amount.value === '').amount;
      field.setAttribute('aria-invalid', 'true');
      field.focus();
      return;
    }

    const settings = sources.map(source => ({
      key: Number(source.key.value),
      amount: source.amount.value === '' ? null : Number(source.amount.value),
    }));
    results = compare(sources.map(source => source.table), settings);
    const counts = new Map();
    for (const result of results) counts.set(result.kind, (counts.get(result.kind) || 0) + 1);
    totals.textContent = Object.entries(status)
      .filter(([kind]) => counts.has(kind))
      .map(([kind, label]) => counts.get(kind).toLocaleString('de-DE') + ' × ' + label).join(' · ');
    resultFilter.replaceChildren(new Option('Alle Befunde', ''), ...Object.entries(status)
      .filter(([kind]) => counts.has(kind))
      .map(([kind, label]) => new Option(label + ' (' + counts.get(kind) + ')', kind)));
    visibleRows = 100;
    showResults();
    for (const step of nextSteps) {
      step.hidden = !step.dataset.csvNext.split(' ').some(kind => counts.has(kind));
    }
    output.hidden = false;
    updateTableScroll();
    const prefix = usingExample ? 'Beispiel mit fiktiven Daten. ' : '';
    message.textContent = prefix + results.length.toLocaleString('de-DE')
      + ' Ergebnisse. Die Vorschau zeigt Auffälligkeiten zuerst.';
    output.querySelector('h2').focus();
  });

  function updateTableScroll() {
    const scrollable = resultTable.clientWidth > 0 && resultTable.scrollWidth > resultTable.clientWidth;
    scrollHint.hidden = !scrollable;
    if (scrollable) resultTable.tabIndex = 0;
    else resultTable.removeAttribute('tabindex');
  }
  if ('ResizeObserver' in window) new ResizeObserver(updateTableScroll).observe(resultTable);

  function showResults() {
    const filtered = results.filter(row => !resultFilter.value || row.kind === resultFilter.value);
    const isMatch = row => ['equal', 'matched'].includes(row.kind);
    const ordered = [...filtered.filter(row => !isMatch(row)), ...filtered.filter(isMatch)];
    const shown = ordered.slice(0, visibleRows);
    const rows = shown.map(row => {
      const tr = document.createElement('tr');
      for (const value of [row.key, status[row.kind], row.leftLines, row.rightLines,
        row.leftAmount, row.rightAmount, row.difference]) {
        const td = document.createElement('td');
        td.textContent = value || '–';
        tr.append(td);
      }
      return tr;
    });
    preview.replaceChildren(...rows);
    cards.replaceChildren(...shown.map(row => {
      const card = document.createElement('li');
      const key = document.createElement('strong');
      key.textContent = row.key || 'Ohne Schlüssel';
      const finding = document.createElement('span');
      finding.textContent = status[row.kind] + (row.difference ? ' · Differenz ' + row.difference : '');
      const details = document.createElement('details');
      const summary = document.createElement('summary');
      summary.textContent = 'Zeilen und Mengen';
      const note = document.createElement('p');
      note.textContent = 'Liste A, Zeile ' + (row.leftLines || '–') + ', Menge ' + (row.leftAmount || '–')
        + '. Liste B, Zeile ' + (row.rightLines || '–') + ', Menge ' + (row.rightAmount || '–') + '.';
      details.append(summary, note);
      card.append(key, finding, details);
      return card;
    }));
    previewNote.textContent = shown.length.toLocaleString('de-DE') + ' von ' + ordered.length.toLocaleString('de-DE')
      + ' passenden Befunden angezeigt. Der Export enthält alle ' + results.length.toLocaleString('de-DE') + ' Befunde.';
    nextResults.hidden = ordered.length <= shown.length;
  }

  resultFilter.addEventListener('change', () => { visibleRows = 100; showResults(); });
  nextResults.addEventListener('click', () => {
    visibleRows += 100;
    showResults();
    if (nextResults.hidden) previewNote.focus();
  });

  download.addEventListener('click', () => {
    if (!results.length) return;
    const url = URL.createObjectURL(new Blob([exportRows(results)], {type: 'text/csv;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'csv-abgleich-ergebnis.csv';
    document.body.append(link);
    link.click();
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 3000);
  });
  tool.hidden = example.hidden = false;
})();
