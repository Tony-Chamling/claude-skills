// Generates compare.mjs test fixtures: base.png / same.png (identical
// 200x200, emerald square on near-black) and moved.png (square shifted
// 20px right -> exactly 8.00% of pixels differ: 2*20*80 / 40000).
import pngjs from 'pngjs';
const { PNG } = pngjs;
import { writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
const here = dirname(fileURLToPath(import.meta.url));

function make(shift) {
  const png = new PNG({ width: 200, height: 200 });
  for (let y = 0; y < 200; y++) for (let x = 0; x < 200; x++) {
    const i = (y * 200 + x) << 2;
    const inSq = x >= 50 + shift && x < 130 + shift && y >= 50 && y < 130;
    png.data[i] = inSq ? 16 : 10;
    png.data[i + 1] = inSq ? 185 : 10;
    png.data[i + 2] = inSq ? 129 : 10;
    png.data[i + 3] = 255;
  }
  return PNG.sync.write(png);
}
writeFileSync(join(here, 'base.png'), make(0));
writeFileSync(join(here, 'same.png'), make(0));
writeFileSync(join(here, 'moved.png'), make(20));
console.log('fixtures written');
