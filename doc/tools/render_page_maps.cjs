// Render matching PNG previews of the editable map's SVG exports.
const path = require('node:path');
const sharp = require('sharp');
const out = path.resolve(__dirname, '../page-navigation');
(async () => {
  for (const name of ['reading-map', 'account-map']) {
    await sharp(path.join(out, name + '.svg')).png().toFile(path.join(out, name + '.png'));
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
