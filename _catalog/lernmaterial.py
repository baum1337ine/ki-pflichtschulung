"""Übungszugänge und zitierbare, versionierte Daten. Kein Modellaufruf im Website-Build."""
import csv
from hashlib import sha256
from html import escape as e
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from arbeitsblaetter import CALC, EXCEL, GROUPS, INVOICE, LAB, LESSONS, PATH, PHYSICS, STUDY
import schaubilder

ROOT = Path(__file__).resolve().parents[1]
STUDY_PUBLISHED = "2026-12-14"
TOOLS = "/werkzeuge/"
DATA = "/assets/studien/v1/"
FILES = "/assets/unterricht/"
STUDY_ZIP = DATA + "ki-datenpruefung-v1.zip"
PRINT_ZIP = FILES + "unterrichtspaket.zip"
SOURCES = ["testplan.json", "versionen.json", "antworten.jsonl", "kontrollplan.json", "gegenprobe.jsonl",
           "ergebnisse.csv", "vergleich.py", "gegenprobe.py", "befund.py", "README.md"]
PRINTS = ["aufgaben.pdf", "loesungen.pdf", "testpaar.docx", "messdaten.csv", "messdaten.xlsx"]
TITLES = {
    STUDY: ("Wie gut prüfen kleine KI-Modelle Daten im Büro?",
            "Zwei Qwen-Modelle lösen 64 Aufgaben zu Rechnungen, Quellen, Kennungen und Summen. Mit Rohantworten, Sollwerten und zwei Gegenproben."),
    TOOLS: ("Kostenlose KI-Werkzeuge und Übungen fürs Büro",
            "Prüfe Daten, rechne Zeit und Kosten nach oder teste, ob eine KI-Antwort zur Quelle passt. Alle Übungen laufen im Browser ohne Anmeldung."),
    PATH: ("20 Arbeitsblätter zu KI und Daten mit Lösungen",
           "Drucke Aufgaben und Musterlösungen getrennt aus. Jede Übung hat eine Gegenprobe für den Unterricht. Dazu gibt es 15 Schaubilder und eine Word-Vorlage."),
    PHYSICS: ("Messdaten mit Excel auswerten und im Diagramm prüfen",
              "Vergleiche den Weg eines Wagens mit einem Modell in Excel. Finde die größte Abweichung in sieben Messpunkten. Mit XLSX, CSV und Lösung."),
}
TERMS = {
    "testpaar": ("Testpaar", "Zwei Aufgaben prüfen dieselbe Regel. Nur ein entscheidendes Detail ändert sich.",
                 "Bei 0042 und 0042 lautet die Antwort auf Textgleichheit Ja. Bei 0042 und 42 muss sie Nein lauten."),
    "vergleichswert": ("Einfacher Vergleichswert", "Eine feste Regel zeigt, wie viele Treffer auch ohne Prüfung der Daten möglich sind.",
                      "Wer immer Ja sagt, trifft bei 32 Ja- und 32 Nein-Aufgaben bereits 32-mal."),
    "fehlalarm": ("Fehlalarm", "Die Prüfung meldet einen Fehler, obwohl die Werte stimmen.",
                  "Die Rechnung enthält genau die bestellte Stückzahl, die KI meldet trotzdem einen Mengenfehler."),
    "uebersehener-fehler": ("Übersehener Fehler", "Ein vorhandener Fehler wird von der Prüfung nicht erkannt.",
                            "Ein Artikel fehlt, aber der Vergleich der Gesamtsummen gibt keinen Hinweis darauf."),
    "abweichung": ("Abweichung", "Ziehe den erwarteten Wert vom Messwert ab. Das Vorzeichen zeigt, in welcher Richtung die Werte voneinander abweichen.",
                 "Gemessen sind 3,35 Meter, erwartet 3,20 Meter. Die Abweichung beträgt +0,15 Meter."),
}


def archive(entries):
    out = BytesIO()
    with ZipFile(out, "w") as z:
        for name, data in entries:
            info = ZipInfo(name, (2026, 12, 14, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, data)
    return out.getvalue()


def downloads():
    files = [(name, (ROOT / DATA[1:] / name).read_bytes()) for name in SOURCES]
    hashes = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in files)
    teaching = [(name, (ROOT / FILES[1:] / name).read_bytes()) for name in PRINTS]
    teaching.extend(("schaubilder/" + Path(key).name, svg.encode()) for key, svg in schaubilder.assets().items())
    return {STUDY_ZIP[1:]: archive(files + [("SHA256SUMS.txt", hashes.encode())]),
            PRINT_ZIP[1:]: archive(teaching)}


