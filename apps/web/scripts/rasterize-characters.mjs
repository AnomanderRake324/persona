import { existsSync } from "node:fs";
import { mkdir, readdir } from "node:fs/promises";
import { join } from "node:path";
import sharp from "sharp";

const [source, output] = process.argv.slice(2);
if (!source || !output || !existsSync(source)) {
  throw new Error("Usage: node scripts/rasterize-characters.mjs <vector directory> <staging directory>");
}
const artwork = (await readdir(source)).filter(name => name.endsWith(".svg")).sort();
if (artwork.length !== 34) throw new Error("Expected 17 complete portrait and full-body pairs.");
await mkdir(output, { recursive: true });
for (const name of artwork) {
  await sharp(join(source, name)).png().toFile(join(output, name.replace(/\.svg$/, ".png")));
}
console.log(`Rasterized ${artwork.length} transparent character illustrations.`);
