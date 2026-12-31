// Header strips only, for teaching the models to read document titles.
// Every type shares the same header styles, so the wording of the title is the only clue.
// usage: node titles.js <outDir> [--n 30000] [--round 5]
// --round 5 adds the titles in round5.js (files start with r5_), --round 6 the titles on dark bands in round6.js (r6_),
// and --round 7 the headers of round7.js (r7_), where the text below the title names other documents.
// --round 8 adds the wordings of round8.js under all three kinds of header (r8_), --round 9 the titles of water and electricity bills (r9_),
// and --round 10 the titles of shop bills and look-alike sales papers (r10_).
// --round 11 adds the titles of round11.js and the words that say a bill is paid or not (r11_).
// Run all of them into the same folder: titles.csv then lists every file.
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');
const L = require('./lib'), { MONO, headBox } = require('./varied'), R4 = require('./round4'), R5 = require('./round5'), R6 = require('./round6'), R7 = require('./round7'), R8 = require('./round8'), R9 = require('./round9'), R10 = require('./round10'), R11 = require('./round11');
const TITLES = {
  invoice: [['ใบแจ้งหนี้', 'ใบแจ้งหนี้', 'ใบแจ้งหนี้ / ใบวางบิล', 'ใบแจ้งหนี้ / ใบส่งของ', 'INVOICE'], 'INVOICE'],
  tax_invoice: [['ใบกำกับภาษี', 'ใบกำกับภาษี', 'ใบกำกับภาษีเต็มรูป', 'ใบกำกับภาษี / ใบส่งของ', 'TAX INVOICE'], 'TAX INVOICE'],
  bank_statement: [['รายการเดินบัญชี', 'รายการเดินบัญชีเงินฝาก', 'ใบแสดงรายการบัญชี', 'ACCOUNT STATEMENT'], 'ACCOUNT STATEMENT'],
  credit_card_statement: [['ใบแจ้งยอดบัตรเครดิต', 'ใบแจ้งยอดบัญชีบัตรเครดิต', 'CREDIT CARD STATEMENT'], 'CREDIT CARD STATEMENT'],
  payslip: [['สลิปเงินเดือน', 'ใบแจ้งเงินเดือน', 'ใบจ่ายเงินเดือน', 'PAY SLIP'], 'PAY SLIP'],
  transfer_slip: [['โอนเงินสำเร็จ', 'โอนเงินสำเร็จ', 'จ่ายบิลสำเร็จ', 'ชำระเงินสำเร็จ', 'เติมเงินสำเร็จ', 'ทำรายการสำเร็จ', 'รายการชำระเงินสำเร็จ', 'รายการโอนเงินสำเร็จ', 'Transfer Successful', 'Payment Successful'], ''],
  withholding_tax: [['หนังสือรับรองการหักภาษี ณ ที่จ่าย', 'หนังสือรับรองการหักภาษี ณ ที่จ่าย', 'หนังสือรับรองหัก ณ ที่จ่าย', 'WITHHOLDING TAX CERTIFICATE'], ''],
  receipt: [['ใบเสร็จรับเงิน', 'ใบเสร็จรับเงิน', 'ใบเสร็จรับเงิน / RECEIPT', 'RECEIPT'], 'RECEIPT'],
};
const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i < 0 ? d : process.argv[i + 1]; };
const out = process.argv[2], n = +arg('n', 30000);
// Titles added in round 4. "other" holds documents outside the ten types, so the readers also learn to say "none of these".
const NEW = {
  ...R4.TITLES,
  other: ['ใบเสนอราคา|QUOTATION', 'ใบสั่งซื้อ|PURCHASE ORDER', 'ใบส่งของ|DELIVERY NOTE', 'ใบส่งสินค้า|DELIVERY ORDER', 'ใบลดหนี้|CREDIT NOTE', 'ใบเพิ่มหนี้|DEBIT NOTE', 'ใบรับรองเงินเดือน|SALARY CERTIFICATE', 'หนังสือมอบอำนาจ|POWER OF ATTORNEY',
    'สัญญาเช่า|RENTAL AGREEMENT', 'สัญญาจ้างงาน|EMPLOYMENT CONTRACT', 'ใบสมัครงาน|APPLICATION FORM', 'ประกาศ|ANNOUNCEMENT', 'รายงานประจำปี|ANNUAL REPORT', 'ใบรับประกัน|WARRANTY CARD', 'ใบเบิกเงิน|PAYMENT REQUEST', 'ใบสำคัญจ่าย|PAYMENT VOUCHER', 'ใบลาพักร้อน|LEAVE FORM',
    'หนังสือรับรอง|CERTIFICATE', 'ใบนัดหมาย|APPOINTMENT', 'รายการสินค้า|PRICE LIST', 'บัตรประจำตัว|IDENTITY CARD', 'ใบปลิว|LEAFLET', 'ตารางเรียน|TIMETABLE', 'ใบขนสินค้า|CUSTOMS FORM', 'กรมธรรม์ประกันภัย|INSURANCE POLICY', 'คำขอเปิดบัญชี|ACCOUNT OPENING FORM', 'แบบฟอร์มลงทะเบียน|REGISTRATION FORM', 'ใบตรวจรับงาน|INSPECTION REPORT'].map((s) => s.split('|')),
};
const round = arg('round', '4'), eleven = round === '11', ten = round === '10' || eleven, nine = round === '9', eight = round === '8' || nine || ten, seven = round === '7' || eight, six = round === '6', five = round === '5' || six || seven, pre = five ? `r${round}_` : ''; // five: every line of a title gets its own label
const order = ten ? ['invoice', 'receipt', 'invoice', 'receipt', 'tax_invoice', 'invoice', 'other'] : nine ? ['invoice', 'receipt', 'invoice', 'receipt', 'invoice', 'tax_invoice', 'other'] : eight ? ['invoice', 'tax_invoice', 'receipt', 'other', 'receipt', 'invoice', 'tax_invoice', 'credit_card_statement', 'other', 'receipt', 'bank_statement', 'payslip', 'withholding_tax'] : seven ? ['invoice', 'tax_invoice', 'receipt', 'invoice', 'tax_invoice', 'other', 'invoice', 'tax_invoice', 'receipt', 'credit_card_statement', 'payslip', 'withholding_tax', 'bank_statement'] : six ? ['invoice', 'tax_invoice', 'receipt', 'other', 'invoice', 'tax_invoice', 'receipt', 'other', 'bank_statement', 'credit_card_statement', 'payslip'] : five ? ['other', 'invoice', 'other', 'tax_invoice', 'other', 'receipt', 'other', 'bank_statement', 'other', 'credit_card_statement'] : ['invoice', 'tax_invoice', 'invoice', 'tax_invoice', 'invoice', 'other', 'receipt', 'other', ...Object.keys(TITLES).slice(2)]; // look-alikes and unknown titles come up more often
// Two titles may share a line or take one line each, so round 5 labels every line by the words on it:
// [what its first words say, which of the ten types comes first on the whole line]. Empty when a title is cut in the middle.
const plain = (s) => s.toUpperCase().replace(/\s/g, '');
const KNOWN = [...Object.entries(R4.TITLES), ...Object.entries(R5.TITLES), ...Object.entries(R6.TITLES), ...Object.entries(R8.TITLES), ...Object.entries(R9.TITLES), ...Object.entries(R10.TITLES), ...Object.entries(R11.TITLES)].flatMap(([t, list]) => list.flatMap((names) => names.filter((s) => !s.includes('/')).map((s) => [plain(s), t])))
  .concat(['ใบส่งของ', 'ใบส่งสินค้า', 'DELIVERY NOTE', 'DELIVERY ORDER'].map((s) => [plain(s), 'other'])).sort((a, b) => b[0].length - a[0].length);
