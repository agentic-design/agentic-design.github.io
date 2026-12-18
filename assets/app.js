import { setupComparisons } from './comparisons.js?v=baseline-showcase-1';
import { setupIterations } from './iterations.js?v=optimization-tabs-1';
import { setupVerification } from './verification.js?v=fem-highlight-1';
import { tasks, mechanisms } from './data.js';
import { setupMethodFigure } from './method.js';

// WebGL and CAD assets are loaded only after the reader asks to explore.
document.querySelectorAll('[data-camera]').forEach(button => { button.disabled = true; });
document.querySelector('#start-viewer').addEventListener('click', async function () {
  this.disabled = true;
  const status = document.querySelector('#model-loading');
  status.textContent = 'Loading the 3D viewer…';
  try {
    const { startViewer } = await import('./mechanism-viewer.js');
    await startViewer(tasks);
  } catch (error) {
    status.textContent = '3D is unavailable in this browser. The mechanism close-up videos above remain available.';
    this.disabled = false;
    this.textContent = 'Retry 3D viewer';
    console.error('3D viewer could not start:', error);
  }
});

const $ = (selector) => document.querySelector(selector);
const menu = $('#menu-toggle');
const nav = $('.nav');
const links = [...document.querySelectorAll('.nav-links a')];
function closeMenu() {
  menu.setAttribute('aria-expanded', 'false');
}
menu.addEventListener('click', () => {
  menu.setAttribute('aria-expanded', String(menu.getAttribute('aria-expanded') !== 'true'));
});
document.addEventListener('click', event => {
  if (!menu.contains(event.target)) closeMenu();
});
nav.addEventListener('focusout', event => {
  if (!nav.contains(event.relatedTarget)) closeMenu();
});
nav.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
    closeMenu();
    menu.focus();
  }
});

// Each link covers its section and the supporting examples that follow it.
const chapters = links.map(link => $(link.hash));
let currentChapter;
function markChapter() {
  const atEnd = window.scrollY + window.innerHeight >= document.documentElement.scrollHeight - 2;
  const active = atEnd ? links.length - 1 : chapters.findLastIndex(section => section.getBoundingClientRect().top <= 120);
  if (active === currentChapter) return;
  currentChapter = active;
  links.forEach((link, i) => {
    if (i === active) link.setAttribute('aria-current', 'location');
    else link.removeAttribute('aria-current');
  });
}
window.addEventListener('scroll', markChapter, { passive: true });
markChapter();

const overview = $('#overview');
const film = overview.querySelector('video');
$('#watch-overview').addEventListener('click', event => {
  if (!overview.showModal) return;
  event.preventDefault();
  overview.showModal();
  hydrate(film);
  film.play().catch(() => {}); // Native controls remain available.
});
overview.addEventListener('close', () => film.pause());

const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
let paused = reducedMotion.matches || Boolean(navigator.connection?.saveData);
const visible = new Set();
const explicitlyPaused = new WeakSet();
const programmaticPause = new WeakSet();
const taskVideo = $('#task-video');
const mechanismVideo = $('#mechanism-video');
let currentTask = tasks[0];
let currentView = 'wide';

function hydrate(video) {
  if (video.dataset.src && !video.getAttribute('src')) {
    video.src = video.dataset.src;
    video.load();
  }
}
function stop(video) {
  if (!video.paused) {
    programmaticPause.add(video);
    video.pause();
  }
}
function play(video) {
  if (!video.hasAttribute('data-manual-play') && !paused && !document.hidden && visible.has(video) && !explicitlyPaused.has(video)) {
    hydrate(video);
    video.play().catch(() => {}); // Native controls remain available if autoplay is blocked.
  }
}
const observer = new IntersectionObserver(entries => {
  for (const { target: video, isIntersecting } of entries) {
    if (isIntersecting) {
      visible.add(video);
      // Controls must remain usable with reduced motion / data saver enabled.
      if (video.controls) hydrate(video);
      play(video);
    } else {
      visible.delete(video);
      stop(video);
    }
  }
}, { threshold: .2 });
document.querySelectorAll('video').forEach(video => {
  video.addEventListener('pause', () => {
    if (programmaticPause.has(video)) programmaticPause.delete(video);
    else if (!video.ended && video.currentTime > 0) explicitlyPaused.add(video);
  });
  video.addEventListener('play', () => {
    explicitlyPaused.delete(video);
    if (document.hidden) stop(video);
  });
  video.addEventListener('error', () => {
    if (video.parentElement.querySelector('.video-error')) return;
    const message = document.createElement('p');
    message.className = 'media-caption video-error';
    message.textContent = 'This video could not load. Please reload the page or download the clip.';
    video.after(message);
  });
  observer.observe(video);
});
function updateMotionButton() {
  const label = paused ? 'Play animations' : 'Pause animations';
  $('#motion-toggle span').textContent = label;
  $('#motion-toggle').title = label;
  $('#motion-toggle').setAttribute('aria-pressed', String(paused));
}
$('#motion-toggle').addEventListener('click', () => {
  paused = !paused;
  updateMotionButton();
  document.querySelectorAll('video').forEach(video => {
    if (paused) stop(video);
    else { explicitlyPaused.delete(video); play(video); }
  });
});
reducedMotion.addEventListener('change', event => {
  paused = event.matches;
  updateMotionButton();
  document.querySelectorAll('video').forEach(video => paused ? stop(video) : play(video));
});
document.addEventListener('visibilitychange', () => {
  document.querySelectorAll('video').forEach(video => document.hidden ? stop(video) : play(video));
});
updateMotionButton();

