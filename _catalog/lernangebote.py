"""Zwei lokale Lernwerkzeuge und passende Zusatzübungen im Kurskatalog."""
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
BROWSER_TOOLS = {
    "/werkzeuge/n8n-wiederanlauf/": (
        "n8n nach einem Abbruch ohne Dubletten neu starten",
        "Übe an vier Aufträgen, welche Daten nach einem Fehler erneut übertragen werden dürfen. Mit zweitem Durchlauf, CSV und Anleitung für n8n.",
    ),
    "/werkzeuge/projektuebergabe/": (
        "Projektübergabe mit ChatGPT vorbereiten und prüfen",
        "Was ist beschlossen, was noch offen? Übe den Quellenvergleich oder schreibe deine eigene Projektübergabe mit Belegen und speichere sie als Text.",
    ),
}


def render_browser_tools(page, breadcrumb, crumb_data, origin):
    pages = {}
    ancestors = [("Startseite", "/"), ("Praxisfälle", "/praxis/")]
    for path, (title, description) in BROWSER_TOOLS.items():
        name = path.strip("/").split("/")[-1]
        contents = (HERE / "lernwerkzeuge" / (name + ".html")).read_text(encoding="utf-8")
        trail = breadcrumb(ancestors, "Projektübergabe" if name == "projektuebergabe" else "n8n-Wiederanlauf")
        body = f'<div class="lernpfad"><div class="wrap">{trail}</div></div><div id="lernwerkzeug">{contents}</div>'
        pages[path[1:] + "index.html"] = page(
            title, description, path, body,
            [{"@type": "WebApplication", "url": origin + path, "name": title,
              "applicationCategory": "EducationalApplication", "inLanguage": "de",
              "description": description, "operatingSystem": "Browser", "isAccessibleForFree": True},
             crumb_data([*ancestors, (title, path)])],
            script=f"/assets/{name}.js", styles=(f"/assets/{name}.css",), local_tool=True,
        )
    return pages


def extra_practice(course_id):
    if course_id == 7481017:
        return """<section><h2>Welche Aufträge darf n8n noch einmal übertragen?</h2>
          <p>Gleiche vier Workshopbuchungen mit der Anmeldeliste ab. Prüfe in der zweiten Runde, ob deine Lösung einen doppelten Eintrag verhindert.</p>
          <a class="action-link" href="/werkzeuge/n8n-wiederanlauf/">Zwei Durchläufe im Browser üben</a></section>"""
    if course_id == 7466313:
        return """<section><h2>Aus zwei Notizen eine Projektübergabe schreiben</h2>
          <p>Welcher Raum ist wirklich gebucht? Vergleiche zwei Belege und entscheide nach einer neuen Freigabe erneut. Für dein eigenes Projekt kannst du eine Textvorlage ausfüllen.</p>
          <a class="action-link" href="/werkzeuge/projektuebergabe/">Projektübergabe ausprobieren</a></section>"""
    if course_id == 7469273:
        slug = "git-ruecknahme"
        title = "Git-Übung für zu Hause"
        explanation = ("Ein kostenloser Chorabend fehlt im Kalender. Zwei Änderungen kommen infrage. "
                       "Finde den verantwortlichen Commit und erhalte die neue Sortierung. "
                       "Du brauchst Git und Python ab 3.9. Das Programm legt ein eigenes temporäres Repository an.")
    elif course_id == 7501463:
        slug = "sql-umsatzpruefung"
        title = "Den SQL-Join mit drei Testfällen prüfen"
        explanation = ("Führe die fehlerhafte Abfrage und die Korrektur lokal aus. Prüfe auch zwei gleich teure Bestellungen "
                       "und eine Bestellung ohne Paket. Du brauchst Python mit DuckDB oder für die Vorübung SQLite aus der Python-Standardbibliothek.")
    else:
        return ""
    filename = f"/assets/uebungen/{slug}.zip"
    files = {slug + "/" + f.name: f.read_bytes() for f in (HERE / "uebungen" / slug).iterdir()
             if f.suffix in {".py", ".md", ".sql"}}
    with ZipFile(HERE.parent / filename[1:]) as archive:
        if len(archive.namelist()) != len(files) or any(archive.read(k) != v for k, v in files.items()):
            raise ValueError(f"Download und Übungsquellen weichen voneinander ab: {filename}")
    return f"""<section><h2>{title}</h2><p>{explanation}</p>
      <p>Entpacke das Paket und beginne mit der Anleitung in README.md. Die Übung läuft lokal mit fiktiven Daten.</p>
      <p><a class="action-link" href="{filename}" download>Übungsprojekt als ZIP herunterladen</a></p>
      <p><a href="https://github.com/baum1337ine/ki-pflichtschulung/tree/main/_catalog/uebungen/{slug}">Anleitung und Quelltext auf GitHub ansehen</a></p></section>"""
