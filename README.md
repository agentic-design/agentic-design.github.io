# AGCCD project website

Static academic project page for **AGCCD: Agentic Gripper and Controller Co-Design with Causal Failure Tracing**. Canonical URL: https://agentic-design.github.io/.

## Preview

```sh
python3 -m http.server 8000
```

Open http://localhost:8000. The checked-in site needs no installation or build step to serve. There are no analytics or third-party runtime requests. Inter is self-hosted under its included SIL Open Font License.

## Publish

Push to `main`. `.github/workflows/pages.yml` uploads the static assets and deploys to GitHub Pages. A repository administrator must first select **Settings → Pages → Build and deployment → Source → GitHub Actions**. The repository was private when the site was created; private-repository Pages requires a supported GitHub plan. Publishing via Pages may make the site public even while the repository remains private. The website is intended for public release.

## Content

- `index.html`: title, authors, method, results, publication links, and citation.
- `assets/data.js`: six task explanations and the 28-mechanism catalogue.
- `assets/app.js`: task and viewpoint selection, mechanism filtering, accessible keyboard navigation, citation copy, and playback management.
- `assets/style.css`: responsive layout and locally served variable font.
- `src/mechanism-viewer.js`: the interactive 3D viewer source; bundled locally with Three.js into `assets/mechanism-viewer.js`.
- `assets/models/`: six GLB assemblies, recorded per-part poses, and source provenance.
- `assets/paper/agccd.pdf`: supplied manuscript `_RSS_2027__Agentic_Design (16).pdf`.
- `assets/media-manifest.json`: all 45 clips, source paths and SHA-256 hashes, rendering notes, sizes, and codec metadata.

The page adapts the task-selection pattern of [VABAR](https://berkeleyautomation.github.io/vabar-website/) and the video-rich research narrative of [Robometer](https://robometer.github.io/), using original layout and code.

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

The **Explore in 3D** section lets readers orbit, zoom, choose front/side/underside cameras, scrub recorded poses, jump between phases, spread parts apart, fade supports, hide fasteners, and click or select individual parts to identify or isolate them. All six mechanisms use the frozen CAD and matching recordings from the paper's render pipeline. It is a geometry/pose explorer, not a browser physics simulation. Spring deformation and flexible-finger bending are not reproduced; exploded offsets are solely a viewing aid. The surrounding robot and task objects are omitted.

Three.js and the selected model load only after **Explore the mechanism in 3D** is clicked. Rendering happens on interaction instead of continuously. Keyboard controls and a part dropdown provide alternatives to pointer selection; videos remain available if WebGL cannot initialize.

To change and rebuild the viewer:

```sh
npm ci
npm run build:viewer
```

Commit the generated bundle along with the source. The deploy workflow serves the bundle directly. The Three.js MIT license is in `assets/models/THREE-LICENSE.txt`.

To re-export the 3D assets using the research Python environment (NumPy, SciPy, trimesh):

```sh
python scripts/export_models.py --source /path/to/dexdesigner-dev
```

The exporter reads trusted local `outputs/figures_work/frozen/` files. It keeps CAD and poses from the same frozen version, emits only chronological task snapshots (not appended peak-summary states), and records source hashes in `assets/models/manifest.json`.

## Scientific media notes

- Six full task rollouts and six translucent mechanism close-ups are recorded simulations; speed badges are preserved (1×–4×).
- Two additional underside views expose the padlock and nut mechanisms.
- The hardware video shows the physical retrieval mechanism on a **dry tabletop**, at 2× speed, not an underwater trial.
- The build clip is a component assembly illustration, not autonomous robot assembly.
- Nut shell separation is illustrative, not simulated fracture. The cable fall after release is a separate visualization; the task model constrains the connector to a guide.
- 28 annotated mechanism animations originate in the mechanism library.
- Figures and numerical results come from the supplied manuscript. Results remain labeled preliminary; the tank design's 13% overload under jam conditions is stated.

Research assets are provided as project supplementary material. This repository does not declare a new license over the paper or media.
