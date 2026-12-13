"""Five local exercises. Inputs never become part of the URL or a form submission."""
from html import escape

PATH = "/werkzeuge/rechenwerkstatt/"
TITLE = "KI-Rechner und Excel-Formelcheck"
DESCRIPTION = ("Berechne den Zeitgewinn nach der Kontrolle, vergleiche KI-Kosten und Modelle, "
               "plane deine Lernzeit und finde typische Tippfehler in Excel-Formeln.")


def number(key, label, initial, low, high, *, money=False):
    mode = "decimal" if money else "numeric"
    return f"""<label>{escape(label)}
      <input type="text" autocomplete="off" inputmode="{mode}" value="{initial}"
        data-key="{key}" data-low="{low}" data-high="{high}" spellcheck="false">
    </label>"""


def ratings():
    criteria = (("quality", "Richtigkeit", 6, 5, 4),
                ("speed", "Tempo", 2, 3, 4),
                ("cost", "Günstiger Preis", 2, 3, 4))
    return "".join(f"""<fieldset class="rw-ratings"><legend>{label}</legend>
        {number(key + 'Weight', 'Gewicht', weight, 0, 10)}
        {number(key + 'A', 'Modell A', a, 1, 5)}
        {number(key + 'B', 'Modell B', b, 1, 5)}
      </fieldset>""" for key, label, weight, a, b in criteria)


def exercises():
    return [
        dict(
            anchor="zeit", short="Zeitgewinn", title="Wie viel Zeit spart KI nach der Kontrolle?",
            context="Miss die Bearbeitungszeit bei vergleichbaren Fällen mit und ohne KI.",
            fields=number("count", "Fälle pro Woche", 10, 1, 100000)
            + number("manual", "Ohne KI (Min. je Fall)", 30, 0, 10080)
            + number("assisted", "Mit KI vor Prüfung (Min.)", 12, 0, 10080)
            + number("review", "Prüfen und korrigieren (Min.)", 6, 0, 10080),
            example="2 Stunden gespart pro Woche",
            math="10 × (30 − 12 − 6) = 120 Minuten. Ohne Kontrolle wären es scheinbar 180 Minuten.",
            tip="Zähle bei der Arbeit mit KI auch Vorbereitung und Wartezeit mit. "
                "Plane für die Prüfung die Nacharbeit ein. Eine einmalige Einrichtung bleibt hier außen vor.",
            course="einen-ki-pilotversuch-im-team-auswerten", cta="Kurs zur Auswertung eines KI-Pilotversuchs",
        ),
        dict(
            anchor="kosten", short="KI-Kosten", title="Welcher Tarif passt zu deiner Nutzung?",
            context="Vergleiche zwei erfundene Tarife oder setze deine Preise ein. "
                    "Beide Tarife rechnen anteilig nach Anfragen ab. Alle Preise in Euro, mit höchstens zwei Nachkommastellen.",
            fields=number("requests", "Anfragen pro Monat", 1500, 0, 10000000)
            + '<div class="rw-pairs">'
            + "".join(f"""<fieldset><legend>Tarif {tariff}</legend>
              {number("base" + tariff, "Grundpreis pro Monat (€)", fixed, 0, 100000, money=True)}
              {number("rate" + tariff, "Preis je 1.000 Anfragen (€)", rate, 0, 100000, money=True)}
            </fieldset>""" for tariff, fixed, rate in (("A", "8,00", "9,00"), ("B", "23,00", "3,00")))
            + "</div>",
            example="Tarif A ist 6,00 € günstiger",
            math="Bei 1.500 Anfragen kostet A 8,00 € + 1,5 × 9,00 € = 21,50 €. B kostet 23,00 € + 1,5 × 3,00 € = 27,50 €.",
            tip="Die Rechnung nutzt Grundpreis plus Verbrauch. Sie passt nur bei gleicher Abrechnungseinheit. "
                "Freikontingente, Paketpreise und getrennte Kosten für Eingabe- und Ausgabetokens sind nicht abgebildet.",
            course="personalplanung-mit-ki-skills-und-lernbudget-prufen", cta="Kurs zu Personalplanung und Lernbudget",
        ),
        dict(
            anchor="lernplan", short="Lernplan", title="Wie viel Lernzeit passt in deine Woche?",
            context="Verteile die verfügbare Zeit auf eine Lektion, eine eigene Aufgabe und die Kontrolle mit der Musterlösung.",
            fields=number("weeks", "Wochen", 4, 1, 52)
            + number("sessions", "Termine pro Woche", 3, 1, 7)
            + number("minutes", "Minuten je Termin", 30, 5, 480),
            example="12 Termine mit insgesamt 6 Stunden",
            math="4 Wochen × 3 Termine × 30 Minuten = 360 Minuten. Pro Termin bleiben 15 Minuten zum Lernen, 10 zum Üben und 5 zum Prüfen.",
            tip="Vorschlag für einen Termin ab fünf Minuten. Nutze etwa die Hälfte der Zeit zum Lernen "
                "und ein Drittel zum Üben. Die restlichen Minuten dienen der Kontrolle. "
                "Bei kurzen Terminen kannst du eine Aufgabe auf mehrere Tage verteilen.",
            course="chatgpt-fur-weiterbildung-lernpfade-und-assessments", cta="Kurs zur Planung von Lernpfaden",
        ),
        dict(
            anchor="modellvergleich", short="Modellvergleich", title="Welches KI-Modell passt zur Aufgabe?",
            context="Teste zwei Modelle mit derselben Aufgabe. Bewerte jedes Merkmal von 1 (schwach) bis 5 (stark). "
                    "Gib wichtigen Merkmalen mehr Gewicht von 0 bis 10. Bei 0 fällt das Merkmal weg.",
            fields=ratings(), example="Modell A liegt im Beispiel vorn",
            math="Für A ergeben (6 × 5 + 2 × 3 + 2 × 3) ÷ 10 genau 4,2 Punkte. B erreicht 4,0 Punkte.",
            tip="Alle Startwerte sind erfunden. Die Punktzahl ist die Summe der gewichteten Bewertungen "
                "geteilt durch die Summe der Gewichte. Lege vorab fest, welche Mindestanforderungen immer erfüllt sein müssen.",
            course="lokale-ki-mit-ollama-modelle-fair-vergleichen", cta="Kurs zum fairen Modellvergleich",
        ),
        dict(
            anchor="formelcheck", short="Excel-Formelcheck", title="Fehlt deiner Excel-Formel eine Klammer?",
            context="Prüfe einen kurzen Formeltext mit erfundenen Zellwerten. Lass vertrauliche Namen, Inhalte und Dateipfade weg.",
            fields="""<label>Formeltext
              <textarea rows="3" autocomplete="off" autocorrect="off" autocapitalize="off"
                spellcheck="false" data-key="formula">=WENN(A2&gt;0;&quot;Ja&quot;;&quot;Nein&quot;</textarea>
            </label>""",
            example="Eine schließende Klammer fehlt",
            math='In <code>=WENN(A2&gt;0;&quot;Ja&quot;;&quot;Nein&quot;)</code> schließt die letzte Klammer die WENN-Funktion.',
            tip="Schließe im Beispiel die WENN-Funktion mit einer runden Klammer. Der Check sucht ein fehlendes Gleichheitszeichen, offene Klammern oder Anführungszeichen, "
                "defekte Bezüge (#BEZUG! oder #REF!) und bestimmte unvollständige Enden. Er führt die Formel nie aus. "
                "Funktionen, Zellinhalte, Trennzeichen und das Rechenergebnis musst du in Excel prüfen.",
            course="mit-codex-eine-excel-formelprufung-bauen", cta="Kurs zum Bau einer eigenen Formelprüfung",
        ),
    ]


