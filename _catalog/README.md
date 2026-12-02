# Udemy-Kurskatalog

Der Katalog übernimmt ausschließlich veröffentlichte, öffentlich zugängliche Kurse aus dem [Udemy-Dozentenprofil](https://www.udemy.com/user/dominik-schuller-5/). Ein Kursdatensatz enthält die Udemy-Kurs-ID, den öffentlichen Slug, das Thema, den Titel, eine eigene Kurzbeschreibung, die Zielgruppe, Lernziele, das Datum der letzten wesentlichen Änderung und den Empfehlungslink-Code.

1. Abgleichen, ob der Kurs im Profil und im Dozentenbereich als öffentlich und live erscheint. Die Kurs-ID dient zum Abgleich. Der Slug bestimmt die öffentliche Adresse dieses Katalogs und sollte stabil bleiben. Falls Udemy seinen Slug ändert, den aktuellen Udemy-Slug in `udemySlug` hinterlegen.
2. Unter **Promoaktionen** den **Referral-Link** des jeweiligen Kurses lesen. Kurs-Slug und den Wert von `referralCode` abgleichen. Fehlt der bestätigte Link, bleibt `referralCode` auf `null` und die Seite zeigt keinen Buchungsbutton.
3. `_catalog/courses.json` aktualisieren und `python3 _catalog/build.py` ausführen. Die Ausgabe für GitHub Pages umfasst Katalog, Kursseiten, Startseitenabschnitt, Sitemap und `llms.txt`.
4. `python3 _catalog/build.py --check` und `node --check kurse/suche.js` ausführen. Geänderte Seiten und Buchungslinks prüfen. Bei einer entfernten Kursseite empfiehlt sich vor dem Löschen eine Entscheidung über die bisherige URL und passende Verweise.
5. Die Änderungen im Website-Repository als Pull Request vorlegen. Nach Veröffentlichung die öffentliche Sitemap und betroffene URLs prüfen. Die Kursproduktion und der Veröffentlichungsablauf in Udemy sind unabhängig vom Website-Katalog.

## Suchmaschinen

- Google Search Console. In der verifizierten Property für `ki-pflichtschulung.online` die [Sitemap](https://ki-pflichtschulung.online/sitemap.xml) einreichen. Nach Veröffentlichung eine repräsentative Kursseite per URL-Prüfung testen. Bei einer vorhandenen Domain-Property die bisherige Verifizierung weiterverwenden. [Google-Anleitung zur Verifizierung](https://support.google.com/webmasters/answer/9008080)
- Bing Webmaster Tools. Bestehende Property verwenden oder die verifizierte Google-Property importieren. Die Sitemap einreichen und die wichtigsten Kursseiten prüfen. [Bing Webmaster Tools](https://www.bing.com/webmasters/)
- IndexNow. Nach dem Deployment der Bestätigungsdatei nur neue, geänderte oder entfernte öffentliche URLs melden. Anschließend den Empfang in Bing Webmaster Tools prüfen. [IndexNow-Protokoll](https://www.indexnow.org/documentation)
- `robots.txt` weist auf die Sitemap hin und erlaubt den Abruf. `llms.txt` bietet eine kompakte Übersicht. Die Kursinhalte selbst stehen als verlinktes HTML mit passenden strukturierten Daten bereit. [Google zu generativen Suchfunktionen](https://developers.google.com/search/docs/appearance/ai-features)
