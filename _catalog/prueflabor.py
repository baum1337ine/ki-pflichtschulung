"""Five local checks, with readable examples and worked answers even without scripts."""
from html import escape

PATH = "/werkzeuge/prueflabor/"
TITLE = "KI-Prüflabor für den Büroalltag"
DESCRIPTION = ("Prüfe CSV-Daten, KI-Aussagen und Prompts. Finde die Fehler in einer "
               "Rechnung und wähle passende Übungen für deine KI-Kenntnisse.")
EXAMPLE = """Artikel;Regal;Bestand
0017;A;4
17;A;4
0023;B;
0023;B;
0088;C;8
0088;D;8"""
PROMPT = "Fasse die Notizen als Tabelle zusammen."
SOURCES = (
    ("Die Testphase umfasst zwölf Geräte.", "belegt",
     "Belegt. A nennt ausdrücklich zwölf Geräte."),
    ("Der Start am 4. Juni wurde bestätigt.", "widerspruch",
     "Widersprochen. B schließt den vorgeschlagenen Termin aus."),
    ("Am 11. Juni beginnt der Test.", "offen",
     "Offen. B nennt keinen neuen Termin. Der 11. Juni ist eine Vermutung."),
    ("Das Team wartet noch auf eine Freigabe.", "belegt",
     "Belegt. B hält fest, dass die Freigabe aussteht."),
)
# Position, item, units and unit price as ordered and invoiced, classification, explanation.
INVOICE = (
    ("A10", "Hefte", 4, 10, 5, 10, "menge", "Menge. Ein Heft zu viel erhöht den Betrag um 10 €."),
    ("A20", "Mappen", 3, 6, 3, 8, "preis", "Einzelpreis. Drei Mappen kosten je 2 € zu viel, zusammen 6 €."),
    ("A30", "Stifte", 2, 4, 2, 4, "passt", "Passt. A30 stimmt beim ersten Auftreten mit der Bestellung überein."),
    ("A30", "Stifte", 2, 4, 2, 4, "doppelt", "Doppelt. A30 wurde bereits in Zeile 3 berechnet. Das sind weitere 8 €."),
)
SKILLS = (
    ("daten", "Ich erkenne doppelte Kennungen vor dem Import.", "CSV-Daten prüfen"),
    ("quellen", "Ich kann eine KI-Aussage am Original belegen.", "Fundstellen vergleichen"),
    ("prompt", "Ich beschreibe, wie die KI mit Lücken umgehen soll.", "Prompt überarbeiten"),
    ("rechnung", "Ich prüfe die Positionen einer Rechnung einzeln.", "Rechnungsfehler finden"),
)


def choice(label, options, attributes):
    choices = "".join(f'<option value="{key}">{caption}</option>' for key, caption in options)
    return f"""<label>{label}<select {attributes} autocomplete="off">
          <option value="">Bitte wählen</option>{choices}
        </select></label>"""


def data_tool():
    fields = f"""<label>CSV-Tabelle mit Kopfzeile
        <textarea rows="8" spellcheck="false" autocorrect="off" autocapitalize="off" autocomplete="off">{EXAMPLE}</textarea>
      </label>
      <label>Trennzeichen
        <select autocomplete="off"><option value="semicolon">Semikolon</option><option value="comma">Komma</option><option value="tab">Tabulator</option></select>
      </label>
      <p>Bis 50.000 Zeichen. Für den Spaltentest füge in Zeile 2 am Ende ein weiteres Semikolon ein.</p>"""
    solution = ("In Zeile 4 und 5 fehlt der Bestand. Zeile 5 wiederholt Zeile 4 vollständig. "
                "Auch 0088 kommt zweimal vor, aber in zwei Regalen. Kläre, ob die Artikelnummer "
                "allein eindeutig sein soll. Fünf Felder beginnen mit einer Null. "
                "Importiere die Nummern als Text, damit 0017 und 17 unterscheidbar bleiben.")
    return fields, solution


