const {readFile, writeFile} = require('node:fs/promises');
const path = require('node:path');
const {chromium} = require('playwright');

const catalog = __dirname;
const assets = path.resolve(catalog, '../assets');
const width = 720;
const escape = text => text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

async function render() {
  const examples = JSON.parse(await readFile(path.join(catalog, 'result-figures.json'), 'utf8'));
  const mediaFile = path.join(catalog, 'media.json');
  const media = JSON.parse(await readFile(mediaFile, 'utf8'));
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({viewport: {width, height: 800}});
    for (const [slug, {title, rows}] of Object.entries(examples)) {
      if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(slug)) throw new Error('Ungültiger Kurs-Slug: ' + slug);
      if (media.courses[slug] && !media.courses[slug].practiceResult) {
        throw new Error('Vorhandenes Kursbild beibehalten: ' + slug);
      }
      const description = rows.map(([label, value]) => label + ': ' + value).join('. ');
      const table = rows.map(([label, value]) =>
        '<tr><th scope="row">' + escape(label) + '</th><td>' + escape(value) + '</td></tr>').join('');
      await page.setContent(`<!doctype html><html lang="de"><meta charset="utf-8"><style>
        * { box-sizing: border-box; }
        body { margin: 0; color: #141d3a; background: #e6ecfa; font-family: Arial, sans-serif; }
        article { width: ${width}px; padding: 27px 30px 31px; border-left: 9px solid #ffd850; }
        p { margin: 0; color: #334976; font-size: 19px; font-weight: 700; }
        h1 { margin: 7px 0 19px; font-size: 35px; line-height: 1.12; letter-spacing: -.6px; }
        table { width: 100%; table-layout: fixed; border-spacing: 0 5px; font-size: 23px; line-height: 1.18; }
        th, td { padding: 11px 15px; background: #fff; text-align: left; vertical-align: middle; }
        th { width: 37%; font-size: 20px; color: #273f70; border-radius: 6px 0 0 6px; }
        td { font-weight: 700; border-radius: 0 6px 6px 0; }
      </style><article><p>Musterergebnis der Arbeitsprobe</p><h1>${escape(title)}</h1>
      <table><tbody>${table}</tbody></table></article></html>`);
      const figure = page.locator('article');
      const box = await figure.boundingBox();
      const file = 'ergebnis-' + slug + '.png';
      await figure.screenshot({path: path.join(assets, file), animations: 'disabled'});
      media.courses[slug] = {
        file, width, height: Math.ceil(box.height), practiceResult: true,
        alt: description, caption: title + '. Musterergebnis der Arbeitsprobe.',
      };
    }
    await writeFile(mediaFile, JSON.stringify(media, null, 2) + '\n', 'utf8');
  } finally {
    await browser.close();
  }
}

render().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
