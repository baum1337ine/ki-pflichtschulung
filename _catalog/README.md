# Udemy-Kurskatalog

Die veröffentlichte Website bietet deutschsprachige Udemy-Kurse von Dominik Schuller. Ihr kurzfristiges bis mittelfristiges Wachstumsziel sind mehr als 20.000 Website-Klicks im Monat und möglichst viele Buchungen über die offiziellen Udemy-Empfehlungslinks.

## Neue Kurse veröffentlichen

1. Im [Udemy-Dozentenprofil](https://www.udemy.com/user/dominik-schuller-5/) die öffentlich sichtbaren Kurse mit dem aktuellen `main` vergleichen. Bei Bedarf weitere Profilseiten öffnen. Den Kurs im Dozentenbereich anhand der ID und des Live-Status bestätigen.
2. Unter **Promoaktionen** den **Referral-Link** des konkreten Kurses lesen. Die Udemy-Kursadresse und den Wert von `referralCode` abgleichen. Fehlt der offizielle Link oder die öffentliche Bestätigung, den Kurs zunächst zurückstellen.
3. Der Eintrag in `courses.json` enthält ID, Slug, Kategorie, Titel, Kurzbeschreibung, Zielgruppe, Lernziele, `referralCode`, `updated` und bei neuen Einträgen `listedOn` als Datum der Aufnahme in den Webkatalog. Bei geänderten Udemy-Slugs die bestehende Website-Adresse über das optionale Feld `udemySlug` erhalten.
4. In `course-details.json` zwei eigene Einleitungsabsätze, mindestens drei Lernschritte, eine konkrete Aufgabe mit Prüfergebnis, zwei kursbezogene FAQs und belegte Anforderungen ergänzen. Videodauer und Lektionszahl nur bei bestätigtem Stand eintragen. Optionale Bilder aus eigenem freigegebenem Material unter `assets/` ablegen und in `media.json` mit Maßen, Alt-Text und Bildunterschrift erfassen.
5. In einer Arbeitskopie vom aktuellen `main` bauen und prüfen. `python3 _catalog/build.py` erzeugt Startseite, Katalog, Kursdetails, Themen- und Anleitungsseiten sowie Sitemap und `llms.txt`. `python3 _catalog/check.py`, `node --check kurse/suche.js` und `git diff --check` prüfen die Ausgabe.
6. Website-Änderungen in einem separaten Branch mit Pull Request veröffentlichen. Nach erfolgreicher Prüfung und konfliktfreiem Merge die neuen URLs, die exakten Empfehlungslinks und die Sitemap auf der Live-Domain abrufen. Udemy bleibt dabei eine Lesequelle. Die Kursproduktion und Udemy-Freigaben werden separat betrieben.

## SEO und Erfolg messen

- Google Search Console und Bing Webmaster Tools zeigen Suchklicks pro Suchmaschine. Den rollierenden Zeitraum der letzten 30 Tage und die einzelnen Seiten getrennt auswerten. Ziele pro URL-Gruppe nach Suchanfragen, Impressionen, Klicks und Klickrate prüfen. Das sind Besuche aus der jeweiligen Suche. [Google-Leistungsbericht](https://support.google.com/webmasters/answer/10268906)
- Udemy weist Buchungen über eigene Promoaktionen im Revenue Report aus. Kursbezogene Werte im selben Zeitraum vergleichen. Für die Rate von Website-Besuchen zu Udemy-Klicks wird zusätzlich eine geeignete Website-Messung benötigt. [Udemy zum Revenue Report](https://support.udemy.com/hc/en-us/sections/206458448-Instructor-payments-general)
- Die Sitemap überträgt neue und aktualisierte Kursseiten. Nach einer größeren Veröffentlichung je eine repräsentative Kurs- und Themenseite über die URL-Prüfung testen. Bestehende Properties weiterverwenden. [Google zur Sitemap und URL-Prüfung](https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl)
- `robots.txt` weist auf die Sitemap hin. Kursinhalte, Quellen, Beispiele und Navigation liegen als verlinktes HTML vor. `llms.txt` spiegelt Kurse, Themen und Anleitungen aus denselben Daten. [Google zu generativen Suchfunktionen](https://developers.google.com/search/docs/appearance/ai-features)

## Verkaufsweg und Klickmessung

- Die Google-Property **KI-Pflichtschulung** erfasst Aufrufe und `udemy_click` nach Zustimmung. Der Tag lädt erst nach der Wahl „Erlauben“. Werbung und automatische Interaktionsmessung sind deaktiviert. Relevante Parameter sind `course_slug`, `cta_position` und `entry_page`. Die Seitenadresse wird ohne Suchparameter gesendet. Die Kurssuche sendet nur ausgewählte Filter und die Angabe Treffer oder keine Treffer. Übungslinks und Udemy-Empfehlungen funktionieren auch bei abgelehnter Statistik.
- Das Monatsziel wird als Suchklicks zur eigenen Domain ausgewertet. Google und Bing liefern separate Zahlen. Aus Analytics kommen Sitzungen mit Einwilligung und Udemy-Klicks. Udemy liefert eigene Promo-Buchungen pro Kurs. Die Verkaufszahlen können weitere Kanäle enthalten, über die derselbe Link geteilt wurde. Deshalb keine Nutzer verbinden und Promo-Buchungen nicht als Website-Conversion ausgeben. Rechnungen für jeden Bericht auf dasselbe Zeitfenster beziehen.
- `classification.json` enthält belegbare Einstufungen und explizite Werkzeugzuordnungen für Kurse, bei denen der Titel sie nicht erkennen lässt. `videos.json` verzeichnet Originalvorschauen aus eigenem freigegebenem Gastmaterial. Testdateien unter `assets/uebungen/` enthalten ausschließlich fiktive Daten.

## Indexierung und laufende Prüfung

- Nach einem Merge `python3 _catalog/live.py` ausführen. Der Test gleicht alle Sitemap-Adressen, selbstreferenzielle Canonicals und die Buchungspositionen jeder Kursseite ab. Udemy-Zielseiten zusätzlich sparsam lesend prüfen. Ein temporärer Udemy-Fehler entfernt keine Website-Seite.
- Für IndexNow nach erfolgreichem Live-Check mit `python3 _catalog/live.py --indexnow /kurse/neuer-kurs/` die JSON-Nutzlast erzeugen. Das JSON per HTTPS an `https://api.indexnow.org/indexnow` senden. 200 bestätigt die Annahme. 202 steht für die ausstehende Bestätigung des Schlüssels. Nur veröffentlichte, geänderte URLs einreichen. [IndexNow-Protokoll](https://www.indexnow.org/documentation)
- Bei geänderten Udemy-Adressen den Website-Slug und Canonical behalten und `udemySlug` ändern. Für einen endgültig eingestellten Kurs zunächst das passende Nachfolgeangebot prüfen. Eine alte URL mit gültigem Nachfolger auf diesen verweisen und aus der Sitemap entfernen. Ist kein Nachfolger sinnvoll, Route aus der Sitemap und den internen Links entfernen. Die bestehende GitHub-Pages-404-Seite übernimmt.
- Bei technischen Prüfungen Indexabdeckung und Google-gemessene Core Web Vitals getrennt ansehen. Für fehlende Felddaten vergleichbare Mobil-Labortests pro Seitentyp nutzen. Vor größeren Releases Tastaturbedienung, Kontrast, Überschriften, Filter und mobile Buchungspositionen prüfen.
- Monatsauswertung je URL mit Suchanfrage, Land, Impressionen, Suchklicks, Besuchen und Udemy-Klicks führen. Zuerst URLs mit substantiellen Impressionen ohne gute Klickrate priorisieren. Text- und Conversion-Änderungen samt Datum im Änderungsprotokoll erfassen. Zitate in KI-Suche mit denselben deutschsprachigen Aufgaben und belegbaren Quellen-URLs vergleichen.
