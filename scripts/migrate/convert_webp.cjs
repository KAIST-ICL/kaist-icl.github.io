// One-time migration: re-encode the raster images under public/images as resized WebP files.
// Usage (from the site root): node scripts/migrate/convert_webp.cjs > qa-webp-map.json
const fs = require('fs');
const path = require('path');
const sharp = require('sharp');
const LIMITS = { people: 900, news: 1600, pages: 1600 };
(async () => {
  const map = {};
  for (const folder of Object.keys(LIMITS)) {
    const dir = path.join('public', 'images', folder);
    for (const name of fs.readdirSync(dir)) {
      if (!/\.(jpe?g|png)$/i.test(name)) continue;
      const src = path.join(dir, name);
      const out = src.replace(/\.(jpe?g|png)$/i, '.webp');
      await sharp(src).rotate().resize({ width: LIMITS[folder], withoutEnlargement: true }).webp({ quality: 82 }).toFile(out);
      map[`/images/${folder}/${name}`] = { webp: `/images/${folder}/${path.basename(out)}`, before: fs.statSync(src).size, after: fs.statSync(out).size };
    }
  }
  process.stdout.write(JSON.stringify(map, null, 1));
})().catch((e) => { console.error(e); process.exit(1); });
