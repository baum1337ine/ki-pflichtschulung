(() => {
  const demo = document.querySelector('[data-excel-import]');
  if (!demo) return;

  const options = demo.querySelector('[data-import-options]');
  const output = demo.querySelector('[data-import-output]');
  const results = demo.querySelector('[data-import-results]');
  const message = demo.querySelector('[data-import-message]');
  const rows = [...demo.querySelectorAll('[data-import-source] tr')].map(row => ({
    list: row.dataset.list,
    article: row.querySelector('[data-article]').textContent,
    quantity: Number(row.querySelector('[data-quantity]').textContent)
  }));

  function groupRows(numeric) {
    const groups = new Map();
    for (const row of rows) {
      // Only digit-only article numbers are affected by this import simulation.
      const key = numeric && /^\d+$/.test(row.article) ? row.article.replace(/^0+(?=\d)/, '') : row.article;
      if (!groups.has(key)) groups.set(key, {bestand: [], lieferung: [], articles: new Set()});
      const group = groups.get(key);
      group[row.list].push(row.quantity);
      group.articles.add(row.article);
    }
    return groups;
  }

  function verdict({bestand, lieferung, articles}) {
    if (articles.size > 1) return 'Offen: zwei Artikel mit demselben Schlüssel';
    if (bestand.length > 1 || lieferung.length > 1) return 'Offen: Mehrfachtreffer prüfen';
    if (!bestand.length) return 'Nur in der Lieferung';
    if (!lieferung.length) return 'Nur im Bestand';
    const difference = lieferung[0] - bestand[0];
    if (!difference) return 'Gleiche Menge';
    return `${difference > 0 ? '+' : ''}${difference} in der Lieferung`;
  }

  function amount(values) {
    if (values.length > 1) return `${values.length} Zeilen`;
    return values.length ? String(values[0]) : 'Fehlt';
  }

  function resultRow(key, group) {
    const tr = document.createElement('tr');
    const header = document.createElement('th');
    header.scope = 'row';
    header.textContent = key;
    tr.append(header);
    for (const value of [amount(group.bestand), amount(group.lieferung), verdict(group)]) {
      tr.insertCell().textContent = value;
    }
    return tr;
  }

  function render() {
    const numeric = options.querySelector('input:checked').value === 'number';
    const groups = groupRows(numeric);
    results.replaceChildren(...[...groups].map(([key, group]) => resultRow(key, group)));
    message.textContent = numeric
      ? `${groups.size} Schlüssel. Die ursprünglichen Artikel 0042 und 42 landen gemeinsam unter 42. Ein Mengenvergleich für diese beiden Artikel ist damit nicht möglich.`
      : `${groups.size} Schlüssel. 0042 und 42 bleiben getrennt. Für 7A sind zwei Lieferzeilen zu klären.`;
  }

  render();
  options.hidden = false;
  output.hidden = false;
  options.addEventListener('change', render);
})();