// The chapter times follow the camera moves in render_padlock_highlight.py.
function setupPadlockFilm() {
  const video = $('#padlock-film');
  const toggle = $('#padlock-play');
  const controls = $('.film-controls');
  const chapters = [...controls.querySelectorAll('[data-start]')];
  const starts = chapters.map(button => Number(button.dataset.start));
  let frame;
  let active = -1;
  function updateProgress() {
    const time = video.currentTime;
    const index = starts.findLastIndex(start => time >= start);
    if (index !== active) {
      chapters.forEach((button, i) => {
        if (i === index) button.setAttribute('aria-current', 'step');
        else button.removeAttribute('aria-current');
        button.style.setProperty('--progress', i < index ? 1 : 0);
      });
      active = index;
    }
    const end = starts[index + 1] ?? video.duration;
    const progress = (time - starts[index]) / (end - starts[index]);
    chapters[index].style.setProperty('--progress', progress);
  }
  function tick() {
    updateProgress();
    if (!video.paused) frame = requestAnimationFrame(tick);
  }
  function updatePlayback() {
    const label = video.paused ? 'Play padlock highlight' : 'Pause padlock highlight';
    toggle.title = label;
    toggle.setAttribute('aria-label', label);
    toggle.classList.toggle('playing', !video.paused);
    cancelAnimationFrame(frame);
    if (Number.isFinite(video.duration)) tick();
  }
  toggle.addEventListener('click', () => {
    if (video.paused) {
      hydrate(video);
      video.play().catch(updatePlayback);
    } else {
      video.pause();
    }
  });
  chapters.forEach((button, i) => button.addEventListener('click', () => {
    // Seeking preserves pause so readers can inspect individual stages.
    hydrate(video);
    video.currentTime = starts[i];
  }));
  video.addEventListener('playing', updatePlayback);
  video.addEventListener('pause', updatePlayback);
  video.addEventListener('seeked', updateProgress);
  video.addEventListener('error', () => { controls.hidden = true; });
  controls.hidden = false;
}
setupPadlockFilm();

