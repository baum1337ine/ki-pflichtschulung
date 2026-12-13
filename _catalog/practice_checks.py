"""Reproduce the published results from the public exercise files."""

import csv
import re
from collections import Counter, defaultdict
from decimal import Decimal
from zipfile import ZipFile


def csv_rows(directory, filename, *, delimiter=","):
    with (directory / filename).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def euros(value):
    return f"{value:.2f}".replace(".", ",") + " €"


def check_bank_material(directory, practice):
    filename, _ = practice["download"]
    worksheet = (directory / filename).read_text(encoding="utf-8")
    assert practice["input"] in worksheet
    invoices, bank, advice = practice["input"].split("\n\n")
    invoices = {key: Decimal(amount.replace(",", ".")) for key, amount in
                (line.split(" | ") for line in invoices.splitlines()[1:])}
    bank = {key: (Decimal(amount.replace(",", ".")), reference) for key, amount, reference in
            (line.split(" | ") for line in bank.splitlines()[1:])}
    advice = {invoice: Decimal(amount.replace(",", ".")) for _, invoice, amount in
              (line.split(" | ") for line in advice.splitlines()[1:])}
    assert sum(advice.values()) == bank["B02"][0]
    assert bank["B03"][1] == "kein Belegverweis"
    direct = sum(amount for amount, reference in bank.values() if reference == "Verwendungszweck R14")
    assigned = direct + sum(advice.values())
    receipts = sum(amount for amount, _ in bank.values())
    outstanding = sum(invoices.values())
    assert set(advice) == {"R15", "R16"} and all(invoices[key] == amount for key, amount in advice.items())
    assert invoices["R17"] == bank["B03"][0] == receipts - assigned
    assert outstanding - assigned == invoices["R14"] - direct + invoices["R17"]
    for value in (direct, invoices["R14"] - direct, receipts, assigned, receipts - assigned,
                  outstanding, outstanding - assigned):
        assert euros(value) in practice["result"], value
    assert euros(outstanding - receipts) in practice["extension"]["check"]
    assert euros(receipts) in practice["extension"]["check"]


def check_excel_downloads(directory):
    source = csv_rows(directory, "excel-schluesselvergleich.csv")
    direct_files = {
        "bestand": "excel-uebung-bestand.csv",
        "lieferung": "excel-uebung-lieferung.csv",
    }
    package_members = {
        "START-HIER.txt", "Excel-Listenabgleich.xlsx", "power-query-listenabgleich.txt",
        "XVERWEIS.txt", *direct_files.values(),
    }
    with ZipFile(directory / "Excel-Listenabgleich-Paket.zip") as archive:
        assert set(archive.namelist()) == package_members
        for filename in ["Excel-Listenabgleich.xlsx", "power-query-listenabgleich.txt", *direct_files.values()]:
            assert archive.read(filename) == (directory / filename).read_bytes(), filename
        formula = archive.read("XVERWEIS.txt").decode()
        assert formula.startswith('=WENN(ANZAHL($E8:$F8)<>2;"";')
        assert formula.count("XVERWEIS(") == 2

    for side, filename in direct_files.items():
        sliced = csv_rows(directory, filename, delimiter=";")
        expected = [
            {"Artikelnummer": row["artikelnummer"], "Menge": row["menge"], "Bezeichnung": row["bezeichnung"]}
            for row in source if row["liste"] == side
        ]
        assert sliced == expected, filename


