// Contact-sheet stills of compositions (one bundle, many frames):
//   node tools/stills.mjs OUTDIR P20M:2,5,9.5 P21M:1,4
// Frames are given in seconds; files OUTDIR/<ID>_<sec>.jpg (540x960).
import {bundle} from '@remotion/bundler';
import {renderStill, selectComposition} from '@remotion/renderer';
import path from 'node:path';
import fs from 'node:fs';

const BROWSER = process.env.REMOTION_BROWSER || '/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const [out, ...jobs] = process.argv.slice(2);
fs.mkdirSync(out, {recursive: true});
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts')});
for (const job of jobs) {
  const [id, secs] = job.split(':');
  const composition = await selectComposition({serveUrl, id, browserExecutable: BROWSER});
  for (const s of secs.split(',').map(Number)) {
    const frame = Math.min(composition.durationInFrames - 1, Math.round(s * composition.fps));
    await renderStill({composition, serveUrl, frame, output: path.join(out, `${id}_${s}.jpg`), imageFormat: 'jpeg', scale: 0.5, browserExecutable: BROWSER});
  }
  console.log(id, 'done');
}
// the bundle copies public/ (GBs of media) into /tmp: remove it, else the disk fills up
fs.rmSync(serveUrl, {recursive: true, force: true});
