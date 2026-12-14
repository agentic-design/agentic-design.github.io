const comparisons = {
  tank: {
    title: 'Water retrieval', scores: [0, 8, 21], labels: ['Stock fingers', 'Early latched design', 'Revised latched design'],
    description: 'The extension mechanism reaches into the tank while the gripper carriages remain above water. In this placement, stock fingers cannot reach the commanded approach pose; the early latched design leaves the cube in the tank, while the revised latched design delivers it to the tray.',
    change: 'Both water-retrieval benchmark designs include a latch. The revision combines a later linkage design with revised approach, actuation, and lifting parameters. It also permits two retries; the selected successful replay does not use that branch.',
  },
  card: {
    title: 'Card pickup and placement', scores: [0, 20, 37], labels: ['Stock fingers', 'Initial design', 'Evaluated revision'],
    description: 'A slider-crank fingernail mechanism sweeps under the card and tips it into a grasp. The video shows stock fingers leaving the card on the mat and the evaluated revision picking it up and seating it in the holder.',
    change: 'The initial design scored 20/40 but predates fabrication CAD, so it is omitted from the video. The evaluated revision has a 49-part CAD assembly and revised approach, closure, and placement parameters.',
  },
};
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
  const comparisonsButtons = [...document.querySelectorAll('[data-comparison]')];
  let current = 'tank';
  const selectComparison = button => {
    const id = button.dataset.comparison;
    if (id === current) return;
    current = id;
    const item = comparisons[id]; const video = $('#iteration-video');
    video.pause(); video.poster = `assets/iterations/${id}-cad-comparison.webp`;
    video.dataset.src = `assets/iterations/${id}-cad-comparison.mp4`; video.src = video.dataset.src; video.load();
    video.setAttribute('aria-label', `${item.title}: ${id === 'card' ? 'stock fingers and evaluated revision' : 'stock fingers, early latched design, and revised latched design'}, complete CAD at twice real time`);
    $('#iteration-title').textContent = item.title; $('#iteration-description').textContent = item.description; $('#iteration-change').textContent = item.change;
    comparisonsButtons.forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    document.querySelectorAll('[data-iteration-label]').forEach((e,i) => { e.textContent = item.labels[i]; });
    document.querySelectorAll('[data-iteration-score]').forEach((e,i) => { e.textContent = `${item.scores[i]} / 40`; });
    document.querySelectorAll('[data-iteration-download]').forEach(link => { link.href = `assets/iterations/${id}-cad-comparison.${link.dataset.iterationDownload}`; });
  };
  comparisonsButtons.forEach(button => button.addEventListener('click', () => selectComparison(button)));
  keyboardGroup(comparisonsButtons, selectComparison);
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
