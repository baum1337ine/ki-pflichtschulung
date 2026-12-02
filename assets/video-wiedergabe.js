for (const button of document.querySelectorAll('button[data-video-player]')) {
  const preview = button.closest('.watch-embed');
  const template = preview.querySelector('template');
  button.hidden = false;
  button.addEventListener('click', () => {
    const player = template.content.firstElementChild.cloneNode(true);
    preview.replaceChildren(player);
    player.focus();
  }, {once: true});
}
