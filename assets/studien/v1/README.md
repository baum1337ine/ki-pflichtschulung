# Zwei kleine Qwen-Modelle im Bürotest

Dominik Schuller, KI-Pflichtschulung, 14. Dezember 2026 (Tiflis, UTC+4). Version 1.
https://ki-pflichtschulung.online/studien/ki-datenpruefung/

Die 64 synthetischen Aufgaben stammen aus vier Vorlagen mit jeweils acht Gegenpaaren.
Die Varianten innerhalb eines Paares unterscheiden sich in den entscheidenden Daten.
Keine realen Bestellungen, personenbezogenen Daten oder Nutzungsstatistiken.

## Ohne Modell nachzählen

Alle Dateien entpacken und im Ordner mit Python 3.10 oder neuer ausführen.

    python3 -B befund.py

Das Skript prüft die Aufgaben, den Sollwert pro Paar, die Prüfsummen der beiden Pläne,
die Vollständigkeit, die Dekodierung der Rohantworten und die mitgelieferte CSV.
Zum Filtern ergebnisse.csv als UTF-8 mit Semikolon öffnen.
Richtig ist 1 bei exakter Übereinstimmung, sonst 0, auch bei ungültiger Antwort.
Ein Paar ist nur zusammen mit seinem Aufgabentyp eindeutig.

## Messungen verstehen

testplan.json und versionen.json dokumentieren Haupttest, System und Modell-Digests.
antworten.jsonl enthält die 128 Antworten mit Zeitstempeln in UTC.
Nach Sichtung des Antwortmusters wurden zwei zusätzliche Varianten in kontrollplan.json
festgelegt. gegenprobe.jsonl enthält die weiteren 256 Antworten auf dieselben Aufgaben.
Im Modus umgekehrt ändert sich nur die Reihenfolge im JSON-Schema, der Prompt bleibt gleich.
Im Modus frei entfallen das Schema und die JSON-Anweisung. Der neue Vorspann verlangt
ein Wort. Wir akzeptieren ja und nein unabhängig von Großschreibung, optional mit Punkt
oder Ausrufezeichen am Ende und mit Leerraum am Rand. Andere Texte zählen als ungültig.
Die Bedingungen lassen sich nicht als 384 unabhängige Testfragen interpretieren.

## Optional lokal wiederholen

Für einen neuen Lauf sind Ollama und die beiden in versionen.json genannten Modelle
lokal erforderlich. Die Python-Skripte sprechen nur den laufenden Dienst auf
127.0.0.1 an (Port 11434 oder STUDIEN_PORT). Keine Modelle werden heruntergeladen.
Der Originallauf nutzte CPU, einen Thread und getrennte Anfragen ohne Chatverlauf.
Die gewählten Optionen stehen im Testplan. Ein anderer Rechner oder Modellstand kann
andere Antworten liefern. Vergleiche die beiden versionen.json vor der Interpretation.

    python3 -B vergleich.py lauf neuer-lauf
    python3 -B gegenprobe.py lauf neuer-lauf
    python3 -B befund.py neuer-lauf

Ein vorhandener Lauf wird fortgesetzt. Bitte einen leeren neuen Ausgabeordner wählen.
Die Hashwerte belegen die Übereinstimmung der Dateien, keine externe Vorregistrierung.
