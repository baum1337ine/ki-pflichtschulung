# Git-Praxis in drei Minuten – Wo ist der Gratis-Termin?

Im Kalender fehlt plötzlich der kostenlose Chorabend. Zwei Änderungen wurden übernommen. Die korrekte Datumssortierung möchtest du behalten. Finde den fehlerhaften Commit und nimm nur dessen Wirkung zurück.

## Loslegen

Du brauchst Git und Python 3.9 oder neuer. Entpacke das Paket und öffne darin ein Terminal. Starte auf macOS oder Linux

```sh
python3 -I -B probe.py
```

Unter Windows geht es mit `py -3 -I -B probe.py`. Das Skript erstellt pro Runde ein eigenes kleines Git-Repository im temporären Ordner. Es arbeitet offline mit erfundenen Daten und ändert keine globalen Git-Einstellungen. Das Übungsrepository bleibt im temporären Ordner.

## Entscheide selbst

1. Lies die beiden Änderungen. Ein Minus zeigt die frühere Zeile, ein Plus die neue. Der Preis steht in `t[2]`.
2. Prüfe, wie jede geänderte Zeile einen Eintrittspreis von null behandelt. Wähle **A** oder **B** und drücke Enter. Bei einem Fehlversuch erhältst du einen Hinweis.
3. Vergleiche vor und nach der Korrektur die beiden Testergebnisse und den Verlauf.

| Stand | Datumssortierung | Gratis-Termin |
|---|---|---|
| Anfang | ROT | GRÜN |
| Nach beiden Änderungen | GRÜN | ROT |
| Nach dem Revert | GRÜN | GRÜN |

Am Ende müssen **Chor, Lesung, Film** in dieser Reihenfolge erscheinen. Im Verlauf stehen vier Commits. Der jüngste ist die gezielte Gegenänderung.

## Auflösung

Commit A hat `>= 0` durch `> 0` ersetzt. Dadurch fällt der Chor heraus. Das Skript führt `git revert --no-edit` mit der tatsächlichen Commit-ID von A aus. Die Sortierung aus B bleibt erhalten. Ein Revert von `HEAD` hätte hier ausgerechnet B getroffen. In eigenen Projekten solltest du zuerst den Arbeitsstand und die betroffenen Zeilen prüfen. Überlappende Änderungen können Konflikte auslösen.

Falls die Probe nicht startet, prüfe mit `git --version` und `python3 --version` die Installation. Öffne das Terminal im entpackten Ordner und stelle sicher, dass du in den temporären Ordner schreiben darfst.

[Mehr zum Prüfen und Zurücknehmen von KI-Änderungen mit Codex und Git](https://ki-pflichtschulung.online/kurse/mit-codex-und-git-ki-anderungen-prufen-und-zurucknehmen/)
