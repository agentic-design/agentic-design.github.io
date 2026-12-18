# AGCCD project website

Static academic project page for **AGCCD: Agentic Gripper and Controller Co-Design with Causal Failure Tracing**. [Project website](https://agentic-design.github.io/) · [arXiv:2612.23116](https://arxiv.org/abs/2612.23116)

## Preview

```sh
python3 -m http.server 8000
```

Open http://localhost:8000. To test seeking in videos, use a server with HTTP byte-range support like GitHub Pages. For example, run `npx serve@14 -l 8000` in place of the Python preview server. The checked-in site needs no installation or build step to serve. There are no analytics or third-party runtime requests. Inter and Patrick Hand are self-hosted under their included SIL Open Font Licenses.

## Publish

Push to `main`. `.github/workflows/pages.yml` uploads the static assets and deploys to GitHub Pages. This public repository uses **Settings → Pages → Build and deployment → Source → GitHub Actions**.

## Content

- `index.html`: title, authors, method, results, publication links, and citation.
- `assets/data.js`: six task explanations and the 28-mechanism catalogue.
- `assets/app.js`: task and viewpoint selection, mechanism filtering, accessible keyboard navigation, citation copy, and playback management.
- `assets/style.css`: responsive layout and locally served variable font.
- `assets/method.js` and `assets/method.css`: interactive Figure 1, stage explanations, media selection, and responsive diagram styling.
- `src/mechanism-viewer.js`: the interactive 3D viewer source; bundled locally with Three.js into `assets/mechanism-viewer.js`.
- `assets/models/`: six GLB assemblies, recorded per-part poses, and source provenance.
- `assets/paper/agccd.pdf`: supplied manuscript `_RSS_2027__Agentic_Design (16).pdf`.
- `assets/media-manifest.json`: the original 45 clips, source paths and SHA-256 hashes, rendering notes, sizes, and codec metadata.

The opening video follows the padlock mechanism from below and links to the full simulation. Author links point to personal sites and to the [AUTOLAB-listed profile](https://autolab.berkeley.edu/people) for Anton Kourakin. The page leads from a short overview and the full abstract to six simulated tasks, a dry-tabletop demonstration of the physical prototype and paired comparisons. The method, revisions and mechanical checks explain how the designs evolved. Preliminary results precede the 3D models, mechanism library and citation.

Task selection draws on [VABAR](https://berkeleyautomation.github.io/vabar-website/). The footer uses the unmodified [UC Berkeley wordmark](https://brand.berkeley.edu/wp-content/themes/gallantry/dist/imgs/logo-uc-berkeley.svg). The header credits the lab with the [official AUTOLAB logo](https://autolab.berkeley.edu/assets/header/logo.svg). Figure 1’s hand-lettered labels, grouped stages, and forward/feedback arrows draw visual inspiration from [Agentic Robotics, Figure 2](https://berkeleyautomation.github.io/agentic-robotics/). Its diagram and code are original; its content adapts AGCCD manuscript version (16), Figure 1 and §IV.

## Interactive method figure

The eight selectable stages explain task inputs, the motion program, mechanism design, controller synthesis, the shared design harness, simulated execution, causal failure tracing, and the physical prototype. Selecting a stage updates the supporting explanation and an existing paper figure or recorded clip. The figure shares the site's lazy playback, pause, and reduced-motion handling. Tab / Enter and arrow keys work alongside pointer input. On smaller screens, the diagram becomes a two-column stage selector; selecting a stage opens its explanation, with a link back to the stages.

The original paper figure remains linked below the interactive adaptation. The controller detail explicitly identifies the padlock graph as a different task example; the physical clip is labeled as a dry-tabletop demonstration. The website diagram illustrates the method and does not run the agent or physics simulation.

## Paper and citation

The preprint record is [arXiv:2612.23116](https://arxiv.org/abs/2612.23116), first submitted December 14, 2026. The local PDF is the supplied manuscript. The citation in `index.html` follows the [arXiv BibTeX export](https://arxiv.org/bibtex/2612.23116) with braces to preserve the capitalization of AGCCD. Both the copy button and the downloadable `.bib` use the text of `#bibtex`.

When updating the paper, check the scholarly metadata, links, abstract and BibTeX in `index.html` together. Verify results, figure crops, captions and qualification limits against the new manuscript before publishing.

## Rebuilding the videos and figures

Requires Python, `ffmpeg`/`ffprobe`, Pillow, and PyMuPDF. Run against the original research workspace:

```sh
python scripts/build_media.py \
  --source /path/to/dexdesigner-dev \
  --paper '/path/to/_RSS_2027__Agentic_Design (16).pdf'
```

The script encodes existing recorded rollouts, close-ups, the prototype demo, and mechanism GIFs as H.264/yuv420p MP4 with faststart, generates WebP posters, copies the manuscript, and crops the four figures from that exact PDF. **Crop coordinates are specific to manuscript version (16)** and must be reviewed for subsequent versions. The source videos must already exist in `outputs/talk/`; this script does not re-run physics or produce new experimental evidence.

Videos load as their section enters view, pause offscreen and in background tabs, and respect reduced-motion and data-saver preferences. A global pause button and native controls remain available. All library clips are available through the mechanism selector; they are not downloaded together.

## Interactive mechanism viewer

The **Interactive mechanism models** section lets readers orbit, zoom, choose front/side/underside cameras, scrub recorded poses, jump between phases, spread parts apart, fade supports, hide fasteners, and click or select individual parts to identify or isolate them. Five mechanisms use the frozen CAD and matching recordings from the paper’s render pipeline. The nutcracker uses the revised research CAD with a tapered steel contact tip and a new nominal recording; it replaces the former broad-jaw model. It is a geometry/pose explorer, not a browser physics simulation. The retrieval spring follows the recorded barrel and rod seats, with its visible length changing between them. Other springs and flexible-finger bending remain rigid approximations; exploded offsets are solely a viewing aid. The robot arm is omitted.

Task objects are visible by default: the bottle and cap, padlock, card and holder, hazelnut, Ethernet plug and neighboring ports, and retrieval cube with tank outline and water level. **Show task objects** and **See through task objects** control their visibility. Objects can be selected and isolated; they never receive exploded offsets. The camera follows the current mechanism/object bounds while preserving the reader's orbit direction and relative zoom. Context fixtures are excluded from camera fitting so they do not shrink the mechanism unnecessarily.

`scripts/task_objects.py` exports simplified geometry using task-model dimensions and the frozen scene recordings. Object poses are interpolated at the mechanism snapshot steps (clamped to the first/last recording when needed) and transformed into the gripper frame. Static fixtures remain fixed in world coordinates. Cap and bottle poses are independent, so removal leaves the bottle behind. At the nut’s recorded failure threshold, the intact shell is replaced by a kernel and two jagged hollow shell pieces. The shell pieces separate illustratively; their trajectories are not fracture physics. Reverse scrubbing restores the intact shell. The short Ethernet cable is a rigid illustration attached to the recorded plug. Geometry/recording source hashes are included in the model manifest.

Three.js and the selected model load only after **Load 3D model** is clicked. Rendering happens on interaction instead of continuously. Keyboard controls and a part dropdown provide alternatives to pointer selection; videos remain available if WebGL cannot initialize.

To change and rebuild the viewer:

```sh
npm ci
npm run build:viewer
```

Commit the generated bundle along with the source. The deploy workflow serves the bundle directly. The Three.js MIT license is in `assets/models/THREE-LICENSE.txt`.

To re-export the 3D assets using the research Python environment (NumPy, SciPy, trimesh):

```sh
python scripts/export_models.py --source /path/to/dexdesigner-dev
python scripts/check_spring.py --source /path/to/dexdesigner-dev
python scripts/check_objects.py --source /path/to/dexdesigner-dev
```

The exporter reads trusted local `outputs/figures_work/frozen/` files, with the nutcracker override at `outputs/website_model_revisions/nut_tip/`. Recreate that override from the research repository root with `PYTHONPATH=. .venv/bin/python website/scripts/record_nut_revision.py` before exporting. This exports the current CAD and captures a new CPU nominal task run together. It keeps CAD and poses from the same frozen version, emits only chronological task snapshots (not appended peak-summary states), and records source hashes in `assets/models/manifest.json`.

## Scientific media notes

- Six full task rollouts and six translucent mechanism close-ups are recorded simulations; speed badges are preserved (1×–4×).
- Two additional underside views expose the padlock and nut mechanisms.
- The hardware video shows the physical retrieval mechanism on a **dry tabletop**, at 2× speed, not an underwater trial.
- The build clip is a component assembly illustration, not autonomous robot assembly.
- Nut shell separation is illustrative, not simulated fracture. The cable fall after release is a separate visualization; the task model constrains the connector to a guide.
- 28 annotated mechanism animations originate in the mechanism library.
- Figures and numerical results come from the supplied manuscript. Results remain labeled preliminary; the tank design's 13% overload under jam conditions is stated.

Research assets are provided as project supplementary material. This repository does not declare a new license over the paper or media.

## Padlock highlight

The 10-second muted loop on the front page interpolates the 44 sampled poses of the padlock task. It uses the same [CAD meshes](assets/models/padlock_key.glb) and [part poses](assets/models/padlock_key.json) as the interactive viewer. The camera moves underneath the gripper and fades the housing to reveal the key, pin and helical groove. Playback is retimed for inspection, with linear position interpolation and spherical interpolation of rotations. Timing in this clip cannot be used to measure task throughput.

The colors, cutaway and four visible spring coils are illustrative. Coil pitch follows the relative motion of the attachment parts using the archived cylindrical envelopes. The lock and shackle retain the viewer’s simplified geometry. The clip adds no new simulation or experimental results.

Run `python scripts/render_padlock_highlight.py` from the site checkout to rebuild `assets/videos/padlock-highlight.mp4` and `assets/posters/padlock-highlight.webp`. Rendering uses Python 3.11, bpy 4.5.3, NumPy 1.26 and ffmpeg with libx264 and libwebp. Set chapter times in the `data-start` attributes in `index.html` if you change the camera path. The local pause button and the site-wide motion control both work with the highlight. With reduced motion or data saver enabled, only the poster loads until a reader interacts.

## Overview video

Run `python scripts/build_hero.py` to rebuild the 24-second, silent overview montage from the six existing task videos. Source cut points are in `assets/hero-manifest.json`. The overview plays on request in a dialog. The video download next to the citation retains the original simultaneous six-task view.

The narrow-tip revision reached 400.19 N in its nominal run, with a 35 N servo cap, no post-crack kernel squeeze, and the kernel remaining on the table. This is a single simulated run, separate from the paper’s reported evaluation; revised FEM and physical validation are not included. Parts, coverage, connectivity, hardware, free/task collision checks, assembly, and masses passed; this is not a full strength gate. The **Contact detail** camera fades surrounding mechanism parts to reveal the tip and shell. The research CAD exports are in `outputs/website_model_revisions/nut_tip/cad/`.

## Verification highlights

The **Mechanical verification** section features four accessible tabs, with FEM selected initially instead of the former fourteen-check gallery:

- **Finite-element analysis:** the card-pickup floating carriage under the saved lifting and jam load cases, freshly recomputed without overwriting research outputs. Task / jam averaged von Mises peaks: 17.11 / 18.91 MPa; maximum displacements: 0.022 / 0.025 mm. Two mesh levels converge with 1.7% change. Both views use the same logarithmic 0.1–30 MPa scale. The default surface is undeformed; the optional ×200 deformation view has an undeformed outline. The interactive viewer also provides a pin-bore close-up, mesh overlay, load arrows, and full CAD assembly context. This is a selected-component analysis, separate from the paper evaluation and any full-design strength gate.
- **Motion & clearance:** the complete 29-part revised narrow-tip nutcracker, bound to its recorded body poses. The saved report checks 13 free-sweep and 137 task configurations (8,180 part pairs, no overlaps above 1 mm³). The rendered shell separation illustrates the recorded crack threshold, not fracture physics.
- **Assembly access:** the actual nine-part key-turner bench subassembly at shaft insertion. The front candidate is blocked; the shaft enters from the rear. The retaining clip and collar belong to the subsequent assembly operations. This is prescribed CAD motion illustrating the saved insertion probe.
- **Guide constraints:** the actual six-part Ethernet-gripper slide detail, moving between its audited ±8 mm limits. The report records four constrained transverse sides, no loose DOFs, and 16.64 / 16.55 mm engagement at the two limits. This is prescribed motion, not a new task rollout.

The three geometric examples have manually controlled videos and expandable two-view figures. FEM opens with a stress figure, task/jam selectors, and a close-up button; its 3D module and 1.3 MB field/CAD buffer load only when requested. The FEM video and comparison figure are expandable. Switching tabs pauses outgoing video; arrow keys and Home/End select tabs. Source records include exact input hashes and rendering scope. Earlier figures remain archived under `assets/verification/` but are no longer featured.

The FEM export retains numerical nodal stresses and displacements from `fem.analyse_part`, with the real tetrahedral boundary mesh and actual CAD context. Colors use the same `turbo` palette and logarithmic normalization in browser, figures, and video. Values below 0.1 MPa use the lowest color. Displayed peak metrics use the solver’s 0.3 mm critical-distance averaging, while surface colors use nodal values (unclipped maxima 23.88 / 26.65 MPa). The 12-second video shows task and jam fields, then varies deformation magnification from ×0 to ×200 while retaining the full jam stress field. It is a visualization of static solutions, not a transient simulation. These fields use inertia relief with a numerical 3–2–1 hold, not an invented physical clamp.

FEM reproduction (research root unless indicated):

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 .venv/bin/python website/scripts/prepare_fem_highlight.py
.venv/bin/python website/scripts/export_fem_viewer.py
npm --prefix website run build:fem
# Serve website/ at 127.0.0.1:8765. In website/, with Playwright available:
node scripts/render_fem_browser.cjs
# Back in the research root:
.venv/bin/python website/scripts/compose_fem_highlight.py
```

Numerical intermediate results remain in `outputs/verification_fem/`; published figures, field buffers, video, and provenance are in `assets/verification/fem/`. No research reports, CAD exports, or paper benchmark results are modified.

Reproduce from the research repository root with the research Python environment, FFmpeg, and a separate `bpy==4.5.3` environment:

```bash
.venv/bin/python website/scripts/render_verification_highlights.py prepare
/tmp/agccd-bpy45/bin/python website/scripts/render_iteration_cad_bpy.py verification_motion frames 96
/tmp/agccd-bpy45/bin/python website/scripts/render_iteration_cad_bpy.py verification_access frames 96
/tmp/agccd-bpy45/bin/python website/scripts/render_iteration_cad_bpy.py verification_guides frames 96
.venv/bin/python website/scripts/render_verification_highlights.py compose
```

Inputs are the trusted CAD caches in `outputs/verification_visuals/`, the revised nutcracker files in `outputs/website_model_revisions/nut_tip/`, and the saved buildcheck reports. `scripts/prepare_verification.py` produces the non-nutcracker caches. These are research artifacts, not bundled in this static website repository. Render packets and resumable frames are written to `outputs/iteration_renders/verification_*/cad-scene/`; remove those generated frames before changing a camera or scene. The exporter asserts that the nutcracker body bindings reproduce every saved CAD task pose. Research CAD, reports, and paper assets are not overwritten.

## Selected stock-gripper comparisons

The **How do stock fingers compare?** section (`#comparisons`) presents Ethernet unplugging, card pickup, and water retrieval in accessible tabs. Each has two independent native video players and a “Play both” control that starts the pair together. Every pair shares its recorded held-out placement; AGCCD succeeds in each selected clip. Full 40-placement rates and throughput remain alongside the examples.

Selections are specified and asserted by `scripts/prepare_baseline_showcase.py`:

- Ethernet, placement 22: a successful stock trial, tied for fastest at 17.84 s; greatest extraction among those ties (95.25 mm). AGCCD succeeds at the same placement in 10.96 s. Aggregate rates: 9/40 vs 37/40; throughput 29.1 vs 158.9 per hour.
- Card, placement 13: smallest final stock distance from the slot plane, 1.32 mm. All stock trials fail; this selects final alignment, not a successful grasp. AGCCD completes pickup and placement. Aggregate rates: 0/40 vs 37/40.
- Water, placement 6: all 40 stock trials tie at zero cube lift and stop at an unreachable approach. This tie is illustrated at a placement with a successful AGCCD replay. Aggregate rates: 0/40 vs 21/40. No uniquely best stock attempt is claimed.

New replays use the saved policies, world, and exact historical CAD revisions. Their outcomes match the historical logs. CAD exports include all represented parts, real robot/gripper visuals, and coils bound to both spring seats. The Ethernet CAD revision encloses two centring springs that have no explicit CAD solids in its own export; its twelve explicitly modeled springs are animated. The fixed Ethernet port row has a display-only support block, analogous to the card holder’s display pedestal. No dynamics are changed by the rendering. These are selected illustrations, not new benchmark samples or an estimate of universal success.

Run the existing record, CAD-export, scene-export, and Blender scripts with `CAD_REPLAY_ROOT=/absolute/path/to/outputs/baseline_showcase` to keep these clips separate from the optimization figures. Use `card stock 13`, `card coopt 13`, `plug stock 22`, and `plug coopt 22` with `record_iterations.py`. The water replay reuses placement 6. Then run `prepare_baseline_showcase.py`, render each scene, and run `compose_baseline_showcase.py`. Playback is 2× with a one-second final hold. Source JSONs include both complete 40-trial lists, selection rules, source hashes, and CAD inventories.

### Ethernet rendering finish

The Ethernet comparison videos use continuous cable jackets through the seven recorded segments of each cable. Additional slack tails lead onto the tabletop; these extensions are visual context, not a cable-dynamics result. The target cable is blue and its neighbours are grey. Original connector geometry receives a polycarbonate finish and decorative contact strips; socket metal, shallow strain-relief ribs, rounded fixture edges, and a neutral worktop make the assembly easier to read. All historical mechanism CAD, connector trajectories, timings, outcomes, and benchmark data are retained.

`prepare_ethernet_finish.py` copies the scene packets into `outputs/ethernet_finish` and checks them byte-for-byte against their sources. It also adds rendering provenance to `assets/comparisons/plug.json`. `ethernet_render_finish.py` is enabled only by the scene's `ethernet_finish` flag. To reproduce, run the preparation script from the research root, render `plug_stock` and `plug_coopt` with `CAD_REPLAY_ROOT=/absolute/path/to/outputs/ethernet_finish`, and run `compose_baseline_showcase.py plug` with the same environment variable. The original frames remain available in `outputs/baseline_showcase`.

## Design optimization and controller recovery

The **Revising the design after a failure** section (`#iterations`) presents Water retrieval and Card pickup in accessible task tabs, with Water retrieval selected initially. Switching tabs pauses the outgoing videos. Arrow keys and Home/End switch between examples. Each task labels the baseline or initial design on the left and the revised mechanism on the right. Each tab has two independent video players side by side (stacked on small screens), compact panel captions, and source links. Videos play only when requested and have individual controls. Water retrieval shows a new unlatched scissor-gripper mechanism study beside the recorded final design; card pickup shows recorded stock fingers beside the final mechanism. Success rates remain 0/40 → 20/40 → 37/40 for card pickup and 0/40 → 8/40 → 21/40 for water retrieval, as reported in `docs/ablation_data/throughput.json`. These are three evaluated conditions, not consecutive single-trial optimization scores or a global optimum.

The replacement comparison videos render **complete historical CAD** in Blender Cycles: 46 parts for the early latched retrieval assembly, 95 for its M2.5/625-bearing revision, and 49 for the evaluated card mechanism. Original robot visual meshes supply the motor housing, carriages, and stock fingers. Every rigid part is bound to a recorded simulation body; unresolved bindings fail the export. Springs follow both recorded seats, with unchanged wire diameter; the retrieval fingers follow the simulated compliant pad displacement. This restores the visual assembly without modifying contact geometry, dynamics, or outcomes. The card stand pedestal is the display-only support used in the paper scene illustration; the historical contact model fixes the holder surfaces to world.

The first comparison videos used the collision export, which omitted structural and visual-only parts. Those videos have been withdrawn and removed from the site assets. They are replaced by `*-cad-comparison.mp4` and the corresponding figures. The early card commit (`e27d307`) predates fabrication CAD; its 20/40 result is retained in the table and source data, but that assembly is not rendered and no later CAD is substituted. The card video therefore has two panels; retrieval has three.

The comparisons replay the first test placement where the initial design fails and the evaluated revision succeeds (card 0; retrieval 6). All six replay outcomes match the historical logs. Rates include all 40 held-out placements, with the same world and 100-episode policy-search budget for all three conditions. Videos run at 2× on a shared clock and hold completed trials. Stock retrieval fails at an unreachable approach pose, not an underwater grasp attempt. CAD inventory and pivot checks do not certify strength, manufacturing feasibility, or physical success. Complete per-condition test logs, source hashes, and the visual inventory are downloadable in `assets/iterations/`.

The seven selectable recovery configurations use the separate archived `scissor_latch_policy_record.npz` and its full controller graph. They show a missed grasp, an empty height check, a 25 mm shift, and successful second grasp and delivery. The camera check reads simulator state with a 30 mm cube-rise threshold. The selected successful throughput replay does not take a retry. The recovery video holds each recorded configuration for three seconds; it is a storyboard, not continuous motion. The diagram omits error, give-up and abort branches; the full graph is downloadable.

Reproduce from the research repository root with its Python environment, FFmpeg, and a separate Python 3.11 environment containing `bpy==4.5.3` (CUDA rendering):

```bash
.venv/bin/python website/scripts/record_iterations.py card stock 0
.venv/bin/python website/scripts/record_iterations.py card initial 0
.venv/bin/python website/scripts/record_iterations.py card coopt 0
.venv/bin/python website/scripts/record_iterations.py tank stock 6
.venv/bin/python website/scripts/record_iterations.py tank initial 6
.venv/bin/python website/scripts/record_iterations.py tank coopt 6
.venv/bin/python website/scripts/prepare_iteration_cad.py tank initial
.venv/bin/python website/scripts/prepare_iteration_cad.py tank coopt
.venv/bin/python website/scripts/prepare_iteration_cad.py card coopt
for case in tank_stock tank_initial tank_coopt card_stock card_coopt; do
  .venv/bin/python website/scripts/export_iteration_scene.py "$case"
  /path/to/bpy-4.5.3/bin/python website/scripts/render_iteration_cad_bpy.py "$case" frames 48
done
.venv/bin/python website/scripts/check_iteration_cad.py
.venv/bin/python website/scripts/render_iterations.py all
```

Historical CAD comes from isolated detached worktrees at the recorded design revisions. No research geometry is changed by these scripts. The comparison compositor refuses missing frames or incomplete visual inventories. `check_iteration_cad.py` checks fixed-pivot anchor agreement over every recorded pose; the compound latch-pin/slider stack is excluded because it includes intentional sliding motion. The recovery storyboard reuses the existing `outputs/figures_work/jobs/recovery_*/clean.png` CAD renders.


## Archived scissor-only development illustration

The scissor-only development block has been removed from the public page. Its source scripts and rendered assets are retained for reproducibility. The archived illustration shows **scissor only → retention requirement during retraction → add a latch**. The first two poses use a complete 29-part reach subassembly built from `CarriageAdapters`, `Scissor`, `TipCarrier`, and `TipGuide`; all component and design-rule checks pass. No slider, toggle spring, coupler, or jaw is included. The historical CAD name `pin_latch` denotes the structural crossing/guide pin in this composition, not a retention latch. Its guide plates and spacer remain in the assembly. These are CAD construction illustrations with a fixed 36 mm reference cube and support, not a recorded no-latch grasp or a scored experiment.

The third pose includes the full 95-part historical latched assembly, robot housing and carriages, spring between its recorded seats, and cube at frame 595 of the successful `tank_coopt` replay. This shows the retained grasp during lift. No historical research geometry is modified. The 8/40 tank benchmark already includes a latch; the benchmark labels now say **Early latched design** and **Revised latched design** to distinguish those conditions from the scissor-only illustration.

Reproduce after preparing the comparison scene packets:

```bash
.venv/bin/python website/scripts/prepare_scissor_progression.py
for case in scissor_reach scissor_retract scissor_latched; do
  /path/to/bpy-4.5.3/bin/python website/scripts/render_iteration_cad_bpy.py "$case" preview 96
done
.venv/bin/python website/scripts/compose_scissor_progression.py
```

`scissor-progression.json` records the component checks, full no-latch part and joint inventories, recorded final pose, and source hashes. `scissor-progression.mp4` is a three-stage storyboard (four seconds per stage), not continuous simulated motion. The former interactive controls have been removed with the block.


## Independent performance videos

Water retrieval now shows the **gripper-equipped scissor**, not the archived reach-only subassembly. `record_unlatched_scissor.py` constructs an illustrative four-cell scissor from the research components, with gripping fingers integral to the last two links. It includes all 26 CAD parts, the original motor housing and carriages, and no latch or independent jaw actuator. The rigid finger extensions overlap and merge with the terminal links; all printed parts are single valid solids. This is a newly constructed mechanism study, not a recovered historical initial design.

MuJoCo simulates closure, bilateral finger contact, an 80 mm commanded housing lift, and carriage reversal. The cube rises about 74 mm before being dropped during retraction, then returns to the tank floor. No cube trajectory is authored and no cube attachment is added. A dynamic housing is constrained to an arm target by a stiff weld; the target drives the housing, not the cube. The source records the assumed contact friction (1.0). Water is visual only. `prepare_performance_panels.py` checks both finger contacts before retraction and pivot anchor agreement over all recorded frames (maximum about 0.072 mm). These checks do not constitute physical or strength validation.

The final water video uses frames 200–762 of the archived successful `tank_coopt` replay, beginning at the tank approach and ending after delivery. All 95 mechanism parts, spring motion and robot housing/carriages are preserved; arm links and the background table are omitted from the rendering for clarity. Both water panels share the same fixed camera and tank/tray geometry. The unlatched clip runs at 1×, the final rollout at 2×. Card panels use the existing complete historical CAD frames at 2×. Videos include a one-second end hold and a lower margin so native playback controls do not cover the task object. Small annotations show the recorded phase, time, and playback speed.

The historical three-condition success rates remain in expandable evaluation notes and source downloads. No 40-placement score is assigned to the new unlatched variant. The old three-panel comparison movies remain archived assets and are no longer embedded.

```bash
.venv/bin/python website/scripts/record_unlatched_scissor.py
.venv/bin/python website/scripts/export_iteration_scene.py tank_nolatch
.venv/bin/python website/scripts/prepare_performance_panels.py
for case in tank_nolatch_panel tank_final_panel; do
  /path/to/bpy-4.5.3/bin/python website/scripts/render_iteration_cad_bpy.py "$case" frames 96
done
.venv/bin/python website/scripts/compose_performance_videos.py
```

Regenerate a panel from scratch by removing only its `outputs/iteration_renders/<case>/cad-scene/frames/` directory first; the renderer resumes existing frames. `water-unlatched.json` includes the study assumptions, full part inventory, pivot checks, contact evidence and source hashes.
