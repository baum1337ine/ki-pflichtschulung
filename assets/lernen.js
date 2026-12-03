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
    quiz.hidden = false;
    quiz.addEventListener('submit', event => {
      event.preventDefault();
      const value = new FormData(quiz).get('answer');
      if (!Object.hasOwn(answers, value)) return;
      status.textContent = answers[value];
      report('exercise_checked', value === quiz.dataset.correct ? 'correct' : 'retry');
    });
  }

  for (const form of document.querySelectorAll('[data-feedback]')) {
    const select = form.querySelector('select');
    const status = form.querySelector('[data-feedback-status]');
    form.hidden = false;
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

  const print = document.querySelector('[data-print-worksheet]');
  if (print) {
    print.hidden = false;
    print.addEventListener('click', () => window.print());
  }
})();