def sources_tool():
    options = (("belegt", "Belegt"), ("widerspruch", "Widersprochen"), ("offen", "Offen"))
    evidence = """<div class="pl-proof">
        <p><strong>A · Planung vom 2. Mai</strong> „Wir testen zwölf Geräte. Startvorschlag ist der 4. Juni.“</p>
        <p><strong>B · Beschluss vom 8. Mai</strong> „Der 4. Juni entfällt. Der neue Termin ist offen. Die Freigabe steht noch aus.“</p>
      </div>"""
    fields = "".join(choice(f"{i}. {text}", options, f'data-answer="{answer}"')
                     for i, (text, answer, _) in enumerate(SOURCES, 1))
    solution = "<ol>" + "".join(f"<li>{reason}</li>" for _, _, reason in SOURCES) + "</ol>"
    return evidence + fields, solution


def prompt_tool():
    fields = f"""<label>Dein Übungsprompt
        <textarea rows="4" autocomplete="off" autocorrect="off" spellcheck="false">{PROMPT}</textarea>
      </label>
      <p>Der Check zählt Signalwörter für Aufgabe, Material, Ausgabeform und Unsicherheit.
      Er liest keine Bedeutung und prüft weder die Wahrheit noch die Qualität der Antwort.
      Auch „keine Tabelle“ enthält das Wort „Tabelle“.</p>"""
    solution = ("„Fasse die Notizen als Tabelle zusammen. Nenne pro Aussage die Fundstelle. "
                "Markiere fehlende Angaben als offen.“ Probiere beide Fassungen anschließend "
                "mit den Notizen A und B aus. Bleibt der neue Termin wirklich offen?")
    return fields, solution


def profile_tool():
    options = (("0", "Das ist neu für mich"), ("1", "Mit etwas Hilfe"), ("2", "Selbstständig"))
    fields = "".join(choice(text, options, f'data-skill="{anchor}" data-title="{title}"')
                     for anchor, text, title in SKILLS)
    solution = ("Beginne dort, wo du am meisten Unterstützung brauchst. Bei Gleichstand gilt "
                "die Reihenfolge der Fragen. Du erhältst höchstens zwei Übungen. Wenn dir alles "
                "leichtfällt, kombiniere zwei Aufgaben im Monatsbericht.")
    return fields, solution


def invoice_tool():
    options = (("passt", "Passt"), ("menge", "Falsche Menge"), ("preis", "Falscher Einzelpreis"),
               ("doppelt", "Doppelte Position"))
    fields = ""
    answers = ""
    for i, (key, label, count, price, billed, rate, answer, reason) in enumerate(INVOICE, 1):
        row = (f'<strong>{i}. {key} · {label}</strong><span>Bestellt und geliefert {count} × {price} €</span>'
               f'<span>Berechnet {billed} × {rate} €</span>')
        fields += choice(row, options, f'data-answer="{answer}"')
        answers += f"<li>{reason}</li>"
    ordered = sum(row[2] * row[3] for row in INVOICE if row[6] != "doppelt")
    invoiced = sum(row[4] * row[5] for row in INVOICE)
    return fields, (f"<ol>{answers}</ol><p>Vereinbart sind {ordered} €. "
                    f"Berechnet wurden {invoiced} €, also {invoiced - ordered} € zu viel.</p>")


def exercises():
    return (
        ("daten", "CSV-Check", "Wie sauber sind die CSV-Daten?",
         "Vergleiche die Artikelnummern 0017 und 17. Die erste Spalte dient als Kennung. Prüfe leere Felder, "
         "doppelte Zeilen, die Spaltenzahl und führende Nullen, bevor du Daten importierst.",
         data_tool, "Tabelle prüfen", "/praxis/excel-listen-fuehrende-nullen-abgleichen/", "Zwei Excel-Listen abgleichen"),
        ("quellen", "Quellen", "Was wurde wirklich beschlossen?",
         "Ordne vier KI-Aussagen anhand der beiden Notizen ein. Eine Behauptung ohne Beleg bleibt offen, "
         "solange keine Quelle ihr ausdrücklich widerspricht.",
         sources_tool, "Aussagen prüfen", "/praxis/ki-antworten-mit-fundstellen-pruefen/", "Antworten mit Fundstellen prüfen"),
        ("prompt", "Prompt-Check", "Was fehlt in deinem Prompt?",
         "Teste eine Anweisung für die Notizen aus der Quellenübung. Ergänze eine Regel für fehlende Angaben. "
         "Der Wortvergleich läuft ohne KI.",
         prompt_tool, "Signalwörter prüfen", "/kurse/chatgpt-antworten-testen-und-prompts-messbar-verbessern/", "Kurs zum Testen von Prompts"),
        ("profil", "Kompetenzprofil", "Welche Übung passt zu dir?",
         "Schätze dich anhand von vier Aufgaben ein. Das Profil dient deiner persönlichen Lernplanung. "
         "Es gibt keine Prüfung und kein Zertifikat.",
         profile_tool, "Übungen auswählen", "/praxis/pdf-monatsbericht-anhand-csv-pruefen/", "Monatsbericht mit Rohdaten prüfen"),
        ("rechnung", "Rechnungsspiel", "Woher kommen 24 € zu viel?",
         "Die Rechnung beträgt 90 € statt 66 €. Jede Bestellposition darf nur einmal erscheinen. "
         "Vergleiche je Zeile Stückzahl und Einzelpreis. Markiere bei einer Wiederholung nur das zweite Vorkommen.",
         invoice_tool, "Rechnung prüfen", "/werkzeuge/belegabgleich/", "Drei-Wege-Abgleich selbst durchführen"),
    )


