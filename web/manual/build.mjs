// Collects the static site in public/: the viewer and the manual written by
// cad/tools/make_manual_5dof.py (cad/manual/), plus the mini-model manual & assets.
import { cpSync, existsSync, mkdirSync, rmSync, statSync } from 'node:fs';

const out = new URL('./public/', import.meta.url);
rmSync(out, { recursive: true, force: true });
mkdirSync(out);

for (const f of ['index.html', 'favicon.svg', 'mini_viewer.json']) {
  cpSync(new URL(f, import.meta.url), new URL(f, out));
}

for (const f of ['viewer.json', 'open_arm_5dof_manual.glb']) {
  const src = new URL(`../../cad/manual/${f}`, import.meta.url);
  if (!existsSync(src)) {
    throw new Error(`${f} is missing: run python cad/tools/make_manual_5dof.py`);
  }
  cpSync(src, new URL(f, out));
}

const miniGlb = new URL('../../cad/stl/mini_model/assembly_riser_home.glb', import.meta.url);
if (!existsSync(miniGlb)) {
  throw new Error('assembly_riser_home.glb is missing in cad/stl/mini_model/');
}
cpSync(miniGlb, new URL('mini_model.glb', out));

const miniImgDir = new URL('./mini_images/', out);
mkdirSync(miniImgDir);
for (let i = 1; i <= 6; i++) {
  const img = new URL(`../../docs/mini_model_images/tach_roi_j${i}.png`, import.meta.url);
  if (existsSync(img)) {
    cpSync(img, new URL(`tach_roi_j${i}.png`, miniImgDir));
  }
}

const size = (f) => `${(statSync(new URL(f, out)).size / 1e6).toFixed(2)} MB`;
console.log(
  `public/: index.html, favicon.svg, viewer.json (${size('viewer.json')}), ` +
  `open_arm_5dof_manual.glb (${size('open_arm_5dof_manual.glb')}), ` +
  `mini_viewer.json, mini_model.glb (${size('mini_model.glb')})`
);
