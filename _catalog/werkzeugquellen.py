"""Static citations and fixed, non-personal example URLs for local browser tools."""
from hashlib import sha256
from html import escape, unescape
from pathlib import Path
import re


def _asset(extension: str) -> str:
    file = Path(__file__).resolve().parent.parent / "assets" / f"werkzeugquellen.{extension}"
    return f"/assets/{file.name}?v={sha256(file.read_bytes()).hexdigest()[:10]}"


def _exercise_picker(slug: str, html: str, title: str) -> str:
    """Use the exercise definitions as the only source of link targets and titles."""
    if slug == "rechenwerkstatt":
        from rechenwerkstatt import exercises
        items = [(entry["anchor"], entry["short"], entry["title"]) for entry in exercises()]
    elif slug == "prueflabor":
        from prueflabor import exercises
        items = [(anchor, label, heading) for anchor, label, heading, *_ in exercises()]
    else:
        return ""
    options = [f'<option value="" data-title="{escape(title)}">Gesamte Seite</option>']
    for anchor, label, heading in items:
        if not re.fullmatch(r"[a-z0-9-]+", anchor) or html.count(f'id="{anchor}"') != 1:
            raise ValueError(f"Ungültige Übung: {slug}#{anchor}")
        options.append(f'<option value="#{anchor}" data-title="{escape(heading)}">{escape(label)}</option>')
    return f"""<label class="wq-picker" hidden>Was möchtest du teilen oder zitieren?
        <select data-wq-picker autocomplete="off">{"".join(options)}</select>
      </label>"""


def enhance(html: str, slug: str) -> str:
    """Enhance the rendered page without changing its metadata or local-only policy."""
    if not re.fullmatch(r"[a-z0-9-]+", slug):
        raise ValueError(f"Unzulässige Werkzeugadresse {slug!r}")
    route = f"/werkzeuge/{slug}/"
    canonical = f"https://ki-pflichtschulung.online{route}"
    if f'<link rel="canonical" href="{canonical}">' not in html:
        raise ValueError(f"Kanonische Adresse prüfen: {slug}")
    title, = re.findall(r"<h1(?:\s[^>]*)?>(.*?)</h1>", html, re.S)
    title = " ".join(unescape(re.sub(r"<[^>]*>", "", title)).split())
    if not title or html.count("</head>") != 1 or html.count("</main>") != 1:
        raise ValueError(f"Unvollständige Werkzeugseite: {slug}")
    if 'id="werkzeugquelle"' in html:
        raise ValueError(f"Quellenangabe doppelt: {slug}")

    # The data are already built into the page. Only the CSV demo needs starting.
    if slug == "csv-abgleich":
        marker = "<section data-csv-output"
        if html.count(marker) != 1 or 'id="beispiel"' in html:
            raise ValueError("Beispielziel für CSV-Abgleich prüfen")
        html = html.replace(marker, '<section id="beispiel" data-csv-output')
    anchor = {"belegabgleich": "abgleich", "n8n-wiederanlauf": "form",
              "projektuebergabe": "demo"}.get(slug)
    if not anchor and 'id="beispiel"' in html:
        anchor = "beispiel"
    if anchor and html.count(f'id="{anchor}"') != 1:
        raise ValueError(f"Ungültiges Beispielziel: {route}#{anchor}")

    picker = _exercise_picker(slug, html, title)
    label = "Beispiel" if anchor else "Werkzeug"
    open_label = "Link öffnen" if picker else f"{label} öffnen"
    copy_label = "Link kopieren" if picker else f"{label}link kopieren"
    link = route + ("#" + anchor if anchor else "")
    note = ("Der Link öffnet die Übung mit den vorgegebenen Daten."
            if anchor else "Der Link öffnet das Werkzeug.")
    if picker:
        note = "Der Link öffnet die gesamte Seite oder eine einzelne Übung."
    stop = "" if title.endswith((".", "?", "!")) else "."
    block = f"""    <section class="wrap werkzeugquelle" aria-labelledby="werkzeugquelle">
      <h2 id="werkzeugquelle">Teilen und zitieren</h2>
      <p>{note} Eigene Eingaben bleiben privat.</p>{picker}
      <div class="wq-actions">
        <a data-wq-link href="{link}" target="_blank" rel="noopener noreferrer">{open_label} <span class="sr-only">(neuer Tab)</span><span aria-hidden="true">↗</span></a>
        <button type="button" class="reset-button" data-wq-copy="link" hidden>{copy_label}</button>
      </div>
      <p class="wq-citation" data-wq-source>Dominik Schuller. <cite>{escape(title)}</cite><span data-wq-stop>{stop}</span> KI-Pflichtschulung. <span data-wq-url>{canonical}</span><span data-wq-date></span></p>
      <button type="button" class="reset-button" data-wq-copy="source" hidden>Quelle kopieren</button>
      <p role="status" data-wq-status></p>
      <textarea rows="4" aria-label="Text zum manuellen Kopieren" readonly hidden data-wq-manual></textarea>
    </section>
"""
    assets = f"""  <link rel="stylesheet" href="{_asset('css')}">
  <script src="{_asset('js')}" defer></script>
"""
    return html.replace("</head>", assets + "</head>").replace("</main>", block + "  </main>")
