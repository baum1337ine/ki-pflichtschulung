-- Eine Zeile pro Bestellung, auch wenn noch kein Paket vorhanden ist.
WITH pakete_je_bestellung AS (
    SELECT bestellung_id, COUNT(*) AS anzahl
    FROM pakete
    GROUP BY bestellung_id
)
SELECT b.bestellung_id, b.betrag_eur, COALESCE(p.anzahl, 0) AS paketanzahl
FROM bestellungen AS b
LEFT JOIN pakete_je_bestellung AS p ON p.bestellung_id = b.bestellung_id
ORDER BY b.bestellung_id;
