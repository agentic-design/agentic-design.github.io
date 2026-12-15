import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

export async function createFEMViewer(canvas, { base = 'assets/verification/fem/' } = {}) {
  const [meta, buffer] = await Promise.all([
    fetch(`${base}data.json`).then(r => { if (!r.ok) throw Error('FEM data unavailable'); return r.json(); }),
    fetch(`${base}fields.bin`).then(r => { if (!r.ok) throw Error('FEM fields unavailable'); return r.arrayBuffer(); })
  ]);
  const array = key => { const a = meta.arrays[key]; return new (a.type === 'uint32' ? Uint32Array : Float32Array)(buffer, a.offset, a.length); };
  const positions = array('points');
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions.slice(), 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(positions.length), 3));
  geometry.setIndex(new THREE.BufferAttribute(array('triangles'), 1));
  geometry.computeBoundingBox();
  const center = geometry.boundingBox.getCenter(new THREE.Vector3());
  const span = geometry.boundingBox.getSize(new THREE.Vector3()).length();
  const scene = new THREE.Scene(); scene.background = new THREE.Color('#f5f7f8');
  const camera = new THREE.OrthographicCamera(-span, span, span, -span, .01, 10000); camera.up.set(0, 0, 1);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.outputColorSpace = THREE.SRGBColorSpace;
  const controls = new OrbitControls(camera, canvas); controls.enableDamping = false; controls.target.copy(center);
  const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide })); scene.add(mesh);
  const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geometry, 28), new THREE.LineBasicMaterial({ color: '#1f3547', transparent: true, opacity: .22 })); scene.add(edges);
  const ghost = new THREE.LineSegments(new THREE.EdgesGeometry(geometry, 28), new THREE.LineBasicMaterial({ color: '#526a7c', transparent: true, opacity: .32 })); ghost.visible = false; scene.add(ghost);
  const wire = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ color: '#152d42', wireframe: true, transparent: true, opacity: .2, depthWrite: false })); wire.visible = false; scene.add(wire);
  const context = new THREE.Group();
  for (const p of meta.context) {
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(array(p.v), 3)); g.setIndex(new THREE.BufferAttribute(array(p.f), 1)); g.computeVertexNormals();
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: p.name === meta.part ? '#2874ad' : '#bac7ce', roughness: .65 })); context.add(m);
  }
  context.visible = false; scene.add(context);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x65727c, 2.5));
  const light = new THREE.DirectionalLight(0xffffff, 2); light.position.set(-100, -150, 250); scene.add(light);
  const arrows = new THREE.Group(); scene.add(arrows); arrows.visible = false;
  let caseName = 'task', mode = 'stress', deformation = 0, showMesh = false, showLoads = false;
  let viewSpan = span * .83;
  function render() { renderer.render(scene, camera); }
  function resize() {
    const width = canvas.clientWidth || 1200, height = canvas.clientHeight || 850, aspect = width / height;
    renderer.setSize(width, height, false); camera.left = -viewSpan * aspect / 2; camera.right = viewSpan * aspect / 2; camera.top = viewSpan / 2; camera.bottom = -viewSpan / 2; camera.updateProjectionMatrix(); render();
  }
  function setCamera(az = 45, el = 23, zoom = 1, target = center.toArray()) {
    const a = THREE.MathUtils.degToRad(az), e = THREE.MathUtils.degToRad(el);
    controls.target.fromArray(target); camera.position.copy(controls.target).add(new THREE.Vector3(Math.cos(a) * Math.cos(e), Math.sin(a) * Math.cos(e), Math.sin(e)).multiplyScalar(span * 3)); camera.zoom = zoom; camera.updateProjectionMatrix(); controls.update(); render();
  }
  function update() {
    const stress = array(`${caseName}_stress`), displacement = array(`${caseName}_displacement`), pos = geometry.attributes.position.array, colors = geometry.attributes.color.array;
    const scale = mode === 'deformation' ? deformation : 0;
    const color = new THREE.Color();
    for (let i = 0; i < stress.length; i++) {
      const t = Math.max(0, Math.min(1, Math.log(Math.max(.1, stress[i]) / .1) / Math.log(300)));
      const rgb = meta.palette[Math.round(t * 255)]; color.setRGB(...rgb, THREE.SRGBColorSpace);
      for (let j = 0; j < 3; j++) { pos[i * 3 + j] = positions[i * 3 + j] + displacement[i * 3 + j] * scale; colors[i * 3 + j] = [color.r, color.g, color.b][j]; }
    }
    geometry.attributes.position.needsUpdate = true; geometry.attributes.color.needsUpdate = true;
    edges.geometry.dispose(); edges.geometry = new THREE.EdgesGeometry(geometry, 28);
    mesh.visible = edges.visible = mode !== 'assembly'; context.visible = mode === 'assembly'; wire.visible = showMesh && mesh.visible; ghost.visible = mode === 'deformation' && scale > 0;
    while (arrows.children.length) { const arrow = arrows.children[0]; arrows.remove(arrow); arrow.line.geometry.dispose(); arrow.cone.geometry.dispose(); arrow.line.material.dispose(); arrow.cone.material.dispose(); }
    const loads = array(`${caseName}_loads`);
    for (let i = 0; i < loads.length; i += 6) {
      const force = new THREE.Vector3(...loads.slice(i + 3, i + 6)), magnitude = force.length(); if (magnitude < 1) continue;
      const point = new THREE.Vector3(...loads.slice(i, i + 3)), length = Math.min(28, magnitude * 3); force.normalize();
      arrows.add(new THREE.ArrowHelper(force, point.addScaledVector(force, -length), length, 0x232f3e, 4, 2));
    }
    arrows.visible = showLoads && mode !== 'assembly'; render();
  }
  const observer = new ResizeObserver(resize); observer.observe(canvas);
  controls.addEventListener('change', render);
  canvas.addEventListener('keydown', event => {
    const d = camera.position.clone().sub(controls.target);
    if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') d.applyAxisAngle(camera.up, event.key === 'ArrowLeft' ? .12 : -.12);
    else if (event.key === 'ArrowUp' || event.key === 'ArrowDown') d.applyAxisAngle(d.clone().cross(camera.up).normalize(), event.key === 'ArrowUp' ? .12 : -.12);
    else if (event.key === '+' || event.key === '=') camera.zoom = Math.min(5, camera.zoom * 1.15);
    else if (event.key === '-') camera.zoom = Math.max(.4, camera.zoom / 1.15);
    else return;
    event.preventDefault(); camera.position.copy(controls.target).add(d); camera.updateProjectionMatrix(); controls.update(); render();
  });
  update(); resize(); setCamera();
  return { meta, setCamera, render, setCase(value) { caseName = value; update(); }, setView(value) { mode = value; if (value === 'assembly') { const box = new THREE.Box3().setFromObject(context); viewSpan = box.getSize(new THREE.Vector3()).length() * .75; setCamera(130, 23, 1, box.getCenter(new THREE.Vector3()).toArray()); } else { viewSpan = span * .83; setCamera(); } resize(); update(); }, setDeformation(value) { deformation = value; update(); }, setMesh(value) { showMesh = value; update(); }, setLoads(value) { showLoads = value; update(); } };
}
