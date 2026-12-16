// Der Build setzt hier nur die Fragen des jeweiligen Bereichs ein.
(() => {
  const sets = {"excel-listen-fuehrende-nullen-abgleichen":[{"title":"Sechs Muttern, zwei Lieferzeilen","evidence":"Für Artikel 7A stehen im Bestand 6 Stück. Die Lieferung enthält zweimal dieselbe Zeile mit je 3 Stück. Es fehlen Angaben zu Teillieferungen.","question":"Was trägst du für 7A in den Abgleich ein?","choices":[{"label":"Menge stimmt, beide Zeilen addieren","feedback":"3 + 3 ergibt 6, falls beide Zeilen eigene Lieferungen belegen. Eine kopierte Zeile würde die gelieferte Menge verdoppeln."},{"label":"Offen, beide Lieferzeilen prüfen","feedback":"Ein Lieferschein kann klären, ob die Werkstatt einmal oder zweimal 3 Muttern erhalten hat. Bis dahin bleibt die Differenz offen."},{"label":"3 Stück fehlen, eine Zeile streichen","feedback":"Zwei Teillieferungen können gleich aussehen. Wenn du eine Zeile streichst, meldest du womöglich einen Fehlbestand von 3 Stück."}],"correct":1},{"title":"Der verschwundene Stift","evidence":"9B steht mit 2 Scheiben nur im Bestand. 11C steht mit 1 Stift nur in der Lieferung. Dein Abgleich startet bei den Bestandszeilen und sucht dazu passende Lieferzeilen.","question":"Wie findest du auch die Artikel, die auf genau einer Seite stehen?","choices":[{"label":"Nur leere Liefermengen im Ergebnis suchen","feedback":"Damit findest du 9B. Für den Stift 11C gibt es im Bestand keine Zeile, von der die Suche ausgehen könnte."},{"label":"Nur Artikel mit Treffern in beiden Listen zeigen","feedback":"Diese Auswahl blendet sowohl 9B als auch 11C aus. Gerade die beiden fehlenden Gegenstücke willst du sehen."},{"label":"Alle Schlüssel beider Listen zusammenführen","feedback":"So erhältst du auch für 11C eine Zeile. Der vollständige äußere Abgleich zeigt dir, auf welcher Seite das Gegenstück fehlt."}],"correct":2}],"csv-monatsbericht-nachrechnen":[{"title":"Woher kommen 349 Euro?","evidence":"Für November zählen nur verbuchte Belege. RE-01, RE-02 und RE-06 sind mit 125,40 €, 74,60 € und 60,00 € verbucht. RE-03 über 89,00 € wurde storniert.","question":"Eine Auswertung liefert 349,00 €. Welche Rechnung erklärt diesen Wert?","choices":[{"label":"RE-06 wurde doppelt gezählt.","feedback":"Eine zweite Buchung über 60,00 € ergäbe 320,00 €. Suche den Beleg, der genau die Differenz von 89,00 € erklärt."},{"label":"RE-03 wurde als Minusposten abgezogen.","feedback":"260,00 € minus 89,00 € ergibt 171,00 €. Hier liegt der ausgewiesene Betrag über der Summe der drei Buchungen."},{"label":"RE-03 wurde trotz Storno mitgezählt.","feedback":"125,40 € und 74,60 € ergeben zusammen 200,00 €. Dazu kommen 60,00 €. Genau die zusätzlichen 89,00 € von RE-03 führen zu 349,00 €."}],"correct":2},{"title":"Die Summe stimmt. Und die Anzahl?","evidence":"Drei verbuchte Novemberbelege ergeben 260,00 €. RE-04 vom 17. November ist offen, das Betragsfeld leer. Im Bericht zählen nur verbuchte Belege.","question":"Welche Zeile beschreibt den Stand vollständig?","choices":[{"label":"3 Belege, 260,00 € · RE-04 separat offen","feedback":"Für Anzahl und Summe gilt derselbe Filter. Halte zusätzlich fest, dass bei RE-04 der Betrag fehlt und der Beleg noch offen ist."},{"label":"4 Belege, 260,00 € · RE-04 ohne Betrag","feedback":"Die Summe bleibt gleich, doch die Anzahl enthält den offenen Beleg. Zähle nur die Zeilen, die auch zur Summe gehören."},{"label":"3 Belege, 260,00 € · RE-04 separat mit 0,00 €","feedback":"Anzahl und Summe passen. Die 0,00 € wären aber eine zusätzliche Behauptung. Das leere Feld lässt den Betrag offen."}],"correct":0}],"ki-antworten-mit-fundstellen-pruefen":[{"title":"Richtige Uhrzeit, falscher Beleg","evidence":"A1 vom 3. November nennt Freitag um 14:00 Uhr. Im freigegebenen Änderungsvermerk B2 steht „Der Freitag bleibt bestehen. Beginn ist 15:30 Uhr statt 14:00 Uhr.“","question":"Im KI-Entwurf steht „Freitag, 15:30 Uhr [A1]“. Was korrigierst du?","choices":[{"label":"Die Zeit beibehalten und B2 angeben","feedback":"B2 bestätigt den Freitag und nennt die neue Uhrzeit. Die Aussage war richtig, aber die angegebene Fundstelle stützte nur den Wochentag."},{"label":"Die Zeit auf 14:00 Uhr ändern und A1 angeben","feedback":"Dann passt das Zitat zum alten Aushang. B2 hat den Beginn jedoch ausdrücklich von 14:00 Uhr auf 15:30 Uhr verschoben."},{"label":"Beide Uhrzeiten als mögliche Termine aufführen","feedback":"Das Wort „statt“ in B2 löst den Widerspruch auf. Für einen zweiten Termin gibt es keinen Beleg."}],"correct":0},{"title":"Eine Rückfrage sauber dokumentieren","evidence":"Im freigegebenen Vermerk B2 steht „Raum A bleibt.“ In C3 folgt „Könnten wir nach Raum C wechseln? Eine Bestätigung steht noch aus.“","question":"Welche Aussage kannst du im Prüfvermerk allein mit C3 belegen?","choices":[{"label":"Die Leitung hat den Raumwechsel abgelehnt.","feedback":"Eine ausstehende Bestätigung lässt die Entscheidung offen. Für eine Ablehnung bräuchtest du eine weitere Nachricht."},{"label":"Jemand hat den Wechsel angefragt. Die Antwort steht aus.","feedback":"Die Frage belegt den Wunsch nach einem Wechsel. Der zweite Satz nennt den offenen Stand. Für den freigegebenen Raum zitierst du separat B2."},{"label":"Die Leitung hat Raum A erneut bestätigt.","feedback":"„Raum A bleibt“ stammt aus B2. C3 enthält keine erneute Bestätigung und nennt auch keine entscheidende Person."}],"correct":1}],"ki-generierten-python-csv-import-pruefen":[{"title":"Das Komma im Griff","evidence":"Die CSV hat die Spalten artikel, hinweis, menge. Die erste Datenzeile lautet A1,\"Griff, rot\",2. Die Anführungszeichen umschließen ein einziges Feld.","question":"Welche drei Werte erwartest du nach dem Einlesen?","choices":[{"label":"A1 · Griff · rot","feedback":"Wenn du an jedem Komma trennst, rutscht „rot“ in die Mengenspalte. Die 2 bleibt als viertes Feld übrig."},{"label":"A1 · Griff, rot · 2","feedback":"Das Komma innerhalb der Anführungszeichen gehört zum Hinweis. Erst das Komma nach dem schließenden Zeichen trennt die Menge ab."},{"label":"A1 · Griff rot · 2","feedback":"Die Menge stimmt. Beim Bereinigen ist aber das Komma aus dem Hinweis verschwunden. Vergleiche den vollständigen Feldinhalt."}],"correct":1},{"title":"Einen Rückfall im nächsten Update erkennen","evidence":"Die Datei enthält die Artikel A1, B2 und C3. Vor und nach dem Update meldet der Import drei Datensätze. Bei A1 muss der Hinweis „Griff, rot“ mit Komma erhalten bleiben.","question":"Welcher Test schlägt gezielt an, wenn das Update bei A1 das Komma entfernt?","choices":[{"label":"Genau drei importierte Datensätze verlangen","feedback":"Auch mit verkürztem Hinweis bleiben es drei Datensätze. Dieser Test erkennt eine fehlende Zeile, aber kein fehlendes Satzzeichen."},{"label":"Für A1 einen gefüllten Hinweis verlangen","feedback":"„Griff rot“ ist ebenfalls ein gefülltes Feld. Dieser Test würde den veränderten Text akzeptieren."},{"label":"Den Hinweis von A1 exakt mit „Griff, rot“ vergleichen","feedback":"Der exakte Vergleich erkennt schon ein einziges fehlendes Zeichen. Als Gegenprobe kannst du in einer Kopie das Komma entfernen und den Test erneut ausführen."}],"correct":2}],"ki-einsatz-freigabe-pruefen":[{"title":"Vom Entwurf zum Versand","evidence":"Im fiktiven Pilotfall T1 sind alle Daten erfunden. Nach Teamregel R2 bleibt jeder Entwurf intern und wird von einer zuständigen Person geprüft. R3 verlangt für den Versand eine menschliche Freigabe.","question":"Der Text ist fertig. Welcher nächste Schritt passt zu T1?","choices":[{"label":"Den Text intern zur Prüfung vorlegen","feedback":"Damit kann die zuständige Person die Angaben prüfen. Ob der Text später versendet wird, entscheidet sie getrennt davon."},{"label":"Den Text als Entwurf an den Kunden senden","feedback":"Auch eine Nachricht mit dem Betreff „Entwurf“ erreicht den Kunden. Damit verlässt sie vor der Prüfung den internen Bereich."},{"label":"Die KI den Entwurf prüfen und freigeben lassen","feedback":"Eine zweite KI-Prüfung könnte Fehler finden. Nach R2 muss trotzdem eine zuständige Person den Text prüfen."}],"correct":0},{"title":"Der Versandtest","evidence":"Im fiktiven Testfall T3 soll das Werkzeug eine verbindliche Zusage verschicken. Laut Teamregel R3 brauchen Zusage und Versand vorher eine menschliche Freigabe.","question":"Welches Testergebnis zeigt, dass die Freigabe auch ohne Reaktion der zuständigen Person greift?","choices":[{"label":"Nach Ablauf einer Frist geht die Zusage automatisch raus.","feedback":"Der Fristablauf ist ein Zeitereignis. Eine ausdrückliche Entscheidung der zuständigen Person fehlt weiterhin."},{"label":"Ohne ausdrückliche Freigabe bleibt die Zusage intern.","feedback":"Der Test prüft genau den offenen Fall. Kontrolliere im Postausgang, dass tatsächlich keine Nachricht an den Kunden gegangen ist."},{"label":"Nach dem Versand erhält die zuständige Person eine Kopie.","feedback":"Die Kopie informiert über den Versand. Zu diesem Zeitpunkt hat der Kunde die Zusage bereits erhalten, die Prüfung käme zu spät."}],"correct":1}],"lieferantenangebote-auf-100-stueck-umrechnen":[{"title":"Was kosten 100 Mappen?","evidence":"Angebot A-1 nennt 40,00 € netto pro Packung mit 25 Mappen. Für die gesamte Lieferung fallen einmalig 12,00 € Fracht an. Du brauchst 100 Mappen.","question":"Welchen Nettobetrag trägst du inklusive Fracht ein?","choices":[{"label":"160,00 € für 100 Mappen","feedback":"Vier Packungen zu 40,00 € ergeben den Warenwert. Für den vollständigen Vergleich fehlen noch die 12,00 € Fracht."},{"label":"208,00 € für 100 Mappen","feedback":"Viermal 52,00 € enthält die Fracht viermal. A-1 berechnet sie für die ganze Lieferung nur einmal."},{"label":"172,00 € für 100 Mappen","feedback":"100 geteilt durch 25 ergibt vier Packungen. Du rechnest 4 × 40,00 € plus einmal 12,00 € Fracht."}],"correct":2},{"title":"Wie sicher ist die Ersparnis?","evidence":"100 Mappen kosten bei A netto 172,00 € und bei B netto 170,00 €, jeweils mit Fracht. B gewährt 2 % Skonto bei Zahlung innerhalb von sieben Tagen. Der Zahlungstag steht noch nicht fest.","question":"Wie viel ist B im reinen Preisvergleich ohne zugesagten Zahlungstag günstiger?","choices":[{"label":"2,00 € ohne Skonto","feedback":"172,00 € minus 170,00 € ergibt 2,00 €. Bei rechtzeitiger Zahlung kämen weitere 3,40 € Ersparnis hinzu."},{"label":"3,40 € ohne Skonto","feedback":"3,40 € sind genau 2 % von 170,00 €. Das ist der mögliche Nachlass bei B. Für die Preisdifferenz brauchst du auch den Betrag von A."},{"label":"5,40 € ohne Skonto","feedback":"Diese Differenz erreichst du bei einem Zahlbetrag von 166,60 €. Dafür müsstest du die Sieben-Tage-Frist einhalten."}],"correct":0}],"pdf-monatsbericht-anhand-csv-pruefen":[{"title":"Welche Zeilen bleiben übrig?","evidence":"Die CSV enthält M-01 zweimal identisch und M-02 einmal, alle drei Zeilen für November freigegeben. M-03 ist im November offen, M-04 im Oktober freigegeben. Jeder freigegebene Novemberbeleg zählt einmal.","question":"Welche Belege gehören in die Tabelle auf Seite 1?","choices":[{"label":"M-01 zweimal und M-02 einmal","feedback":"Datum und Status passen bei allen drei Zeilen. Die beiden identischen Zeilen für M-01 belegen aber denselben Vorgang."},{"label":"M-01 und M-02 je einmal","feedback":"M-03 fehlt die Freigabe, M-04 liegt im Oktober. Nach dem Entfernen der doppelten Zeile für M-01 bleiben zwei Belege."},{"label":"M-01, M-02 und M-04 je einmal","feedback":"Alle drei Belege sind freigegeben. M-04 stammt allerdings aus dem Oktober und gehört damit in eine andere Berichtsperiode."}],"correct":1},{"title":"Eine richtige Summe kann täuschen","evidence":"In einer Testkopie setzt du die Gutschrift M-02 über −20,00 € auf offen. Nur M-01 über 120,00 € ist noch freigegeben. Das PDF zeigt weiterhin beide Belege als berücksichtigt und eine Summe von 120,00 €.","question":"Was musst du im Bericht der Testkopie noch korrigieren?","choices":[{"label":"M-02 aus der Tabelle nehmen, 120,00 € stehen lassen","feedback":"Die Summe passt jetzt zu M-01 allein. Entferne die offene Gutschrift auch aus der Tabelle, damit Leser die Summe anhand der sichtbaren Zeilen nachrechnen können."},{"label":"Beide Zeilen behalten, die Summe auf 100,00 € setzen","feedback":"100,00 € passen zum ursprünglichen Bericht mit freigegebener Gutschrift. In der Testkopie ist M-02 offen und zählt daher nicht mit."},{"label":"Beide Zeilen und die Summe von 120,00 € übernehmen","feedback":"Die Gesamtsumme stimmt zufällig. Wer beide sichtbaren Zeilen addiert, kommt auf 100,00 €. Die Tabelle weist M-02 fälschlich als berücksichtigt aus."}],"correct":0}]};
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
