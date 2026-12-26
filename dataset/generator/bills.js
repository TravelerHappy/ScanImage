// Says which of the older sheets (round 4) are bills or receipts for electricity or water. Draws nothing. render.js does this itself from round 9 on.
// usage: node bills.js <out.csv> [training images per type]
const fs = require('fs');
const { context } = require('./lib'), R4 = require('./round4'), { billKind } = require('./round9');
const n = +(process.argv[3] || 1200), rows = ['file,kind'];
for (const t of ['invoice', 'receipt']) for (const [split, m] of [['train', n], ['val', 100], ['test', 100], ['test_unseen_layout', 100]]) for (let i = 0; i < m; i++) {
  const x = context(`r4/${t}/${split}/${i}`), set = R4.LAYOUTS[t], unseen = split === 'test_unseen_layout', k = i % set.train.length, kind = billKind(t, (unseen ? set.unseen : set.train[k])(x));
  if (kind) rows.push(`${split}/${t}/r4_${String(i).padStart(4, '0')}_L${unseen ? 'U4' : `R4${k}`}.jpg,${kind}`);
}
fs.writeFileSync(process.argv[2], rows.join('\n') + '\n');
