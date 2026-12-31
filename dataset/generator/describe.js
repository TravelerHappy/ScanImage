// Lists the language and markings of each test document, so scores can be split by them. Draws nothing.
// usage: node describe.js <out.csv> [images per type and split]
const fs = require('fs');
const types = require('./types'), { context } = require('./lib'), R4 = require('./round4'), R5 = require('./round5'), R9 = require('./round9'), R10 = require('./round10'), R11 = require('./round11');
const n = +(process.argv[3] || 100), rows = ['file,language,marked'];
for (const round of [3, 4]) for (const t of Object.keys(types)) for (const split of ['val', 'test', 'test_unseen_layout']) for (let i = 0; i < n; i++) {
  const x = context(`${round === 4 ? 'r4/' : ''}${t}/${split}/${i}`), unseen = split === 'test_unseen_layout';
  let layout, html, marked = false;
  if (round === 4) {
    const set = R4.LAYOUTS[t], k = i % set.train.length;
    layout = unseen ? 'U4' : `R4${k}`;
    const plain = (unseen ? set.unseen : set.train[k])(x);
    html = R4.withOverlay(x, plain, unseen);
    marked = html !== plain;
  } else {
    const k = types[t].layouts.length;
    layout = unseen ? k - 1 : i % 10 < 7 ? 'V' : i % (k - 1);
    html = (layout === 'V' ? types[t].varied : types[t].layouts[layout])(x);
  }
  const text = html.replace(/<[^>]*>/g, ' ');
  rows.push(`${split}/${t}/${round === 4 ? 'r4_' : ''}${String(i).padStart(4, '0')}_L${layout}.jpg,${/[ก-๙]/.test(text) ? 'thai' : 'english'},${marked ? 1 : 0}`);
}
for (const [t, set] of Object.entries(R5.LAYOUTS)) for (const [s, split] of ['val', 'test', 'test_unseen_layout'].entries()) for (let i = 0; i < R5.COUNTS[t][s + 1]; i++) {
  const x = context(`r5/${t}/${split}/${i}`), unseen = s === 2, k = i % set.train.length, plain = (unseen ? set.unseen : set.train[k])(x), html = R4.withOverlay(x, plain, unseen);
  rows.push(`${split}/${t}/r5_${String(i).padStart(4, '0')}_L${unseen ? 'U5' : `R5${k}`}.jpg,${/[ก-๙]/.test(html.replace(/<[^>]*>/g, ' ')) ? 'thai' : 'english'},${html !== plain ? 1 : 0}`);
}
for (const [n, R] of [[9, R9], [10, R10], [11, R11]]) for (const [t, set] of Object.entries(R.LAYOUTS)) for (const [s, split] of [[1, 'val'], [2, 'test'], [4, 'check']]) for (let i = 0; i < R.COUNTS[t][s]; i++) {
  const x = context(`r${n}/${t}/${split}/${i}`), k = i % set.train.length, html = R4.withOverlay(x, (s === 4 ? set.check : set.train[k])(x), s === 4);
  rows.push(`${split}/${t}/r${n}_${String(i).padStart(4, '0')}_L${s === 4 ? `C${n}` : `R${n}${k}`}.jpg,${/[ก-๙]/.test(html.replace(/<[^>]*>/g, ' ')) ? 'thai' : 'english'},${html.includes('pointer-events:none') ? 1 : 0}`);
}
fs.writeFileSync(process.argv[2], rows.join('\n') + '\n');
