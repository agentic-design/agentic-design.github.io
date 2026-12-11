import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const $ = selector => document.querySelector(selector);
const COLORS = { input: 0x2676b8, output: 0xde9138, transmission: 0x9fb7c8, support: 0xb8bfc5, hardware: 0x919aa4, object: 0xc78b44 };
const ROLES = {
  input: 'Input: couples the gripper’s actuation into the mechanism.',
  output: 'Output: acts on the task object or directly controls its motion.',
  transmission: 'Transmission: carries motion or force between the input and output.',
  support: 'Support: locates and constrains the moving components.',
  hardware: 'Hardware: a fastener, bearing, guide, spring, or other assembly component.',
  object: 'Task object: simplified geometry following the recorded scene motion. It stays in place in exploded views.',
};
const PHASES = {
  placed: 'Positioned', descend: 'Approach', approach: 'Approach', settle: 'Settle', lower: 'Lower',
  close: 'Squeeze', open: 'Open', lift: 'Lift', raise: 'Raise', carry: 'Carry', release: 'Release',
  crack: 'Crack threshold', grip: 'Grip', pull: 'Extract', insert: 'Insert', retreat: 'Retract',
  enter: 'Enter', catch: 'Catch', deliver: 'Deliver', latch: 'Latch', reset: 'Reset',
  reach_down: 'Extend', latched: 'Latched', pull_up: 'Retract', lift_out: 'Lift out', back_out: 'Extract',
};
const phaseLabel = phase => PHASES[phase] || phase.replace(/_/g, ' ').replace(/^(close|open)(\d+)$/, (_, action, n) => `${action === 'close' ? 'Squeeze' : 'Open'} ${n}`).replace(/^./, c => c.toUpperCase());

