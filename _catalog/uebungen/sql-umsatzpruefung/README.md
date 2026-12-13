# SQL mit DuckDB – warum aus 100 Euro plötzlich 130 werden

Ein fiktiver Shop erhält drei Bestellungen über 20, 30 und 50 Euro. Die zweite Bestellung kommt in zwei Paketen. Seit der Bericht auch den Versand berücksichtigt, zeigt er 130 Euro. Woher kommen die zusätzlichen 30 Euro?

## Deine Aufgabe

Erstelle einen Bericht mit **genau einer Zeile je Bestellung**. Zeige Bestellnummer, Betrag und Paketanzahl. Bestellungen ohne Paket bleiben sichtbar. In dieser Übung zählt jeder Bestellbetrag genau einmal zum Umsatz. Alle Beträge sind volle Euro.

1. Lies [die Ausgangsdaten](beispiel.sql) und [die fehlerhafte Abfrage](fehler.sql). Schreibe für jedes Paket die zugehörige Bestellnummer und den Betrag auf.
2. Überlege, ob `SUM(DISTINCT betrag_eur)` das Problem dauerhaft löst. Was passiert bei einer weiteren Bestellung über 30 Euro?
3. Entwirf die Abfrage selbst. Für einen eigenen Versuch kannst du den Inhalt von [loesung.sql](loesung.sql) in einer Arbeitskopie austauschen. Die drei Spalten müssen in der genannten Reihenfolge stehen. Nenne die Betragsspalte `betrag_eur`.

## Offline prüfen

Öffne im entpackten Übungsordner ein Terminal. Du brauchst Python 3.9 oder neuer. Für die DuckDB-Variante muss das Python-Paket `duckdb` in deiner Umgebung bereits verfügbar sein.

```sh
python3 -B pruefen.py --duckdb
```

Ohne DuckDB kannst du dieselben Abfragen als **SQL-Vorübung mit SQLite** aus der Python-Standardbibliothek ausführen.

```sh
python3 -B pruefen.py --sqlite
```

Unter Windows kannst du `python3` durch `py -3` ersetzen. Das Skript legt die Tabellen bei jedem Start neu im Arbeitsspeicher an. Die Datenbank wird beim Beenden geschlossen. Die Abfragen brauchen weder Netzwerk noch Zugangsdaten.

## Auflösung und Gegenproben

Die Verknüpfung liefert pro passendem Paket eine Zeile. Dadurch erscheint der Betrag von Bestellung 2 zweimal. `SUM(DISTINCT betrag_eur)` zählt jeden **Zahlenwert** einmal. Bei einer zweiten Bestellung zum selben Preis geht damit ein echter Verkauf verloren.

In [der Musterlösung](loesung.sql) gruppierst du zuerst die Pakete nach Bestellnummer. Danach gibt es je Bestellung höchstens einen passenden Paketeintrag. Ein `LEFT JOIN` erhält auch Bestellungen ohne Versand. `COALESCE` setzt ihre Paketanzahl auf `0`.

| Aufeinander aufbauende Fälle | Bestellungen | Roh-Join | SUM(DISTINCT) | Korrekt |
|---|---:|---:|---:|---:|
| Drei Bestellungen, vier Pakete | 3 | 130 € | 100 € | 100 € |
| Vierte Bestellung über 30 € ohne Paket | 4 | 160 € | 100 € | 130 € |
| Zusätzliches Paket für Bestellung 1 | 4 | 180 € | 100 € | 130 € |

Erwartet werden drei grüne Ergebnisse. Das Skript prüft neben den Summen jede einzelne Bestellnummer, ihren Betrag und ihre Paketanzahl. Ersetze in deiner Arbeitskopie probeweise `LEFT JOIN` durch `INNER JOIN`. Der zweite Fall muss rot werden, weil Bestellung 4 verschwindet.

## Wie passt das zu dbt?

Du kannst die gruppierten Pakete und den Bestellbericht später als getrennte dbt-Modelle aufbauen. Prüfe im Bericht die Bestellnummer auf Eindeutigkeit und fehlende Werte. Vergleiche zusätzlich alle Bestellnummern und die Umsatzsumme mit der Quelle. Eine fehlende Bestellung kann trotz eindeutiger Schlüssel unbemerkt bleiben. Diese kleine Übung führt nur SQL aus und setzt keine dbt-Installation voraus.

[Mit dbt und DuckDB komplette Berichte prüfen](https://ki-pflichtschulung.online/kurse/datenmodelle-mit-dbt-und-duckdb-bauen-und-prufen/)
