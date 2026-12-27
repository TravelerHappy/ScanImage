// Step 1: draw clean documents. usage: node render.js <outDir> [--train N] [--other N] [--types a,b] [--round 4]
// --round 5 draws round5.js: more statements, two-title documents and the group "other", with its own number of images per type.
// --round 6 draws round6.js the same way: titles on dark bands, blank forms and passbook pages, for training only.
// --round 7 draws round7.js: new training layouts, and the folder "check" with one new layout for every type.
// --round 8 draws round8.js: sheets seen in daily use (cash bills, till rolls, rent bills, open passbooks) and another folder "check".
// --round 9 draws round9.js: water and electricity bills, watermarks of invented agencies, and one more "check". kinds.csv says what each bill is for.
// Without --round it draws the round 3 set. With --round 4 it draws the additional layouts, watermarks and stamps in round4.js.
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const types = require('./types'), { context, FONTS, HAND } = require('./lib'), { MONO } = require('./varied');
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : process.argv[i + 1]; };
const out = process.argv[2];
const round = arg('round', '3'), { withOverlay } = require('./round4');
const R = round === '3' ? null : require(`./round${round}`), prefix = R ? `r${round}` : '';
const names = arg('types', Object.keys(R && R.COUNTS ? R.LAYOUTS : types).join(',')).split(',');

// Where the title of each document is, for scoring apart the test images on which it was cut off or covered (see visible.py).
const WORDS = {
  invoice: 'ใบแจ้งหนี้|ใบวางบิล|ใบแจ้งค่า|บิลค่า|หนังสือแจ้งค่า|INVOICE|BILL|CHARGE NOTICE', tax_invoice: 'ใบกำกับภาษี|TAX INVOICE', receipt: 'ใบเสร็จ|บิลเงินสด|ใบรับเงิน|ใบสำคัญรับเงิน|RECEIPT|CASH', transfer_slip: 'สำเร็จ|เรียบร้อยแล้ว|SUCCESS|COMPLETED',
  bank_statement: 'เดินบัญชี|รายการบัญชี|STATEMENT', credit_card_statement: 'ใบแจ้งยอด|รายการใช้บัตร|STATEMENT', payslip: 'เงินเดือน|ใบแจ้งรายได้|PAY ?SLIP|SALARY SLIP|EARNINGS', withholding_tax: 'หนังสือรับรอง|WITHHOLDING',
};
function titleBox(words) { // runs in the page: the marked title, or else the largest text with the words of a title
  const root = document.getElementById('root'), q = document.createRange(); let best = root.querySelector('[data-title]'), size = 17;
  if (!best && words) {
    const re = new RegExp(words, 'i'), walk = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    for (let n; (n = walk.nextNode());) if (re.test(n.data)) { const z = parseFloat(getComputedStyle(n.parentElement).fontSize); if (z > size) { size = z; best = n; } }
  }
  if (!best) return [];
  q.selectNodeContents(best); const b = q.getBoundingClientRect();
  return [b.left, b.top, b.right, b.bottom].map(Math.round);
}
const jobs = [], boxes = [], kinds = [], check = arg('check'); // --check 0 leaves out the check images of a round
const splits = ['train', 'val', 'test', 'test_unseen_layout', ...(+round >= 7 ? ['check'] : [])];
for (const t of names) for (const [split, n] of splits.map((s, i) => [s, s === 'check' && check ? check : arg(i ? 'other' : 'train', R && R.COUNTS ? R.COUNTS[t][i] : i ? 100 : 1200)])) {
  if (R) {
    const k = R.LAYOUTS[t].train.length;
    for (let i = 0; i < n; i++) jobs.push({ t, split, i, layout: { test_unseen_layout: `U${round}`, check: `C${round}` }[split] || `R${round}${i % k}` });
    continue;
  }
  const k = types[t].layouts.length;
  // 7 of every 10 images use the randomly composed layout (V); the rest use the fixed ones. The last fixed layout is only for testing.
  for (let i = 0; i < n; i++) jobs.push({ t, split, i, layout: split === 'test_unseen_layout' ? k - 1 : i % 10 < 7 ? 'V' : i % (k - 1) });
}
const face = (f) => ['Regular', 'Bold'].filter((w) => fs.existsSync(`${__dirname}/fonts/${f}-${w}.ttf`)).map((w) => `@font-face{font-family:${f};font-weight:${w === 'Bold' ? 700 : 400};src:url(data:font/ttf;base64,${fs.readFileSync(`${__dirname}/fonts/${f}-${w}.ttf`).toString('base64')})}`).join('');
const css = [...FONTS, ...HAND, ...MONO].map(face).join('') + `*{box-sizing:border-box}body{margin:0;color:#222;line-height:1.5}.doc{overflow:hidden}.row{display:flex;justify-content:space-between;gap:14px}.g{color:#666}.s{font-size:.86em}.n{text-align:right;white-space:nowrap}h1{margin:6px 0;line-height:1.3}table{width:100%;border-collapse:collapse}th,td{text-align:left}th.n,td.n{text-align:right}.box{border:1px solid #999;padding:12px 16px}`;

