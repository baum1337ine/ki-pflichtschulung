// Die drei Aufgaben sind fest vorgegeben. Keine Übertragung, kein Speicherzugriff.
(() => {
  const box = document.querySelector('.ki-check');
  const cases = [...box.querySelectorAll('.fall')];
  const nav = box.querySelector('.fall-seiten');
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
    actions.hidden = false;
    result.hidden = true;
    box.style.setProperty('--fall', (index + 1) / cases.length);
    indicator.textContent = (index + 1) + ' / ' + cases.length;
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
  nav.hidden = false;
  show(0);
})();