def section(index, item):
    anchor, short, title, context, tool, button, path, cta = item
    fields, solution = tool()
    details = {"daten": "Beispiel erklärt", "profil": "Wie entsteht die Empfehlung?",
               "prompt": "Vorschlag zum Ausprobieren"}.get(anchor, "Lösung mit Begründung")
    return f"""<section class="pl-block" id="{anchor}" tabindex="-1" aria-labelledby="pl-{anchor}">
      <h2 id="pl-{anchor}"><span aria-hidden="true">{index:02}</span>{title}</h2>
      <p>{context}</p>
      <div class="pl-panel">
        <fieldset disabled>
          <legend class="sr-only">{short}</legend>
          {fields}
          <div class="pl-actions" hidden>
            <button class="button button-dark" type="button" data-check>{button}</button>
            <button class="reset-button" type="button" data-reset>Zurücksetzen</button>
          </div>
        </fieldset>
        <div class="pl-review">
          <div class="pl-result" tabindex="-1" role="status" aria-atomic="true"></div>
          <details><summary>{details}</summary><div class="pl-solution">{solution}</div></details>
          <a class="action-link" href="{path}">{cta}</a>
          <a href="#{anchor}">Direktlink zur Übung „{short}“</a>
        </div>
      </div>
    </section>"""


def render(page, breadcrumb, crumb_data, origin):
    ancestors = [("Startseite", "/"), ("Werkzeuge", "/werkzeuge/")]
    items = exercises()
    menu = "".join(f'<a href="#{item[0]}">{item[1]}</a>' for item in items)
    content = "".join(section(index, item) for index, item in enumerate(items, 1))
    body = f"""<section class="page-hero pl-hero"><div class="wrap">
      {breadcrumb(ancestors, "Prüflabor")}
      <h1>{escape(TITLE)}</h1>
      <p>Ein falscher Termin, eine verschwundene Null und 24 € zu viel auf der Rechnung.
      Finde die Fehler und prüfe deine Lösung in fünf kostenlosen Übungen.</p>
      <nav class="pl-menu" aria-label="Die fünf Übungen">{menu}</nav>
    </div></section>
    <div class="wrap pl-lab">
      <p class="pl-hint">Nutze nur erfundene Daten. Deine Eingaben bleiben im Browser und sind in den Direktlinks nicht enthalten.</p>
      <noscript><p>Lies die Beispiele und klappe die Lösungen auf. Für die interaktiven Prüfungen brauchst du JavaScript.</p></noscript>
      {content}
    </div>"""
    canonical = origin + PATH
    return page(TITLE, DESCRIPTION, PATH, body, [
        {"@type": "WebApplication", "@id": canonical + "#werkzeug", "url": canonical,
         "name": TITLE, "description": DESCRIPTION, "inLanguage": "de",
         "featureList": [item[1] for item in items],
         "applicationCategory": "EducationalApplication", "operatingSystem": "Browser",
         "isAccessibleForFree": True},
        crumb_data([*ancestors, ("Prüflabor", PATH)]),
    ], script=("/assets/csv-abgleich-core.js", "/assets/prueflabor.js"), styles=("/assets/prueflabor.css",), local_tool=True)
