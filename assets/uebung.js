(() => {
  if (!navigator.clipboard?.writeText) return;
  for (const button of document.querySelectorAll('button[data-copy]')) {
    const source = document.getElementById(button.dataset.copy);
    const status = document.getElementById(button.dataset.copy + '-status');
    if (!source || !status) continue;
    const sharing = button.dataset.copyKind === 'link';
    const formula = button.dataset.copyKind === 'formula';
    button.hidden = false;
    button.addEventListener('click', async () => {
      status.textContent = '';
      try {
        await navigator.clipboard.writeText(source.textContent);
        status.textContent = sharing ? 'Link kopiert.' : formula ? 'Formel kopiert.' : 'Ausgangsdaten kopiert.';
        if (sharing && !button.hasAttribute('data-copy-untracked')) {
          document.dispatchEvent(new CustomEvent('site_journey', {
            detail: {action: 'share_copy', value: 'open', course: button.dataset.copyCourse}
          }));
        }
      } catch {
        status.textContent = sharing ? 'Du kannst den Direktlink markieren und kopieren.'
          : 'Kopieren fehlgeschlagen. Du kannst den Text direkt markieren und kopieren.';
        source.focus({preventScroll: true});
      }
    });
  }
})();
