// Collects the static control page in public/: the page and the 3D model of the manual
// (cad/manual/, written by cad/tools/make_manual_5dof.py).
import { cpSync, existsSync, mkdirSync, rmSync, statSync } from 'node:fs';

const out = new URL('./public/', import.meta.url);
rmSync(out, { recursive: true, force: true });
mkdirSync(out);
for (const f of ['index.html', 'favicon.svg']) cpSync(new URL(f, import.meta.url), new URL(f, out));
for (const f of ['viewer.json', 'open_arm_5dof_manual.glb', 'open_arm_5dof_v2_parts.glb', 'open_arm_canh_that.glb']) {
  const src = new URL(`../../cad/manual/${f}`, import.meta.url);
  if (!existsSync(src)) throw new Error(`${f} is missing: run python cad/tools/make_manual_5dof.py (v2_parts: make_web_parts_v2.py, canh_that: make_canh_that.py)`);
  cpSync(src, new URL(f, out));
}
const size = (f) => `${(statSync(new URL(f, out)).size / 1e6).toFixed(2)} MB`;
console.log(`public/: index.html, favicon.svg, viewer.json (${size('viewer.json')}), open_arm_5dof_manual.glb (${size('open_arm_5dof_manual.glb')})`);
