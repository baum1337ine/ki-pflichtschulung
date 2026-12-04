(() => {
  function report(action, value, course = '') {
    return !document.dispatchEvent(new CustomEvent('site_journey', {
      detail: {action, value, course}, cancelable: true
    }));
  }

  const quiz = document.querySelector('.exercise-quiz');
  if (quiz) {
    const answers = JSON.parse(document.querySelector('#antworten').textContent);
    const status = quiz.querySelector('[data-quiz-result]');
    const retry = quiz.querySelector('[data-quiz-retry]');
    const next = document.querySelector('[data-quiz-next]');
    const solution = document.querySelector('#loesung');
    const feedback = document.querySelector('[data-feedback="learning_feedback"]');
    const progress = document.querySelector('[data-learning-progress]');
    const remember = progress.querySelector('[data-remember-learning]');
    const reset = progress.querySelector('[data-reset-learning]');
    const saveResult = progress.querySelector('[data-export-learning]');
    const progressStatus = progress.querySelector('[data-learning-status]');
    const storageKey = 'kip-lernstatus:' + location.pathname;
    let stored = '';
    let completed = false;
    try { stored = localStorage.getItem(storageKey) || ''; } catch { /* Optional local storage. */ }

    function renderProgress() {
      remember.hidden = Boolean(stored);
      reset.hidden = !stored;
      progressStatus.textContent = stored === 'abgeschlossen' ? 'Auf diesem Gerät als abgeschlossen gemerkt.'
        : stored === 'begonnen' ? 'Auf diesem Gerät als begonnen gemerkt.' : '';
    }

    function writeProgress(value) {
      try {
        if (value) localStorage.setItem(storageKey, value);
        else localStorage.removeItem(storageKey);
        stored = value;
        renderProgress();
      } catch {
        progressStatus.textContent = 'Dieser Browser kann den Lernstand gerade nicht lokal speichern.';
      }
    }

    remember.addEventListener('click', () => writeProgress(completed ? 'abgeschlossen' : 'begonnen'));
    reset.addEventListener('click', () => writeProgress(''));
    saveResult.addEventListener('click', () => {
      const result = [document.querySelector('h1').textContent, location.origin + location.pathname, '',
        quiz.dataset.solution].join('\n');
      const url = URL.createObjectURL(new Blob([result], {type: 'text/plain;charset=utf-8'}));
      const link = document.createElement('a');
      link.href = url;
      link.download = 'ki-arbeitsprobe-pruefergebnis.txt';
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
    progress.hidden = false;
    renderProgress();

    function revealNextStep() {
      next.hidden = false;
      feedback.hidden = false;
    }

    quiz.hidden = false;
    quiz.addEventListener('submit', event => {
      event.preventDefault();
      const selected = new FormData(quiz).getAll('answer');
      if (!selected.length) {
        status.textContent = 'Wähle mindestens eine Zeile aus.';
        return;
      }
      const correct = selected.sort().join(',') === quiz.dataset.correct;
      const single = !quiz.dataset.correct.includes(',');
      status.textContent = correct ? quiz.dataset.solution : single ? answers[selected[0]]
        : 'Diese Auswahl stimmt noch nicht. Prüfe Kennung, Menge und doppelte Vorkommen für jede Zeile.';
      retry.hidden = correct;
      if (correct) {
        completed = true;
        saveResult.hidden = false;
        if (stored) writeProgress('abgeschlossen');
        revealNextStep();
      }
      report('exercise_checked', correct ? 'correct' : 'retry');
    });
    retry.addEventListener('click', () => {
      quiz.reset();
      quiz.querySelector('input').focus();
      status.textContent = '';
      retry.hidden = true;
    });
    solution.addEventListener('toggle', () => {
      if (solution.open) revealNextStep();
    });
    if (solution.open) revealNextStep();
  }

  for (const form of document.querySelectorAll('[data-feedback]')) {
    const select = form.querySelector('select');
    const status = form.querySelector('[data-feedback-status]');
    if (form.dataset.feedback !== 'learning_feedback') form.hidden = false;
    form.addEventListener('submit', event => {
      event.preventDefault();
      if (!select.value) return;
      if (report(form.dataset.feedback, select.value, form.dataset.course)) {
        status.textContent = 'Danke für deine Rückmeldung.';
        form.reset();
      } else {
        status.textContent = 'Deine Antwort wurde nicht übertragen. Du kannst sie mit erlaubter Statistik senden.';
      }
    });
  }

  for (const print of document.querySelectorAll('[data-print-worksheet]')) {
    print.hidden = false;
    print.addEventListener('click', () => {
      document.body.dataset.printView = print.dataset.printWorksheet;
      window.print();
    });
  }
  window.addEventListener('afterprint', () => { delete document.body.dataset.printView; });
})();
