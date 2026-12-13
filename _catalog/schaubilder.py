"""Self-contained teaching graphics. Regenerate with python3 _catalog/schaubilder.py."""
from html import escape
from pathlib import Path

CREDIT = "Dominik Schuller · KI-Pflichtschulung"
NAVY = "#11183a"
MUTED = "#465173"
GOLD = "#ffd850"
BLUE = "#344caa"
TEAL = "#006858"
RED = "#a2351d"
ICE = "#eef1fd"
MINT = "#d8f4e9"
PEACH = "#ffebe4"
WHITE = "#ffffff"


def text(x, y, value, size=30, color=NAVY, align="start", weight=700):
    return (f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{align}">{escape(str(value))}</text>')


def mid(x, y, value, size=30, color=NAVY, weight=700):
    return text(x, y, value, size, color, "middle", weight)


def box(x, y, width, height, fill=ICE, r=12):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="{fill}" rx="{r}"/>'


def line(x1, y1, x2, y2, color=MUTED, width=4):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linecap="round"/>')


def dot(x, y, r=7, fill=NAVY):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>'


def arrow(x, y, end, color=MUTED):
    return (line(x, y, end, y, color, 5) + line(end - 10, y - 10, end, y, color, 5)
            + line(end - 10, y + 10, end, y, color, 5))


def rows(headings, values, centers, size=29):
    """Three-row tables with a left-aligned first column."""
    header = text(46, 162, headings[0], 25, MUTED)
    header += "".join(mid(x, 162, h, 25, MUTED) for x, h in zip(centers, headings[1:]))
    for i, (label, rest, fill, ink) in enumerate(values):
        y = 177 + 78 * i
        header += box(28, y, 664, 68, fill)
        header += text(46, y + 44, label, size)
        header += "".join(mid(x, y + 44, val, size, ink) for x, val in zip(centers, rest))
    return header


def tests():
    return (box(28, 134, 664, 67, NAVY)
            + mid(360, 179, "KI-Text  „12. Juni, 16 Plätze sicher“", 30, WHITE)
            + text(47, 250, "12. Juni", 32, RED) + arrow(234, 240, 273)
            + text(302, 250, "13. Juni freigegeben", 30, TEAL)
            + text(47, 318, "16 Plätze", 32, RED) + arrow(234, 308, 273)
            + text(302, 318, "14 Plätze freigegeben", 30, TEAL)
            + text(47, 386, "„sicher“", 32, RED) + arrow(234, 376, 273)
            + text(302, 386, "2 weitere noch offen", 30, TEAL))


def zeros():
    result = mid(167, 160, "Artikel", 26, MUTED) + mid(394, 160, "Als Text", 26, TEAL) + mid(605, 160, "Als Zahl", 26, RED)
    for y, label, key in [(187, "Kurz", "0042"), (310, "Lang", "42")]:
        result += box(28, y, 264, 90) + box(311, y, 165, 90, MINT)
        result += text(48, y + 57, label, 29) + text(270, y + 57, key, 35, BLUE, "end")
        result += mid(394, y + 59, key, 40, TEAL)
        result += line(482, y + 45, 537, 293, RED)
    return result + box(530, 241, 157, 105, PEACH) + mid(608, 311, "42", 52, RED)


def csv_check():
    return rows(("Zeile", "Artikel", "Menge", "Prüfpunkt"), [
        ("B", ("leer", "3", "ID fehlt"), PEACH, RED),
        ("C", ("7A", "fünf", "Text statt Zahl"), ICE, BLUE),
        ("D + E", ("9B", "je 6", "Doppelt?"), PEACH, RED),
    ], [204, 344, 554])


def invoices():
    return rows(("Position", "Bestellt", "Berechnet", "Differenz"), [
        ("B80/20", ("120 €", "104 €", "−16 €"), PEACH, RED),
        ("B80/30", ("32 €", "48 €", "+16 €"), PEACH, RED),
        ("Gesamt¹", ("220 €", "220 €", "0 €"), ICE, BLUE),
    ], [269, 430, 601]) + text(45, 427, "¹ Einschließlich der Positionen 10 und 40 mit je 0 € Differenz.", 20, MUTED, weight=400)


def project():
    return ("".join(mid(276 + day * 115, 161, f"Tag {day + 1}", 25, MUTED) for day in range(4))
            + text(34, 225, "Daten", 30) + box(219, 181, 225, 65, ICE)
            + mid(331, 224, "2 Tage", 28, BLUE)
            + text(34, 304, "Text", 30) + box(219, 260, 340, 65, BLUE)
            + mid(389, 304, "3 Tage", 28, WHITE)
            + text(34, 384, "Prüfung", 30) + box(564, 340, 110, 65, TEAL)
            + mid(619, 383, "1 Tag", 27, WHITE)
            + line(456, 213, 620, 213, MUTED, 3) + line(620, 213, 620, 330, MUTED, 3)
            + line(571, 293, 620, 293, MUTED, 3) + dot(620, 293, 7, NAVY))


def event():
    result = mid(169, 160, "Ereignis", 27, MUTED) + mid(367, 160, "ID neu?", 27, MUTED) + mid(571, 160, "Ausgabe", 27, MUTED)
    for y, label, state, action, fill, ink in [
        (184, "1. Mal · E17", "Ja", "1 Entwurf", MINT, TEAL),
        (311, "2. Mal · E17", "Nein", "Kein neuer", ICE, BLUE),
    ]:
        result += box(28, y, 236, 89) + mid(146, y + 55, label, 29)
        result += arrow(274, y + 45, 314) + dot(367, y + 45, 42, ink) + mid(367, y + 55, state, 28, WHITE)
        result += arrow(420, y + 45, 459) + box(470, y, 222, 89, fill) + mid(581, y + 55, action, 29, ink)
    return result


def bank():
    return (mid(162, 164, "Bankzeile B02", 27, MUTED) + mid(532, 164, "Zahlungsavis A02", 27, MUTED)
            + box(28, 229, 263, 124, NAVY) + mid(159, 309, "370 €", 54, WHITE)
            + line(297, 290, 346, 290) + line(346, 234, 346, 351)
            + arrow(346, 234, 392) + arrow(346, 351, 392)
            + box(404, 184, 288, 99, MINT) + text(426, 246, "R15", 30, TEAL) + text(670, 246, "220 €", 38, TEAL, "end")
            + box(404, 302, 288, 99, MINT) + text(426, 365, "R16", 30, TEAL) + text(670, 365, "150 €", 38, TEAL, "end"))


def prompt():
    return (box(28, 131, 664, 65, PEACH) + mid(360, 174, "„Fasse den Termin kurz zusammen.“", 31, RED)
            + text(43, 253, "Aufgabe", 27, BLUE) + text(211, 253, "Nenne Tag, Zeit und Raum.", 30)
            + text(43, 319, "Belege", 27, BLUE) + text(211, 319, "Nutze nur P1, E2 und R3.", 30)
            + text(43, 385, "Grenze", 27, BLUE) + text(211, 385, "Markiere offene Anfragen.", 30))


def sources():
    result = line(69, 166, 69, 379, MUTED, 4)
    for y, key, status, value, ink in [
        (169, "P1", "Entwurf", "18. Mai, 17 Uhr · A", MUTED),
        (240, "E2", "Freigabe", "19. Mai, 18 Uhr · A", TEAL),
        (311, "R3", "Anfrage", "B noch offen", RED),
        (382, "R4", "Bestätigt", "19. Mai, 18 Uhr · B", TEAL),
    ]:
        result += dot(69, y - 10, 27, ink) + mid(69, y - 2, key, 22, WHITE)
        result += text(122, y, status, 29, ink) + text(332, y, value, 31)
    return result


def formula():
    return (text(39, 159, "Fehler im Beispiel", 25, RED)
            + box(28, 176, 664, 78, PEACH)
            + mid(360, 228, '=WENN(A2>0;"Ja";"Nein"', 39, RED)
            + text(39, 298, "Mit schließender Klammer", 25, TEAL)
            + box(28, 315, 664, 81, MINT)
            + mid(360, 368, '=WENN(A2>0;"Ja";"Nein")', 39, TEAL))


def time_saved():
    return (text(33, 166, "Ohne KI", 28) + text(687, 166, "30 Min.", 28, NAVY, "end")
            + box(30, 180, 660, 63, ICE) + mid(360, 222, "30 Min. bearbeiten", 30, BLUE)
            + text(33, 291, "Mit KI", 28) + text(687, 291, "18 Min.", 28, NAVY, "end")
            + box(30, 305, 264, 94, BLUE, 0) + box(294, 305, 132, 94, GOLD, 0)
            + box(426, 305, 264, 94, MINT, 0)
            + mid(162, 345, "12 Min.", 29, WHITE) + mid(162, 380, "bearbeiten", 26, WHITE)
            + mid(360, 345, "6 Min.", 29) + mid(360, 380, "prüfen", 26)
            + mid(558, 345, "12 Min.", 29, TEAL) + mid(558, 380, "gespart", 26, TEAL))


def prices():
    # x covers 0 to 5,000 requests, y covers 0 to 55 euros.
    result = text(34, 155, "A · 8 € + 9 € je 1.000", 26, BLUE) + text(369, 155, "B · 23 € + 3 € je 1.000", 26, TEAL)
    result += line(79, 178, 79, 368, MUTED, 3) + line(79, 368, 658, 368, MUTED, 3)
    result += text(32, 195, "€", 26, MUTED)
    for x, amount in [(80, "0"), (365, "2.500"), (650, "5.000")]:
        result += mid(x, 403, amount, 26, MUTED)
    result += line(80, 342.4, 650, 198.4, BLUE, 7) + line(80, 294.4, 650, 246.4, TEAL, 7)
    result += line(365, 270.4, 365, 368, MUTED, 2) + dot(365, 270.4, 13, NAVY)
    return (result + mid(365, 222, "30,50 €", 32)
            + text(667, 205, "A", 25, BLUE) + text(667, 254, "B", 25, TEAL)
            + mid(365, 428, "Anfragen pro Monat", 20, MUTED, 400))


def learning():
    result = mid(360, 166, "4 Wochen × 3 Termine × 30 Minuten", 32)
    for i in range(4):
        result += "".join(box(33 + 167*i + 52*j, 188, 44, 43, BLUE, 6) for j in range(3))
    result += mid(360, 283, "Vorschlag für einen Termin", 27, MUTED)
    for x, w, bg, ink, minutes, activity in [
        (30, 330, ICE, BLUE, 15, "Lernen"), (360, 220, MINT, TEAL, 10, "Üben"), (580, 110, GOLD, NAVY, 5, "Prüfen"),
    ]:
        result += box(x, 302, w, 99, bg, 0) + mid(x + w//2, 344, f"{minutes} Min.", 27, ink) + mid(x + w//2, 382, activity, 26, ink)
    return result


def ratings():
    return rows(("Kriterium", "Gewicht", "Modell A", "Modell B"), [
        ("Richtigkeit", ("6", "5", "4"), MINT, TEAL),
        ("Tempo", ("2", "3", "4"), ICE, BLUE),
        ("Preisvorteil", ("2", "3", "4"), ICE, BLUE),
    ], [307, 464, 612])


def rates():
    result = text(41, 164, "Team A", 29) + text(681, 164, "3 von 10 falsch", 29, MUTED, "end")
    result += box(36, 180, 648, 62, ICE, 0) + box(36, 180, 194.4, 62, RED, 0) + mid(133, 223, "30 %", 32, WHITE)
    result += text(41, 294, "Team B", 29) + text(681, 294, "6 von 60 falsch", 29, MUTED, "end")
    result += box(36, 310, 648, 62, ICE, 0) + box(36, 310, 64.8, 62, RED, 0) + text(119, 353, "10 %", 32, RED)
    return result + text(38, 410, "Anteil falscher Fälle an allen geprüften Fällen", 24, MUTED)


# Each caption states the key relationship in plain language for non-visual use.
CHARTS = (
    ("ki-aussagen", "KI-Antworten", "Was hat die KI verwechselt?", tests,
     "Vorschlag und Freigabe getrennt prüfen.",
     "Die Freigabe F2 nennt den 13. Juni und 14 Plätze. Die zwei Zusatzplätze aus N3 sind noch offen."),
    ("fuehrende-nullen", "Excel", "Zwei Artikel, eine Nummer?", zeros,
     "Artikelnummern als Text importieren.",
     "Die kurze Schraube hat die Kennung 0042, die lange 42. Als Zahlen würden beide zur 42."),
    ("csv-pruefen", "Datenqualität", "Drei Prüfungen für eine CSV", csv_check,
     "D und E vor dem Löschen abgleichen.",
     "In B fehlt der Artikel. C enthält eine ausgeschriebene Menge. D und E können zwei gleich große Lieferungen sein."),
    ("rechnung", "Belegabgleich", "Trotz 220 € stimmt etwas nicht", invoices,
     "Gegenläufige Fehler heben sich auf.",
     "Bei 20 sind es 16 € weniger und bei 30 genau 16 € mehr. Die Endsumme verdeckt beide Abweichungen."),
    ("projekt", "Projektplanung", "Warum dauert es vier Tage?", project,
     "Die Prüfung wartet auf beide Aufgaben.",
     "Daten und Text starten gleichzeitig. Drei Tage für den Text und ein Tag für die Prüfung ergeben vier Arbeitstage."),
    ("ereignis-id", "n8n", "Ein Ereignis, zwei Zustellungen", event,
     "Vor der Ausgabe die Ereignis-ID prüfen.",
     "E17 kommt zweimal an. Der Ablauf erstellt nur dann einen Entwurf, wenn er die ID erstmals hinterlegt."),
    ("zahlung", "Datenabgleich", "Eine Zahlung, zwei Rechnungen", bank,
     "220 € + 150 € ergeben den Eingang.",
     "Das Avis A02 ordnet 370 € aus Bankzeile B02 den Rechnungen R15 und R16 zu."),
    ("prompt", "Auftrag an die KI", "Was fehlt im Prompt?", prompt,
     "Aufgabe, Belege und Grenzen nennen.",
     "Die überarbeitete Anweisung verlangt Tag, Zeit und Raum aus drei benannten Quellen und markiert offene Anfragen."),
    ("quellenstand", "Quellen prüfen", "Wann wechselt der Raum?", sources,
     "Erst R4 bestätigt den Raumwechsel.",
     "E2 bestätigt A für den 19. Mai um 18 Uhr. R3 fragt B an. Erst R4 ändert den Raum, der Termin bleibt gleich."),
    ("formel", "Excel", "Eine Klammer fehlt", formula,
     "Gegenprobe mit A2 = 0 ergibt „Nein“.",
     "Die WENN-Funktion endet nach dem zweiten Text mit einer schließenden Klammer. Für positive Zahlen lautet das Ergebnis „Ja“."),
    ("zeitgewinn", "KI-Zeitgewinn", "Wie viel Zeit bleibt übrig?", time_saved,
     "10 Fälle × 12 Minuten = 2 Stunden frei.",
     "Von 30 Minuten entfallen mit KI 12 auf die Bearbeitung und 6 auf die Prüfung. Pro Fall bleiben 12 Minuten übrig."),
    ("tarife", "KI-Kosten", "Ab wann lohnt sich Tarif B?", prices,
     "Über 2.500 Anfragen ist B günstiger.",
     "Bei anteiliger Abrechnung kosten beide Beispieltarife für 2.500 Anfragen je 30,50 €. Bei weniger Anfragen ist A günstiger."),
    ("lernzeit", "Weiterbildung", "Sechs Stunden in vier Wochen", learning,
     "12 Termine ergeben 360 Minuten.",
     "Drei Termine pro Woche genügen im Beispiel. Je Termin sind 15 Minuten fürs Lernen, 10 fürs Üben und 5 fürs Prüfen vorgesehen."),
    ("modellwahl", "KI-Modelle", "Was zählt bei der Modellwahl?", ratings,
     "Gewichtete Punkte · A 4,2 und B 4,0",
     "Auf einer Skala von 1 bis 5 erreicht A mit den Beispielgewichten 42 geteilt durch 10 Punkte, B erreicht 40 geteilt durch 10."),
    ("fehlerquote", "Testauswertung", "Mehr Fehler, kleinere Quote?", rates,
     "A hat die höhere Fehlerquote.",
     "Bei A sind 3 von 10 Fällen falsch, bei B 6 von 60. Die Quoten von 30 und 10 Prozent gelten für diese zwei Stichproben."),
)


def chart_svg(index, topic, title, graphic, takeaway, caption):
    return "\n".join((
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="560" viewBox="0 0 720 560" '
        'role="img" aria-labelledby="titel beschreibung" font-family="Arial, Helvetica, sans-serif">',
        f'<title id="titel">{escape(title)}</title>',
        f'<desc id="beschreibung">Übungsbeispiel. {escape(caption)} {escape(takeaway)} {CREDIT}</desc>',
        box(0, 0, 720, 560, WHITE, 0), box(0, 0, 720, 114, NAVY, 0),
        box(30, 15, 48, 33, GOLD, 6), mid(54, 40, f"{index:02}", 23),
        text(95, 40, topic, 25, WHITE), text(688, 40, "Übungsbeispiel", 22, GOLD, "end", 400),
        text(30, 93, title, 40, WHITE),
        graphic(),
        box(28, 444, 664, 58, GOLD, 8), mid(360, 482, takeaway, 29),
        text(30, 540, CREDIT, 21, MUTED), text(690, 540, "ki-pflichtschulung.online", 21, MUTED, "end", 400),
        "</svg>\n",
    ))


def assets():
    return {f"assets/schaubilder/{slug}.svg": chart_svg(i, *args)
            for i, (slug, *args) in enumerate(CHARTS, 1)}


def render():
    figures = []
    for slug, topic, title, _, _, caption in CHARTS:
        src = f"/assets/schaubilder/{slug}.svg"
        figures.append(f"""<figure id="bild-{slug}">
          <a href="{src}"><img loading="lazy" decoding="async" width="720" height="560" src="{src}"
            alt="Schaubild zu {escape(topic)} öffnen · {escape(title)}"></a>
          <figcaption><strong>{escape(title)}</strong> {escape(caption)}
            <br><small>{CREDIT}</small><br>
            <a href="{src}" download>SVG herunterladen<span class="sr-only"> · {escape(title)}</span></a>
          </figcaption>
        </figure>""")
    return '<div class="bildraster">\n' + "\n".join(figures) + "\n</div>"


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    for relative, svg in assets().items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(svg, encoding="utf-8")
