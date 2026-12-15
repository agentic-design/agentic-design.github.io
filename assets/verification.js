// Native video controls preserve independent playback and reduced-motion behavior.
export function setupVerification() {
  const root = document.querySelector('#verification');
  if (!root) return;
  setupFEM();
  const tabs = [...root.querySelectorAll('[data-verification-tab]')];
  function show(tab) {
    tabs.forEach(button => {
      const active = button === tab;
      button.setAttribute('aria-selected', String(active));
      button.tabIndex = active ? 0 : -1;
      const panel = document.getElementById(button.getAttribute('aria-controls'));
      panel.hidden = !active;
      if (!active) panel.querySelectorAll('video').forEach(video => video.pause());
    });
  }
  tabs.forEach((tab, index) => {
    tab.addEventListener('click', () => show(tab));
    tab.addEventListener('keydown', event => {
      let next;
      if (event.key === 'ArrowRight') next = (index + 1) % tabs.length;
      else if (event.key === 'ArrowLeft') next = (index + tabs.length - 1) % tabs.length;
      else if (event.key === 'Home') next = 0;
      else if (event.key === 'End') next = tabs.length - 1;
      else return;
      event.preventDefault();
      tabs[next].focus();
      show(tabs[next]);
    });
  });
}

async function setupFEM() {
  const root = document.querySelector('#verification-fem');
  if (!root) return;
  const q = selector => root.querySelector(selector);
  const base = 'assets/verification/fem/';
  let meta, viewer, current = 'task', detail = false;
  const cases = [...root.querySelectorAll('[data-fem-case]')];
  const poster = q('#fem-poster'), canvas = q('#fem-canvas'), start = q('#fem-start');
  const view = q('#fem-view'), scale = q('.fem-scale'), status = q('#fem-status');
  try {
    const response = await fetch(`${base}data.json`);
    if (!response.ok) throw Error('Unavailable');
    meta = await response.json();
    q('.fem-colorbar').style.background = `linear-gradient(to right, ${meta.palette.map(rgb => `rgb(${rgb.map(v => Math.round(v * 255)).join(' ')})`).join(',')})`;
    q('#fem-convergence').textContent = meta.mesh.change_pct;
  } catch {
    status.textContent = 'The FEM data could not load. The figure and video downloads remain available.';
    cases.forEach(button => { button.disabled = true; });
    start.disabled = true;
    return;
  }
  function setDetail(active) {
    detail = active; q('#fem-detail').setAttribute('aria-pressed', String(detail));
    q('#fem-detail').textContent = detail ? 'Show whole part' : 'Inspect pin bore';
    poster.src = `${base}${current}${detail ? '-detail' : ''}.webp`;
    if (viewer) {
      if (view.value === 'assembly') { view.value = 'stress'; setView(); detail = active; q('#fem-detail').setAttribute('aria-pressed', String(detail)); q('#fem-detail').textContent = detail ? 'Show whole part' : 'Inspect pin bore'; }
      viewer.setCamera(45, 23, detail ? 3.4 : 1, detail ? [-69, -31, -141] : undefined);
    }
  }
  function setView() {
    viewer.setView(view.value); viewer.setDeformation(200);
    detail = false; q('#fem-detail').setAttribute('aria-pressed', 'false'); q('#fem-detail').textContent = 'Inspect pin bore';
    scale.hidden = view.value === 'assembly';
    q('#fem-mesh').disabled = q('#fem-loads').disabled = view.value === 'assembly';
    q('#fem-shape-note').textContent = view.value === 'deformation' ? 'Displacement ×200 · gray outline: undeformed' : view.value === 'assembly' ? 'Blue: analyzed carriage' : 'Undeformed geometry';
  }
  cases.forEach(button => button.addEventListener('click', () => {
    current = button.dataset.femCase;
    cases.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    const result = meta.cases[current === 'task' ? 0 : 1];
    q('#fem-peak').innerHTML = `${result.peaks_MPa.von_mises.toFixed(2)} <small>MPa</small>`;
    q('#fem-displacement').innerHTML = `${result.deflection_mm.max.toFixed(3)} <small>mm</small>`;
    poster.src = `${base}${current}${detail ? '-detail' : ''}.webp`;
    poster.alt = `${current === 'task' ? 'Task' : 'Jam'} load: computed stress field ${detail ? 'around the pin bore' : 'on the card-pickup carriage'}.`;
    viewer?.setCase(current);
    status.textContent = `${current === 'task' ? 'Task' : 'Jam'} load selected. Averaged peak ${result.peaks_MPa.von_mises.toFixed(2)} MPa; maximum displacement ${result.deflection_mm.max.toFixed(3)} mm.`;
  }));
  q('#fem-detail').addEventListener('click', () => setDetail(!detail));
  start.addEventListener('click', async () => {
    start.disabled = true; start.textContent = 'Loading FEM viewer…';
    try {
      const { createFEMViewer } = await import('./fem-viewer.js?v=fem-highlight-1');
      canvas.hidden = false; poster.hidden = true;
      viewer = await createFEMViewer(canvas);
      viewer.setCase(current); if (detail) viewer.setCamera(45, 23, 3.4, [-69, -31, -141]);
      start.hidden = true; q('#fem-tools').hidden = false;
      status.textContent = 'Drag to rotate; scroll or pinch to zoom. Keyboard: arrow keys rotate, + / − zoom. Load arrows show the directions and relative magnitudes of applied forces and reactions.';
    } catch {
      canvas.hidden = true; poster.hidden = false; start.disabled = false; start.textContent = 'Retry 3D viewer';
      status.textContent = '3D is unavailable in this browser. The stress figures and video remain available.';
    }
  });
  view.addEventListener('change', setView);
  q('#fem-mesh').addEventListener('change', event => viewer?.setMesh(event.target.checked));
  q('#fem-loads').addEventListener('change', event => viewer?.setLoads(event.target.checked));
  q('#fem-reset').addEventListener('click', setView);
}
