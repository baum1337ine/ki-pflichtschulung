-- Absichtlicher Fehler. Welche Bestellung erscheint zweimal?
SELECT b.bestellung_id, b.betrag_eur, p.paket_id
FROM bestellungen AS b
LEFT JOIN pakete AS p ON p.bestellung_id = b.bestellung_id
ORDER BY b.bestellung_id, p.paket_id;