const say = (s) => (KNOWN.find(([k]) => plain(s).startsWith(k)) || [])[1];
const labels = (text) => { const all = text.split('/').map(say), first = all[0]; return first ? [first, all.find((t) => t && t !== 'other') || 'other'] : ['', '']; };
function visualLines(e) { // runs in the page
  const out = [], walk = document.createTreeWalker(e, NodeFilter.SHOW_TEXT), q = document.createRange();
  for (let n; (n = walk.nextNode());) for (let i = 0; i < n.length; i++) {
    q.setStart(n, i); q.setEnd(n, i + 1); const b = q.getBoundingClientRect(), l = out[out.length - 1];
    if (!b.width && !b.height) continue;
    if (l && Math.abs((b.top + b.bottom) / 2 - (l.box[1] + l.box[3]) / 2) < 0.5 * (l.box[3] - l.box[1])) { l.text += n.data[i]; l.box = [Math.min(l.box[0], b.left), Math.min(l.box[1], b.top), Math.max(l.box[2], b.right), Math.max(l.box[3], b.bottom)]; }
    else out.push({ text: n.data[i], box: [b.left, b.top, b.right, b.bottom] });
  }
  return out;
}
const face = (f) => ['Regular', 'Bold'].filter((w) => fs.existsSync(`${__dirname}/fonts/${f}-${w}.ttf`)).map((w) => `@font-face{font-family:${f};font-weight:${w === 'Bold' ? 700 : 400};src:url(data:font/ttf;base64,${fs.readFileSync(`${__dirname}/fonts/${f}-${w}.ttf`).toString('base64')})}`).join('');
const css = [...L.FONTS, ...L.HAND, ...MONO].map(face).join('') + `*{box-sizing:border-box}body{margin:0;color:#222;line-height:1.5}.doc{overflow:hidden}.row{display:flex;justify-content:space-between;gap:14px}.g{color:#666}.s{font-size:.86em}table{width:100%;border-collapse:collapse}.box{border:1px solid #999;padding:12px 16px}`;
(async () => {
  for (const t of Object.keys(NEW)) fs.mkdirSync(path.join(out, t), { recursive: true });
  const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  let next = 0;
  const where = []; // the box of each title, so a found text line can be checked against it
  await Promise.all([1, 2, 3, 4].map(async () => {
    const page = await browser.newPage({ viewport: { width: 1200, height: 500 } });
    await page.setContent(`<style>${css}</style><div id="root"></div>`);
    await page.evaluate(`window.visualLines = ${visualLines}`);
    await page.evaluate((fs_) => Promise.all(fs_.flatMap((f) => [document.fonts.load(`16px ${f}`, 'กA'), document.fonts.load(`700 16px ${f}`, 'กA')])), L.FONTS);
    while (next < n) {
      const i = next++, t = order[i % order.length], x = L.context(`${five ? `r${round}` : ''}title/${i}`), [names, sub] = TITLES[t] || [], fresh = five || !names || x.r.chance(0.6);
      const w = x.r.int(800, 1050), who = x.r.chance(0.6) ? x.co : x.bank;
      const extra = `${x.addr()}<br>${x.r.chance(0.7) ? 'เลขประจำตัวผู้เสียภาษี ' + x.tax() : 'โทร ' + x.phone()}`;
      const under = `<div style="height:${x.r.int(8, 34)}px"></div>` + headBox(x, `${x.co2}<br>${x.addr()}<br>วันที่ ${x.date()}`);
      let top, note = '';
      if (fresh) { const o = R4.setup(x); top = (eight ? R8.heads : seven ? R7.top : six ? R6.band : R4.head)(x, o, who === x.co ? o.co : o.bank, R4.title(x, o, five ? R5.spaced(x, (eleven ? R11 : ten ? R10 : nine ? R9 : eight ? R8 : seven ? R7 : six ? R6 : R5).TITLES[t]) : NEW[t]), extra, six || eight ? 50 : undefined); if (seven && R7.MENTION[t]) note = `<div class="s">${R7.mention(x, o, t)}</div>`; } else top = L.header(x, who, x.r.pick(names), sub, extra);
      const body = top + note + under;
      const html = `<div class="doc" style="width:${w}px;height:${Math.round(w * 0.35)}px;padding:50px ${x.padX}px;background:${x.paper}">${body}</div>`;
      const { title, lines, ...box } = await page.evaluate(([h, f, s]) => { const e = document.getElementById('root'); e.style.cssText = `font-family:${f};font-size:${s}px`; e.innerHTML = h; const b = e.firstElementChild.getBoundingClientRect(), q = document.createRange(); q.selectNodeContents(e.querySelector('[data-title]')); const v = q.getBoundingClientRect(); return { width: b.width, height: b.height, title: [v.x, v.y, v.right, v.bottom].map(Math.round), lines: visualLines(e.querySelector('[data-title]')) }; }, [html, x.font, x.fs]);
      await page.screenshot({ path: path.join(out, t, `${pre}${String(i).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 90, clip: { x: 0, y: 0, ...box } });
      const file = `${t}/${pre}${String(i).padStart(5, '0')}.jpg`;
      if (five) for (const l of lines) where.push([file, ...labels(l.text), ...l.box.map(Math.round)].join(','));
      else where.push([file, t, t, ...title].join(','));
    }
  }));
  const list = path.join(out, 'titles.csv'), old = five && fs.existsSync(list) ? fs.readFileSync(list, 'utf8').trim().split('\n').slice(1).filter((l) => !l.includes(`/${pre}`)) : [];
  fs.writeFileSync(list, 'file,label,whole,x0,y0,x1,y1\n' + [...old, ...where.sort()].join('\n') + '\n');
  await browser.close();
})();