def exercise(index, item):
    anchor = item["anchor"]
    reset = "Beispielformel einsetzen" if anchor == "formelcheck" else "Beispielwerte einsetzen"
    return f"""<section id="{anchor}" class="rw-block" tabindex="-1" aria-labelledby="{anchor}-titel">
      <h2 id="{anchor}-titel"><span aria-hidden="true">{index:02}</span>{item['title']}</h2>
      <p>{item['context']}</p>
      <div class="rw-panel">
        <fieldset class="rw-fields" disabled>
          <legend class="sr-only">{item['short']}</legend>
          {item['fields']}
          <button type="button" class="rw-reset" hidden>{reset}</button>
        </fieldset>
        <div class="rw-output">
          <div role="status" aria-atomic="true" id="{anchor}-ergebnis">
            <strong>{item['example']}</strong>
            <p>{item['math']}</p>
          </div>
          <p class="rw-note">{item['tip']}</p>
        </div>
      </div>
      <div class="rw-links">
        <a href="/kurse/{item['course']}/" class="action-link">{item['cta']}</a>
        <a href="#{anchor}">Direktlink „{item['short']}“</a>
      </div>
    </section>"""


def render(page, breadcrumb, crumb_data, origin):
    ancestors = [("Startseite", "/"), ("Werkzeuge", "/werkzeuge/")]
    items = exercises()
    nav = "".join(f'<a href="#{item["anchor"]}">{item["short"]}</a>' for item in items)
    contents = "".join(exercise(i, item) for i, item in enumerate(items, 1))
    body = f"""<section class="page-hero rw-hero"><div class="wrap">
      {breadcrumb(ancestors, "Rechenwerkstatt")}
      <h1>{TITLE}</h1>
      <p>Zehn Fälle, jeweils 18 Minuten schneller. Wie viel Zeit sparst du, wenn du pro Fall 6 Minuten prüfst? Rechne mit deinen eigenen Werten.</p>
      <nav class="rw-menu" aria-label="Zu den fünf Werkzeugen">{nav}</nav>
    </div></section>
    <div class="wrap rw-workshop">
      <p class="rw-privacy">Kostenlos und ohne Anmeldung. Die Werkzeuge verarbeiten deine Eingaben nur auf diesem Gerät. Direktlinks enthalten keine Eingabewerte.</p>
      <noscript><p>Aktiviere JavaScript, um die Beispiele zu verändern. Den Rechenweg findest du auch hier auf der Seite.</p></noscript>
      {contents}
    </div>"""
    canonical = origin + PATH
    return page(TITLE, DESCRIPTION, PATH, body, [
        {"@type": "WebApplication", "@id": canonical + "#werkzeug", "url": canonical,
         "name": TITLE, "description": DESCRIPTION, "inLanguage": "de",
         "featureList": [item["short"] for item in items],
         "applicationCategory": "EducationalApplication", "operatingSystem": "Browser",
         "isAccessibleForFree": True},
        crumb_data([*ancestors, ("Rechenwerkstatt", PATH)]),
    ], script="/assets/rechenwerkstatt.js", styles=("/assets/rechenwerkstatt.css",), local_tool=True)
