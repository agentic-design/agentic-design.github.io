const $ = selector => document.querySelector(selector);
function keyboardGroup(buttons, select) {
  buttons.forEach((button, i) => button.addEventListener('keydown', event => {
    let next;
    if (event.key === 'ArrowRight') next = (i + 1) % buttons.length;
    if (event.key === 'ArrowLeft') next = (i + buttons.length - 1) % buttons.length;
    if (event.key === 'Home') next = 0;
    if (event.key === 'End') next = buttons.length - 1;
    if (next === undefined) return;
    event.preventDefault(); buttons[next].focus(); select(buttons[next]);
  }));
}
export function setupIterations() {
  const tabs = [...document.querySelectorAll('[data-optimization-tab]')];
  const selectTab = selected => {
    tabs.forEach(tab => {
      const active = tab === selected;
      const panel = document.getElementById(tab.getAttribute('aria-controls'));
      tab.setAttribute('aria-selected', String(active)); tab.tabIndex = active ? 0 : -1;
      if (!active) panel.querySelectorAll('video').forEach(video => video.pause());
      panel.hidden = !active;
    });
  };
  tabs.forEach(tab => tab.addEventListener('click', () => selectTab(tab)));
  keyboardGroup(tabs, selectTab);

  const buttons = [...document.querySelectorAll('[data-recovery-step]')];
  buttons.forEach(button => { button.disabled = true; }); $('#recovery-step').disabled = true;
  fetch('assets/iterations/recovery.json').then(response => {
    if (!response.ok) throw new Error('Recovery data unavailable'); return response.json();
  }).then(({steps}) => {
    function select(index) {
      const step = steps[index]; $('#recovery-image').src = `assets/iterations/${step.image}`;
      $('#recovery-image').alt = `${step.title}. ${step.description} Cube rise: ${step.cube_raised_mm.toFixed(1)} mm.`;
      $('#recovery-full').href = `assets/iterations/recovery-${index+1}.png`;
      $('#recovery-number').textContent = `${String(index+1).padStart(2,'0')} / 07`;
      $('#recovery-step-title').textContent = step.title; $('#recovery-description').textContent = step.description;
      $('#recovery-time').textContent = `${step.time_s.toFixed(2)} s`; $('#recovery-height').textContent = `${step.cube_raised_mm.toFixed(1)} mm`;
      $('#recovery-step').value = index; $('#recovery-step').setAttribute('aria-valuetext', `${index+1} of 7: ${step.title}`);
      buttons.forEach((button,i) => button.setAttribute('aria-pressed', String(i === index)));
      document.querySelectorAll('[data-recovery-node]').forEach(node => node.classList.toggle('active', node.dataset.recoveryNode === step.node));
      document.querySelectorAll('[data-recovery-edge]').forEach(edge => edge.classList.toggle('active', ({empty: [2,3], retry: [3,4], caught: [5,6]})[edge.dataset.recoveryEdge].includes(index)));
      $('#recovery-graph-desc').textContent = `Enter, catch, then raise and check. An empty grasp goes to retry and back to catch. A caught cube goes to deliver. Current node: ${step.node}. ${step.description}`;
    }
    buttons.forEach((button,index) => { button.disabled = false; button.addEventListener('click', () => select(index)); });
    keyboardGroup(buttons, button => select(Number(button.dataset.recoveryStep)));
    $('#recovery-step').disabled = false; $('#recovery-step').addEventListener('input', event => select(Number(event.target.value)));
    select(2);
  }).catch(() => { $('#recovery-description').textContent = 'Interactive steps could not load. The recovery video and source files below remain available.'; });
}
