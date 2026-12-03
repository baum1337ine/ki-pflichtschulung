(() => {
  'use strict';

  const maxBytes = 2 * 1024 * 1024;
  const maxRows = 10_000;
  const maxColumns = 80;
  const scale = 1_000_000n;
  const status = {
    equal: 'Gleich',
    matched: 'In beiden Listen',
    changed: 'Menge geändert',
    left: 'Nur in Liste A',
    right: 'Nur in Liste B',
    duplicate: 'Doppelter Schlüssel',
    missing: 'Schlüssel fehlt',
    invalid: 'Menge unlesbar',
  };

  function decode(buffer) {
    if (buffer.byteLength > maxBytes) throw new Error('Die Datei ist größer als 2 MB.');
    try {
      return new TextDecoder('utf-8', {fatal: true}).decode(buffer);
    } catch (error) {
      if (!(error instanceof TypeError)) throw error;
      return new TextDecoder('windows-1252').decode(buffer);
    }
  }

  function records(source, delimiter) {
    const rows = [];
    let row = [];
    let field = '';
    let quoted = false;
    let closed = false;
    let line = 1;
    let rowLine = 1;

    function fieldEnd() {
      row.push(field);
      if (row.length > maxColumns) throw new Error('Es sind höchstens 80 Spalten möglich.');
      field = '';
      closed = false;
    }

    function rowEnd() {
      const hasData = row.length || field || closed;
      fieldEnd();
      if (hasData) {
        rows.push({line: rowLine, values: row});
        if (rows.length > maxRows + 1) throw new Error('Es sind höchstens 10.000 Datenzeilen möglich.');
      }
      row = [];
    }

    for (let i = 0; i < source.length; i++) {
      const character = source[i];
      if (quoted) {
        if (character === '"') {
          if (source[i + 1] === '"') {
            field += '"';
            i++;
          } else {
            quoted = false;
            closed = true;
          }
        } else if (character === '\r' || character === '\n') {
          field += character;
          if (character === '\r' && source[i + 1] === '\n') field += source[++i];
          line++;
        } else {
          field += character;
        }
      } else if (character === delimiter) {
        fieldEnd();
      } else if (character === '\r' || character === '\n') {
        if (character === '\r' && source[i + 1] === '\n') i++;
        rowEnd();
        rowLine = ++line;
      } else if (character === '"' && !field && !closed) {
        quoted = true;
      } else if (character === '"' || closed) {
        throw new Error('Ungültige Anführungszeichen in Zeile ' + line + '.');
      } else {
        field += character;
      }
    }
    if (quoted) throw new Error('Ein Feld ab Zeile ' + rowLine + ' hat ein offenes Anführungszeichen.');
    if (row.length || field || closed) rowEnd();
    return rows;
  }

  function read(source, separator = 'auto') {
    source = source.replace(/^\uFEFF/, '');
    if (source.includes('\0')) throw new Error('Bitte als CSV oder TSV in UTF-8 exportieren.');
    const delimiters = {comma: ',', semicolon: ';', tab: '\t'};
    if (separator !== 'auto' && !Object.hasOwn(delimiters, separator)) {
      throw new Error('Unbekanntes Trennzeichen.');
    }
    const candidates = separator === 'auto' ? Object.values(delimiters) : [delimiters[separator]];
    const tables = [];
    const errors = [];
    for (const delimiter of candidates) {
      try {
        const [header, ...rows] = records(source, delimiter);
        if (!header || !rows.length) throw new Error('Die Datei braucht eine Kopfzeile und mindestens eine Datenzeile.');
        const headers = header.values.map(value => value.trim());
        if (headers.some(value => !value) || new Set(headers).size !== headers.length) {
          throw new Error('Jede Spalte braucht einen eindeutigen Namen.');
        }
        const inconsistent = rows.find(row => row.values.length !== headers.length);
        if (inconsistent) throw new Error('Zeile ' + inconsistent.line + ' hat eine andere Spaltenzahl als die Kopfzeile.');
        tables.push({headers, rows});
      } catch (error) {
        errors.push(error);
      }
    }
    if (!tables.length) throw errors[0];
    const splitTables = tables.filter(table => table.headers.length > 1);
    if (splitTables.length > 1) throw new Error('Mehrere Trennzeichen sind möglich. Bitte eines auswählen.');
    if (splitTables.length) return splitTables[0];
    if (separator === 'auto' && /[,;\t]/.test(tables[0].headers[0])) {
      throw new Error('Das Trennzeichen ist unklar. Bitte das Trennzeichen aus deinem Export auswählen.');
    }
    return tables[0];
  }

  function quantity(value) {
    const parts = /^([+-]?)(\d{1,20})(?:[,.](\d{1,6}))?$/.exec(value.trim());
    if (!parts) return null;
    const [, sign, whole, decimals = ''] = parts;
    const scaled = BigInt(whole) * scale + BigInt(decimals.padEnd(6, '0'));
    return sign === '-' ? -scaled : scaled;
  }

  function decimal(value) {
    const size = value < 0n ? -value : value;
    const fraction = String(size % scale).padStart(6, '0').replace(/0+$/, '');
    return (value < 0n ? '-' : '') + String(size / scale) + (fraction ? ',' + fraction : '');
  }

  function byKey(table, keyIndex) {
    const index = new Map();
    const missing = [];
    for (const row of table.rows) {
      const key = row.values[keyIndex];
      if (!key.trim()) {
        missing.push(row);
        continue;
      }
      if (!index.has(key)) index.set(key, []);
      index.get(key).push(row);
    }
    return {index, missing};
  }

  function compare(tables, settings) {
    const [a, b] = tables.map((table, i) => byKey(table, settings[i].key));
    const withQuantity = settings.every(setting => setting.amount !== null);
    const results = [];
    function add(key, kind, left, right, difference = '') {
      results.push({
        key, kind, difference,
        leftLines: left.map(row => row.line).join(', '),
        rightLines: right.map(row => row.line).join(', '),
        leftAmount: withQuantity && left.length === 1 ? left[0].values[settings[0].amount] : '',
        rightAmount: withQuantity && right.length === 1 ? right[0].values[settings[1].amount] : '',
      });
    }
    for (const key of new Set([...a.index.keys(), ...b.index.keys()])) {
      const left = a.index.get(key) || [];
      const right = b.index.get(key) || [];
      if (left.length > 1 || right.length > 1) add(key, 'duplicate', left, right);
      else if (!right.length) add(key, 'left', left, right);
      else if (!left.length) add(key, 'right', left, right);
      else if (!withQuantity) add(key, 'matched', left, right);
      else {
        const leftValue = quantity(left[0].values[settings[0].amount]);
        const rightValue = quantity(right[0].values[settings[1].amount]);
        if (leftValue === null || rightValue === null) add(key, 'invalid', left, right);
        else add(key, leftValue === rightValue ? 'equal' : 'changed', left, right, decimal(rightValue - leftValue));
      }
    }
    for (const row of a.missing) add('', 'missing', [row], []);
    for (const row of b.missing) add('', 'missing', [], [row]);
    return results;
  }

  function exportRows(results) {
    // Neutralize spreadsheet formulas in raw input values. Generated differences are numeric.
    function quoted(value, raw = false) {
      const control = /^[\t\r\n]/.test(value);
      const formula = /^\s*[=+@\-＝＋＠－]/u.test(value) && quantity(value) === null;
      if (raw && (control || formula)) value = "'" + value;
      return '"' + value.replaceAll('"', '""') + '"';
    }
    const headers = ['Schlüssel', 'Ergebnis', 'Zeile A', 'Zeile B', 'Menge A', 'Menge B', 'Differenz B − A'];
    const rows = results.map(row => [
      quoted(row.key, true), quoted(status[row.kind]), quoted(row.leftLines), quoted(row.rightLines),
      quoted(row.leftAmount, true), quoted(row.rightAmount, true), quoted(row.difference),
    ].join(';'));
    return '\uFEFF' + [headers.map(header => quoted(header)).join(';'), ...rows].join('\r\n') + '\r\n';
  }

  const core = {decode, read, compare, exportRows, status, maxBytes};
  if (typeof module !== 'undefined') module.exports = core;
  else window.csvAbgleich = core;
})();
