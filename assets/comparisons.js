export function setupComparisons() {
  const root = document.querySelector('#comparisons');
  if (!root) return;
  const tabs = [...root.querySelectorAll('[data-comparison-tab]')];
  function select(tab) {
    tabs.forEach(button => {
      const active = button === tab;
      button.setAttribute('aria-selected', String(active)); button.tabIndex = active ? 0 : -1;
      const panel = document.getElementById(button.getAttribute('aria-controls'));
      panel.hidden = !active;
      if (!active) { panel.dataset.playRequest = ''; panel.querySelectorAll('video').forEach(video => video.pause()); }
    });
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => select(tab));
    tab.addEventListener('keydown', event => {
      let next;
      if (event.key === 'ArrowRight') next = (index + 1) % tabs.length;
      else if (event.key === 'ArrowLeft') next = (index + tabs.length - 1) % tabs.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = tabs.length - 1;
      else return;
      event.preventDefault(); tabs[next].focus(); select(tabs[next]);
    });
  });
  root.querySelectorAll('.comparison-panel').forEach(panel => {
    const videos = [...panel.querySelectorAll('video')], play = panel.querySelector('[data-play-pair]'), pause = panel.querySelector('[data-pause-pair]'), status = panel.querySelector('.comparison-status');
    const update = () => { pause.disabled = videos.every(video => video.paused); };
    videos.forEach(video => { video.addEventListener('play', update); video.addEventListener('pause', update); video.addEventListener('ended', update); });
    pause.addEventListener('click', () => { panel.dataset.playRequest = ''; videos.forEach(video => video.pause()); });
    play.addEventListener('click', async () => {
      const request = String(performance.now()); panel.dataset.playRequest = request;
      play.disabled = true; status.textContent = 'Loading both videos…';
      try {
        await Promise.all(videos.map(video => new Promise((resolve, reject) => {
          video.pause(); video.preload = 'auto';
          if (!video.getAttribute('src')) video.src = video.dataset.src;
          if (video.readyState >= 2) return resolve();
          const cleanup = () => { video.removeEventListener('loadeddata', ready); video.removeEventListener('error', error); clearTimeout(timer); };
          const ready = () => { cleanup(); resolve(); }, error = () => { cleanup(); reject(Error('Video unavailable')); };
          const timer = setTimeout(error, 20000);
          video.addEventListener('loadeddata', ready); video.addEventListener('error', error); video.load();
        })));
        if (panel.hidden || panel.dataset.playRequest !== request) return;
        videos.forEach(video => { video.currentTime = 0; });
        await Promise.all(videos.map(video => video.play()));
        status.textContent = 'Both videos playing from the beginning at 2× speed.';
      } catch { videos.forEach(video => video.pause()); status.textContent = 'Use the individual video controls to play the clips.'; }
      finally { play.disabled = false; update(); }
    });
  });
}
