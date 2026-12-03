(() => {
  'use strict';

  const maxExpanded = 16 * 1024 * 1024;
  const tool = document.querySelector('[data-csv-tool]');
  let reader;

  // The file picker accepts ordinary XLSX containers only. Bound archive metadata before reading sheets.
  function checkArchive(buffer) {
    const view = new DataView(buffer);
    for (let end = buffer.byteLength - 22; end >= Math.max(0, buffer.byteLength - 65557); end--) {
      if (view.getUint32(end, true) !== 0x06054b50 || end + 22 + view.getUint16(end + 20, true) !== buffer.byteLength) continue;
      const entries = view.getUint16(end + 10, true);
      let offset = view.getUint32(end + 16, true);
      if (view.getUint32(end + 4, true) || entries < 1 || entries > 256 || offset + view.getUint32(end + 12, true) !== end) break;
      let total = 0;
      let workbook = false;
      const decoder = new TextDecoder();
      for (let index = 0; index < entries; index++) {
        if (offset + 46 > end || view.getUint32(offset, true) !== 0x02014b50 || view.getUint16(offset + 8, true) & 1) break;
        const nameLength = view.getUint16(offset + 28, true);
        const name = offset + 46;
        offset = name + nameLength + view.getUint16(offset + 30, true) + view.getUint16(offset + 32, true);
        if (offset > end) break;
        total += view.getUint32(name - 22, true);
        if (total > maxExpanded) throw new Error('Das entpackte Arbeitsbuch ist größer als 16 MB.');
        workbook ||= decoder.decode(new Uint8Array(buffer, name, nameLength)) === 'xl/workbook.xml';
        if (index + 1 === entries && offset === end && workbook) return;
      }
      break;
    }
    throw new Error('Die Datei ist kein unterstütztes XLSX-Arbeitsbuch. Speichere das Blatt als XLSX oder CSV UTF-8.');
  }

  async function open(buffer) {
    checkArchive(buffer);
    reader ||= new Promise((resolve, reject) => {
      const script = document.createElement('script');
      script.src = tool.dataset.xlsxReader;
      script.integrity = 'sha256-DLNT+DDXKIOFSSyD0newWN3qxmTKUc8Tk6of0+K3CTk=';
      script.onload = () => resolve(window.XLSX);
      script.onerror = () => { reader = null; script.remove(); reject(new Error('Der Excel-Leser ist gerade nicht verfügbar. Verwende CSV UTF-8.')); };
      document.head.append(script);
    });
    const xlsx = await reader;
    return xlsx.read(buffer, {type: 'array', cellFormula: false, cellHTML: false, cellNF: true});
  }

  function rows(book, name) {
    const {utils} = window.XLSX;
    const sheet = book.Sheets[name];
    if (!sheet?.['!ref']) throw new Error('Dieses Blatt ist leer.');
    const range = utils.decode_range(sheet['!ref']);
    if (range.e.r > 10_000 || range.e.c >= 80) throw new Error('Pro Blatt sind höchstens 10.000 Datenzeilen und 80 Spalten möglich.');
    const headers = [];
    for (let column = 0; column <= range.e.c; column++) {
      headers.push(String(sheet[utils.encode_cell({r: 0, c: column})]?.v ?? '').trim());
    }
    while (headers.length && !headers.at(-1)) headers.pop();
    if (!headers.length || headers.some(name => !name) || new Set(headers).size !== headers.length) {
      throw new Error('Jede Spalte braucht in Zeile 1 einen eindeutigen Namen.');
    }
    const data = [];
    for (let row = 1; row <= range.e.r; row++) {
      const values = [];
      for (let column = 0; column <= range.e.c; column++) {
        const cell = sheet[utils.encode_cell({r: row, c: column})];
        const value = cell?.v;
        const text = value === undefined ? '' : cell.t === 'n' && /^0{2,}$/.test(cell.z ?? '')
          ? utils.format_cell(cell) : String(value);
        if (column < headers.length) values.push(text);
        else if (text) throw new Error('Für jede Datenspalte muss in Zeile 1 ein Name stehen.');
      }
      if (values.some(Boolean)) data.push({line: row + 1, values});
    }
    if (!data.length) throw new Error('Das Blatt braucht mindestens eine Datenzeile.');
    return {headers, rows: data};
  }

  window.csvXlsx = {open, rows};
})();
