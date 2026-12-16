// Die drei Aufgaben sind fest vorgegeben. Keine Übertragung, kein Speicherzugriff.
(() => {
  const box = document.querySelector('.ki-check');
  const cases = [...box.querySelectorAll('.fall')];
  const nav = box.querySelector('.fall-seiten');
  const choice = box.querySelector('.fall-auswahl');
  const buttons = [...box.querySelectorAll('.fall-wahl button')];
  const actions = box.querySelector('.antworten');
  const result = box.querySelector('.feedback');
  const next = result.querySelector('button');
  const indicator = nav.querySelector('span');
  let index = 0;

  function focusTitle(title) {
    title.focus({preventScroll:true});
    const rect = title.getBoundingClientRect();
    if (rect.top < 0 || rect.bottom > innerHeight) title.scrollIntoView({block:'center'});
  }

  function show(position, moveFocus = false) {
    index = (position + cases.length) % cases.length;
    cases.forEach((item, i) => { item.hidden = i !== index; });
    buttons.forEach((button, i) => {
      button.setAttribute('aria-pressed', String(i === index));
    });
    actions.hidden = false;
    result.hidden = true;
    box.style.setProperty('--fall', (index + 1) / cases.length);
    indicator.textContent = (index + 1) + ' / ' + cases.length;
    if (buttons[index]) indicator.setAttribute('aria-label', buttons[index].textContent + ', Aufgabe ' + (index + 1) + ' von ' + cases.length);
    if (moveFocus) focusTitle(cases[index].querySelector('h3'));
    box.dispatchEvent(new CustomEvent('aufgabe', {detail:index}));
  }
  for (const item of cases) item.querySelector('details').hidden = true;
  for (const button of actions.querySelectorAll('button')) {
    button.addEventListener('click', () => {
      const item = cases[index];
      const correct = item.dataset.richtig === button.dataset.wahl;
      const headline = result.querySelector('h3');
      const answer = item.dataset.richtig === '1' ? 'Die KI hat recht.' : 'Die KI irrt.';
      headline.textContent = correct ? 'Richtig erkannt! ' + answer : answer;
      result.dataset.correct = String(correct);
      result.querySelector('p').textContent = item.querySelector('details p').textContent.replace(/^(Ja|Nein)\. /, '');
      result.querySelector('.beispiel-zahlen').replaceChildren(item.querySelector('.bilanz').cloneNode(true));
      result.querySelector('a').href = item.querySelector('details a').href;
      next.textContent = index + 1 < cases.length ? 'Nächster Fall →' : 'Von vorn ↺';
      actions.hidden = true;
      item.hidden = true;
      result.hidden = false;
      focusTitle(headline);
      box.dispatchEvent(new CustomEvent('aufgabe', {detail:index + 0.5}));
    });
  }
  nav.querySelector('button:first-child').addEventListener('click', () => show(index - 1));
  nav.querySelector('button:last-child').addEventListener('click', () => show(index + 1));
  next.addEventListener('click', () => show(index + 1, true));
  buttons.forEach((button, i) => {
    button.addEventListener('click', () => show(i));
    button.addEventListener('keydown', event => {
      if (event.altKey || event.ctrlKey || event.metaKey) return;
      const destination = {Home: 0, End: cases.length - 1,
        ArrowUp: i - 1, ArrowLeft: i - 1, ArrowDown: i + 1, ArrowRight: i + 1}[event.key];
      if (destination == null) return;
      event.preventDefault();
      show(destination);
      buttons[index].focus({preventScroll:true});
    });
  });
  nav.hidden = false;
  if (choice) choice.hidden = false;
  show(0);
})();
