(() => {
  if (!navigator.clipboard?.writeText) return;
  for (const button of document.querySelectorAll('button[data-copy]')) {
    const source = document.getElementById(button.dataset.copy);
    const status = document.getElementById(button.dataset.copy + '-status');
    if (!source || !status) continue;
    button.hidden = false;
    button.addEventListener('click', async () => {
      status.textContent = '';
      try {
        await navigator.clipboard.writeText(source.textContent);
        status.textContent = 'Ausgangsdaten kopiert.';
      } catch {
        status.textContent = 'Kopieren fehlgeschlagen. Du kannst die Ausgangsdaten direkt markieren.';
        source.focus({preventScroll: true});
      }
    });
  }
})();
