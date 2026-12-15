// Die vorhandene Liste bleibt die einzige Quelle für Treffer und Auswahl.
(() => {
  const count = document.getElementById('kursanzahl');
  const list = document.getElementById('kursliste');
  if (!count || !list) return;

  const group = document.createElement('div');
  group.className = 'course-views';
  group.setAttribute('role', 'group');
  group.setAttribute('aria-label', 'Kursansicht');
  const modes = [
    ['grid', 'Kacheln', 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z'],
    ['list', 'Liste', 'M3 5h2m4 0h12M3 12h2m4 0h12M3 19h2m4 0h12'],
  ];
  for (const [mode, label, path] of modes) {
    const button = document.createElement('button');
    button.type = 'button';
    button.title = label;
    button.setAttribute('aria-controls', list.id);
    button.setAttribute('aria-label', label);
    button.setAttribute('aria-pressed', String(mode === 'grid'));
    button.innerHTML = '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" '
      + 'stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">'
      + '<path d="' + path + '"/></svg><span>' + label + '</span>';
    button.addEventListener('click', () => {
      list.classList.toggle('course-rows', mode === 'list');
      for (const option of group.children) option.setAttribute('aria-pressed', String(button === option));
    });
    group.append(button);
  }
  count.after(group);
})();
