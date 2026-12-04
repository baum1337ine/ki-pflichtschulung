(() => {
  const search = document.querySelector('#video-suche');
  if (search) {
    const normalize = value => value.toLocaleLowerCase('de-DE').normalize('NFD').replace(/\p{M}/gu, '');
    const groups = [...document.querySelectorAll('#video-liste section')].map(section => ({
      section,
      clips: [...section.querySelectorAll('[data-video-terms]')].map(link => ({
        row: link.closest('li'), terms: normalize(link.textContent + ' ' + link.dataset.videoTerms),
      })),
    }));
    document.querySelector('#video-filter').hidden = false;
    search.addEventListener('input', () => {
      const words = normalize(search.value).trim().split(/\s+/).filter(Boolean);
      let total = 0;
      for (const {section, clips} of groups) {
        let visible = 0;
        for (const {row, terms} of clips) {
          row.hidden = !words.every(word => terms.includes(word));
          if (!row.hidden) visible++;
        }
        section.hidden = !visible;
        total += visible;
      }
      document.querySelector('#video-suche-status').textContent = total + (total === 1 ? ' Video' : ' Videos');
    });
  }

  const player = document.querySelector('video#video');
  const playbackHelp = document.querySelector('#video-ladefehler');
  if (player && playbackHelp) {
    const showFailure = () => { playbackHelp.hidden = false; };
    player.addEventListener('error', showFailure, true);
    player.addEventListener('loadedmetadata', () => { playbackHelp.hidden = true; });
    if (player.error || player.networkState === HTMLMediaElement.NETWORK_NO_SOURCE) showFailure();
    playbackHelp.querySelector('button').addEventListener('click', () => {
      player.focus();
      player.load();
    });
  }
  const chapterLinks = document.querySelectorAll('[data-video-start]');
  if (!player || !chapterLinks.length) return;
  const timestamps = new Set([...chapterLinks].map(link => link.dataset.videoStart));

  function seek(value) {
    if (timestamps.has(value)) player.currentTime = Number(value);
  }
  const initialTime = new URLSearchParams(location.search).get('t');
  if (player.readyState >= 1) seek(initialTime);
  else player.addEventListener('loadedmetadata', () => seek(initialTime), {once: true});
  for (const link of chapterLinks) {
    link.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button) return;
      event.preventDefault();
      history.replaceState(history.state, '', link.href);
      seek(link.dataset.videoStart);
      player.focus();
    });
  }
})();
