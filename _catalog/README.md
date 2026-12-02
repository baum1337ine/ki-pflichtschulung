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