def check_practice_material(directory, cases):
    results = {case["slug"]: {row[0]: row[1] for row in case["rows"]} for case in cases}

    check_excel_downloads(directory)
    excel = results["excel-listen-fuehrende-nullen-abgleichen"]
    lists = defaultdict(lambda: defaultdict(list))
    for row in csv_rows(directory, "excel-schluesselvergleich.csv"):
        lists[row["liste"]][row["artikelnummer"]].append(int(row["menge"]))
    stock, supplied = lists["bestand"], lists["lieferung"]
    assert set(excel) == stock.keys() | supplied.keys()
    assert stock["0042"] == supplied["0042"] and excel["0042"] == f"Gleich, jeweils {stock['0042'][0]}"
    assert excel["42"] == f"{supplied['42'][0] - stock['42'][0]:+} in der Lieferung"
    assert len(supplied["7A"]) == 2 and excel["7A"] == "Offen, zwei Lieferzeilen"
    assert stock.keys() - supplied.keys() == {"9B"} and excel["9B"] == "Nur im Bestand"
    assert supplied.keys() - stock.keys() == {"11C"} and excel["11C"] == "Nur in der Lieferung"

    month = results["csv-monatsbericht-nachrechnen"]
    ledger = csv_rows(directory, "monatsbericht-pruefdaten.csv")
    booked = [row for row in ledger if row["status"] == "verbucht"]
    november = [row for row in booked if row["datum"].startswith("2026-11-")]
    total = sum(Decimal(row["betrag"]) for row in november)
    assert month["Berücksichtigte Belege"] == ", ".join(row["beleg"] for row in november)
    assert month["Summe"] == f"{total:.2f}".replace(".", ",") + " €"
    unpriced, = [row for row in ledger if row["status"] == "offen" and not row["betrag"]]
    assert month["Offener Prüfpunkt"] == f'{unpriced["beleg"]} ohne Betrag'
    assert sum(Decimal(row["betrag"]) for row in booked) - total == Decimal("15.00")

    source = (directory / "quellen-fundstellen-werkstatt.txt").read_text(encoding="utf-8")
    sources = re.split(r"\[([A-Z][0-9])\]", source)
    by_ref = dict(zip(sources[1::2], sources[2::2], strict=True))
    citations = results["ki-antworten-mit-fundstellen-pruefen"]
    assert len(by_ref) == 3 and set(by_ref) == {"A1", "B2", "C3"}
    for claim, reference in citations.items():
        assert claim.replace(" Uhr", "") in by_ref[reference], claim
    assert "statt 14:00 Uhr" in by_ref[citations["15:30 Uhr"]]
    assert "Bestätigung steht noch aus" in by_ref[citations["Raum C"]]

    imported = csv_rows(directory, "python-csv-abnahme.csv")
    acceptance = results["ki-generierten-python-csv-import-pruefen"]
    by_article = {row["artikel"]: row for row in imported}
    assert acceptance["Importierte Datensätze"] == str(len(imported))
    assert acceptance["Hinweis bei A1"] == by_article["A1"]["hinweis"]
    assert acceptance["Menge B2"] == by_article["B2"]["menge"] == "0"
    assert acceptance["Menge C3"] == "leer" and by_article["C3"]["menge"] == ""

    controls = (directory / "ki-freigabe-testfaelle.txt").read_text(encoding="utf-8")
    cases_by_id = dict(re.findall(r"(?m)^(T[0-9]) \| (.+)$", controls))
    review = results["ki-einsatz-freigabe-pruefen"]
    assert set(cases_by_id) == set(review)
    assert "Fiktive" in cases_by_id["T1"] and review["T1"] == "Im Pilot möglich"
    assert "Freigabe unklar" in cases_by_id["T2"] and review["T2"] == "Eingabe pausieren"
    assert "ohne menschliche Prüfung" in cases_by_id["T3"] and review["T3"] == "Automatik deaktiviert lassen"

    offers = results["lieferantenangebote-auf-100-stueck-umrechnen"]
    a, b = csv_rows(directory, "lieferantenvergleich-angebote.csv", delimiter=";")
    assert a["angebot"] == "A" and b["angebot"] == "B"
    price = {}
    for offer in (a, b):
        pack_size = int(offer["stueck_pro_einheit"])
        packs = (100 + pack_size - 1) // pack_size
        net = Decimal(offer["preis_netto_eur"].replace(",", "."))
        freight = Decimal(offer["fracht_eur"].replace(",", "."))
        price[offer["angebot"]] = packs * net + freight
        assert offers[offer["angebot"] + " netto"] == euros(price[offer["angebot"]])
    assert offers["B mit Skonto"] == euros(price["B"] * (1 - Decimal(b["skonto_prozent"]) / 100))
    assert b["skonto_tage"] == "7" and price["A"] - price["B"] == Decimal("2.00")
    assert a["bestaetigte_ankunft"] == "2027-05-08" and offers["Ankunft A"] == "Bestätigt am 8. Mai"
    assert b["versanddatum"] == "2027-05-06" and not b["bestaetigte_ankunft"] and offers["Ankunft B"] == "Offen"

    pdf = results["pdf-monatsbericht-anhand-csv-pruefen"]
    entries = csv_rows(directory, "pdf-monatsbericht-quelldaten.csv", delimiter=";")
    selected = [row for row in entries if row["status"] == "freigegeben" and row["datum"].startswith("2026-11-")]
    assert len(selected) == 3 and selected[0] == selected[1]
    by_receipt = {row["beleg"]: int(row["netto_cent"]) for row in selected}
    assert by_receipt == {"M-01": 12000, "M-02": -2000}
    assert entries[3]["status"] == "offen" and entries[4]["datum"].startswith("2026-10-")
    correct = Decimal(sum(by_receipt.values())) / 100
    assert pdf["Sollsumme"] == euros(correct)
    assert pdf["PDF-Befund"] == euros(Decimal(120) - correct) + " zu hoch"
    assert (directory / "pdf-monatsbericht-zur-pruefung.pdf").read_bytes().startswith(b"%PDF-")

    files = {filename for case in cases for filename, _ in case["files"]}
    assert all((directory / filename).stat().st_size > 0 for filename in files)


