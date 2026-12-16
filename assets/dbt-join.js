(() => {
  const demo = document.getElementById('dbt-join');
  if (!demo) return;
  const controls = demo.querySelector('fieldset');
  const output = demo.querySelector('.dbt-result');
  const precise = controls.querySelector('[value="position"]');
  const omit = controls.querySelector('[data-dbt-omit]');
  const order = demo.querySelector('[data-dbt-order]').dataset.dbtOrder;
  const positions = [...demo.querySelectorAll('[data-dbt-position]')].map(row => ({
    order,
    key: row.dataset.dbtPosition,
    label: row.querySelector('strong').textContent,
    lines: [...row.querySelectorAll('[data-dbt-line]')].map(cell => ({
      order, key: row.dataset.dbtPosition, id: cell.dataset.dbtLine, amount: Number(cell.textContent)
    }))
  }));
  const sum = rows => rows.reduce((total, row) => total + row.amount, 0);

  function update() {
    const lines = positions.flatMap(p => p.lines).filter(item => !omit.checked || item.id !== 'L12');
    const source = sum(lines);
    let reported = 0;
    const rows = positions.map(p => {
      const matches = lines.filter(l => p.order === l.order && (!precise.checked || p.key === l.key));
      const parts = matches.map(l => l.amount + ' (' + l.id + ')');
      const quantity = sum(matches);
      reported += quantity;
      const row = document.createElement('li');
      row.textContent = p.label + ' — ' + (parts.length ? parts.join(' + ') : 'kein Treffer') + ' = ' + quantity + ' Stück';
      return row;
    });
    output.querySelector('[data-dbt-rows]').replaceChildren(...rows);
    output.querySelector('[data-dbt-explanation]').textContent = precise.checked
      ? omit.checked
        ? 'Position 2 bleibt mit 0 Stück sichtbar. Ein Blick auf die Summe allein würde diese offene Position übersehen.'
        : 'Jede Lieferzeile zählt genau einmal. Was muss bei Position 2 stehen, wenn L12 noch aussteht?'
      : omit.checked
        ? 'L10 und L11 enthalten nur Platten. Der Bericht zählt sie fälschlich auch als Winkel.'
        : 'L10, L11 und L12 tauchen jeweils zweimal auf. Ergänze die Position als zweiten Schlüssel.';
    output.querySelector('[role="status"]').textContent =
      'Bericht ' + reported + ' Stück · Lieferzeilen ' + source + ' Stück · ' +
      (reported === source ? 'Mengen stimmen überein.' : (reported - source) + ' Stück zu viel.');
  }

  controls.addEventListener('change', update);
  update();
  controls.hidden = false;
  output.hidden = false;
})();
