// Der Build setzt hier nur die Fragen des jeweiligen Bereichs ein.
(() => {
  const sets = {"notebooklm-quellen-pruefen":[{"title":"Den richtigen Raum eintragen","evidence":"Die Freigabe E2 nennt den 19. Mai um 18 Uhr in Werkraum A. In der neueren Meldung R3 steht, dass Werkraum B als Ersatz angefragt ist.","question":"Was trägst du als bestätigten Ort in die Einladung ein?","choices":[{"label":"Werkraum B mit Verweis auf R3","feedback":"R3 ist neuer, aber die Zusage für B steht noch aus. Prüfe den Wortlaut der letzten Freigabe."},{"label":"Werkraum A mit Verweis auf E2","feedback":"E2 bestätigt Werkraum A. Du kannst die Anfrage für B separat als offen vermerken."},{"label":"Den Raum vorerst offenlassen","feedback":"Die Anfrage für B hebt die vorhandene Freigabe für A nicht auf."}],"correct":1}],"codex-python-mit-tests":[{"title":"Den Mengenbericht testen","evidence":"Zulässig sind ganze Mengen ab eins. Die sechs Eingaben lauten 12, 0, „unbekannt“, 1, 2.5 und ein leeres Feld. Nach einem Fehler läuft die Prüfung weiter.","question":"Welches Ergebnis muss dein Test erwarten?","choices":[{"label":"Eine gültige Zeile mit insgesamt 12 Stück","feedback":"Nach der Null und dem Text folgt noch eine gültige Menge. Die 1 liegt genau an der erlaubten Untergrenze."},{"label":"Drei gültige Zeilen mit insgesamt 15 Stück","feedback":"Dieses Ergebnis erhältst du, wenn du 2.5 auf 2 kürzt. Gib diese Zeile als Fehler aus."},{"label":"Zwei gültige Zeilen mit insgesamt 13 Stück","feedback":"12 und 1 bestehen die Prüfung. Die vier übrigen Zeilen brauchen jeweils einen eigenen Fehlergrund."}],"correct":2}],"datenlisten-mit-chatgpt-abgleichen":[{"title":"Einen scheinbaren Treffer prüfen","evidence":"In der Inventur steht A-107 für vier Kabel. In den Stammdaten gibt es zu A-107 vier Kabel und eine zweite Zeile mit fünf Kabelsätzen. Zum Abgleich dient die ID.","question":"Wie behandelst du A-107 im Prüfprotokoll?","choices":[{"label":"Als doppelte ID zur Klärung markieren","feedback":"In den Stammdaten kommt A-107 zweimal vor. Erst wenn die ID eindeutig ist, kannst du die Mengen vergleichen."},{"label":"Wegen der vier passenden Kabel bestätigen","feedback":"Name und Menge passen in einer Zeile. Die zweite Zeile mit derselben ID bleibt dadurch ungeklärt."},{"label":"Eine Abweichung von fünf Stück melden","feedback":"Dafür müsstest du die beiden Mengen addieren. Ob die Zeilen zusammengehören, ist gerade die offene Frage."}],"correct":0}],"chatgpt-antworten-mit-gegenproben-pruefen":[{"title":"Die Lücke im Tagesbericht finden","evidence":"Die Frühschicht meldet 18 und 12 Stück. In der Spätschicht meldet H1 weitere 20 Stück. Der Eintrag für H2 fehlt. Das Tagesziel liegt bei 60 Stück.","question":"Welche Aussage ist durch das Protokoll gedeckt?","choices":[{"label":"50 Stück sind belegt. Ob das Ziel erreicht ist, bleibt offen.","feedback":"18 plus 12 plus 20 ergibt 50. Erst der fehlende Wert zeigt, ob H2 die nötigen zehn Stück geschafft hat."},{"label":"50 Stück sind das Tagesergebnis. Zehn Stück fehlen zum Ziel.","feedback":"Dafür müsste bei H2 ausdrücklich eine Null stehen. Ein leeres Feld lässt die Menge offen."},{"label":"62 Stück sind fertig. Das Ziel ist um zwei Stück übertroffen.","feedback":"Die zwölf Stück von H2 stammen aus der Frühschicht. Für die Spätschicht fehlt ein eigener Messwert."}],"correct":0}],"codex-regressionstest-python-unittest":[{"title":"Den fehlerhaften Testlauf einordnen","evidence":"Es gibt zwei Plätze und zwei Buchungen. Eine ist aktiv, die andere storniert. Nur aktive Buchungen belegen Plätze. Die Funktion zieht die Länge der gesamten Liste ab und meldet null freie Plätze.","question":"Welche Änderung behebt die Ursache des Fehlers?","choices":[{"label":"Den Test auf null freie Plätze umstellen","feedback":"Damit passt der Test zur fehlerhaften Ausgabe. Das Storno gibt nach der Buchungsregel aber einen Platz frei."},{"label":"Den stornierten Eintrag aus dem Test löschen","feedback":"Dann prüfst du eine Liste mit nur einer Buchung. Der ursprüngliche Fehler bei einem Storno bliebe unentdeckt."},{"label":"In der Funktion nur aktive Buchungen zählen","feedback":"Die Funktion zieht nun eine aktive Buchung von zwei Plätzen ab. Der Test kann weiterhin einen freien Platz erwarten."}],"correct":2}],"ollama-dokumente-lokal-quellen-version-pruefen":[{"title":"Die gültige Anweisung finden","evidence":"Für Lager Nord gilt ab 10. April WA-2 mit sieben Kalendertagen. Ab 1. Mai ersetzt WA-3 sie dort durch fünf Tage. WA-4 vom 6. Mai schlägt für Lager Süd drei Tage vor.","question":"Welche Rückmeldefrist gilt am 8. Mai im Lager Nord?","choices":[{"label":"Sieben Kalendertage nach WA-2","feedback":"Das wäre etwa am 20. April die richtige Frist. Ab dem 1. Mai gilt für Nord bereits WA-3."},{"label":"Fünf Kalendertage nach WA-3","feedback":"Ort und Datum passen zu WA-3. WA-4 ist ein Vorschlag für ein anderes Lager."},{"label":"Drei Kalendertage nach WA-4","feedback":"WA-4 betrifft Lager Süd. Zudem liegt dort nur ein Vorschlag vor."}],"correct":1}],"chatgpt-notebooklm-quellen-vergleich":[{"title":"Die Bestuhlung planen","evidence":"B1 nennt voraussichtlich 16 Plätze. F2 gibt 14 Plätze für den Auftakt frei. Laut Nachtrag N3 ist die Entscheidung über zwei weitere Plätze offen.","question":"Welche Zeile für die Raumplanung lässt sich vollständig belegen?","choices":[{"label":"16 Plätze sind laut B1 für den Auftakt freigegeben.","feedback":"B1 beschreibt den voraussichtlichen Bedarf. Die anschließende Freigabe F2 nennt 14 Plätze."},{"label":"14 Plätze sind bestätigt, zwei weitere laut N3 abgelehnt.","feedback":"N3 enthält noch keine Entscheidung. Eine Ablehnung wäre eine zusätzliche Behauptung."},{"label":"14 Plätze sind laut F2 bestätigt, zwei weitere laut N3 offen.","feedback":"Damit hat jede Aussage eine passende Quelle. Zwei Reservestühle könntest du separat als Empfehlung nennen."}],"correct":2}],"chatgpt-im-buero-lernen":[{"title":"Die Terminmail gegenlesen","evidence":"Deine Notiz lautet „Treffen bisher Donnerstag 14 Uhr, neu Freitag 10 Uhr, gleicher Raum.“","question":"Welchen Satz kannst du unverändert verschicken?","choices":[{"label":"Wir treffen uns am Freitag um 10 Uhr im bisherigen Raum.","feedback":"Der neue Wochentag, die Uhrzeit und der unveränderte Ort stimmen mit der Notiz überein."},{"label":"Wir treffen uns am Freitag um 14 Uhr im bisherigen Raum.","feedback":"Der Tag stimmt. 14 Uhr war die bisherige Uhrzeit am Donnerstag."},{"label":"Wir treffen uns am Freitag um 10 Uhr in Besprechungsraum A.","feedback":"Die Notiz nennt keinen Raumnamen. „Im bisherigen Raum“ gibt genau die bestätigte Information wieder."}],"correct":0}],"ki-dokumentversionen-pruefen":[{"title":"Eine Ausnahme richtig anwenden","evidence":"Laut Grundregel A1 erfolgt die Ausgabe am Empfang. Die freigegebene Ergänzung A2 legt für den Lesesaal den Infotisch fest. Der neue Entwurf A3 nennt für alle Räume den Seiteneingang.","question":"Wo findet die Ausgabe laut den freigegebenen Regeln statt?","choices":[{"label":"In allen Räumen zum Seiteneingang.","feedback":"A3 beschreibt erst einen Entwurf. Die beiden freigegebenen Regelungen gelten weiter."},{"label":"Im Lesesaal zum Infotisch, sonst zum Empfang.","feedback":"A2 ändert die Ausgabe nur für den Lesesaal. Für die übrigen Räume gilt A1 weiter."},{"label":"In allen Räumen einschließlich Lesesaal zum Empfang.","feedback":"Das wäre die Grundregel allein. Für den Lesesaal gibt es bereits eine freigegebene Ausnahme."}],"correct":1}],"excel-csv-sqlite-dubletten-fehlende-ids":[{"title":"Sechs Zeilen, sechs Treffer?","evidence":"Erwartet sind A10, A11, B20, B21, C30 und D40 jeweils einmal. Der Bericht enthält A10, A10, A11, B20, B21 und D40.","question":"Was zeigt die Prüfung pro ID?","choices":[{"label":"A10 kommt doppelt vor und C30 fehlt.","feedback":"Die zusätzliche Zeile für A10 gleicht die fehlende Zeile für C30 in der Gesamtzahl aus. Beim Zählen pro ID fällt beides auf."},{"label":"Alle sechs erwarteten IDs sind enthalten.","feedback":"Die Zeilenzahl stimmt. Suche im Bericht gezielt nach C30 und zähle die Treffer für A10."},{"label":"A10 steht doppelt im Bericht, B21 fehlt.","feedback":"A10 kommt tatsächlich zweimal vor. B21 steht direkt vor D40. Vergleiche die Liste noch einmal mit den erwarteten IDs."}],"correct":0}],"pdf-bericht-csv-nachrechnen":[{"title":"Die Summe im PDF kontrollieren","evidence":"Die CSV enthält zweimal denselben Beleg M-01 über 120 Euro und einmal M-02 über −20 Euro. Jeder Beleg zählt einmal. Im PDF stehen 220 Euro netto.","question":"Welche Nettosumme gehört ins PDF?","choices":[{"label":"220 Euro aus allen drei Zeilen","feedback":"120 plus 120 minus 20 ergibt den Wert aus dem Entwurf. Darin ist M-01 doppelt enthalten."},{"label":"140 Euro aus beiden Belegen","feedback":"Du hast beide Belege nur einmal gezählt. Prüfe noch das Vorzeichen der 20 Euro bei M-02."},{"label":"100 Euro aus beiden Belegen","feedback":"M-01 zählt einmal mit 120 Euro. Nach Abzug der 20 Euro aus M-02 bleiben 100 Euro."}],"correct":2}],"wissensuebergabe-chatgpt-belege":[{"title":"Die offene Aufgabe erkennen","evidence":"S1 nennt für die Werkzeugausgabe Samstag um 10 Uhr. Laut Freigabe S2 beginnt sie nun um halb zwölf am Südschalter. S3 bestätigt die Schalterprüfung. Für den Ersatzschlüssel ist noch niemand benannt.","question":"Was muss die nächste Schicht noch klären?","choices":[{"label":"Ob die Ausgabe um 10 Uhr oder halb zwölf beginnt.","feedback":"S2 ändert den Termin ausdrücklich auf halb zwölf. Damit ist die frühere Uhrzeit aus S1 überholt."},{"label":"Wer die Übergabe des Ersatzschlüssels übernimmt.","feedback":"Die Schalterprüfung ist erledigt. Eine bestätigte Zuständigkeit für den Schlüssel fehlt weiterhin."},{"label":"Ob der Südschalter bereits geprüft worden ist.","feedback":"S3 bestätigt die Prüfung. Der offene Punkt betrifft die Person für die Schlüsselübergabe."}],"correct":1}],"ollama-lokal-dokumente-lernen":[{"title":"Den Beleg für die Frist prüfen","evidence":"Bei der Gegenprobe erhält das lokale Modell nur EK-24 v3. Das Dokument ist als Entwurf gekennzeichnet und nennt drei Arbeitstage. Gesucht ist die gültige Frist für den 12. Oktober.","question":"Welche Antwort kann das Modell allein mit dieser Quelle belegen?","choices":[{"label":"Am 12. Oktober gelten drei Arbeitstage.","feedback":"Die Zahl steht im Entwurf. Ob die Regel am 12. Oktober in Kraft ist, geht daraus nicht hervor."},{"label":"Die gültige Frist lässt sich damit nicht belegen.","feedback":"Die Quelle nennt einen Vorschlag. Für eine verbindliche Aussage fehlt in dieser Gegenprobe die gültige Fassung."},{"label":"Am 12. Oktober gelten fünf Arbeitstage.","feedback":"Fünf Tage stehen in v2 aus der ersten Runde. In dieser Gegenprobe liegt dem Modell nur v3 vor."}],"correct":1}],"chatgpt-notebooklm-lokale-suche-vergleichen":[{"title":"Drei Suchwege fair vergleichen","evidence":"ChatGPT, NotebookLM und die lokale Suche erhalten Q1 und Q2. Q1 bestätigt 18 Uhr in Raum A. Q2 fragt Raum B an. Jetzt bestätigt Q3 den Wechsel nach B bei gleicher Uhrzeit.","question":"Wie prüfst du, ob alle drei Wege die Änderung erkennen?","choices":[{"label":"Q3 überall hinzufügen und dieselbe Frage mit Beleg stellen.","feedback":"Jetzt haben alle drei Wege dieselbe Grundlage. Die neue Antwort muss Raum B belegen und 18 Uhr beibehalten."},{"label":"Nur dem ersten Werkzeug Q3 geben und alle erneut befragen.","feedback":"Die anderen beiden Wege hätten weiterhin nur eine Anfrage für B. Ihre Antworten wären deshalb kaum vergleichbar."},{"label":"Q3 überall hinzufügen und nur nach der Uhrzeit fragen.","feedback":"Die Uhrzeit bleibt unverändert. Auch ein System, das den Raumwechsel übersehen hat, könnte richtig antworten."}],"correct":0}],"json-chatgpt-datentypen-pruefen":[{"title":"Eine JSON-Ausgabe abnehmen","evidence":"Die Anfrage ANF-042 nennt drei Stück. Die JSON-Ausgabe lässt sich lesen und enthält die richtige ID sowie im Pflichtfeld „menge“ die ganze Zahl 4. Gefordert ist eine ganze Zahl.","question":"Bei welcher Prüfung fällt die Ausgabe durch?","choices":[{"label":"Beim Einlesen der JSON-Syntax","feedback":"Die Ausgabe lässt sich bereits lesen. Ein syntaktisch gültiges Dokument kann trotzdem einen falschen Wert enthalten."},{"label":"Bei der Prüfung des Datentyps","feedback":"Die 4 ist eine ganze Zahl. Ein Typfehler läge etwa vor, wenn die Menge als Text geliefert würde."},{"label":"Beim Abgleich mit der Originalanfrage","feedback":"ANF-042 nennt drei Stück. Die Ausgabe erfüllt die formalen Anforderungen und weicht trotzdem um ein Stück ab."}],"correct":2}],"bestehendes-python-projekt-pruefen":[{"title":"Die Monatsgrenze testen","evidence":"Der Bericht soll alle gültigen April-Buchungen enthalten. P-00 ist vom 31. März, P-01 vom 1. April und P-02 vom 3. April. Alle drei sind gültig.","question":"Welche IDs muss der Test für den Aprilbericht genau erwarten?","choices":[{"label":"P-01 und P-02","feedback":"Der erste April gehört bereits zum Bericht. P-00 liegt einen Tag vor der Monatsgrenze."},{"label":"P-00, P-01 und P-02","feedback":"Alle Buchungen sind gültig. P-00 stammt aber noch aus dem März und muss aus dem Aprilbericht herausfallen."},{"label":"Ausschließlich P-02","feedback":"Damit würdest du den ersten April ausschließen. Gerade P-01 prüft, ob der früheste zulässige Tag enthalten ist."}],"correct":0}],"ki-pilot-zeit-qualitaet-auswerten":[{"title":"Den Zeitgewinn einordnen","evidence":"Dieselben Fälle dauerten vorher 187 Minuten und mit KI einschließlich Nacharbeit 157 Minuten. Zwei kritische Befunde sind offen. Das Team vergleicht die Schwellen von 15 und 20 Prozent.","question":"Welches Fazit gehört in den Bericht?","choices":[{"label":"Rund 19 Prozent gespart, zwei Befunde offen.","feedback":"19 Prozent ergeben sich beim Teilen durch 157. Maßgeblich für die Ersparnis ist die frühere Dauer von 187 Minuten."},{"label":"Rund 16 Prozent gespart, zwei Befunde offen.","feedback":"30 Minuten geteilt durch 187 ergeben rund 16 Prozent. Damit sind 15 Prozent erreicht, 20 Prozent verfehlt. Prüfe die beiden Befunde separat."},{"label":"Rund 16 Prozent gespart, Qualitätsprüfung abgeschlossen.","feedback":"Die Zeitrechnung stimmt. Die zwei kritischen Befunde bleiben offen, auch wenn die Ersparnis über 15 Prozent liegt."}],"correct":1}],"kundendaten-in-chatgpt":[{"title":"Eine Anfrage nachstellen","evidence":"Für einen Schreibtest brauchst du nur den Grund einer Reklamation. Im Original stehen außerdem Name, Adresse und Auftragsnummer.","question":"Wie baust du den Testfall auf?","correct":1,"choices":[{"label":"Nur den Kundennamen abkürzen","feedback":"Adresse und Auftragsnummer stammen dann weiter aus dem echten Auftrag. Welche Angaben brauchst du für den Schreibtest überhaupt?"},{"label":"Die Reklamation mit erfundenen Angaben nachstellen","feedback":"Der Test bewahrt die Aufgabe. Du kannst die Antwort am erfundenen Fall beurteilen, ohne Angaben aus dem echten Auftrag zu übernehmen."},{"label":"Den Auftrag ohne seine letzte Seite verwenden","feedback":"Der Seitenumfang sagt wenig darüber aus, ob noch echte Angaben enthalten sind. Prüfe die benötigten Felder."}]}],"ki-schulungsnachweis":[{"title":"Einen Nachweis ergänzen","evidence":"In der Liste steht nur „Service, KI-Einführung, 3. Mai“. Deine Kollegin möchte nachvollziehen, welche Aufgabe das Team geübt hat.","question":"Was hilft ihr am meisten?","correct":2,"choices":[{"label":"Der Termin dauerte 45 Minuten.","feedback":"Die Länge ist erfasst. Was die Teilnehmenden ausprobiert haben, bleibt offen."},{"label":"Sechs Personen nahmen am Termin teil.","feedback":"Die Teilnehmerzahl hilft bei der Organisation. Die praktische Aufgabe fehlt noch."},{"label":"Das Team prüfte einen Antwortentwurf am Beispielbeleg.","feedback":"Der Eintrag benennt die Tätigkeit und die Grundlage für die Prüfung. Damit lässt sich die Übung nachvollziehen."}]}],"ki-kompetenzplan":[{"title":"Den nächsten Anlass festhalten","evidence":"Das Team übt bisher nur interne Textentwürfe. In der nächsten Version soll das Werkzeug Antworten zum Versand vorbereiten.","question":"Welches Ereignis sollte eine erneute Prüfung auslösen?","correct":0,"choices":[{"label":"Das Team führt die Versandvorbereitung ein.","feedback":"Die Aufgabe verändert sich. Prüft vor dem ersten Einsatz, wie Entwurf, Kontrolle und Freigabe künftig zusammenspielen."},{"label":"Die Vorlage erhält eine neue Schriftart.","feedback":"Die Form ändert sich. Die neue Verantwortung im Versand bleibt dabei unberücksichtigt."},{"label":"Der Besprechungsraum bekommt einen neuen Namen.","feedback":"Für diesen Fall ist entscheidend, was das Team mit dem Werkzeug tut. Sieh dir die geplante Funktion an."}]}],"ist-ki-schulung-pflicht":[{"title":"Zwei Rollen im Team","evidence":"Eine Person prüft die Quellen eines KI-Entwurfs. Eine andere gibt die Antwort frei. Heute soll die erste Person ihre Aufgabe üben.","question":"Welche Übung passt zu dieser Rolle?","correct":0,"choices":[{"label":"Jede Aussage der passenden Belegstelle zuordnen","feedback":"Das übt den Quellenabgleich. Offene Aussagen kann die Person für die Freigabe kennzeichnen."},{"label":"Die endgültige Versandfreigabe erteilen","feedback":"Die Freigabe übernimmt in diesem Beispiel die zweite Person. Welche Vorarbeit benötigt sie?"},{"label":"Die Formatierung des Briefkopfs vereinheitlichen","feedback":"Einheitliche Gestaltung trägt noch keinen Beleg für die Aussagen im Text bei."}]}],"verbotene-ki-praktiken":[{"title":"Was macht das Werkzeug wirklich?","evidence":"Ein Anbieter verspricht eine Gesprächsanalyse. Die Beschreibung lässt offen, ob das System nur Aussagen zusammenfasst oder aus Gesichtern Emotionen ableitet.","question":"Welche Rückfrage klärt den Unterschied?","correct":2,"choices":[{"label":"Wie schnell erscheint die Zusammenfassung?","feedback":"Die Laufzeit beschreibt die Geschwindigkeit. Welche Informationen verarbeitet das System?"},{"label":"Wie viele Personen können sich gleichzeitig anmelden?","feedback":"Die Zahl der Zugänge sagt nichts über die Art der Auswertung aus."},{"label":"Welche Signale fließen in welche Auswertung ein?","feedback":"So lassen sich verwendete Daten und abgeleitete Aussagen getrennt beschreiben. Eine solche Klärung ist der erste Schritt zur Einordnung."}]}],"ai-act-risikoklassen":[{"title":"Zwei Einsätze vergleichen","evidence":"Team A korrigiert Tippfehler in einer E-Mail. Team B möchte mit derselben Software Bewerbungen vorsortieren.","question":"Welche Angabe unterscheidet die beiden Fälle am besten?","correct":1,"choices":[{"label":"Die Versionsnummer des gemeinsamen Produkts","feedback":"Die Version kann identisch sein. Schreibe auf, welche Aufgabe das Produkt im jeweiligen Ablauf übernimmt."},{"label":"Wofür das Ergebnis im jeweiligen Team verwendet wird","feedback":"Die Korrektur eines Textes und eine Vorauswahl betreffen verschiedene Aufgaben. Damit hast du den Zweck für die weitere Prüfung beschrieben."},{"label":"Der Preis pro Zugang für beide Teams","feedback":"Aus dem Preis ergibt sich die tatsächliche Verwendung des Ergebnisses nicht."}]}]};
  const area = document.getElementById('selbst-pruefen');
  if (!area) return;
  const slug = new URL(document.querySelector('link[rel="canonical"]').href).pathname.split('/')[2];
  const starts = [...document.querySelectorAll('button[data-fall]')];
  let trigger;
  function node(tag, text, cls) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    if (cls) el.className = cls;
    if (tag === 'button') el.type = 'button';
    return el;
  }
  function focusRound() {
    area.focus({preventScroll: true});
    area.scrollIntoView({block: 'start'});
  }
  function hideRound() {
    area.hidden = true;
    trigger.setAttribute('aria-expanded', 'false');
    trigger.focus();
    trigger = null;
  }
  function round(key, step, focus) {
    const tasks = sets[key];
    const task = tasks[step];
    const final = step + 1 === tasks.length;
    area.hidden = false;
    area.tabIndex = -1;
    area.setAttribute('role', 'region');
    area.setAttribute('aria-labelledby', 'probe-titel');
    area.dataset.status = 'offen';
    const head = node('div', '', 'probe-kopf');
    const info = node('div', '', 'probe-info');
    info.append(node('span', tasks.length > 1 ? 'Frage ' + (step + 1) + ' von ' + tasks.length : 'Kurztest'));
    if (trigger) {
      const close = node('button', 'Schließen');
      close.addEventListener('click', hideRound);
      info.append(close);
    }
    const title = node('h3', task.title);
    title.id = 'probe-titel';
    head.append(info, title, node('p', task.evidence));
    const body = node('div', '', 'probe-antworten');
    const question = node('strong', task.question);
    question.id = 'probe-frage';
    const choices = node('div', '', 'probe-auswahl');
    choices.setAttribute('role', 'group');
    choices.setAttribute('aria-labelledby', question.id);
    const feedback = node('div', '', 'probe-feedback');
    feedback.setAttribute('role', 'status');
    feedback.setAttribute('aria-atomic', 'true');
    const bottom = node('div', '', 'probe-fuss');
    const restart = node('button', 'Neu versuchen');
    restart.addEventListener('click', () => round(key, 0, true));
    const next = node('button', 'Nächste Frage →');
    next.dataset.weiter = '';
    next.addEventListener('click', () => round(key, step + 1, true));
    const link = node('a');
    if (trigger) {
      const target = trigger.closest('li').querySelector('a');
      link.href = target.href + '#aufgabe';
      link.textContent = 'Mit den Testdaten weiter →';
    } else {
      const target = document.querySelector('#loesung, #durchfuehrung, #plan');
      if (target) {
        link.href = '#' + target.id;
        link.textContent = ({loesung: 'Musterlösung ansehen', durchfuehrung: 'Prüfweg ansehen', plan: 'Zum Plan'})[target.id] + ' →';
      }
    }
    bottom.hidden = true;
    if (!final) bottom.append(next);
    else if (link.hasAttribute('href')) bottom.append(link);
    bottom.append(restart);

    task.choices.forEach(({label, feedback: explanation}, i) => {
      const option = node('button');
      option.dataset.antwort = i;
      const mark = node('span', String.fromCharCode(65 + i));
      mark.setAttribute('aria-hidden', 'true');
      option.append(mark, document.createTextNode(label));
      option.setAttribute('aria-pressed', 'false');
      option.addEventListener('click', () => {
        const ok = i === task.correct;
        area.dataset.status = ok ? 'richtig' : 'falsch';
        for (const btn of choices.children) {
          btn.setAttribute('aria-pressed', String(btn === option));
          btn.firstElementChild.textContent = btn === option ? (ok ? '✓' : '×') : String.fromCharCode(65 + Number(btn.dataset.antwort));
        }
        feedback.replaceChildren(node('strong', ok ? 'Richtig.' : 'Noch nicht ganz.'), document.createTextNode(' ' + explanation));
        if (!ok) feedback.append(node('span', 'Wähle eine andere Antwort.'));
        bottom.hidden = !ok;
        // Auf kleinen Bildschirmen bleibt der Bezug zur gewählten Antwort erhalten.
        const rect = feedback.getBoundingClientRect();
        if (rect.bottom > innerHeight - 14) feedback.scrollIntoView({block: 'nearest'});
      });
      choices.append(option);
    });
    body.append(question, choices, feedback, bottom);
    area.replaceChildren(head, body);
    if (focus) focusRound();
  }

  for (const button of starts) {
    if (!sets[button.dataset.fall]) continue;
    button.hidden = false;
    button.setAttribute('aria-label', 'Kurztest starten · ' + button.closest('li').querySelector('a').textContent);
    button.addEventListener('click', () => {
      if (trigger === button) return hideRound();
      trigger?.setAttribute('aria-expanded', 'false');
      trigger = button;
      trigger.setAttribute('aria-expanded', 'true');
      round(button.dataset.fall, 0, true);
    });
  }
  if (starts.length) {
    area.addEventListener('keydown', e => {
      if (e.key === 'Escape' && trigger) hideRound();
    });
  } else if (Object.hasOwn(sets, slug)) {
    round(slug, 0, false);
    const jump = document.querySelector('.probe-weg');
    if (jump) jump.hidden = false;
  }
})();
