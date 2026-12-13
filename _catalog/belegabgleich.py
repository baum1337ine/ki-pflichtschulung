"""Practice case for a local three-way match. All quantities and prices are fictional."""
from html import escape
import json


BELEG_TOOL = "/werkzeuge/belegabgleich/"
COURSE = "/kurse/rechnungen-prufen-bestellung-und-wareneingang-abgleichen/"
DOWNLOAD = "/assets/uebungen/bestellung-wareneingang-rechnung.csv"

# Only sample data. Prices are integer euro cents per unit.
LINES = (
    ("10", "Ordner", 8, 500, 8, 500),
    ("20", "Ablagekörbe", 10, 1200, 8, 1300),
    ("30", "Mappen", 4, 800, 4, 1200),
    ("40", "Locher", 2, 1400, 2, 1400),
)
RECEIPTS = (
    ("WE3/10", "B80/10", 8),
    ("WE3/20", "B80/20", 6),
    ("WE3/20", "B80/20", 6),
    ("WE3/30", "B80/30", 4),
    ("WE3/40", "B81/40", 2),
)


def euro(cents):
    return f"{cents // 100},{cents % 100:02d}"


def exercise_csv():
    rows = ["Belegart;Zeilenkennung;Bestellposition;Stück;Nettopreis je Stück in EUR"]
    rows.extend(f"Bestellung;B80/{pos};B80/{pos};{qty};{euro(price)}" for pos, _, qty, price, _, _ in LINES)
    rows.extend(f"Wareneingang;{code};{key};{qty};" for code, key, qty in RECEIPTS)
    rows.extend(f"Rechnung;R91/{pos};B80/{pos};{qty};{euro(price)}" for pos, _, _, _, qty, price in LINES)
    return "\ufeff" + "\n".join(rows) + "\n"


def line_card(pos, name, quantity, price, charged, rate):
    # Show receipts by printed line number so the wrong order reference is visible.
    receipts = "".join(f"<li>{code} · {qty} Stück für <strong>{key}</strong></li>"
                       for code, key, qty in RECEIPTS if code.endswith("/" + pos))
    return f"""<article class="beleg-card" data-pos="{pos}">
          <h3><span>{pos}</span> {escape(name)}</h3>
          <p><b>Bestellung B80/{pos}</b> · {quantity} × {euro(price)} €</p>
          <p>Wareneingang laut Export</p><ul>{receipts}</ul>
          <fieldset><legend>Rechnung R91/{pos} für B80/{pos}</legend>
            <label>Stück<span class="sr-only"> in Position {pos}</span>
              <input type="text" inputmode="numeric" autocomplete="off" value="{charged}" maxlength="5" readonly data-qty>
            </label>
            <label>Euro je Stück<span class="sr-only"> in Position {pos}</span>
              <input type="text" inputmode="decimal" autocomplete="off" value="{euro(rate)}" maxlength="10" readonly data-rate>
            </label>
          </fieldset>
          <div class="beleg-note" hidden></div>
        </article>"""


