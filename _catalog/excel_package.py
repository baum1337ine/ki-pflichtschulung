"""Public practice downloads for the Excel exercise and its browser example."""

import csv
from io import BytesIO, StringIO
from zipfile import ZipFile, ZipInfo

from practice_checks import csv_rows

SOURCE_CSV = "excel-schluesselvergleich.csv"
WORKBOOK = "Excel-Listenabgleich.xlsx"
POWER_QUERY = "power-query-listenabgleich.txt"
PACKAGE = "Excel-Listenabgleich-Paket.zip"
PRACTICE_PATH = "/praxis/excel-listen-fuehrende-nullen-abgleichen/"
CSV_FILES = {"bestand": "excel-uebung-bestand.csv", "lieferung": "excel-uebung-lieferung.csv"}
XLOOKUP = (
    '=WENN(ANZAHL($E8:$F8)<>2;"";'
    'XVERWEIS("lieferung|ID:"&$B8;Listen[Liste]&"|"&Listen[Schlüssel];Listen[Menge];"";0)'
    '-XVERWEIS("bestand|ID:"&$B8;Listen[Liste]&"|"&Listen[Schlüssel];Listen[Menge];"";0))'
)

PACKAGE_START = """Zwei Excel-Listen abgleichen
KI-Pflichtschulung

Alle Verfahren nutzen dieselben neun fiktiven Zeilen. Die Originaldaten,
die Anleitung und die nachrechenbare Musterlösung findest du unter
https://ki-pflichtschulung.online/praxis/excel-listen-fuehrende-nullen-abgleichen/

1. Excel mit XVERWEIS
   Öffne Excel-Listenabgleich.xlsx. Das Blatt Abgleich zeigt die Referenz.
   Kopiere die Formel aus XVERWEIS.txt in J8 und ziehe sie bis J12.
   Leere Ergebnisse gehören zu fehlenden oder mehrdeutigen Treffern.
   Das Ergebnis ist Liefermenge minus Bestand.

2. Power Query in Excel
   Öffne dieselbe Arbeitsmappe. Erstelle darin eine leere Abfrage.
   Ersetze den Inhalt im Erweiterten Editor durch power-query-listenabgleich.txt.
   Lade das Ergebnis in ein neues Blatt. Prüfe fünf Artikelnummern.

3. Lokaler CSV-Abgleich
   Öffne https://ki-pflichtschulung.online/werkzeuge/csv-abgleich/
   Liste A ist excel-uebung-bestand.csv, Liste B ist excel-uebung-lieferung.csv.
   Wähle jeweils Artikelnummer und Menge. Die Dateien bleiben im Browser.

Artikelnummern beim Datenimport als Text behandeln.
0042 und 42 sind verschiedene Artikel. Bei 7A gibt es zwei Lieferzeilen.
"""


def split_csv(directory):
    data = csv_rows(directory, SOURCE_CSV)
    downloads = {}
    for kind, filename in CSV_FILES.items():
        tab = StringIO()
        writer = csv.writer(tab, delimiter=";", lineterminator="\n")
        writer.writerow(("Artikelnummer", "Menge", "Bezeichnung"))
        writer.writerows((row["artikelnummer"], row["menge"], row["bezeichnung"])
                         for row in data if row["liste"] == kind)
        downloads[filename] = tab.getvalue()
    return downloads


def make_downloads(directory):
    buffer = BytesIO()
    downloads = {filename: data.encode("utf-8-sig") for filename, data in split_csv(directory).items()}
    package_files = {
        "START-HIER.txt": PACKAGE_START.encode(),
        WORKBOOK: (directory / WORKBOOK).read_bytes(),
        **downloads,
        POWER_QUERY: (directory / POWER_QUERY).read_bytes(),
        "XVERWEIS.txt": (XLOOKUP + "\n").encode(),
    }
    with ZipFile(buffer, "w") as archive:
        for name, content in package_files.items():
            archive.writestr(ZipInfo(name), content)
    return {**downloads, PACKAGE: buffer.getvalue()}
