-- Ein fiktiver Shop. Jeder Betrag gehört zur gesamten Bestellung.
-- Für die Kopfrechnung verwenden wir nur volle Euro.
CREATE TABLE bestellungen (
    bestellung_id INTEGER PRIMARY KEY,
    betrag_eur INTEGER NOT NULL
);

CREATE TABLE pakete (
    paket_id INTEGER PRIMARY KEY,
    bestellung_id INTEGER NOT NULL REFERENCES bestellungen(bestellung_id)
);

INSERT INTO bestellungen VALUES (1, 20), (2, 30), (3, 50);
INSERT INTO pakete VALUES (101, 1), (102, 2), (103, 2), (104, 3);