export async function startViewer(tasks) {
  const stage = $('#model-stage');
  const fieldset = $('#explorer-controls');
  const placeholder = $('#model-placeholder');
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setClearColor(0xf5f8fa, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const canvas = renderer.domElement;
  canvas.tabIndex = 0;
  canvas.setAttribute('role', 'img');
  canvas.setAttribute('aria-label', 'Interactive CAD mechanism. Use the adjacent controls to inspect parts and recorded poses.');
  canvas.setAttribute('aria-describedby', 'model-help');
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, 1, .1, 100000);
  camera.up.set(0, 0, 1);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x5c7182, 2.6));
  const key = new THREE.DirectionalLight(0xffffff, 3.2); key.position.set(400, -300, 650); scene.add(key);
  const fill = new THREE.DirectionalLight(0xd9eaff, 1.8); fill.position.set(-400, 300, 200); scene.add(fill);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = false;
  controls.screenSpacePanning = true;
  controls.zoomSpeed = .8;
  const loader = new GLTFLoader();
  const raycaster = new THREE.Raycaster();
  let root, data, meshes = [], selected = '', span = 200, mechanismSpan = 200, center = new THREE.Vector3();
  let request = 0, visible = true, renderQueued = false, contactView = false;

  function render() {
    if (renderQueued || !visible || document.hidden) return;
    renderQueued = true;
    requestAnimationFrame(() => {
      renderQueued = false;
      renderer.render(scene, camera);
      const callout = $('#part-callout');
      const item = meshes.find(m => m.name === selected);
      if (item && item.visible) {
        const p = item.getWorldPosition(new THREE.Vector3()).project(camera);
        const x = (p.x + 1) * stage.clientWidth / 2;
        const y = (1 - p.y) * stage.clientHeight / 2;
        callout.hidden = p.z < -1 || p.z > 1 || x < 0 || x > stage.clientWidth || y < 0 || y > stage.clientHeight;
        callout.style.left = `${Math.min(stage.clientWidth - 85, Math.max(85, x))}px`;
        callout.style.top = `${Math.max(40, y)}px`;
      } else callout.hidden = true;
    });
  }
  function resize() {
    const width = stage.clientWidth, height = stage.clientHeight;
    if (!width || !height) return;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    render();
  }
  function view(name = 'home') {
    if (!data) return;
    contactView = name === 'contact';
    if (contactView) {
      const nut = meshes.find(m => m.userData.part.name === 'Hazelnut kernel');
      controls.target.copy(nut.position);
      camera.position.copy(nut.position).add(new THREE.Vector3(35, -110, 30).divideScalar(Math.min(1, camera.aspect)));
      controls.minDistance = 12; controls.update(); appearance(); render(); return;
    }
    const direction = {
      home: data.task === 'force_amplifier' ? new THREE.Vector3(-.15, -1, .24) : new THREE.Vector3(1.5, -1, .7), front: new THREE.Vector3(1, 0, .03),
      side: new THREE.Vector3(0, -1, .03), below: new THREE.Vector3(.02, -.02, -1),
    }[name];
    // Fit the bounding sphere in the narrower viewport dimension, including mobile.
    const fov = THREE.MathUtils.degToRad(camera.fov);
    const limiting = Math.min(fov, 2 * Math.atan(Math.tan(fov / 2) * camera.aspect));
    const distance = span * .52 / Math.sin(limiting / 2);
    camera.position.copy(center).add(direction.normalize().multiplyScalar(distance));
    camera.near = Math.max(.01, span / 1000);
    camera.far = span * 100;
    camera.updateProjectionMatrix();
    controls.target.copy(center);
    controls.minDistance = span * .08;
    controls.maxDistance = span * 12;
    controls.update();
    appearance(); render();
  }
  function appearance() {
    const fade = $('#model-fade').checked;
    const hardware = $('#model-hardware').checked;
    const isolate = $('#model-isolate').checked && Boolean(selected);
    const objects = $('#model-objects').checked;
    const objectFade = $('#model-object-fade').checked;
    for (const mesh of meshes) {
      const p = mesh.userData.part;
      const chosen = mesh.name === selected;
      mesh.visible = mesh.userData.stateVisible !== false && (!isolate || chosen) && (hardware || p.role !== 'hardware' || chosen) && (!p.taskObject || objects);
      const opacity = chosen ? 1 : contactView && (p.name === 'ram' || p.role === 'hardware') ? .13 : p.taskObject ? (objectFade ? Math.min(.22, p.opacity ?? 1) : p.opacity ?? 1) : fade && p.support ? .12 : selected && !isolate ? .38 : 1;
      mesh.material.opacity = opacity;
      mesh.material.transparent = opacity < 1;
      mesh.material.depthWrite = opacity === 1;
      mesh.material.emissive.setHex(chosen ? 0x614513 : 0x000000);
      mesh.material.emissiveIntensity = chosen ? .2 : 0;
      mesh.children.forEach(edge => { edge.material.opacity = opacity * .25; });
    }
    canvas.dataset.objects = String(objects);
    canvas.dataset.objectFade = String(objectFade);
    render();
  }
  function selectPart(node) {
    selected = node;
    $('#model-part').value = node;
    $('#model-isolate').disabled = !node;
    if (!node) $('#model-isolate').checked = false;
    const item = data.parts.find(p => p.node === node);
    $('#model-part-info').textContent = item ? `${item.label}. ${ROLES[item.role]}` : 'Select a part to highlight it and see its role.';
    $('#part-callout').textContent = item?.label || '';
    canvas.dataset.selected = node;
    appearance();
  }
  function frameBounds(follow = false) {
    // Fit the current interaction, rather than all locations visited by the arm.
    // Keep the reader's orbit direction and relative zoom when scrubbing.
    const bounds = new THREE.Box3();
    for (const mesh of meshes) {
      const p = mesh.userData.part;
      if (mesh.userData.stateVisible === false || p.context || (p.taskObject && !$('#model-objects').checked)) continue;
      mesh.updateMatrixWorld(true);
      bounds.union(mesh.geometry.boundingBox.clone().applyMatrix4(mesh.matrixWorld));
    }
    const nextCenter = bounds.getCenter(new THREE.Vector3());
    const nextSpan = bounds.getSize(new THREE.Vector3()).length();
    if (contactView) {
      const nut = meshes.find(m => m.userData.part.name === 'Hazelnut kernel');
      nextCenter.copy(nut.position);
    }
    if (follow) {
      const offset = camera.position.clone().sub(controls.target).multiplyScalar(contactView ? 1 : nextSpan / span);
      camera.position.copy(nextCenter).add(offset);
      controls.target.copy(nextCenter);
    }
    center.copy(nextCenter); span = nextSpan;
    controls.minDistance = span * .08; controls.maxDistance = span * 12;
    camera.near = Math.max(.01, span / 1000); camera.far = span * 100;
    camera.updateProjectionMatrix();
    if (follow) controls.update();
  }
  function pose(follow = true) {
    if (!data) return;
    const index = Number($('#model-pose').value);
    const frame = data.frames[index];
    const explode = Number($('#model-explode').value) / 100;
    meshes.forEach((mesh, i) => {
      mesh.userData.stateVisible = frame.objectVisibility?.[mesh.name] ?? true;
      const transform = frame.transforms[i];
      mesh.position.fromArray(transform);
      mesh.quaternion.fromArray(transform, 3);
      const scale = frame.objectScales?.[mesh.name] ?? 1;
      mesh.scale.set(scale, scale, frame.scales?.[mesh.name] ?? scale);
      if (!mesh.userData.part.taskObject) mesh.position.addScaledVector(mesh.userData.explode, explode * mechanismSpan * .23);
    });
    if (selected && meshes.find(m => m.name === selected)?.userData.stateVisible === false) selectPart('');
    appearance();
    canvas.dataset.cracked = String(frame.cracked ?? false);
    canvas.dataset.visibleObjects = String(meshes.filter(m => m.userData.part.taskObject && m.visible).length);
    $('#model-pose-count').textContent = `${index + 1} / ${data.frames.length}`;
    $('#model-phase').textContent = phaseLabel(frame.phase);
    $('#model-pose').setAttribute('aria-valuetext', `Pose ${index + 1} of ${data.frames.length}: ${phaseLabel(frame.phase)}`);
    $('#model-explode-value').textContent = `${Math.round(explode * 100)}%`;
    $('#model-explode-note').textContent = explode ? 'Exploded illustration — part spacing is not physical motion.' : 'Assembled configuration';
    let phaseStart = 0;
    for (let i = 1; i <= index; i++) if (data.frames[i].phase !== data.frames[i - 1].phase) phaseStart = i;
    document.querySelectorAll('#model-phases button').forEach(button => button.setAttribute('aria-pressed', String(Number(button.dataset.frame) === phaseStart)));
    canvas.dataset.pose = String(index);
    canvas.dataset.explode = String(explode);
    frameBounds(follow === true);
    render();
  }
  function disposeModel(model) {
    model?.traverse(object => {
      object.geometry?.dispose();
      if (Array.isArray(object.material)) object.material.forEach(material => material.dispose());
      else object.material?.dispose();
    });
  }
  async function load(task) {
    const token = ++request;
    stage.setAttribute('aria-busy', 'true');
    fieldset.disabled = true;
    $('#model-loading').textContent = 'Loading CAD parts and recorded poses…';
    $('#model-title').textContent = 'Loading mechanism…';
    try {
      const [model, json] = await Promise.all([
        loader.loadAsync(`assets/models/${task}.glb`),
        fetch(`assets/models/${task}.json`).then(response => {
          if (!response.ok) throw new Error(`Model data: ${response.status}`);
          return response.json();
        }),
      ]);
      if (token !== request) { disposeModel(model.scene); return; }
      if (root) { scene.remove(root); disposeModel(root); }
      root = model.scene; data = json; selected = ''; contactView = false;
      $('[data-camera=contact]').hidden = task !== 'force_amplifier';
      meshes = data.parts.map(p => {
        const mesh = root.getObjectByName(p.node);
        if (!mesh?.isMesh) throw new Error(`Missing CAD part: ${p.node}`);
        mesh.material.dispose();
        mesh.material = new THREE.MeshStandardMaterial({ color: p.color || COLORS[p.role], roughness: .65, metalness: p.role === 'hardware' ? .45 : .06, flatShading: true, side: THREE.DoubleSide });
        mesh.userData.part = p;
        mesh.userData.explode = new THREE.Vector3();
        if (p.role !== 'hardware') {
          const edges = new THREE.LineSegments(new THREE.EdgesGeometry(mesh.geometry, 35), new THREE.LineBasicMaterial({ color: 0x263e50, transparent: true, opacity: .25 }));
          mesh.add(edges);
        }
        return mesh;
      });
      scene.add(root);
      // Bound the whole recorded sequence so later poses stay in the same view.
      const bounds = new THREE.Box3();
      data.frames.forEach(frame => meshes.forEach((mesh, i) => {
        mesh.position.fromArray(frame.transforms[i]);
        mesh.quaternion.fromArray(frame.transforms[i], 3);
        const scale = frame.objectScales?.[mesh.name] ?? 1;
        mesh.scale.set(scale, scale, frame.scales?.[mesh.name] ?? scale);
        mesh.updateMatrixWorld(true);
        mesh.geometry.computeBoundingBox();
        if (!mesh.userData.part.taskObject) bounds.union(mesh.geometry.boundingBox.clone().applyMatrix4(mesh.matrixWorld));
      }));
      center = bounds.getCenter(new THREE.Vector3());
      span = bounds.getSize(new THREE.Vector3()).length();
      mechanismSpan = span;
      meshes.forEach((mesh, i) => {
        const direction = new THREE.Vector3(...data.parts[i].center).sub(center);
        if (direction.length() < span * .03) direction.set(Math.cos(i * 2.4), Math.sin(i * 2.4), .4);
        mesh.userData.explode.copy(direction.normalize());
      });
      $('#model-task').value = task;
      $('#model-pose').max = String(data.frames.length - 1);
      // Show the long retrieval mechanism extended on first inspection.
      const firstPhase = { scissor_latch: 'latched', card_pickup: 'close', advil_cap: 'close1', rj45_unplug: 'insert' }[task];
      const initial = Math.max(0, data.frames.findIndex(frame => frame.phase === firstPhase));
      $('#model-pose').value = String(initial); $('#model-explode').value = '0';
      $('#model-isolate').checked = false; $('#model-isolate').disabled = true;
      const empty = new Option('Click a part or choose one', '');
      $('#model-part').replaceChildren(empty, ...data.parts.map(p => new Option(p.label, p.node)));
      $('#model-phases').replaceChildren();
      data.frames.forEach((frame, i) => {
        if (i && frame.phase === data.frames[i - 1].phase) return;
        const button = document.createElement('button');
        button.type = 'button'; button.dataset.frame = String(i);
        button.textContent = phaseLabel(frame.phase);
        button.addEventListener('click', () => { $('#model-pose').value = String(i); pose(); });
        $('#model-phases').append(button);
      });
      const label = tasks.find(item => item.id === task).short;
      const partCount = data.parts.filter(p => !p.taskObject).length;
      $('#model-title').textContent = `${label} · mechanism and task objects`;
      $('#model-object-note').textContent = data.objectNote;
      canvas.setAttribute('aria-label', `${label} mechanism and task objects: rotatable 3D CAD with ${partCount} mechanism parts.`);
      canvas.dataset.objectCount = String(data.parts.filter(p => p.taskObject).length);
      canvas.dataset.model = task;
      $('#model-video-link').href = `#task-${task}`;
      placeholder.hidden = true;
      fieldset.disabled = false;
      document.querySelectorAll('[data-camera]').forEach(button => { button.disabled = false; });
      pose(false); selectPart(''); resize(); view();
    } catch (error) {
      $('#model-title').textContent = 'Could not load this mechanism';
      if (root) fieldset.disabled = false;
      throw error;
    } finally { stage.setAttribute('aria-busy', 'false'); }
  }

  tasks.forEach(task => $('#model-task').append(new Option(task.short, task.id)));
  stage.append(canvas);
  try { await load('force_amplifier'); }
  catch (error) { renderer.dispose(); controls.dispose(); canvas.remove(); $('#model-task').replaceChildren(); throw error; }
  controls.addEventListener('change', render);
  const resizeObserver = new ResizeObserver(resize); resizeObserver.observe(stage);
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; if (visible) render(); }).observe(stage);
  document.addEventListener('visibilitychange', render);
  $('#model-task').addEventListener('change', event => {
    load(event.target.value).catch(() => { $('#model-part-info').textContent = 'Could not load this mechanism. Choose another task or try again.'; });
  });
  $('#model-pose').addEventListener('input', () => pose());
  $('#model-explode').addEventListener('input', () => pose());
  ['#model-fade', '#model-hardware', '#model-isolate'].forEach(id => $(id).addEventListener('change', appearance));
  $('#model-objects').addEventListener('change', () => {
    if (!$('#model-objects').checked && data.parts.find(p => p.node === selected)?.taskObject) selectPart('');
    appearance(); frameBounds(true); render();
  });
  $('#model-object-fade').addEventListener('change', appearance);
  $('#model-part').addEventListener('change', event => selectPart(event.target.value));
  document.querySelectorAll('[data-camera]').forEach(button => button.addEventListener('click', () => view(button.dataset.camera)));
  let pointerStart;
  canvas.addEventListener('pointerdown', event => { pointerStart = [event.clientX, event.clientY]; });
  canvas.addEventListener('pointerup', event => {
    if (!pointerStart || Math.hypot(event.clientX - pointerStart[0], event.clientY - pointerStart[1]) > 5) return;
    const rect = canvas.getBoundingClientRect();
    raycaster.setFromCamera(new THREE.Vector2((event.clientX - rect.left) / rect.width * 2 - 1, -(event.clientY - rect.top) / rect.height * 2 + 1), camera);
    // Ignore ghosted supports when picking so the revealed transmission can be selected.
    const hits = raycaster.intersectObjects(meshes.filter(mesh => mesh.visible && mesh.material.opacity >= .3), false);
    selectPart(hits[0]?.object.name || '');
  });
  canvas.addEventListener('keydown', event => {
    const offset = camera.position.clone().sub(controls.target);
    if (event.key === '+' || event.key === '=') offset.multiplyScalar(.85);
    else if (event.key === '-') offset.multiplyScalar(1.15);
    else if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') offset.applyAxisAngle(camera.up, event.key === 'ArrowLeft' ? .15 : -.15);
    else if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
      const axis = offset.clone().cross(camera.up).normalize();
      offset.applyAxisAngle(axis, event.key === 'ArrowUp' ? .15 : -.15);
    } else return;
    event.preventDefault(); camera.position.copy(controls.target).add(offset); controls.update(); render();
  });
}