def study(origin):
    with (ROOT / DATA[1:] / "ergebnisse.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    models = ("qwen2.5:0.5b", "qwen2.5:1.5b")
    def count(mode, model, task=""):
        data = [r for r in rows if r["Modus"] == mode and r["Modell"] == model and r["Fall"].startswith(task)]
        assert len(data) == (16 if task else 64)
        return sum(int(r["Richtig"]) for r in data)
    assert len(rows) == 384 and sum(r["Modus"] == "json" and r["Antwort"] == "ja" for r in rows) == 127
    assert [[count(mode, m) for m in models] for mode in ("json","umgekehrt","frei")] == [[32,33],[32,33],[37,47]]
    fields = {"rechnung": ("Rechnungen", "Weicht die Menge je Artikel ab?", INVOICE),
              "schluessel": ("Kennungen", "Zählt jede führende Null?", EXCEL),
              "quellen": ("Quellen", "Ist ein Raum angefragt oder bestätigt?", LAB+"#quellen"),
              "bericht": ("Berichte", "Stimmt die Summe der Anmeldungen?", PATH+"#ja")}
    table = "".join(f'<tr><th scope="row"><a href="{link}">{name}</a></th>'
                    + "".join(f"<td>{count('json',m,k)}/16</td>" for m in models) + "</tr>"
                    for k,(name,question,link) in fields.items())
    examples = ""
    for k,(name,question,link) in fields.items():
        row = next(r for r in rows if r["Fall"].startswith(k+"-") and r["Soll"]=="nein" and r["Richtig"]=="0"
                   and r["Fall"]!="quellen-01" and (k!="schluessel" or r["Fall"]=="schluessel-07"))
        examples += f"""<details id="{k}"><summary>{question}</summary>
        <p>{e(row['Frage'])}</p><p><strong>Richtig ist Nein.</strong> {e(row['Prüfweg'].rstrip('.'))}.
        Im ersten Durchlauf antworteten beide mit Ja.</p>
        <p>Fall {row['Fall']} · <a href="{link}">{name} selbst prüfen</a></p></details>"""
    return f"""
    <p class="lm-by"><a href="/dozent/">Dominik Schuller</a> · Eigener Praxistest vom 14. Dezember 2026 · Version 1</p>
    <aside class="lm-finding"><strong>127 von 128 Antworten lauteten „Ja“.</strong>
      <p>Nur 64-mal war das richtig. Wer bei jeder Aufgabe Ja gesagt hätte, wäre damit fast genauso gut gewesen wie die beiden getesteten Modelle zusammen. Sie lösten insgesamt 65 Aufgaben richtig.</p>
      <a href="#daten">Testdaten und Rohantworten herunterladen</a></aside>
    <h2>Woran scheitert der Vergleich?</h2>
    <p>Stell dir zwei Artikelnummern vor. Im Lager steht <code>0042</code>, in der Bestellung <code>42</code>.
    Sind die Texte exakt gleich, wenn jede Null zählt? Beide Modelle bejahten das. Sie sagten auch Ja, als in beiden Listen <code>0042</code> stand.</p>
    <p>Eine Einzelprüfung mit der passenden Nummer hätte den Fehler verborgen. <a href="{EXCEL}">Probiere den Vergleich in Excel aus</a> oder <a href="{FILES}testpaar.docx" download>erstelle ein eigenes Testpaar in Word</a>.</p>
    <h2 id="ergebnisse">Welche Aufgaben lösten die Modelle?</h2>
    <table><caption>Richtige Antworten im Haupttest mit JSON-Vorgabe</caption>
    <thead><tr><th scope="col">Aufgabe</th><th scope="col">Qwen2.5<br>0,5B</th><th scope="col">Qwen2.5<br>1,5B</th></tr></thead>
    <tbody>{table}</tbody><tfoot><tr><th scope="row">Gesamt</th><td>32/64</td><td>33/64</td></tr></tfoot></table>
    <p>Jede Gruppe enthält acht Paare. Pro Paar ist einmal Ja und einmal Nein richtig. Das kleinere Modell löste kein Paar vollständig, das größere eines von 32. In den folgenden Beispielen kannst du die Fehlurteile nachprüfen.</p>
    {examples}
    <h2 id="gegenproben">Was ändert das Antwortformat?</h2>
    <p>Nach dem auffälligen Ja-Muster haben wir zwei weitere Durchläufe geplant. Beide verwenden dieselben 64 Aufgaben.</p>
    <table><caption>Richtige Antworten je Modell und Durchlauf</caption>
    <thead><tr><th scope="col">Vorgabe</th><th scope="col">0,5B</th><th scope="col">1,5B</th></tr></thead>
    <tbody><tr><th scope="row">JSON mit Ja zuerst</th><td>32/64</td><td>33/64</td></tr>
    <tr><th scope="row">JSON mit Nein zuerst</th><td>32/64</td><td>33/64</td></tr>
    <tr><th scope="row">Ein Wort ohne Schema</th><td>37/64</td><td>47/64</td></tr></tbody></table>
    <p>Die umgekehrte Reihenfolge der zulässigen Werte im JSON-Schema änderte keine Antwort. Der Fragetext blieb dabei gleich.
    Ohne Schema und mit geänderter Anweisung antwortete das größere Modell nur noch 17-mal mit Ja. Es löste alle 16 Quellenfragen und alle 16 Textvergleiche richtig, aber nur 7 von 16 Summenaufgaben.</p>
    <p>Für den eigenen Test lohnt sich deshalb ein Blick auf beide Fehlerrichtungen. Bei der freien Antwort erkannte das größere Modell 31 von 32 Nein-Fällen und nur 16 von 32 Ja-Fällen.</p>
    <h2 id="grenzen">Wie weit tragen die Ergebnisse?</h2>
    <p>Vier Aufgabenvorlagen mit fiktiven Daten, zwei kleine Modelle derselben Familie und ein Durchlauf je Einstellung ergeben eine Momentaufnahme.
    Es sind 64 unterschiedliche Fragen und 384 Antworten. Die Varianten hängen zusammen. Der Versuch sagt nichts über andere Modelle oder reale Fehlerquoten in Unternehmen aus.</p>
    <p>Beim Wechsel zum einzelnen Wort haben sich Anweisung und technische Vorgabe gleichzeitig geändert. Welcher Faktor welchen Anteil hatte, bleibt offen. Der Test untersucht kurze Entscheidungen ohne Begründung oder Werkzeuge.</p>
    <details id="methode"><summary>Testaufbau und Zählregel</summary>
    <p>Die Aufgaben, Sollwerte und Optionen für den Haupttest lagen vor dem ersten Aufruf fest. Die Gegenproben entstanden nach Sichtung der ersten Ergebnisse. Die Reihenfolge wurde je Aufgabengruppe mit festem Startwert gemischt und für alle Durchgänge beibehalten.</p>
    <p>Lokaler CPU-Lauf mit Ollama 0.11.10, Qwen2.5 0.5B und 1.5B, Temperatur 0, Seed 141226, Kontext 1024, maximal 24 Ausgabetokens. Jede Anfrage startete ohne Gesprächsverlauf. Im Haupttest musste das einzige Feld <code>antwort</code> den Wert <code>ja</code> oder <code>nein</code> enthalten.</p>
    <p>Bei Einzelwörtern akzeptieren wir auch Großschreibung, Leerraum am Rand und einen abschließenden Punkt oder ein Ausrufezeichen. Ungültige Antworten würden als falsch zählen. Alle 384 ließen sich zuordnen. Die Rohzeiten sind in UTC gespeichert, der Testtag folgt der Ortszeit Tiflis (UTC+4).</p></details>
    <h2 id="daten">Testdaten, Prüfsummen und Skripte</h2>
    <p><a class="button button-dark" href="{STUDY_ZIP}" download>Gesamten Versuch laden (ZIP)</a></p>
    <ul><li><a href="{DATA}ergebnisse.csv" download>Alle 384 Ergebnisse als CSV</a> · UTF-8, Semikolon</li>
    <li><a href="{DATA}testplan.json">64 Aufgaben mit Sollwerten</a> und <a href="{DATA}kontrollplan.json">Plan der Gegenproben</a></li>
    <li>Rohantworten als JSONL für <a href="{DATA}antworten.jsonl" download>Haupttest</a> und <a href="{DATA}gegenprobe.jsonl" download>Gegenproben</a></li></ul>
    <p>Zum Nachzählen das ZIP entpacken und <code>python3 -B befund.py</code> ausführen. Dafür brauchst du kein Sprachmodell. Die <a href="https://github.com/baum1337ine/ki-pflichtschulung/tree/main/assets/studien/v1">Anleitung mit Quellcode auf GitHub</a> erklärt, wie du mit lokal installierten Modellen einen eigenen Lauf startest.</p>
    <h2 id="zitieren">Quellenangabe</h2>
    <p>Dominik Schuller (2026). <cite>{TITLES[STUDY][0]}</cite> KI-Pflichtschulung, Version 1 vom 14. Dezember 2026. <a href="{STUDY}">{origin}{STUDY}</a></p>
    <p><a href="{PATH}#ja">Übung zum Ja-Muster</a> · <a href="{TOOLS}">Alle Werkzeuge</a> · <a href="/pruefbegriffe/#testpaar">Prüfbegriffe</a></p>"""


def lessons():
    content = f"""<p><a class="button button-dark" href="{FILES}aufgaben.pdf" download>20 Aufgaben als PDF</a>
    <a class="button button-dark" href="{FILES}loesungen.pdf" download>Lösungsheft als PDF</a></p>
    <p><a href="{PRINT_ZIP}" download>Alle Materialien mit Schaubildern, Word und Excel (ZIP)</a></p>
    <p>Plane pro Fall etwa 15 Minuten ein. Lass die Gruppe zuerst allein entscheiden und zu zweit eine Gegenprobe entwickeln. Öffne danach die Lösung. Die Nummern entsprechen den Seiten in den beiden Heften.</p>
    <nav class="lm-links" aria-label="Arbeitsblätter nach Thema">""" + "".join(
        f'<a href="#gruppe-{i}">{g}</a>' for i,g in enumerate(GROUPS,1)
    ) + '<a href="#schaubilder">15 Schaubilder</a><a href="#nutzung">Nutzung</a></nav>'
    for n,(slug,title,role,case,task,answer,counter,more) in enumerate(LESSONS,1):
        if n%5 == 1:
            content += f'<h2 id="gruppe-{1+n//5}">{GROUPS[n//5]}</h2>'
        content += f"""<section id="{slug}" class="lm-sheet">
          <p class="lm-by">{n:02} · {e(role)}</p><h3><a href="#{slug}">{e(title)}</a></h3>
          <p>{e(case)}</p><p><b>Auftrag</b> · {e(task)}</p>
          <details><summary>Lösung und Gegenprobe<span class="sr-only"> für Blatt {n}</span></summary>
          <p>{e(answer)}</p><p><b>Gegenprobe</b> · {e(counter)}</p></details>
          <p><a href="{more}">Passende Übung oder Vertiefung<span class="sr-only"> für Blatt {n}</span></a>
          · <a href="{FILES}aufgaben.pdf#page={n}">Aufgabenblatt {n} im PDF</a></p></section>"""
    return content+f"""
    <h2 id="schaubilder">15 Schaubilder für Unterricht und Präsentationen</h2>
    <p>Öffne ein Bild in voller Größe oder lade es als skalierbare SVG-Datei herunter. In der Bildunterschrift steht die Kernaussage.</p>
    {schaubilder.render()}
    <h2 id="nutzung">Material verwenden</h2>
    <p>Die 20 Arbeitsblätter, Lösungen und 15 Schaubilder dieser Sammlung kannst du mit Quellenangabe im Unterricht und für interne Schulungen einsetzen, ausdrucken und an die Teilnehmenden weitergeben. Ein anklickbarer Link ist freiwillig.</p>
    <p>Quelle für deine Unterlagen · Dominik Schuller, <cite>{TITLES[PATH][0]}</cite>, KI-Pflichtschulung, 14. Dezember 2026. Für ein einzelnes Blatt kopiere den Link seiner Überschrift.</p>
    <p><a href="{FILES}testpaar.docx" download>Eigene Fälle in Word anlegen</a> · <a href="{TOOLS}">Im Browser weiterüben</a></p>"""


def physics():
    table = ""
    for t,cm in enumerate((0,81,158,240,335,401,479)):
        vals = (f"{cm/100:.2f}", f"{t*.8:.2f}", f"{(cm-80*t)/100:+.2f}" if cm!=80*t else "0,00")
        table += f'<tr><th scope="row">{t}</th>' + "".join('<td>'+v.replace(".",",")+'</td>' for v in vals) + "</tr>"
    return f"""<p><a class="button button-dark" href="{FILES}messdaten.csv" download>Messreihe als CSV</a>
      <a class="button button-dark" href="{FILES}messdaten.xlsx" download>Excel mit Diagramm</a></p>
    <p>Für Mathematik und Physik ab der Sekundarstufe I · etwa 20 Minuten · fiktive Messwerte</p>
    <h2>Fährt der Wagen mit gleichbleibender Geschwindigkeit?</h2>
    <p>Ein Wagen startet am Nullpunkt. Ein Modell sagt für jede Sekunde weitere 0,80 Meter voraus.
    Die letzte Messung liegt nur einen Zentimeter neben der Vorhersage. Genügt das, um die ganze Fahrt zu beurteilen?</p>
    <ol><li>Importiere die CSV als UTF-8, mit Semikolon als Trennzeichen und Dezimalkomma. Prüfe zuerst die sieben Wertepaare.</li>
    <li>Schreibe die Geschwindigkeit 0,8 in F2. Ergänze zu Zeit in A und Weg in B zwei Spalten für Modellweg und Abweichung.</li>
    <li>Berechne in C2 mit <code>=A2*$F$2</code> den Modellweg und in D2 mit <code>=B2-C2</code> die Abweichung. Kopiere beide Formeln bis Zeile 8.</li>
    <li>Zeichne ein XY-Punktdiagramm mit der Zeit in Sekunden auf der waagerechten Achse und der Strecke in Metern auf der senkrechten. Zeige das Modell als Linie und die Messung als Punkte.</li>
    <li>Vergleiche in einer weiteren Spalte mit <code>=ABS(D2)</code> die Beträge der Abweichungen. Bei welcher Zeit würdest du erneut messen?</li></ol>
    <details id="loesung"><summary>Rechenweg und Ergebnis vergleichen</summary>
    <table><caption>Messung minus Modell, gerundet auf Zentimeter</caption><thead><tr><th scope="col">Zeit<br>(s)</th>
    <th scope="col">Weg<br>(m)</th><th scope="col">Modell<br>(m)</th><th scope="col">Differenz<br>(m)</th></tr></thead><tbody>{table}</tbody></table>
    <p>Nach 4 Sekunden erwartet das Modell 3,20 m. Die Messung ergibt 3,35 m. Die Differenz von +0,15 m ist im Betrag am größten.
    Wiederhole diesen Messpunkt. Aus den Daten allein lässt sich die Ursache noch nicht erkennen.</p></details>
    <h2>Wie verändert sich das Ergebnis bei einem anderen Tempo?</h2>
    <p>In der fertigen Excel-Datei steht die Geschwindigkeit in C6. Setze sie auf 1 m/s. Das Modell liegt nach sechs Sekunden bei 6 m und der Messwert bei 4,79 m. Die größte Abweichung beträgt jetzt −1,21 m. Stelle danach 0,8 m/s wieder her.</p>
    <p>Quelle · Dominik Schuller, KI-Pflichtschulung, 14. Dezember 2026 · <a href="{PATH}#messung">Kurzfassung als Arbeitsblatt 5</a> · <a href="{CALC}#formelcheck">Formel prüfen</a></p>"""


def directory():
    groups = [
        ("Tabellen und Rechnungen", [
            ("/werkzeuge/csv-abgleich/", "Zwei Listen abgleichen", "Welche Kennungen und Mengen unterscheiden sich?"),
            (LAB+"#daten", "Datenqualität einer CSV prüfen", "Wo fehlen Felder und welche Zeilen kommen doppelt vor?"),
            (CALC+"#formelcheck", "Excel-Formel prüfen", "Finde typische Tippfehler in Bezügen und Klammern."),
            (INVOICE, "Drei Belege abgleichen", "Prüfe Bestellung, Wareneingang und Rechnung je Position."),
            (LAB+"#rechnung", "Rechnungsfehler aufspüren", "Entscheide selbst, welche Positionen du klären musst.")]),
        ("Quellen und Arbeitsabläufe", [
            (LAB+"#quellen", "Quellen lesen", "Welche der vier Aussagen sind tatsächlich belegt?"),
            ("/werkzeuge/projektuebergabe/", "Projekt übergeben", "Trenne Entscheidungen und offene Fragen mit Belegen."),
            (LAB+"#prompt", "Prompt durchsehen", "Welche Signalwörter findet der einfache Regeltest?"),
            ("/werkzeuge/n8n-wiederanlauf/", "n8n sicher neu starten", "Welche Aufträge kannst du nach einem Abbruch erneut senden?")]),
        ("Zeit, Kosten und Weiterbildung", [
            (CALC+"#zeit", "Zeitgewinn berechnen", "Wie viel bleibt nach der Nachprüfung übrig?"),
            (CALC+"#kosten", "KI-Kosten kalkulieren", "Was kostet der geplante Einsatz?"),
            (CALC+"#modellvergleich", "Modelle vergleichen", "Wie verändert deine Gewichtung die Reihenfolge?"),
            (LAB+"#profil", "Lernbedarf einschätzen", "Finde passende Aufgaben für deinen Kenntnisstand."),
            (CALC+"#lernplan", "Lernzeit planen", "Verteile deine Lernzeit über die Woche.")])]
    return "".join(f'<h2>{name}</h2><div class="lm-grid">' + "".join(
        f'<a href="{href}"><strong>{title}</strong><span>{note}</span></a>' for href,title,note in items
    )+'</div>' for name,items in groups) + f"""
    <h2>Übungen im Unterricht nutzen</h2><p>Unter jedem Werkzeug findest du eine Quellenangabe und einen Link zum Teilen. Eigene Eingaben stehen nicht im Link.</p>
    <p><a href="{PATH}">Arbeitsblätter mit Lösungen</a> · <a href="{STUDY}">Vergleichstest mit offenen Daten</a> · <a href="/praxis/">Alle Praxisfälle</a></p>"""


def render(page, breadcrumb, crumb_data, origin, resource_dates):
    pages = {}
    for route, text in [(STUDY,study(origin)), (TOOLS,directory()), (PATH,lessons()), (PHYSICS,physics())]:
        title, desc = TITLES[route]
        parent = ("Unterrichtsmaterial","/unterrichtsmaterial/") if route in (PATH,PHYSICS) else ("Praxisfälle","/praxis/")
        ancestors = [("Startseite","/"), parent]
        label = {STUDY:"KI-Vergleich", TOOLS:"Werkzeuge", PATH:"Arbeitsblätter", PHYSICS:"Excel und Physik"}[route]
        body = f"""<section class="page-hero"><div class="wrap">{breadcrumb(ancestors,label)}
            <h1>{title}</h1><p>{desc}</p></div></section>
            <article class="wrap section prose lm">{text}</article>"""
        kind = {STUDY:"Dataset", PHYSICS:"LearningResource"}.get(route,"CollectionPage")
        schema = {"@type":kind,"url":origin+route,"name":title,"inLanguage":"de","description":desc,
                  "dateModified":resource_dates[route],"author":{"@type":"Person","name":"Dominik Schuller","url":origin+"/dozent/"}}
        if route == STUDY:
            schema.update({"version":"1","datePublished":STUDY_PUBLISHED,"isAccessibleForFree":True,
                           "creator":schema["author"],"measurementTechnique":"64 synthetische Aufgaben in 32 Paaren je Modell und Durchlauf",
                           "distribution":[{"@type":"DataDownload","encodingFormat":mime,"contentUrl":origin+url}
                                           for mime,url in [("text/csv",DATA+"ergebnisse.csv"),("application/zip",STUDY_ZIP)]]})
        pages[route[1:]+"index.html"] = page(title,desc,route,body,
            [schema,crumb_data([*ancestors,(label,route)])],styles=("/assets/lernmaterial.css",),local_tool=True)
    return pages
