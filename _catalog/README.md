# Udemy-Kurskatalog

Die veröffentlichte Website bietet deutschsprachige Udemy-Kurse von Dominik Schuller. Das erste Reichweitenziel sind mehr als 20.000 monatliche Suchklicks zur Website. Die Geschäftsziele betragen 100.000 EUR monatlichen Dozentenerlös und über einen Horizont von zwei bis drei Jahren mehr als 500.000 EUR im Monat. Die Website und eigene Kanäle führen organisch zu den offiziellen Udemy-Empfehlungslinks.

## Neue Kurse veröffentlichen

1. Im [Udemy-Dozentenprofil](https://www.udemy.com/user/dominik-schuller-5/) die öffentlich sichtbaren Kurse mit dem aktuellen `main` vergleichen. Bei Bedarf weitere Profilseiten öffnen. Den Kurs im Dozentenbereich anhand der ID und des Live-Status bestätigen.
2. Unter **Promoaktionen** den **Referral-Link** des konkreten Kurses lesen. Die Udemy-Kursadresse und den Wert von `referralCode` abgleichen. Fehlt der offizielle Link oder die öffentliche Bestätigung, den Kurs zunächst zurückstellen.
3. Der Eintrag in `courses.json` enthält ID, Slug, Kategorie, Titel, Kurzbeschreibung, Zielgruppe, Lernziele, `referralCode`, `updated` und bei neuen Einträgen `listedOn` als Datum der Aufnahme in den Webkatalog. Bei geänderten Udemy-Slugs die bestehende Website-Adresse über das optionale Feld `udemySlug` erhalten.
4. In `course-details.json` zwei eigene Einleitungsabsätze, mindestens drei Lernschritte, eine konkrete Aufgabe mit Prüfergebnis, zwei kursbezogene FAQs und belegte Anforderungen ergänzen. `practice.extension` hält fest, welche Angabe sich für die Gegenprobe ändert (`task`) und welches Ergebnis dadurch erwartet wird (`check`). Für jeden neuen Lernschritt einen festen `anchor` wie `kursabschnitt-quellen-vergleichen` vergeben. Bestehende `anchor`- und `legacyAnchor`-Werte bei Umstellungen behalten. Videodauer und Lektionszahl nur bei bestätigtem Stand eintragen. Optionale Bilder aus eigenem freigegebenem Material unter `assets/` ablegen und in `media.json` mit Maßen, Alt-Text und Bildunterschrift erfassen.
5. In einer Arbeitskopie vom aktuellen `main` bauen und prüfen. `python3 _catalog/build.py` erzeugt Startseite, Katalog, Kursdetails, Themen- und Anleitungsseiten sowie Sitemap und `llms.txt`. `python3 _catalog/check.py`, `node --check kurse/suche.js` und `git diff --check` prüfen die Ausgabe.
6. Website-Änderungen in einem separaten Branch mit Pull Request veröffentlichen. Nach erfolgreicher Prüfung und konfliktfreiem Merge die neuen URLs, die exakten Empfehlungslinks und die Sitemap auf der Live-Domain abrufen. Udemy bleibt dabei eine Lesequelle. Die Kursproduktion und Udemy-Freigaben werden separat betrieben.

Für den täglichen Stapel zuerst die vollständige Dozentenübersicht über alle Seiten und Status erfassen und die eindeutigen IDs gegen das aktuelle `main` abgleichen. `python3 _catalog/intake.py /privater/pfad/udemy-inventar.csv --expected-total <GESAMTZAHL>` prüft die Spalten `course_id,status,language,public_url,recommendation_url` und stellt neue bestätigte deutschsprachige Angebote zur Ausarbeitung zusammen. Der Abgleich verarbeitet ausschließlich die gelesene Bestandsaufnahme. Link, Kurs-ID und sichtbarer Veröffentlichungsstatus stammen von Udemy. Vorläufige Fälle bleiben im nächsten Abgleich sichtbar. Pro Tag die fertig geprüften Kurse gesammelt veröffentlichen und die knappen Ergebnisnotizen zu offenen Fällen privat halten.

Der Katalog liefert 24 Kurskarten pro statischer Seite. Die Suche lädt die weiteren Karten aus einem versionierten Suchindex und zeigt passende Treffer in Blöcken. Die Seitenlinks bieten Zugriff auf den gesamten Katalog, auch wenn der Index vorübergehend fehlt oder JavaScript deaktiviert ist. Die Vergleichsseite lädt ihre vollständige Kursliste separat. Themen- und Katalogseiten verlinken auf die kanonischen Kursseiten.

## SEO und Erfolg messen

- Google Search Console und Bing Webmaster Tools zeigen Suchklicks pro Suchmaschine. Den rollierenden Zeitraum der letzten 30 Tage und die einzelnen Seiten getrennt auswerten. Ziele pro URL-Gruppe nach Suchanfragen, Impressionen, Klicks und Klickrate prüfen. Das sind Besuche aus der jeweiligen Suche. [Google-Leistungsbericht](https://support.google.com/webmasters/answer/10268906)
- Udemy weist Buchungen über eigene Promoaktionen im Revenue Report aus. Kursbezogene Werte im selben Zeitraum vergleichen. Für die Rate von Website-Besuchen zu Udemy-Klicks wird zusätzlich eine geeignete Website-Messung benötigt. [Udemy zum Revenue Report](https://support.udemy.com/hc/en-us/sections/206458448-Instructor-payments-general)
- Die Sitemap überträgt neue und aktualisierte Kursseiten. Nach einer größeren Veröffentlichung je eine repräsentative Kurs- und Themenseite über die URL-Prüfung testen. Bestehende Properties weiterverwenden. [Google zur Sitemap und URL-Prüfung](https://developers.google.com/search/docs/crawling-indexing/ask-google-to-recrawl)
- `robots.txt` weist auf die Sitemap hin. Kursinhalte, Quellen, Beispiele und Navigation liegen als verlinktes HTML vor. `llms.txt` spiegelt Kurse, Themen und Anleitungen aus denselben Daten. [Google zu generativen Suchfunktionen](https://developers.google.com/search/docs/appearance/ai-features)

## Verkaufsweg und Klickmessung

- Die Google-Property **KI-Pflichtschulung** erfasst Aufrufe und `udemy_click` nach Zustimmung. Der Tag lädt erst nach der Wahl „Erlauben“. Werbung und automatische Interaktionsmessung sind deaktiviert. Relevante Parameter sind `course_slug`, `cta_position` und `entry_page`. `catalog_search` erfasst Suchaktion, ausgewählte Filter und Trefferstatus. `catalog_result_click` erfasst den Kurs und den Einstieg über Suche, Katalog oder geführte Kurswahl. Die Seitenadresse wird ohne Suchparameter gesendet. Übungslinks und Udemy-Empfehlungen funktionieren auch bei abgelehnter Statistik.
- Das Monatsziel wird als Suchklicks zur eigenen Domain ausgewertet. Google und Bing liefern separate Zahlen. Aus Analytics kommen Sitzungen mit Einwilligung und Udemy-Klicks. Udemy liefert eigene Promo-Buchungen pro Kurs. Die Verkaufszahlen können weitere Kanäle enthalten, über die derselbe Link geteilt wurde. Deshalb keine Nutzer verbinden und Promo-Buchungen nicht als Website-Conversion ausgeben. Rechnungen für jeden Bericht auf dasselbe Zeitfenster beziehen.
- `classification.json` enthält belegbare Einstufungen und explizite Werkzeugzuordnungen für Kurse, bei denen der Titel sie nicht erkennen lässt. `videos.json` verzeichnet Originalvorschauen aus eigenem freigegebenem Gastmaterial. Testdateien unter `assets/uebungen/` enthalten ausschließlich fiktive Daten.

## Indexierung und laufende Prüfung

- Nach einem Merge `python3 _catalog/live.py` ausführen. Der Test gleicht alle Sitemap-Adressen, selbstreferenzielle Canonicals und die Buchungspositionen jeder Kursseite ab. Udemy-Zielseiten zusätzlich sparsam lesend prüfen. Ein temporärer Udemy-Fehler entfernt keine Website-Seite.
- Für IndexNow nach erfolgreichem Live-Check mit `python3 _catalog/live.py --indexnow /kurse/neuer-kurs/` die JSON-Nutzlast erzeugen. Das JSON per HTTPS an `https://api.indexnow.org/indexnow` senden. 200 bestätigt die Annahme. 202 steht für die ausstehende Bestätigung des Schlüssels. Nur veröffentlichte, geänderte URLs einreichen. [IndexNow-Protokoll](https://www.indexnow.org/documentation)
- Bei geänderten Udemy-Adressen den Website-Slug und Canonical behalten und `udemySlug` ändern. Für einen endgültig eingestellten Kurs zunächst das passende Nachfolgeangebot prüfen. Eine alte URL mit gültigem Nachfolger auf diesen verweisen und aus der Sitemap entfernen. Ist kein Nachfolger sinnvoll, Route aus der Sitemap und den internen Links entfernen. Die bestehende GitHub-Pages-404-Seite übernimmt.
- Bei technischen Prüfungen Indexabdeckung und Google-gemessene Core Web Vitals getrennt ansehen. Für fehlende Felddaten vergleichbare Mobil-Labortests pro Seitentyp nutzen. Vor größeren Releases Tastaturbedienung, Kontrast, Überschriften, Filter und mobile Buchungspositionen prüfen.
- Monatsauswertung je URL mit Suchanfrage, Land, Impressionen, Suchklicks, Besuchen und Udemy-Klicks führen. Zuerst URLs mit substantiellen Impressionen ohne gute Klickrate priorisieren. Text- und Conversion-Änderungen samt Datum im Änderungsprotokoll erfassen. Zitate in KI-Suche mit denselben deutschsprachigen Aufgaben und belegbaren Quellen-URLs vergleichen.

Für YouTube-Links zu Kursen und einzelnen Arbeitsproben den Parameter `video` mit einer freigegebenen Kennung verwenden, zum Beispiel `?video=yt-000001`. Neue Kennungen fortlaufend vergeben und die Obergrenze in `assets/analytics.js` auf die letzte tatsächlich freigegebene Kennung setzen. Analytics erhält nach Einwilligung ausschließlich die validierte Kennung, niemals die vollständige URL mit Suchparametern. `youtube_landing` zählt den Einstieg über ein Video. `udemy_click` enthält dieselbe Videokennung, wenn der Besuch noch dem Einstieg zugeordnet ist. Die Zuordnung wird spätestens 30 Minuten nach der letzten erfassten auf die Kampagne bezogenen Interaktion ungültig. Ein Short mit verknüpfter Demo kann Reichweite erzeugen. Der Website-Besuch wird dem Link in der Demo zugeordnet.

Für den Dezemberstart sind `excel-dezember-2026` auf der Excel-Arbeitsprobe und `ki-kompetenz-dezember-2026` auf dem Schulungsnachweis registriert. Die anerkannten Kombinationen für Community-Beiträge, LinkedIn und redaktionelle Verweise stehen in `assets/analytics.js`. Die GA4-Dimension `traffic_channel` übernimmt nur hinterlegte Quellen. Der Download-Klick wird als `site_journey` mit `journey_action=resource_download` und dem Material in `journey_value` erfasst. Der öffentliche Kopierlink enthält keine Kampagnenparameter. `share_copy` zählt einen erfolgreichen Kopiervorgang nach Einwilligung.

Für den Kampagnenvergleich Sitzungen mit `resource_download` und `udemy_click` je Einstiegsseite und Kanal zählen. Absolute Fallzahlen mit ausgeben. Die Video-Kennung der Langdemo bleibt separat. Kaufzahlen aus Udemy nur dort für die Erfolgskontrolle ergänzen, wo der Udemy-Bericht eine belastbare Zuordnung für den Vergleich erlaubt.

## Lernwege, Kurswahl und Antwortdaten

- `lernwege.json` enthält die geordnete Kursfolge, Aufgabe, Hinweis, Musterlösung, Material und die Transferaufgabe. Die Übungsseite bleibt auch ohne JavaScript über die Musterlösung und den Download benutzbar. Ein Arbeitsblatt lässt sich lokal drucken. Kursvergleiche greifen auf dieselben Lernziele, Einstufungen und Anforderungen wie die Kursseiten zu.
- Der Vergleich hält zunächst bis zu drei Kurse auf der aktuellen Seite. „Auf diesem Gerät merken“ speichert nur angeklickte Katalogkennungen. Gespeicherte Auswahlen bleiben auf dem Gerät löschbar. Der Link zur Auswahl kann unabhängig davon kopiert werden.
- Das Ereignis `site_journey` enthält `journey_action`, `journey_value`, den bereinigten Einstieg und bei einem Kursbezug den Slug. Die Analyse nutzt ausschließlich die dokumentierten Kategorien aus `assets/analytics.js`. Die Antwortfelder speichern keinen Freitext und funktionieren als freiwillige Statistik. Testläufe im jeweiligen Produktions-Tab mit `?analytics_test=1` an der ersten URL starten. Dieser Tab sendet bis zum Schließen keine Statistik.

## Monatliches Ziel und Wochenentscheidung

Für den rollierenden Bericht sind die letzten 30 vollständigen Tage zu verwenden. Aus den jeweiligen Systemen stammende Exporte getrennt und privat außerhalb des Repositories ablegen. Die Spalten für `python3 _catalog/weekly.py --from YYYY-MM-DD --through YYYY-MM-DD` sind:

| Argument | Spalten (UTF-8 CSV) |
| --- | --- |
| `--search` | `engine,intent,page,clicks,impressions`. Je Suchmaschine eine einheitliche Datentabelle verwenden. Fehlende Suchanfragen unter `unbekannt` ausweisen, sofern sie in Seitensummen bestimmbar sind. |
| `--site` | `entry_type,sessions,sessions_with_next_step,sessions_with_udemy_exit`. Eindeutige einwilligende Sitzungen aus der GA4-Auswertung verwenden. |
| `--udemy` | `course_id,purchases,refunds,net_revenue,currency`. Nur im Bericht bestätigte eigene Aktionen verwenden und die Währung des Reports beibehalten. |
| `--launch` | `course_slug,sessions,sessions_with_practice,sessions_with_udemy_exit`. Je Startweg eine Zeile mit einwilligenden Sitzungen. Arbeitsproben über `resource_open` mit Kurs-Slug oder `course_practice_click` bestimmen. Für Udemy-Abgänge `udemy_click` und denselben Kurs-Slug verwenden. |
| `--feedback` | `value,responses`. Freiwillige Antworten mit `journey_action=learning_feedback` auswerten. |

Der Vergleichswert von 20.000 bezieht sich auf Suchklicks zur eigenen Domain. Für Entscheidungen zuerst die Beobachtungen zu Suchanfragen, Kaufhindernissen und Lernproblemen festhalten. Je Woche je eine prüfbare Änderung auswählen. Vor der Änderung den Ausgangswert und das Ziel notieren. Kleine Stichproben mit freiwilligen Aufgaben-Tests ergänzen. Ein Vergleich bei gleicher Reichweite ist ein Szenario, kein Rankingversprechen.

Die drei Startwege in `einstiege.json` verbinden Arbeitsprobe, Kursseite und offizielle Udemy-Buchung. Die Fortschritte für 100.000 EUR und 500.000 EUR verwenden den Dozentenerlös nach Erstattungen. GA4 misst Sitzungen und Abgänge. Bestätigte Verkäufe und Erlöse stammen aus dem Udemy-Bericht und werden nach Währung ausgewertet.

## Veröffentlichung und Fehlerbehandlung

- `python3 _catalog/live.py --smoke` kontrolliert die kanonischen Hauptwege und die veröffentlichten Such- und Übungsskripte. Die CI ruft nach einer Veröffentlichung mehrfach ab, damit eine kurzfristige Verzögerung allein keinen Fehler auslöst.
- Wenn ein Import weniger Kurse als erwartet findet, den Revisionsstand beibehalten, die fraglichen veröffentlichen IDs erneut bestätigen und erst nach dieser Prüfung einen Website-PR öffnen. Für neue IDs prüfen, ob Empfehlungslink, tatsächliche Voraussetzungen und Beispielmaterial abgesichert sind.
- Wenn ein Release die Buchung oder Navigation beeinträchtigt, zuerst den letzten erfolgreichen Website-Commit und den Live-Zustand feststellen. Dann den ursächlichen Website-PR mit einem Revert-PR zurücknehmen und dieselben statischen und Browser-Tests ausführen.
- Laufende Wiedervorlagen priorisieren Seiten zu Recht, Werkzeugoberflächen und Buchungsbedingungen. Öffentlich datierte Prüfungen beziehen sich auf einen tatsächlichen Test oder eine überprüfte Quelle. Neue Termine und unbestätigte Preise gehören ausschließlich in die private Planung.