(async () => {
  for (const t of names) for (const s of splits) fs.mkdirSync(path.join(out, s, t), { recursive: true });
  const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  let next = 0;
  const worker = async () => {
    const page = await browser.newPage({ viewport: { width: 1320, height: 1500 } });
    await page.setContent(`<style>${css}</style><div id="root"></div>`);
    await page.evaluate((fs_) => Promise.all(fs_.flatMap((f) => [document.fonts.load(`16px ${f}`, 'กA'), document.fonts.load(`700 16px ${f}`, 'กA')])), [...FONTS, ...HAND, ...MONO]);
    await page.evaluate(`window.titleBox = ${titleBox}`);
    while (next < jobs.length) {
      const j = jobs[next++];
      const x = context(`${R ? prefix + '/' : ''}${j.t}/${j.split}/${j.i}`);
      let html;
      if (R) {
        const kept = { test_unseen_layout: 'unseen', check: 'check' }[j.split], set = R.LAYOUTS[j.t];
        html = withOverlay(x, (kept ? set[kept] : set.train[+j.layout.slice(2)])(x), !!kept);
      } else html = (j.layout === 'V' ? types[j.t].varied : types[j.t].layouts[j.layout])(x);
      if (x.kind) kinds.push(`${j.split}/${j.t}/${prefix}_${String(j.i).padStart(4, '0')}_L${j.layout}.jpg,${x.kind}`);
      const box = await page.evaluate(([h, f, s]) => { const e = document.getElementById('root'); e.style.cssText = `font-family:${f};font-size:${s}px`; e.innerHTML = h; const b = e.firstElementChild.getBoundingClientRect(); return { width: b.width, height: Math.min(b.height, 2000) }; }, [html, x.font, x.fs]);
      const file = `${j.split}/${j.t}/${R ? prefix + '_' : ''}${String(j.i).padStart(4, '0')}_L${j.layout}.jpg`;
      boxes.push([file, ...(await page.evaluate((w) => titleBox(w), WORDS[j.t]))].join(','));
      await page.screenshot({ path: path.join(out, file), type: 'jpeg', quality: 92, clip: { x: 0, y: 0, ...box }, fullPage: true });
      if (next % 1000 === 0) console.log(next, '/', jobs.length);
    }
  };
  await Promise.all([1, 2, 3, 4].map(worker));
  await browser.close();
  if (kinds.length) fs.writeFileSync(path.join(out, 'kinds.csv'), 'file,kind\n' + kinds.sort().join('\n') + '\n');
  fs.appendFileSync(path.join(out, 'title_boxes.csv'), boxes.sort().join('\n') + '\n'); // file, x0, y0, x1, y1; only the file when there is no title
})();
