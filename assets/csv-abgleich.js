(() => {
  'use strict';

  const tool = document.querySelector('[data-csv-tool]');
  const {decode, read, compare, exportRows, status, maxBytes} = window.csvAbgleich;
  const message = tool.querySelector('[data-csv-message]');
  const output = tool.querySelector('[data-csv-output]');
  const preview = tool.querySelector('[data-csv-preview]');
  const previewNote = tool.querySelector('[data-csv-preview-note]');
  const totals = tool.querySelector('[data-csv-totals]');
  const submit = tool.querySelector('[type=submit]');
  const download = tool.querySelector('[data-csv-download]');
  const example = document.querySelector('[data-csv-example]');
  const samples = JSON.parse(document.querySelector('#csv-beispieldaten').textContent);
  const nextSteps = [...tool.querySelectorAll('[data-csv-next]')];
  const sources = [...tool.querySelectorAll('[data-csv-source]')].map(group => ({
    file: group.querySelector('input'),
    separator: group.querySelector('[data-separator]'),
    key: group.querySelector('[data-key]'),
    amount: group.querySelector('[data-amount]'),
    feedback: group.querySelector('[data-file-feedback]'),
    table: null,
    revision: 0,
  }));
  const filesReady = () => sources.every(source => source.table);
  let results = [];
  let usingExample = false;

  function clearResult() {
    output.hidden = true;
    results = [];
    preview.replaceChildren();
    totals.textContent = '';
    message.textContent = '';
  }

  function fill(select, headers, label) {
    select.replaceChildren(new Option(label, ''), ...headers.map((header, i) => new Option(header, i)));
  }

  function resetSource(source) {
    source.revision++;
    source.table = null;
    source.separator.disabled = false;
    source.key.disabled = source.amount.disabled = true;
    source.feedback.textContent = '';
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
    source.separator.disabled = sample;
    const label = sample ? 'Beispieldaten geladen. ' : '';
    source.feedback.textContent = label + table.rows.length.toLocaleString('de-DE') + ' Datenzeilen erkannt.';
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
      showSource(source, read(decode(buffer), source.separator.value));
    } catch (error) {
      if (source.revision !== revision) return;
      source.feedback.textContent = error.message || 'Die Datei konnte nicht gelesen werden.';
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
    output.querySelector('h2').focus();
  });

  tool.addEventListener('submit', event => {
    event.preventDefault();
    clearResult();
    if (!filesReady()) return;
    if (sources.some(source => source.key.value === '')) {
      message.textContent = 'Wähle für beide Dateien eine Schlüsselspalte.';
      sources.find(source => source.key.value === '').key.focus();
      return;
    }
    if (sources.filter(source => source.amount.value !== '').length === 1) {
      message.textContent = 'Wähle für die Mengenprüfung in beiden Dateien eine Mengenspalte.';
      sources.find(source => source.amount.value === '').amount.focus();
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
    const priority = results.filter(result => !['equal', 'matched'].includes(result.kind));
    const matches = results.filter(result => ['equal', 'matched'].includes(result.kind));
    const shown = [...priority, ...matches].slice(0, 100);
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
    previewNote.textContent = results.length > shown.length
      ? 'Die Vorschau zeigt 100 Einträge. Der Export enthält alle ' + results.length.toLocaleString('de-DE') + '.'
      : '';
    for (const step of nextSteps) {
      step.hidden = !step.dataset.csvNext.split(' ').some(kind => counts.has(kind));
    }
    output.hidden = false;
    const prefix = usingExample ? 'Beispiel mit fiktiven Daten. ' : '';
    message.textContent = prefix + results.length.toLocaleString('de-DE')
      + ' Ergebnisse. Die Vorschau zeigt Auffälligkeiten zuerst.';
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
