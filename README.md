# AGCCD project website

Static academic project page for **AGCCD: Agentic Gripper and Controller Co-Design with Causal Failure Tracing**. Canonical URL: https://agentic-design.github.io/.

## Preview

```sh
python3 -m http.server 8000
```

Open http://localhost:8000. The checked-in site needs no installation or build step to serve. There are no analytics or third-party runtime requests. Inter and Patrick Hand are self-hosted under their included SIL Open Font Licenses.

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
- `assets/media-manifest.json`: all 45 clips, source paths and SHA-256 hashes, rendering notes, sizes, and codec metadata.

The publication layout uses a video-backed title treatment inspired by [ImPress](https://vr-impress.github.io/), with the supplied manuscript abstract and descriptive scientific section headings. Task selection also draws on [VABAR](https://berkeleyautomation.github.io/vabar-website/). Layout and code are original. The UC Berkeley wordmark is the unmodified official white SVG from [Berkeley’s brand site](https://brand.berkeley.edu/wp-content/themes/gallantry/dist/imgs/logo-uc-berkeley.svg).

The authors appear directly below the title, followed by the Berkeley wordmark and the unmodified [official AUTOLAB logo](https://autolab.berkeley.edu/assets/header/logo.svg) side by side. Figure 1’s hand-lettered labels, grouped stages, and forward/feedback arrows draw visual inspiration from [Agentic Robotics, Figure 2](https://berkeleyautomation.github.io/agentic-robotics/). Its diagram and code are original; its content adapts AGCCD manuscript version (16), Figure 1 and §IV.

## Interactive method figure

The eight selectable stages explain task inputs, the motion program, mechanism design, controller synthesis, the shared design harness, simulated execution, causal failure tracing, and the physical prototype. Selecting a stage updates the supporting explanation and an existing paper figure or recorded clip. The figure shares the site's lazy playback, pause, and reduced-motion handling. Tab / Enter and arrow keys work alongside pointer input. On smaller screens, the diagram becomes a two-column stage selector; selecting a stage opens its explanation, with a link back to the stages.

The original paper figure remains linked below the interactive adaptation. The controller detail explicitly identifies the padlock graph as a different task example; the physical clip is labeled as a dry-tabletop demonstration. The website diagram illustrates the method and does not run the agent or physics simulation.

## Updating the paper for arXiv

1. Replace `assets/paper/agccd.pdf` with the release PDF.
2. Add the real arXiv link to both resource areas in `index.html`, replacing the forthcoming text.
3. Update the citation year, identifier, archive fields, and social metadata as appropriate. The current citation is a 2026 preprint citation, not an accepted-conference claim.
4. Update results, captions, and figures if they change in the paper. Add a public research-code URL when available; the development repository is currently private.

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

## Header video

Run `python scripts/build_hero.py` to rebuild the 24-second, silent title-background montage from the six existing task videos. Source cut points are in `assets/hero-manifest.json`. The background has a static poster and respects the global animation control and reduced-motion preference.

The narrow-tip revision reached 400.19 N in its nominal run, with a 35 N servo cap, no post-crack kernel squeeze, and the kernel remaining on the table. This is a single simulated run, separate from the paper’s reported evaluation; revised FEM and physical validation are not included. Parts, coverage, connectivity, hardware, free/task collision checks, assembly, and masses passed; this is not a full strength gate. The **Contact detail** camera fades surrounding mechanism parts to reveal the tip and shell. The research CAD exports are in `outputs/website_model_revisions/nut_tip/cad/`.

## Verification figures

The **Mechanical verification** gallery includes all 12 `buildcheck` stages, plus an input–output motion comparison and a recorded water-retrieval example. Figures use current CAD caches, saved geometric checks, the new narrow-tip recording, and an archived card-pickup FEM field. Captions distinguish historical measurements from newly rerun checks. The FEM figure is an archived task/jam example, not validation of the revised CAD.

`assets/verification/` contains 2380 × 1360 PNGs, WebP previews, PDFs, SVGs with editable labels, per-figure source records, and CSV data for the four plots. SVG/PDF CAD renders are embedded raster images; chart geometry and labels remain vector elements. The ZIP bundles the figures, measurements, provenance, and plot data. No generated or hypothetical stress fields are used.

Reproduce from the research repository root:

```bash
PYTHONPATH=. .venv/bin/python website/scripts/prepare_verification.py
PYTHONPATH=. .venv/bin/python website/scripts/render_verification.py prepare
~/.cache/dexdesigner/venv-bpy/bin/python docs/figures/src/render_bpy.py outputs/verification_visuals/jobs 96
PYTHONPATH=. .venv/bin/python website/scripts/render_verification.py compose
```

The CAD preparation step caches trusted local meshes under `outputs/verification_visuals/`. Remove an individual case cache to regenerate it after changing CAD. Blender Cycles renders the actual mesh geometry; Matplotlib composes the labels, measurements and plots. Each figure's JSON records the exact input file hashes. Existing research reports and paper assets are not overwritten.

## Design revisions and controller recovery

The **Design and controller revisions** section (`#iterations`) adds two 1920 × 1080 comparisons and one controller storyboard. Card pickup reports 0/40 → 20/40 → 37/40 successes; water retrieval reports 0/40 → 8/40 → 21/40. These are the three conditions in `docs/ablation_data/throughput.json`, not consecutive single-trial optimization scores. The endpoint is an evaluated revision, not a claimed global optimum.

The comparison videos replay historical test placements with the saved world, mechanism, and selected policy parameters. They use the first placement where the initial mechanism fails and the evaluated revision succeeds (card placement 0; tank placement 6). All six replay outcomes match the historical logs. Rates come from all 40 held-out placements; all three conditions use the same world and 100-episode policy-search budget. Videos run at 2× on a shared clock, hold completed trials, and show historical simulation geometry (including simplified collision proxies), not full fabrication CAD. Colors, transparent tank walls, background, cameras, and inactive-arm visibility are presentation changes only. The stock water-retrieval trial fails at an unreachable approach pose; it is not an underwater grasp attempt.

The seven selectable recovery configurations use the archived `scissor_latch_policy_record.npz` and its full controller graph. The CAD renders show a missed grasp, an empty height check, a 25 mm shift, and a successful second grasp and delivery. The camera check reads simulator state with a 30 mm cube-rise threshold. This graph execution is separate from the throughput comparison; the selected successful throughput replay does not take a retry. The downloadable video holds each recorded configuration for three seconds; it is a storyboard rather than continuous motion. The displayed task path omits error, give-up and abort branches; the complete graph is downloadable.

`assets/iterations/` includes MP4s, PNG/WebP/PDF figures, seven CAD stills, the full graph, the recorded height trace, source hashes, selected episodes, and all 40 test records for each comparison condition. `assets/iterations.js` links configuration selection, the highlighted graph node, and recorded measurements. Native video controls, keyboard navigation and a range input are supported.

Reproduce from the research repository root with its installed Python environment and FFmpeg:

```bash
.venv/bin/python website/scripts/record_iterations.py card stock 0
.venv/bin/python website/scripts/record_iterations.py card initial 0
.venv/bin/python website/scripts/record_iterations.py card coopt 0
.venv/bin/python website/scripts/record_iterations.py tank stock 6
.venv/bin/python website/scripts/record_iterations.py tank initial 6
.venv/bin/python website/scripts/record_iterations.py tank coopt 6
.venv/bin/python website/scripts/render_iterations.py all
```

Replay preparation uses detached historical worktrees and relocates stale mesh file references without changing physical parameters. The renderer uses MuJoCo EGL for the comparisons and the existing seven `outputs/figures_work/jobs/recovery_*/clean.png` CAD renders for the recovery sequence.
