"""Offline-Übung zu SQL-Joins. Alle Tabellen leben nur im Arbeitsspeicher."""
import argparse
from pathlib import Path
import sqlite3

ORDNER = Path(__file__).resolve().parent


def lade(name):
    return (ORDNER / name).read_text(encoding="utf-8").strip().rstrip(";")


def starte(modus):
    if modus == "duckdb":
        try:
            import duckdb
        except ModuleNotFoundError:
            raise SystemExit("DuckDB fehlt in dieser Python-Umgebung. Nutze alternativ --sqlite.")
        print("DuckDB", duckdb.__version__)
        return duckdb.connect(":memory:", config={"enable_external_access": False, "threads": 1})
    print("SQLite", sqlite3.sqlite_version, "– SQL-Vorübung")
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON")
    return db


def erwarte(name, wert, soll):
    if wert != soll:
        raise SystemExit(f"ROT · {name} – erwartet {soll}, erhalten {wert}")


def pruefe(db, titel, zeilen, falsch, eindeutig, richtig, details=False):
    def abfrage(sql):
        return db.execute(sql).fetchall()

    roh = lade("fehler.sql")
    ziel = lade("loesung.sql")
    print("\n" + titel)
    if details:
        print("Bestellung | Betrag in EUR | Paket")
        for nummer, betrag, paket in abfrage(roh):
            print(f"{nummer:>10} | {betrag:>13} | {paket:>5}")
    summe, distinct = abfrage(
        f"SELECT SUM(betrag_eur), SUM(DISTINCT betrag_eur) FROM ({roh}) AS roh"
    )[0]
    quelle = abfrage("SELECT SUM(betrag_eur) FROM bestellungen")[0][0]
    tatsaechlich = abfrage(ziel)
    korrigiert = abfrage(f"SELECT SUM(betrag_eur) FROM ({ziel}) AS bericht")[0][0]
    print(f"Bestellungen {quelle} EUR · Roh-Join {summe} EUR · SUM(DISTINCT) {distinct} EUR")
    erwarte("Ausgangswert", quelle, richtig)
    erwarte("Fehler reproduzierbar", summe, falsch)
    erwarte("Beträge ohne Wiederholung", distinct, eindeutig)
    erwarte("Bestellung, Euro und Paketanzahl", sorted(tatsaechlich), zeilen)
    erwarte("Korrigierte Summe", korrigiert, richtig)
    print(f"GRÜN · {len(zeilen)} Bestellungen, Beträge und Paketzahlen stimmen. Summe {korrigiert} EUR.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    wahl = parser.add_mutually_exclusive_group(required=True)
    for modus in ("duckdb", "sqlite"):
        wahl.add_argument("--" + modus, dest="modus", action="store_const", const=modus)
    modus = parser.parse_args().modus
    db = starte(modus)
    try:
        if modus == "duckdb":
            db.execute(lade("beispiel.sql"))
        else:
            db.executescript(lade("beispiel.sql"))
        pruefe(db, "1 · Teillieferung", [(1, 20, 1), (2, 30, 2), (3, 50, 1)],
               130, 100, 100, details=True)
        db.execute("INSERT INTO bestellungen VALUES (4, 30)")
        pruefe(db, "2 · Gleicher Preis, noch kein Paket",
               [(1, 20, 1), (2, 30, 2), (3, 50, 1), (4, 30, 0)], 160, 100, 130)
        db.execute("INSERT INTO pakete VALUES (105, 1)")
        pruefe(db, "3 · Ein weiteres Paket, kein weiterer Verkauf",
               [(1, 20, 2), (2, 30, 2), (3, 50, 1), (4, 30, 0)], 180, 100, 130)
    finally:
        db.close()


if __name__ == "__main__":
    main()