def check_area_material(directory, areas):
    def result_rows(slug):
        return {row[0]: row[1:] for row in areas[slug]["results"]}

    purchasing = result_rows("ki-im-einkauf")
    quotes = csv_rows(directory, areas["ki-im-einkauf"]["file"], delimiter=";")
    assert set(purchasing) == {row["angebot"] for row in quotes}
    assert areas["ki-im-einkauf"]["arrivalStatus"] == {
        row["angebot"]: "confirmed" if row["bestaetigte_ankunft"] else "open"
        for row in quotes
    }
    for quote in quotes:
        pack = int(quote["menge_pro_pack"])
        packs = (120 + pack - 1) // pack
        amount = Decimal(packs * int(quote["preis_cent_pro_pack"]) + int(quote["fracht_cent"])) / 100
        assert purchasing[quote["angebot"]][:2] == [f"{packs * pack} Stück", euros(amount)]
    on_time = {row["angebot"] for row in quotes if row["bestaetigte_ankunft"]
               and row["bestaetigte_ankunft"] <= "2027-02-12"}
    assert on_time == {"A", "B"} and "Günstigstes" in purchasing["A"][2]

    hr = result_rows("ki-im-personal")
    teams = csv_rows(directory, areas["ki-im-personal"]["file"], delimiter=";")
    time = {row["team"]: int(row["teilnehmende"]) * Decimal(row["stunden_je_person"].replace(",", "."))
            for row in teams}
    assert all(Decimal(hr["Team " + name][0]) == hours for name, hours in time.items())
    assert sum(time.values()) == Decimal(hr["Bedarf insgesamt"][0]) == 24
    assert sum(time[row["team"]] for row in teams if row["in_dieser_runde"] == "ja") == 19

    controlling = result_rows("ki-im-controlling")
    lines = csv_rows(directory, areas["ki-im-controlling"]["file"], delimiter=";")
    differences = [int(row["ist_gebucht_eur"]) - int(row["plan_eur"]) for row in lines]
    expected = [controlling[name][0] for name in ("Lizenzen", "Dienstleistungen", "IT-Material gebucht",
                                                  "Gebuchter Gesamtstand", "Mit angenommenem Nachtrag")]
    total = sum(differences)
    actual = [*differences, total, total + sum(int(row["offen_eur"]) for row in lines)]
    assert [f"{value:+} €".replace("-", "−") for value in actual] == expected

    book_slug = "ki-in-der-buchhaltung"
    book_area = areas[book_slug]
    book_result = result_rows(book_slug)
    journal = csv_rows(directory, book_area["file"], delimiter=";")
    assert book_area["inputs"] == [
        [row["zeile"], row["quelle"], row["beleg"] or "—", euros(Decimal(row["betrag_cent"]) / 100)]
        for row in journal
    ]
    totals = Counter()
    for row in journal:
        totals[row["quelle"]] += int(row["betrag_cent"])
    assert totals == {"Bank": 57000, "Buchung": 57000}
    assert book_result["Gesamtsummen"][0] == f'Je {euros(Decimal(totals["Bank"]) / 100)}'
    bank = {row["beleg"]: row for row in journal if row["quelle"] == "Bank" and row["beleg"]}
    postings = Counter(row["beleg"] for row in journal if row["quelle"] == "Buchung")
    assert bank["RE-410"]["betrag_cent"] == next(row["betrag_cent"] for row in journal if row["zeile"] == "J-01")
    assert postings["RE-410"] == 1 and book_result["RE-410"][0] == "Bestätigt"
    assert postings["RE-411"] == 2 and book_result["RE-411"][0] == "Doppelt gebucht"
    assert postings["RE-412"] == 0 and book_result["RE-412"][0] == "Buchung fehlt"
    without_reference = [row for row in journal if row["quelle"] == "Bank" and not row["beleg"]]
    assert len(without_reference) == 1 and without_reference[0]["zeile"] == "B-04"
    assert without_reference[0]["betrag_cent"] == next(row["betrag_cent"] for row in journal if row["zeile"] == "J-04")
    assert book_result["B-04 und RE-413"][0] == "Zuordnung offen"
    corrected = Counter(row["beleg"] if row["zeile"] != "J-03" else "RE-412"
                        for row in journal if row["quelle"] == "Buchung")
    assert all(corrected[reference] == 1 for reference in bank)