def render_beleg_tool(page, breadcrumb, crumb_data, origin):
    title = "Drei-Wege-Abgleich für Rechnungen"
    description = ("Prüfe Bestellung, Wareneingang und Rechnung an vier Positionen. "
                   "Finde Mengen- und Preisfehler mit Testdaten, CSV und Musterlösung. Kostenlos im Browser.")
    ancestors = [("Startseite", "/"), ("Praxisfälle", "/praxis/")]
    data = json.dumps({"receipts": RECEIPTS, "order": [[f"B80/{pos}", qty, price] for pos, _, qty, price, _, _ in LINES]},
                      separators=(",", ":"))
    cards = "".join(line_card(*line) for line in LINES)
    canonical = origin + BELEG_TOOL
    body = f"""<section class="page-hero beleg-hero"><div class="wrap">
      {breadcrumb(ancestors, "Belegabgleich")}
      <h1>{title}</h1>
      <p>Bestellt für <strong>220 €</strong>, berechnet wurden <strong>220 €</strong>. Welche Fehler verstecken sich hinter der gleichen Summe?</p>
      <div class="beleg-actions">
        <a class="button" href="#abgleich">Vier Positionen prüfen</a>
        <a href="{DOWNLOAD}" download>Testbelege als CSV</a>
      </div>
    </div></section>
    <div class="wrap section prose beleg-tool">
      <section id="abgleich">
        <h2>Welche Zeilen passen zusammen?</h2>
        <p>Du hast eine Bestellung, den Wareneingang aus dem Lager und eine Rechnung. Vergleiche die Bestellnummer und die Position, dann die Stückzahl und den Nettopreis. Zähle jede identische Eingangszeile nur einmal.</p>
        <p>Alle Daten sind erfunden. Die Übung läuft auf deinem Gerät, ohne Anmeldung und ohne Datei-Upload.</p>
        <noscript><p>Du kannst alle vier Positionen direkt mit der <a href="#muster">Musterlösung</a> vergleichen. Aktiviere JavaScript, um die Rechnung zu verändern.</p></noscript>
        <form data-beleg autocomplete="off">
          <div data-interactive hidden>
          <p>Teste zuerst die Originalrechnung. Ändere danach die Mengen oder Preise, um eine Korrektur durchzuspielen.</p>
          <div class="beleg-actions">
            <button type="submit" class="button button-dark">Rechnung prüfen</button>
            <button type="reset" class="reset-button">Original wiederherstellen</button>
          </div>
          <div id="befund" tabindex="-1" hidden>
            <h3>Dein Prüfergebnis</h3>
            <p data-total></p>
            <p data-count></p>
            <button class="reset-button" type="button" data-export>Differenzliste als CSV speichern</button>
          </div>
          <p role="alert" class="beleg-error"></p>
          </div>
        <script type="application/json" id="belegdaten">{data}</script>
        <div class="beleg-grid">{cards}</div>
        <div data-options hidden>
          <label><input type="checkbox" id="nachtrag"> Gegenprobe mit einem zusätzlichen Wareneingang WE4/20 über zwei Stück für B80/20</label>
          <div class="beleg-actions">
            <button type="submit" class="button button-dark" data-check>Rechnung prüfen</button>
            <a class="action-link" href="#muster">Zur Musterlösung</a>
          </div>
        </div>
        </form>
      </section>
      <section id="muster">
        <h2>Warum der Summenvergleich scheitert</h2>
        <details open><summary>Musterlösung für die Originalrechnung</summary>
          <p>Nur Position 10 stimmt vollständig überein. Bei Position 20 sinkt der Rechnungsbetrag gegenüber der Bestellung um 16 €. Position 30 ist genau 16 € teurer. Beide Effekte heben sich in der Gesamtsumme auf.</p>
          <ol class="beleg-solution">
            <li><strong>B80/10 · Ordner.</strong> Acht Stück sind bestellt, eingegangen und für je 5 € berechnet. Alle drei Belege passen zusammen.</li>
            <li><strong>B80/20 · Ablagekörbe.</strong> WE3/20 erscheint zweimal mit derselben Kennung. Damit sind sechs Stück belegt. R91/20 berechnet acht Stück zu 13 € statt 12 €. Im Lager sind zwei Stück und im Einkauf der Preisaufschlag von 1 € je Stück zu klären.</li>
            <li><strong>B80/30 · Mappen.</strong> Vier Stück stimmen. 4 × 12 € in R91/30 ergeben 48 €. Bestellt waren 4 × 8 € für 32 €. Bitte den Einkauf, den Preisunterschied zu prüfen.</li>
            <li><strong>B80/40 · Locher.</strong> WE3/40 nennt B81/40. Trotz gleicher Positionsnummer fehlt der Eingangsnachweis für B80/40. Frage im Lager nach dem passenden Beleg. Die gelieferte Menge bleibt offen.</li>
          </ol>
          <p><strong>Gegenprobe.</strong> Mit zwei zusätzlichen Stück aus WE4/20 stimmt die Rechnungsmenge für Position 20. Die Preisabweichung von insgesamt 8 € und die doppelte Exportzeile bleiben sichtbar.</p>
        </details>
      </section>
      <section>
        <h2>Den Abgleich mit KI üben</h2>
        <p>Nutze die <a href="{DOWNLOAD}" download>CSV mit den drei fiktiven Belegen</a>. Die Datei enthält 13 Datenzeilen mit Semikolon als Trennzeichen. Vergleiche eine KI-Antwort mit der Lösung. Schließe die Gegenprobe zunächst aus.</p>
        <blockquote>Prüfe B80 gegen die Eingänge und R91. Nenne pro Bestellposition die Zeilenkennungen, belegte und berechnete Menge, Preisunterschied und nächste Rückfrage. Trenne Dubletten von weiteren Lieferungen. Markiere fehlende Nachweise ausdrücklich als offen.</blockquote>
        <p>Das Werkzeug vergleicht eine einzelne Rechnung in ganzen Stückzahlen ohne Teilrechnungen, Steuern und Rabatte. Die Übung löst keine Zahlungsfreigabe aus.</p>
      </section>
      <section class="guide">
        <h2>Wie dokumentierst du die Abweichungen?</h2>
        <p>Im Kurs baust du eine Differenzliste mit Fundstellen und hältst fest, wer im Lager oder Einkauf den nächsten Schritt übernimmt.</p>
        <div class="beleg-actions">
          <a class="button" href="{COURSE}">Kurs zur Rechnungsprüfung</a>
          <a class="action-link" href="/werkzeuge/csv-abgleich/">Zwei eigene Listen abgleichen</a>
        </div>
      </section>
    </div>"""
    return {
        BELEG_TOOL.lstrip("/") + "index.html": page(title, description, BELEG_TOOL, body, [
            {"@type": "WebApplication", "@id": canonical + "#werkzeug", "url": canonical,
             "name": title, "description": description, "inLanguage": "de",
             "applicationCategory": "EducationalApplication", "operatingSystem": "Browser",
             "isAccessibleForFree": True},
            crumb_data([*ancestors, ("Belegabgleich", BELEG_TOOL)]),
        ], script="/assets/belegabgleich.js", styles=("/assets/belegabgleich.css",), local_tool=True),
        DOWNLOAD.lstrip("/"): exercise_csv(),
    }