function replaceVideo(video, id) {
  stop(video);
  explicitlyPaused.delete(video);
  video.poster = `assets/posters/${id}.webp`;
  video.dataset.src = `assets/videos/${id}.mp4`;
  video.removeAttribute('src');
  video.load();
  video.parentElement.querySelector('.video-error')?.remove();
  if (visible.has(video)) { hydrate(video); play(video); }
}
setupMethodFigure(id => {
  const video = $('#method-video');
  if (id) replaceVideo(video, id);
  else stop(video);
});
function selectView(view) {
  currentView = view === 'below' && !currentTask.below ? 'wide' : view;
  document.querySelectorAll('[data-view]').forEach(button => {
    button.hidden = button.dataset.view === 'below' && !currentTask.below;
    button.setAttribute('aria-pressed', String(button.dataset.view === currentView));
  });
  const suffix = currentView === 'wide' ? '' : `-${currentView}`;
  replaceVideo(taskVideo, currentTask.id + suffix);
  taskVideo.setAttribute('aria-label', `${currentTask.short}: ${currentView === 'wide' ? 'full task' : currentView === 'below' ? 'underside view' : 'mechanism close-up'} simulation`);
  $('#task-download').href = `assets/videos/${currentTask.id}${suffix}.mp4`;
  $('#task-speed').textContent = `${currentTask.speed} playback${currentView !== 'wide' ? ' · translucent surroundings' : ''}`;
}
function selectTask(id, updateHash = false) {
  const task = tasks.find(task => task.id === id);
  if (!task) return;
  currentTask = task;
  $('#task-category').textContent = task.category;
  $('#task-title').textContent = task.title;
  $('#task-goal').textContent = task.goal;
  $('#task-mechanism').textContent = task.mechanism;
  $('#task-note').textContent = task.note;
  $('#task-steps').replaceChildren(...task.steps.map(text => {
    const li = document.createElement('li'); li.textContent = text; return li;
  }));
  document.querySelectorAll('#task-tabs button').forEach(button => {
    const selected = button.dataset.task === id;
    button.setAttribute('aria-selected', String(selected));
    button.tabIndex = selected ? 0 : -1;
  });
  $('#task-panel').setAttribute('aria-labelledby', `tab-${id}`);
  selectView(currentView);
  if (updateHash) history.replaceState(null, '', `#task-${id}`);
}
tasks.forEach(task => {
  const button = document.createElement('button');
  button.id = `tab-${task.id}`;
  button.dataset.task = task.id;
  button.setAttribute('role', 'tab');
  button.setAttribute('aria-controls', 'task-panel');
  const img = document.createElement('img');
  img.src = `assets/images/${task.id}.webp`; img.alt = ''; img.loading = 'lazy'; img.width = 90; img.height = 65;
  const label = document.createElement('span'); label.textContent = task.short;
  button.append(img, label);
  button.addEventListener('click', () => selectTask(task.id, true));
  $('#task-tabs').append(button);
});
$('#task-tabs').addEventListener('keydown', event => {
  const buttons = [...$('#task-tabs').querySelectorAll('button')];
  const index = buttons.indexOf(document.activeElement);
  if (index < 0) return;
  let next;
  if (event.key === 'ArrowRight') next = (index + 1) % buttons.length;
  else if (event.key === 'ArrowLeft') next = (index - 1 + buttons.length) % buttons.length;
  else if (event.key === 'Home') next = 0;
  else if (event.key === 'End') next = buttons.length - 1;
  else return;
  event.preventDefault(); buttons[next].focus(); buttons[next].click();
});
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => selectView(button.dataset.view)));
function readHash() {
  if (location.hash.startsWith('#task-')) {
    currentView = 'wide';
    selectTask(location.hash.slice(6));
    $('#tasks').scrollIntoView({ behavior: 'instant' });
  }
}
selectTask(tasks[0].id);
window.addEventListener('hashchange', readHash);
// The address may already point at this task after a reader scrolls back up.
document.addEventListener('click', event => {
  const link = event.target.closest('a[href^="#task-"]');
  if (link && link.hash === location.hash && !event.ctrlKey && !event.metaKey && !event.shiftKey) {
    event.preventDefault();
    readHash();
  }
});
if (location.hash.startsWith('#task-')) requestAnimationFrame(readHash);

let selectedMechanism = mechanisms[0].id;
function selectMechanism(id) {
  const item = mechanisms.find(m => m.id === id);
  selectedMechanism = id;
  $('#mechanism-name').textContent = item.name;
  $('#mechanism-category').textContent = item.category;
  mechanismVideo.setAttribute('aria-label', `${item.name}: annotated mechanism simulation`);
  document.querySelectorAll('#mechanism-list button').forEach(button => {
    button.setAttribute('aria-pressed', String(button.dataset.mechanism === id));
  });
  replaceVideo(mechanismVideo, `library-${id}`);
}
function renderMechanisms(category = 'all') {
  const items = mechanisms.filter(m => category === 'all' || m.category === category);
  $('#mechanism-list').replaceChildren(...items.map(item => {
    const button = document.createElement('button');
    button.dataset.mechanism = item.id;
    button.textContent = item.name;
    const arrow = document.createElement('span'); arrow.textContent = '↗'; arrow.setAttribute('aria-hidden', 'true'); button.append(arrow);
    button.addEventListener('click', () => selectMechanism(item.id));
    return button;
  }));
  selectMechanism(items.some(m => m.id === selectedMechanism) ? selectedMechanism : items[0].id);
}
[...new Set(mechanisms.map(item => item.category))].forEach(category => {
  const option = document.createElement('option'); option.value = category; option.textContent = category;
  $('#mechanism-filter').append(option);
});
$('#mechanism-filter').addEventListener('change', event => renderMechanisms(event.target.value));
renderMechanisms();

const bibtex = $('#bibtex').textContent;
$('#download-citation').href = 'data:application/x-bibtex;charset=utf-8,' + encodeURIComponent(bibtex + '\n');
$('#download-citation').hidden = false;
$('#copy-citation').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(bibtex);
    $('#copy-citation').textContent = 'Copied ✓';
    $('#copy-status').textContent = 'BibTeX copied to clipboard.';
    setTimeout(() => { $('#copy-citation').textContent = 'Copy BibTeX'; }, 2200);
  } catch {
    const range = document.createRange(); range.selectNodeContents($('#bibtex'));
    const selection = window.getSelection(); selection.removeAllRanges(); selection.addRange(range);
    $('#copy-status').textContent = 'Citation selected. Use your browser’s Copy command.';
    $('#copy-citation').textContent = 'Selected · Copy manually';
    setTimeout(() => { $('#copy-citation').textContent = 'Copy BibTeX'; }, 3000);
  }
});

setupVerification();

setupIterations();

setupComparisons();
