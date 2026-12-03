"""Prepare a report from separately exported search, website and Udemy data."""

import argparse
import csv
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from urllib.parse import urlsplit


def export_rows(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not set(fields) <= set(reader.fieldnames or ()):
            raise ValueError(f"{path.name}: Erwartet werden {', '.join(fields)}.")
        return list(reader)


def section(title):
    print(f"\n## {title}\n")


def count(row, key):
    number = int(row[key])
    if number < 0:
        raise ValueError(f"{key} darf nicht negativ sein.")
    return number


def path_only(value):
    url = urlsplit(value)
    if url.netloc and url.hostname != "ki-pflichtschulung.online":
        raise ValueError("Such- und Website-Daten müssen zur eigenen Domain gehören.")
    if not url.path.startswith("/") or any(character in url.path for character in "|\n\r"):
        raise ValueError("Ungültiger Seitenpfad.")
    return url.path


def rate(numerator, denominator):
    return f"{numerator / denominator:.1%} ({numerator}/{denominator})" if denominator else f"keine Basis ({numerator}/0)"


def search_report(source, target):
    section("Suchsichtbarkeit")
    if source is None:
        print("Such-Export fehlt. Für den Zielabstand ist keine belastbare Zahl verfügbar.")
        return
    fields = ("engine", "intent", "page", "clicks", "impressions")
    channel_totals = defaultdict(int)
    opportunities = defaultdict(lambda: [0, 0])
    intent_totals = defaultdict(int)
    for row in export_rows(source, fields):
        clicks = count(row, "clicks")
        impressions = count(row, "impressions")
        if clicks > impressions or row["engine"] not in {"google", "bing"}:
            raise ValueError("Ungültiger Such-Export. Quelle und Klickzahlen prüfen.")
        channel_totals[row["engine"]] += clicks
        intent_totals[row["intent"]] += clicks
        page = path_only(row["page"])
        opportunities[page][0] += clicks
        opportunities[page][1] += impressions
    if not channel_totals:
        print("Such-Export enthält keine Daten. Zielabstand bleibt offen.")
        return
    for engine, clicks in sorted(channel_totals.items()):
        print(f"- {engine}: {clicks:,} Suchklicks")
    for intent, clicks in sorted(intent_totals.items()):
        if intent not in {"marke", "aufgabe", "wissen", "unbekannt"}:
            raise ValueError(f"Unbekannte Suchabsicht: {intent}")
        print(f"- Suchabsicht {intent}: {clicks:,} Suchklicks")
    total = sum(channel_totals.values())
    print(f"- Abstand des vorliegenden Exports zum Monatsziel von {target:,}: {max(0, target - total):,} Klicks.")
    if "bing" not in channel_totals or "google" not in channel_totals:
        print("- Der Export deckt nur eine Suchmaschine ab.")
    print("\nSeiten mit der größten beobachteten Reichweite und ihrer CTR:")
    print("| Seite | Klickrate | Impressionen |")
    print("| --- | ---: | ---: |")
    for path, (clicks, impressions) in sorted(opportunities.items(), key=lambda item: (-item[1][1], item[0]))[:12]:
        print(f"| {path} | {rate(clicks, impressions)} | {impressions:,} |")
    print("\nSensitivität bei gleicher Sichtbarkeit und jeweils 5, 15 und 30 Prozent mehr Klicks pro Seite. Das sind Szenarien.")
    for factor in (Decimal("1.05"), Decimal("1.15"), Decimal("1.30")):
        projected = sum(min(impressions, int(factor * clicks)) for clicks, impressions in opportunities.values())
        print(f"- +{(factor - 1):.0%}: {projected:,} modellierte Suchklicks")


def website_report(source):
    section("Website und Udemy-Abgänge")
    if source is None:
        print("GA4-Export fehlt. Qualität der Kurswahl und Udemy-Abgänge bleiben offen.")
        return
    fields = ("entry_type", "sessions", "sessions_with_next_step", "sessions_with_udemy_exit")
    print("| Einstieg | Nächster Schritt | Mindestens ein Udemy-Abgang |")
    print("| --- | ---: | ---: |")
    for row in export_rows(source, fields):
        if row["entry_type"] not in {"start", "ratgeber", "katalog", "kurs", "lernweg", "video", "andere"}:
            raise ValueError("Unbekannter Einstiegstyp.")
        sessions = count(row, "sessions")
        next_step = count(row, "sessions_with_next_step")
        exits = count(row, "sessions_with_udemy_exit")
        if max(next_step, exits) > sessions:
            raise ValueError("Sitzungszahlen widersprechen sich. Prüfe, ob Sitzungen statt Ereignissen exportiert wurden.")
        print(f'| {row["entry_type"]} | {rate(next_step, sessions)} | {rate(exits, sessions)} |')
    print("\nErfasst sind einwilligende Sitzungen. Bei kleinen Fallzahlen die Gründe qualitativ prüfen.")


def udemy_report(source):
    section("Eigene Aktionen auf Udemy")
    if source is None:
        print("Udemy-Export fehlt. Käufe, Erstattungen und Nettoerlös bleiben offen.")
        return
    fields = ("course_id", "purchases", "refunds", "net_revenue", "currency")
    totals = defaultdict(lambda: {"purchases": 0, "refunds": 0, "revenue": Decimal(0)})
    print("| Kurs-ID | Käufe | Erstattungen | Nettoerlös |")
    print("| --- | ---: | ---: | ---: |")
    for row in export_rows(source, fields):
        if not row["course_id"].isdigit() or row["currency"] not in {"EUR", "USD", "CHF", "GBP"}:
            raise ValueError("Udemy-Kurs-ID oder Währung ungültig.")
        revenue = Decimal(row["net_revenue"])
        if not revenue.is_finite():
            raise ValueError("Ungültiger Nettoerlös.")
        purchases = count(row, "purchases")
        refunds = count(row, "refunds")
        print(f'| {row["course_id"]} | {purchases} | {refunds} | {revenue:.2f} {row["currency"]} |')
        total = totals[row["currency"]]
        total["purchases"] += purchases
        total["refunds"] += refunds
        total["revenue"] += revenue
    print("\nEigene Aktionen können mehrere Verteilungskanäle enthalten. Die Herkunft einzelner Käufe bleibt offen.")
    if not totals:
        print("Der Export enthält keine Datensätze. Der Dozentenerlös bleibt offen.")
        return
    for currency, total in sorted(totals.items()):
        print(f'- {currency}: {total["purchases"]:,} Käufe, {total["refunds"]:,} Erstattungen, '
              f'{total["revenue"]:.2f} {currency} Dozentenerlös.')
    euro = totals.get("EUR")
    if euro is None:
        print("- Für EUR-Ziele bleibt der Abstand offen. Währungen werden getrennt geführt.")
        return
    if len(totals) > 1:
        print("- Die Zielrechnung verwendet den EUR-Anteil. Andere Währungen sind separat ausgewiesen.")
    average = euro["revenue"] / euro["purchases"] if euro["purchases"] else None
    if average is not None and average > 0:
        print(f"- Beobachteter Erlös nach Erstattungen je erfasstem EUR-Kauf: {average:.2f} EUR.")
    for target in (100_000, 500_000):
        gap = max(Decimal(0), target - euro["revenue"])
        print(f"- Abstand zum Monatsziel von {target:,} EUR: {gap:.2f} EUR.")
        if average is not None and average > 0:
            purchases = (Decimal(target) / average).to_integral_value(rounding=ROUND_CEILING)
            print(f"  Bei gleichem Erlös je Kauf wären {purchases:,} Käufe im Monat nötig.")


def launch_report(source):
    section("Buchungswege zum Start")
    if source is None:
        print("GA4-Auszug für die Schwerpunktkurse fehlt. Besuche, Arbeitsproben und Abgänge bleiben offen.")
        return
    starts = json.loads(Path(__file__).with_name("einstiege.json").read_text(encoding="utf-8"))
    labels = {start["course"]: start["label"] for start in starts}
    seen = set()
    print("| Aufgabe | Einwilligende Sitzungen | Sitzungen mit Arbeitsprobe | Sitzungen mit Udemy-Abgang |")
    print("| --- | ---: | ---: | ---: |")
    for row in export_rows(source, ("course_slug", "sessions", "sessions_with_practice", "sessions_with_udemy_exit")):
        slug = row["course_slug"]
        if slug not in labels or slug in seen:
            raise ValueError("Schwerpunktkurs im GA4-Auszug fehlt in der Startliste oder kommt doppelt vor.")
        seen.add(slug)
        sessions = count(row, "sessions")
        practice = count(row, "sessions_with_practice")
        exits = count(row, "sessions_with_udemy_exit")
        if max(practice, exits) > sessions:
            raise ValueError("Zahlen des Startwegs widersprechen sich. Prüfe, ob Sitzungen statt Ereignissen exportiert wurden.")
        print(f"| {labels[slug]} | {sessions:,} | {rate(practice, sessions)} | {rate(exits, sessions)} |")
    for slug in labels.keys() - seen:
        print(f"- {labels[slug]}: kein Auszug vorhanden.")
    print("\nDieselbe Sitzung kann mehrere Aufgaben aufrufen. Udemy-Zuordnung bleibt separat.")


def feedback_report(source):
    section("Rückmeldungen zu den Übungen")
    if source is None:
        print("Feedback-Export fehlt. Die Wirkung der Übungen bleibt offen.")
        return
    categories = {
        "self_solved": "Selbst gelöst", "solved_with_help": "Mit Hinweis gelöst",
        "unclear_task": "Aufgabe unklar", "unclear_solution": "Lösung unklar"
    }
    results = defaultdict(int)
    for row in export_rows(source, ("value", "responses")):
        if row["value"] in categories:
            results[row["value"]] += count(row, "responses")
    total = sum(results.values())
    print(f"- Ohne Hilfe gelöst: {rate(results['self_solved'], total)}")
    for key, label in categories.items():
        print(f"- {label}: {results[key]}")
    print("- Freiwillige Antworten sind eine Stichprobe. Offene Schritte einzeln nachprüfen.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", type=date.fromisoformat, required=True, dest="start")
    parser.add_argument("--through", type=date.fromisoformat, required=True)
    for key in ("search", "site", "udemy", "feedback", "launch"):
        parser.add_argument("--" + key, type=Path)
    args = parser.parse_args()
    days = (args.through - args.start).days + 1
    if days != 30:
        parser.error("Bitte für alle Quellen denselben vollständigen 30-Tage-Zeitraum angeben.")
    print(f"# Website-Wachstumsbericht\n\nZeitraum: {args.start} bis {args.through} einschließlich.")
    search_report(args.search, 20_000)
    website_report(args.site)
    launch_report(args.launch)
    udemy_report(args.udemy)
    feedback_report(args.feedback)
    section("Nächste Entscheidungen")
    print("Eine Suchchance, ein Hindernis vor der Buchung und einen Lernschritt auswählen. "
          "Jeweils Beginn, Vergleichswert, Zielgröße und Beobachtungstermin aufschreiben.")


if __name__ == "__main__":
    main()
