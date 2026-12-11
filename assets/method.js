// Explanations adapt Figure 1 and §IV of manuscript version (16).
const stages = {
  task: {
    label: '1 / 8 · Inputs', title: 'Specify the task and its environment',
    body: 'AGCCD receives a natural language instruction, object and environment models, a distribution of initial configurations, and success criteria. The robot arm, gripper base, workspace, and sensors are fixed.',
    example: 'Retrieve an object from the bottom of a water tank while keeping the original gripper and its electronics above the water.',
    image: 'assets/posters/scissor_latch.webp', alt: 'Simulated robot and water tank for the retrieval task', caption: 'Retrieval task environment · simulation',
    href: '#task-scissor_latch', link: 'View the retrieval task',
  },
  program: {
    label: '2 / 8 · Manipulation strategy', title: 'Express the intended interactions',
    body: 'A motion program specifies arm motion, gripper actuation, desired mechanism motions and forces, and contact events. It describes what each phase must accomplish before the mechanism and control code are synthesized.',
    example: 'Enter the tank, catch the object, raise it, and deliver it. The mechanism supplies reach and retention; the arm supplies approach and transport.',
    video: 'scissor_latch', alt: 'Recorded retrieval sequence in simulation', caption: 'Recorded task rollout · simulation · 4× playback',
    href: '#task-scissor_latch', link: 'View the full task and close-up',
  },
  design: {
    label: '3 / 8 · Mechanical design', title: 'Synthesize the underactuated mechanism',
    body: 'The agent composes parametric mechanisms and reusable CAD components to produce the motions, forces, and contacts specified by the motion program.',
    example: 'A scissor linkage extends reach; a latch, jaws, and spring provide object capture and retention. The sequence shown illustrates the component assembly.',
    video: 'assembly', alt: 'Illustrated assembly of the retrieval mechanism', caption: 'Component assembly illustration',
    href: '#explore', link: 'Inspect the interactive CAD models',
  },
  control: {
    label: '4 / 8 · Controller synthesis', title: 'Generate executable, closed-loop control',
    body: 'The controller is a directed graph of robot skills. Nodes issue arm and gripper commands or acquire observations; conditional edges choose subsequent actions, including retries and recovery.',
    example: 'Figure 1 summarizes the retrieval actions as enter → catch → raise → deliver, with replanning after an entry failure. The detailed control graph shown here is the paper’s padlock example.',
    image: 'assets/images/controller.webp', alt: 'Paper control graph for padlock unlocking, with observation checks and recovery branches', caption: 'Padlock control graph · Figure 3 from the paper',
    href: 'assets/images/controller.webp', link: 'Open the control graph at full resolution',
  },
  tools: {
    label: '5 / 8 · Shared design resources', title: 'Check the proposed mechanism',
    body: 'The design harness provides 28 parametric mechanisms and reusable CAD components. Verification checks kinematics, joint realization, geometric interference, assembly feasibility, and structural strength under task and jam loads.',
    example: 'The scissor linkage, latch, jaws, and spring must be physically realizable as an assembly. The paper reports that the retrieval design still exceeds PLA strength by 13% under jam loads.',
    image: 'assets/images/stress.webp', alt: 'Peak stress before and after finite-element feedback for the six mechanisms', caption: 'Structural feedback across the six tasks · paper results',
    href: '#library', link: 'Explore the parametric mechanism library',
  },
  simulation: {
    label: '6 / 8 · Joint evaluation', title: 'Execute the mechanism and controller together',
    body: 'Physics simulation evaluates how the proposed mechanism behaves under its controller. Execution traces and mechanical loads provide evidence for diagnosing failures and checking the design.',
    example: 'The retrieval rollout shows the scissor linkage extending, the jaws capturing the object, and the mechanism retracting. The close-up makes the surrounding geometry translucent.',
    video: 'scissor_latch-detail', alt: 'Translucent close-up of the retrieval mechanism during simulated execution', caption: 'Mechanism close-up · simulation · 4× playback',
    href: '#task-scissor_latch', link: 'Compare the task and mechanism views',
  },
  diagnosis: {
    label: '7 / 8 · Revision feedback', title: 'Identify the earliest failed interaction',
    body: 'The agent compares execution with the motion program, tests candidate causes through targeted modifications, and repeats simulation. Mechanical, controller, strategy, and observability limitations lead to different revisions.',
    example: 'The entry failure illustrated in Figure 1 prompts motion replanning. More generally, revisions can change the mechanism, controller, or motion program; both design and code may need to change together.',
    image: 'assets/images/overview.webp', alt: 'Original paper overview showing the retrieval entry failure and revision of the controller', caption: 'Failure and revision example · original Figure 1',
    href: '#failure-tracing', link: 'Read the four failure categories',
  },
  physical: {
    label: '8 / 8 · Physical demonstration', title: 'Fabricate and operate the prototype',
    body: 'The synthesized retrieval mechanism is fabricated and mounted on a physical robot. This provides a demonstration of the mechanism’s motion and object handling outside simulation.',
    example: 'The prototype extends, captures an object, and retracts on a dry tabletop. The physical demonstration shown here is not an underwater trial.',
    video: 'hardware', alt: 'Physical retrieval prototype handling an object on a dry tabletop', caption: 'Physical robot · dry tabletop · 2× playback',
    href: '#hardware', link: 'View the physical prototype section',
  },
};

export function setupMethodFigure(onMediaChange) {
  const figure = document.querySelector('#method-figure');
  const buttons = [...figure.querySelectorAll('[data-method]')];
  const get = id => figure.querySelector(`#method-${id}`);
  function select(button) {
    const key = button.dataset.method;
    const stage = stages[key];
    buttons.forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    figure.querySelectorAll('[data-connects]').forEach(edge => {
      edge.classList.toggle('is-active', edge.dataset.connects.split(' ').includes(key));
    });
    get('detail-label').textContent = stage.label;
    get('detail-title').textContent = stage.title;
    get('detail-body').textContent = stage.body;
    const lead = document.createElement('strong');
    lead.textContent = 'Retrieval example. ';
    get('detail-example').replaceChildren(lead, stage.example);
    get('detail-link').href = stage.href;
    get('detail-link').textContent = `${stage.link} ↗`;
    get('media-caption').textContent = stage.caption;
    const video = get('video');
    const image = get('detail-image');
    video.hidden = !stage.video;
    image.hidden = Boolean(stage.video);
    if (stage.video) video.setAttribute('aria-label', stage.alt);
    else { image.src = stage.image; image.alt = stage.alt; }
    onMediaChange(stage.video || null);
  }
  buttons.forEach(button => button.addEventListener('click', () => {
    select(button);
    if (window.matchMedia('(max-width: 850px)').matches) {
      get('detail').scrollIntoView({ behavior: 'instant', block: 'start' });
    }
  }));
  figure.querySelector('.method-diagram').addEventListener('keydown', event => {
    const index = buttons.indexOf(document.activeElement);
    if (index < 0) return;
    let next;
    if (['ArrowRight', 'ArrowDown'].includes(event.key)) next = (index + 1) % buttons.length;
    else if (['ArrowLeft', 'ArrowUp'].includes(event.key)) next = (index - 1 + buttons.length) % buttons.length;
    else if (event.key === 'Home') next = 0;
    else if (event.key === 'End') next = buttons.length - 1;
    else return;
    event.preventDefault(); buttons[next].focus(); select(buttons[next]);
  });
  figure.querySelectorAll('[data-connects]').forEach(edge => {
    edge.classList.toggle('is-active', edge.dataset.connects.split(' ').includes('design'));
  });
}
