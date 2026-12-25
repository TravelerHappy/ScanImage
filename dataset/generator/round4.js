// Layouts added in round 4: Thai utility bills, billing notes, A4 receipts, statement continuation pages, English and bilingual forms.
// Field lists follow public guidance (Revenue Department, bank and accounting help pages); positions, names, numbers and brands are invented.
// Every entry has { train: [...], unseen: fn }. The unseen layout is never used for training.
const L = require('./lib'), V = require('./varied');
const { kv, table, qr, barcode, money, round2, pad, logo } = L;

const FIRST = ['Sommut', 'Jamlong', 'Thotsop', 'Tuayang', 'Manee', 'Piti', 'Chujai', 'Weera'], LAST = ['Baimaiplee', 'Fakhram', 'Saithong', 'Mekloi', 'Namkhang', 'Daokrajai'];
const CO = ['Somjeed Trading', 'Flying Whale', 'Moon Rabbit', 'Winged Turtle', 'Tiny Elephant Logistics', 'Paper Boat', 'Little Dino', 'Nine Tail Cat'];
const BANK = ['Farsai', 'Tonkla', 'Hinghoi', 'Mekkhao', 'Platapian', 'Daonuea', 'Lukpong', 'Baibua', 'Kanghan', 'Hoisang'];
const GOODS = { 'กระดาษ A4': 'A4 paper', 'หมึกพิมพ์': 'Printer ink', 'แฟ้มเอกสาร': 'Document folder', 'ปากกาลูกลื่น': 'Ballpoint pen', 'โต๊ะทำงาน': 'Office desk', 'เก้าอี้สำนักงาน': 'Office chair', 'ค่าบริการติดตั้ง': 'Installation fee', 'สายไฟ': 'Electric cable', 'หลอดไฟ LED': 'LED bulb', 'กล่องพัสดุ': 'Parcel box', 'ค่าออกแบบ': 'Design service', 'ค่าขนส่ง': 'Delivery fee', 'น้ำดื่ม': 'Drinking water', 'ค่าบำรุงรักษา': 'Maintenance fee' };
const MEN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

// Language, invented people and blank-form mode for one document. 60% Thai, 20% English, 20% bilingual, the same for every type.
function setup(x) {
  const r = x.r, lang = r.pick(['th', 'th', 'th', 'en', 'both']), join = r.int(0, 2), blank = r.chance(0.06);
  const t = (th, en) => (lang === 'th' ? th : lang === 'en' ? en : join === 0 ? `${th} / ${en}` : join === 1 ? `${th}<br><span class="s g">${en}</span>` : `${th} (${en})`);
  const en = lang === 'en', dots = () => '.'.repeat(r.int(10, 30));
  const [ca, cb] = r.sample(CO, 2);
  const o = {
    r, lang, en, blank, t, one: (th, e) => (en ? e : th), v: (s) => (blank ? dots() : s),
    name: () => o.v(en ? `${r.pick(['Mr. ', 'Ms. ', ''])}${r.pick(FIRST)} ${r.pick(LAST)}` : x.name()),
    co: en ? ca + ' Co., Ltd.' : x.co, co2: en ? cb + ' Co., Ltd.' : x.co2,
    addr: () => o.v(en ? `${r.int(1, 999)}/${r.int(1, 99)} Rainbow Road, Bangkok 00000` : x.addr()),
    bank: en ? BANK[L.BANKS.indexOf(x.bank)] + ' Bank' : x.bank, bank2: en ? BANK[L.BANKS.indexOf(x.bank2)] + ' Bank' : x.bank2,
    date: (d, m) => o.v(en ? `${pad(d || x.d)} ${MEN[((m || x.mo) - 1) % 12].slice(0, 3)} ${x.y - 543}` : x.date(d, m)),
    month: () => o.v(en ? `${MEN[x.mo - 1]} ${x.y - 543}` : `${L.MONTHS[x.mo - 1]} ${x.y}`),
    m: (n) => (blank ? '' : money(n)), tax: () => o.v(x.tax()), no: (p, n) => o.v(p + r.digits(n)),
    branch: () => r.pick([t('สำนักงานใหญ่', 'Head office'), `${t('สาขาที่', 'Branch')} ${pad(r.int(1, 30)).padStart(5, '0')}`]),
  };
  return o;
}
const gap = (x, a = 8, b = 30) => `<div style="height:${x.r.int(a, b)}px"></div>`;
const shuffle = (x, a) => x.r.sample(a, a.length);
const sheet = (x, w, h, body, extra = '') => `<div class="doc" style="position:relative;width:${w}px;min-height:${h}px;padding:${x.r.int(24, 64)}px ${x.padX}px;font-size:${x.r.int(13, 19)}px;line-height:${x.r.pick([1.3, 1.45, 1.6])};background:${x.paper};${extra}">${body}</div>`;
const A4 = (x, body) => { const w = x.r.int(820, 1050); return sheet(x, w, Math.round(w * x.r.pick([1.25, 1.414, 1.414])), body); };
const HALF = (x, body) => { const w = x.r.int(950, 1250); return sheet(x, w, Math.round(w * x.r.uniform(0.5, 0.72)), body); };
const lift = (x) => { x.r.uniform = (a, b) => a + x.r.next() * (b - a); return x; };
const grid = (x, rows, n = 3) => `<div style="display:grid;grid-template-columns:repeat(${n},1fr);gap:${x.r.int(4, 14)}px ${x.r.int(10, 26)}px">${rows.map(([k, v]) => `<div><div class="g s">${k}</div><div>${v}</div></div>`).join('')}</div>`;
const facts = (x, rows) => x.r.pick([() => kv(rows), () => grid(x, rows, x.r.int(2, 4)), () => rows.map(([k, v]) => `<div>${k}: ${v}</div>`).join(''), () => kv(rows, `width:${x.r.int(320, 460)}px;margin-left:auto`)])();
const panel = (x, h) => x.r.pick([h, `<div class="box">${h}</div>`, `<div style="background:${x.light};padding:12px 16px;border-radius:${x.r.int(0, 14)}px">${h}</div>`, `<div style="border:1.5px solid ${x.c};padding:10px 14px">${h}</div>`, `<div style="border-left:5px solid ${x.c};padding:4px 14px">${h}</div>`]);
const line = (x, label, w = 230) => `<div style="width:${w}px;text-align:center">${L.signature(x)}<div style="border-top:1px dotted #333;padding-top:4px">${label}</div></div>`;
const signs = (x, labels) => `<div style="display:flex;justify-content:${labels.length > 1 ? 'space-around' : 'flex-end'};margin-top:${x.r.int(20, 70)}px;align-items:flex-end">${labels.map((l) => line(x, l)).join('')}</div>`;
const pays = (x, o) => x.r.pick(['', `<div class="row" style="align-items:center;margin-top:16px"><div class="s">${o.t('ชำระผ่านเคาน์เตอร์หรือแอปธนาคาร', 'Pay at a counter or by mobile app')}<br>Ref.1 ${x.r.digits(12)}&nbsp;&nbsp;Ref.2 ${x.r.digits(10)}</div>${x.r.chance(0.5) ? barcode(x, x.r.int(200, 320)) : qr(x, x.r.int(80, 130))}</div>`, `<div style="text-align:center;margin-top:16px">${qr(x, x.r.int(90, 150))}</div>`]);

// The same headers serve every type, so that only the words of the title tell the types apart.
function head(x, o, who, title, sub = '') {
  const r = x.r, T = `<div data-title style="display:inline-block;font-size:${r.int(22, 40)}px;font-weight:${r.pick([400, 700, 700])};line-height:1.35;color:${r.pick([x.c, x.c, '#222', '#b3202a'])}">${title}</div>`;
  const lg = r.chance(0.7) ? logo(x, r.int(36, 74)) : '', W = `<div><b style="font-size:${r.int(16, 24)}px">${who}</b><div class="g s">${sub}</div></div>`;
  return r.pick([
    () => L.header(x, who, title, '', sub),
    () => `<div class="row" style="align-items:center"><div style="display:flex;gap:12px;align-items:center">${lg}${W}</div>${T}</div>`,
    () => `<div style="text-align:center"><div style="display:inline-block;border:2px solid ${x.c};border-radius:${r.int(0, 14)}px;padding:4px 26px">${T}</div></div>${gap(x)}${W}`,
    () => `<div style="text-align:center">${T}</div><div style="text-align:center">${W}</div>`,
    () => `<div class="row"><div>${T}</div><div style="text-align:right;display:flex;gap:12px">${W}${lg}</div></div><div style="border-top:${r.int(1, 5)}px solid ${x.c};margin-top:10px"></div>`,
    () => `<div style="display:flex;gap:12px;align-items:center">${lg}${W}</div>${gap(x, 6, 18)}${T}`,
    () => `<div style="background:${x.light};padding:14px 18px" class="row"><div>${W}</div><div>${T}</div></div>`,
  ])();
}

// ---------- goods and services: invoice, tax invoice and receipt share all of this ----------
function sale(x, o) {
  const r = x.r, items = r.sample(Object.keys(GOODS), r.int(1, 8)).map((n) => { const q = r.int(1, 40), p = r.int(10, 2500); return [o.one(n, GOODS[n]), q, p, q * p]; });
  const sub = items.reduce((a, i) => a + i[3], 0), vat = round2(sub * 0.07);
  return { items, sub, vat, total: round2(sub + vat) };
}
const TITLE = {
  invoice: [['ใบแจ้งหนี้', 'INVOICE'], ['ใบแจ้งหนี้', 'INVOICE'], ['ใบแจ้งหนี้/ใบส่งของ', 'INVOICE / DELIVERY NOTE'], ['ใบแจ้งหนี้/ใบกำกับภาษี', 'INVOICE / TAX INVOICE'], ['ใบวางบิล', 'BILLING NOTE'], ['ใบแจ้งค่าบริการ', 'SERVICE INVOICE']],
  tax_invoice: [['ใบกำกับภาษี', 'TAX INVOICE'], ['ใบกำกับภาษี', 'TAX INVOICE'], ['ใบกำกับภาษี/ใบเสร็จรับเงิน', 'TAX INVOICE / RECEIPT'], ['ใบกำกับภาษี/ใบส่งของ', 'TAX INVOICE / DELIVERY ORDER'], ['ใบกำกับภาษี/ใบแจ้งหนี้', 'TAX INVOICE / INVOICE']],
  receipt: [['ใบเสร็จรับเงิน', 'RECEIPT'], ['ใบเสร็จรับเงิน', 'OFFICIAL RECEIPT'], ['ใบเสร็จรับเงิน/ใบกำกับภาษี', 'RECEIPT / TAX INVOICE'], ['ใบเสร็จรับเงิน/ใบกำกับภาษี', 'RECEIPT / TAX INVOICE']],
};
const title = (x, o, list) => { const [th, en] = x.r.pick(list); return o.lang === 'both' ? x.r.pick([`${th}<br><span style="font-size:.6em">${en}</span>`, `${th} ${en}`]) : o.one(th, en); };
const CARD_T = [['ใบแจ้งยอดบัญชีบัตรเครดิต', 'CREDIT CARD STATEMENT'], ['ใบแจ้งยอดบัตรเครดิต', 'CREDIT CARD STATEMENT'], ['ใบแจ้งยอดการใช้บัตร', 'CARD STATEMENT'], ['รายการใช้บัตรเครดิต', 'CREDIT CARD STATEMENT']];
const PAY_T = [['สลิปเงินเดือน', 'PAY SLIP'], ['ใบแจ้งเงินเดือน', 'PAYSLIP'], ['ใบจ่ายเงินเดือน', 'SALARY SLIP'], ['ใบแจ้งรายได้', 'EARNINGS STATEMENT']];
const WHT_T = [['หนังสือรับรองการหักภาษี ณ ที่จ่าย', 'WITHHOLDING TAX CERTIFICATE']];
const copyMark = (x, o) => (x.r.chance(0.4) ? `<div style="text-align:${x.r.pick(['right', 'left', 'center'])}" class="s">${x.r.pick([o.t('ต้นฉบับ', 'ORIGINAL'), o.t('สำเนา', 'COPY'), '(' + o.t('เอกสารออกเป็นชุด', 'Issued as a set') + ')', o.t('สำหรับลูกค้า', 'For customer')])}</div>` : '');
function trade(kind, look, names = TITLE[kind].filter((a) => a[0] !== 'ใบวางบิล')) { // names: round 5 passes other titles for the same sheet
  return (x) => {
    lift(x); const o = setup(x), r = x.r, s = sale(x, o), t = o.t;
    const paid = kind === 'receipt';
    const h = head(x, o, o.co, title(x, o, names), `${o.addr()}<br>${t('เลขประจำตัวผู้เสียภาษี', 'Tax ID')} ${o.tax()} ${r.chance(0.5) ? o.branch() : ''}`);
    const cust = panel(x, `${t(paid ? 'ได้รับเงินจาก' : 'ลูกค้า', paid ? 'Received from' : 'Bill to')}<br><b>${r.chance(0.7) ? o.v(o.co2) : o.name()}</b><br>${o.addr()}${r.chance(0.6) ? `<br>${t('เลขประจำตัวผู้เสียภาษี', 'Tax ID')} ${o.tax()} ${r.chance(0.5) ? o.branch() : ''}` : ''}`);
    const meta = panel(x, facts(x, [[t('เลขที่', 'No.'), o.no(r.pick(['', 'IV', 'RE', 'TX', 'A-']), 7)], [t('วันที่', 'Date'), o.date()], ...(!paid && kind !== 'other' && r.chance(0.6) ? [[t('ครบกำหนด', 'Due date'), o.date(x.d, x.mo + 1)]] : []), ...(r.chance(0.4) ? [[t('อ้างอิง', 'Ref.'), o.no('PO', 5)]] : []), ...(r.chance(0.3) ? [[t('พนักงานขาย', 'Sales'), o.name()]] : [])]));
    const cols = [...(r.chance(0.7) ? [[t('ลำดับ', 'No.')]] : []), [t('รายการ', 'Description')], [t('จำนวน', 'Qty'), 1], [t('ราคาต่อหน่วย', 'Unit price'), 1], [t('จำนวนเงิน', 'Amount'), 1]];
    const rows = s.items.map((i, k) => [...(cols.length === 5 ? [String(k + 1)] : []), ...i.map((v, j) => (j ? (o.blank ? '' : j === 1 ? String(v) : v) : o.blank ? '' : v))]);
    while (rows.length < r.pick([0, 0, 6, 10])) rows.push(cols.map(() => ''));
    const items = table(x, cols, rows);
    const sums = kv([[t('รวมเป็นเงิน', 'Subtotal'), o.m(s.sub)], [t('ภาษีมูลค่าเพิ่ม 7%', 'VAT 7%'), o.m(s.vat)], [`<b>${t('จำนวนเงินรวมทั้งสิ้น', 'Grand total')}</b>`, `<b>${o.m(s.total)}</b>`]], `width:${r.int(330, 430)}px;margin-left:auto`);
    const words = r.chance(0.5) && !o.en ? `<div style="background:${x.light};padding:6px 12px">(${o.v(L.bahtText(Math.floor(s.total) % 999999))})</div>` : '';
    const how = paid
      ? `<div>${t('ชำระโดย', 'Paid by')} ${[t('เงินสด', 'Cash'), t('โอนเงิน', 'Transfer'), t('เช็ค', 'Cheque')].map((n, i) => `${i === 0 ? '☑' : '☐'} ${n}`).join('&nbsp;&nbsp;')}</div>`
      : r.pick(['', `<div>${t('โอนเข้าบัญชี', 'Pay to')} ${o.bank} ${o.v(x.acct())}</div>`]);
    const sg = signs(x, paid ? [t('ผู้รับเงิน', 'Received by'), ...(r.chance(0.4) ? [t('ผู้จัดการ', 'Manager')] : [])] : r.pick([[t('ผู้รับสินค้า', 'Received by'), t('ผู้มีอำนาจลงนาม', 'Authorized signature')], [t('ผู้มีอำนาจลงนาม', 'Authorized signature')]]));
    const big = `<div style="text-align:${r.pick(['left', 'right', 'center'])}"><span class="g">${t('จำนวนเงินรวมทั้งสิ้น', 'Grand total')}</span><div style="font-size:${r.int(28, 44)}px;font-weight:700;color:${x.c}">${o.m(s.total) || '........'} ${o.one('บาท', 'THB')}</div></div>`;
    if (look === 'striped') { // continuous printer paper, landscape: kept for the unseen test
      const holes = `background:radial-gradient(circle at 12px 14px,#bbb 5px,#fff0 6px) 0 0/24px 28px repeat-y,radial-gradient(circle at 12px 14px,#bbb 5px,#fff0 6px) 100% 0/24px 28px repeat-y,repeating-linear-gradient(#fff 0 26px,${x.light} 26px 52px)`;
      return `<div class="doc" style="width:1250px;min-height:${r.int(720, 860)}px;padding:34px 60px;font:${r.int(15, 18)}px ${r.pick(V.MONO)},Sarabun;${holes}"><div class="row"><div>${o.co}<br>${o.addr()}</div>${meta}</div><div style="text-align:center" ><span data-title style="font-size:30px;font-weight:700">${title(x, o, names)}</span></div>${cust}${gap(x)}${table(x, cols, rows, 4)}${sums}<div class="row">${how}${sg}</div></div>`;
    }
    const parts = r.pick([
      [copyMark(x, o), h, `<div class="row" style="align-items:flex-start"><div style="flex:1.3">${cust}</div><div style="flex:1">${meta}</div></div>`, items, sums, words, how, sg],
      [h, big, meta, cust, items, sums, how, sg],
      [h, meta, cust, items, `<div class="row"><div style="flex:1">${words}${how}</div><div>${sums}</div></div>`, sg, copyMark(x, o)],
      [copyMark(x, o), h, `<div class="row"><div style="flex:1">${meta}</div><div style="flex:1.2">${cust}</div></div>`, items, words, sums, sg, how],
    ]);
    return (r.chance(0.3) ? HALF : A4)(x, parts.filter(Boolean).join(gap(x)) + (paid || kind === 'other' ? '' : pays(x, o)));
  };
}
const shortTax = (x) => { // abbreviated tax invoice on a small sheet
  lift(x); const o = setup(x), s = sale(x, o), t = o.t;
  return sheet(x, x.r.int(560, 760), x.r.int(600, 900), `${head(x, o, o.co, o.t('ใบกำกับภาษีอย่างย่อ', 'TAX INVOICE (ABB)'), `${t('เลขประจำตัวผู้เสียภาษี', 'Tax ID')} ${o.tax()} ${o.branch()}`)}${gap(x)}${facts(x, [[t('เลขที่', 'No.'), o.no('', 8)], [t('วันที่', 'Date'), o.date()]])}${gap(x)}${table(x, [[t('รายการ', 'Item')], [t('จำนวน', 'Qty'), 1], [t('จำนวนเงิน', 'Amount'), 1]], s.items.map((i) => [i[0], String(i[1]), o.blank ? '' : i[3]]))}${kv([[`<b>${t('รวมทั้งสิ้น', 'Total')}</b>`, `<b>${o.m(s.sub)}</b>`]])}<div class="g s">${t('ราคารวมภาษีมูลค่าเพิ่มแล้ว', 'VAT included')}</div>`);
};
const billing = (x) => { // one note that lists many invoices
  lift(x); const o = setup(x), t = o.t, n = x.r.int(2, 12);
  const list = Array.from({ length: n }, (_, i) => [String(i + 1), o.no('IV', 6), o.date(x.r.int(1, 28)), o.date(x.r.int(1, 28), x.mo + 1), x.r.int(500, 90000)]), sum = list.reduce((a, r) => a + r[4], 0);
  return (x.r.chance(0.35) ? HALF : A4)(x, [head(x, o, o.co, title(x, o, [['ใบวางบิล', 'BILLING NOTE'], ['ใบวางบิล/ใบแจ้งหนี้', 'BILLING NOTE / INVOICE'], ['ใบแจ้งหนี้/ใบวางบิล', 'INVOICE / BILLING NOTE']]), o.addr()), ...shuffle(x, [panel(x, `${t('ลูกค้า', 'Customer')} <b>${o.co2}</b><br>${o.addr()}`), facts(x, [[t('เลขที่', 'No.'), o.no('BL', 6)], [t('วันที่', 'Date'), o.date()]])]),
    table(x, [[t('ลำดับ', 'No.')], [t('เลขที่ใบแจ้งหนี้', 'Invoice no.')], [t('ลงวันที่', 'Dated')], [t('วันครบกำหนด', 'Due')], [t('จำนวนเงิน', 'Amount'), 1]], o.blank ? list.map(() => ['', '', '', '', '']) : list), kv([[`<b>${t('รวมทั้งสิ้น', 'Total')}</b>`, `<b>${o.m(sum)}</b>`]], 'width:360px;margin-left:auto'),
    `<div>${t('นัดชำระเงินวันที่', 'Payment date')} ${x.r.chance(0.5) ? '......................' : o.date(x.d, x.mo + 1)}</div>`, signs(x, [t('ผู้รับวางบิล', 'Received by'), t('ผู้วางบิล', 'Billed by')])].join(gap(x)));
};

// ---------- utility bills: an invoice while unpaid, a receipt once a collector has signed for the money ----------
const UTILITY = {
  power: { who: ['การไฟฟ้าเมืองสายรุ้ง', 'Rainbow City Electricity'], bill: [['ใบแจ้งค่าไฟฟ้า', 'ELECTRICITY BILL'], ['ใบแจ้งหนี้ค่าไฟฟ้า', 'ELECTRICITY INVOICE'], ['บิลค่าไฟฟ้า', 'ELECTRICITY BILL']], paid: ['ใบเสร็จรับเงินค่าไฟฟ้า', 'ELECTRICITY RECEIPT'], unit: ['หน่วย', 'kWh'], fee: [['ค่าพลังงานไฟฟ้า', 'Energy charge'], ['ค่าบริการรายเดือน', 'Service charge'], ['ค่า Ft', 'Ft charge']] },
  water: { who: ['การประปาเมืองก้อนเมฆ', 'Cloud City Waterworks'], bill: [['ใบแจ้งค่าน้ำประปา', 'WATER BILL'], ['บิลค่าน้ำประปา', 'WATER BILL'], ['ใบแจ้งหนี้ค่าน้ำ', 'WATER INVOICE']], paid: ['ใบเสร็จรับเงินค่าน้ำประปา', 'WATER RECEIPT'], unit: ['ลบ.ม.', 'm³'], fee: [['ค่าน้ำประปา', 'Water charge'], ['ค่าบริการทั่วไป', 'Service charge'], ['ค่าเช่ามาตรวัดน้ำ', 'Meter rent']] },
  phone: { who: ['หิ่งห้อยโทรคมนาคม', 'Hinghoi Telecom'], bill: [['ใบแจ้งค่าบริการ', 'SERVICE BILL'], ['ใบแจ้งค่าโทรศัพท์', 'TELEPHONE BILL'], ['ใบแจ้งค่าบริการอินเทอร์เน็ต', 'INTERNET BILL']], paid: ['ใบเสร็จรับเงินค่าบริการ', 'SERVICE RECEIPT'], unit: ['นาที', 'min'], fee: [['ค่าบริการรายเดือน', 'Monthly fee'], ['ค่าโทรส่วนเกิน', 'Extra calls'], ['ค่าอินเทอร์เน็ต', 'Internet']] },
};
const utility = (paid, form) => (x) => {
  lift(x); const o = setup(x), r = x.r, t = o.t, k = r.pick(Object.keys(UTILITY)), u = UTILITY[k], prev = r.int(100, 9000), used = r.int(5, 480), rate = r.int(300, 900) / 100;
  if (r.chance(0.12)) { o.blank = true; o.v = () => '.'.repeat(r.int(10, 34)); o.m = () => ''; }
  const f = u.fee.map(([a, b], i) => [t(a, b), i ? r.int(500, 9000) / 100 : round2(used * rate)]), sub = round2(f.reduce((a, b) => a + b[1], 0)), vat = round2(sub * 0.07), total = round2(sub + vat);
  const who = o.one(...u.who), h = head(x, o, who, paid ? o.lang === 'both' ? `${u.paid[0]}<br><span style="font-size:.6em">${u.paid[1]}</span>` : o.one(...u.paid) : title(x, o, u.bill), r.chance(0.6) ? o.addr() : '');
  const cust = panel(x, `${t('ชื่อ', 'Name')} ${o.name()}<br>${t('ที่อยู่', 'Address')} ${o.addr()}`);
  const ids = facts(x, r.sample([[t('หมายเลขผู้ใช้', 'Customer no.'), o.no('', 12)], [t('เลขที่ใบแจ้ง', 'Invoice no.'), o.no('', 10)], [t('ประจำเดือน', 'Bill period'), o.month()], [t('วันที่อ่านหน่วย', 'Reading date'), o.date()], [t('รหัสเครื่องวัด', 'Meter no.'), o.no('', 8)], [t('สาย', 'Route'), o.no('', 4)], [t('ประเภท', 'Type'), o.no('', 4)]], r.int(3, 7)));
  const meter = k === 'phone' ? '' : table(x, [[t('เลขครั้งหลัง', 'Current reading'), 1], [t('เลขครั้งก่อน', 'Previous reading'), 1], [`${t('จำนวนที่ใช้', 'Used')} (${o.one(...u.unit)})`, 1]], [o.blank ? ['', '', ''] : [String(prev + used), String(prev), String(used)]]);
  const fees = table(x, [[t('รายการ', 'Description')], [t('จำนวนเงิน', 'Amount'), 1]], [...f.map((a) => [a[0], o.blank ? '' : a[1]]), [t('ภาษีมูลค่าเพิ่ม 7%', 'VAT 7%'), o.blank ? '' : vat], [`<b>${t('รวมเงิน', 'Total')}</b>`, `<b>${o.m(total)}</b>`]]);
  const past = r.chance(0.45) ? table(x, [[t('วันที่จด', 'Date')], [o.one(...u.unit), 1]], Array.from({ length: r.int(3, 6) }, (_, i) => [o.date(r.int(1, 28), ((x.mo + 10 - i) % 12) + 1), String(r.int(5, 480))])) : '';
  const due = `<div style="border:2px solid ${x.c};padding:10px 16px" class="row"><b>${paid ? t('ได้รับเงินแล้ว', 'PAID') : t('กรุณาชำระภายใน', 'Please pay by')} ${paid ? '' : o.date(x.d, x.mo + 1)}</b><b style="font-size:1.4em">${o.m(total)}</b></div>`;
  const end = paid ? signs(x, r.pick([[t('ผู้เก็บเงิน', 'Collector')], [t('ผู้เก็บเงิน', 'Collector'), t('สมุห์บัญชี', 'Accountant')]])) : pays(x, o) + (r.chance(0.2) ? signs(x, [t('ผู้เก็บเงิน', 'Collector')]) : '');
  const mid = [cust, ids, meter, fees, past, due];
  if (form === 'two') return HALF(x, `${h}${gap(x)}<div style="display:flex;gap:26px"><div style="flex:1.2">${cust}${gap(x)}${meter}${gap(x)}${past}</div><div style="flex:1">${ids}${gap(x)}${fees}${gap(x)}${due}</div></div>${end}`);
  const body = [h, ...r.pick([mid, mid, [ids, cust, meter, past, fees, due], [cust, due, ids, meter, fees, past]]), end].filter(Boolean).join(gap(x));
  return r.pick([() => A4(x, body), () => sheet(x, r.int(420, 620), 700, body), () => sheet(x, r.int(640, 820), 700, body)])();
};
const bookReceipt = (x) => { // half-sheet from a receipt book
  lift(x); const o = setup(x), t = o.t, n = x.r.int(100, 90000), hand = (s) => `<span style="font-family:${x.hand};color:${x.ink};font-size:1.25em">${s}</span>`, f = (a, b) => `<div style="display:flex;margin-top:${x.r.int(8, 20)}px">${a}&nbsp;<span style="flex:1;border-bottom:1px dotted #444">${o.blank ? '' : hand(b)}</span></div>`;
  return HALF(x, `<div class="row s"><span>${t('เล่มที่', 'Book no.')} ${x.r.int(1, 60)}</span><span>${t('เลขที่', 'No.')} ${x.r.digits(4)}</span></div>${head(x, o, o.co, title(x, o, TITLE.receipt.slice(0, 2)), o.addr())}${f(t('วันที่', 'Date'), o.date())}${f(t('ได้รับเงินจาก', 'Received from'), o.name())}${f(t('เป็นค่า', 'For'), o.one(...x.r.pick([['ค่าเช่าห้อง', 'Room rent'], ['ค่าเล่าเรียน', 'Tuition fee'], ['ค่ามัดจำ', 'Deposit'], ['ค่าบริการ', 'Service']])))}${f(t('จำนวนเงิน', 'Amount'), `${o.en ? '' : L.bahtText(n)} (${money(n)})`)}${signs(x, [t('ผู้รับเงิน', 'Received by')])}`);
};
const schoolReceipt = (x) => { // unseen: numbered fee list with two signatures, amounts split into baht and satang
  lift(x); const o = setup(x), t = o.t, list = x.r.sample([['ค่าเทอม', 'Tuition'], ['ค่ากิจกรรม', 'Activities'], ['ค่าหนังสือ', 'Books'], ['ค่าประกัน', 'Insurance'], ['ค่าอาหารกลางวัน', 'Lunch'], ['ค่าคอมพิวเตอร์', 'Computer']], x.r.int(2, 6)).map((a) => [o.one(...a), x.r.int(100, 9000)]), sum = list.reduce((a, b) => a + b[1], 0);
  return sheet(x, 900, x.r.int(700, 1100), `<div style="text-align:center">${logo(x, 70)}<br><b style="font-size:22px">${o.one('โรงเรียนก้อนเมฆวิทยา', 'Cloud School')}</b><br><span data-title style="font-size:28px;font-weight:700">${title(x, o, TITLE.receipt.slice(0, 2))}</span></div><div class="row"><span>${t('ชื่อ', 'Name')} ${o.name()}</span><span>${o.date()}</span></div>${gap(x)}${table(x, [[t('ลำดับ', 'No.')], [t('รายการ', 'Item')], [t('บาท', 'Baht'), 1], [t('สต.', 'St.'), 1]], [...list.map((a, i) => [String(i + 1), a[0], o.blank ? '' : a[1].toLocaleString('en-US'), o.blank ? '' : '00']), ['', `<b>${t('รวม', 'Total')}</b>`, o.blank ? '' : sum.toLocaleString('en-US'), '00']], 5)}${signs(x, [t('ผู้รับเงิน', 'Received by'), t('ผู้ชำระเงิน', 'Paid by')])}`);
};

// ---------- bank records ----------
const KIND = [['ถอนเงินสด', 'Cash withdrawal', -1], ['โอนเงินออก', 'Transfer out', -1], ['ชำระค่าสินค้า', 'Bill payment', -1], ['ค่าธรรมเนียม', 'Fee', -1], ['ตัดบัตรเดบิต', 'Debit card', -1], ['รับโอนเงิน', 'Transfer in', 1], ['ฝากเงินสด', 'Cash deposit', 1], ['เงินเดือน', 'Salary', 1], ['ดอกเบี้ย', 'Interest', 1], ['ฝากเช็ค', 'Cheque deposit', 1]];
const CODE = ['DEP', 'W/D', 'NBD', 'NBW', 'INT', 'TX', 'CCB', 'RTD', 'COR', 'TRD', 'TRW', 'PC', 'CS', 'PCN', 'CSN', 'IN', 'CC', 'CM', 'CD', 'CW', 'C1', 'C2', 'XD', 'XW', 'FE', 'ATM', 'CSH', 'BSD', 'SWD', 'MOB'];
function history(x, o, n) {
  let bal = x.r.int(2000, 400000) + x.r.int(0, 99) / 100, day = 1; const open = round2(bal), rows = []; let inn = 0, out = 0;
  for (let i = 0; i < n; i++) {
    let k = x.r.pick(KIND); const amt = x.r.chance(0.5) ? x.r.int(1, 90) * 100 : x.r.int(500, 900000) / 100;
    if (k[2] < 0 && amt > bal) k = KIND[5];
    bal = round2(bal + k[2] * amt); if (k[2] > 0) inn += amt; else out += amt;
    day = Math.min(28, day + x.r.int(0, Math.max(1, Math.floor(40 / n))));
    rows.push({ day, date: x.r.next() && `${pad(day)}/${pad(x.mo)}/${String(x.y - (o.en ? 543 : 0)).slice(2)}`, time: `${pad(x.r.int(6, 22))}:${pad(x.r.int(0, 59))}`, k: o.one(k[0], k[1]), code: x.r.pick(CODE), out: k[2] < 0 ? amt : '', inn: k[2] > 0 ? amt : '', amt, sign: k[2], bal });
  }
  return { open, rows, inn: round2(inn), out: round2(out), close: bal };
}
const ST = [['รายการเดินบัญชี', 'ACCOUNT STATEMENT'], ['รายการเดินบัญชีเงินฝากออมทรัพย์', 'STATEMENT OF SAVINGS ACCOUNT'], ['รายการเดินบัญชีย้อนหลัง', 'BANK STATEMENT'], ['ใบแจ้งรายการบัญชี', 'STATEMENT OF ACCOUNT']];
const account = (x, o) => [[o.t('ชื่อบัญชี', 'Account name'), o.name()], [o.t('เลขที่บัญชี', 'Account no.'), o.v(x.acct())], [o.t('สาขา', 'Branch'), o.one(L.MONTHS[x.r.int(0, 11)] + 'บุรี', MEN[x.r.int(0, 11)] + ' Town')], [o.t('รอบระหว่างวันที่', 'Period'), `${o.date(1)} - ${o.date(28)}`]];
const statementBody = (x, o, l, first = true) => {
  const t = o.t, way = () => x.r.pick([['แอป', 'Mobile'], ['ATM', 'ATM'], ['สาขา', 'Branch'], ['ระบบ', 'Auto'], ['EDC', 'EDC']]);
  const peer = () => (x.r.chance(0.6) ? `<span class="s g">${o.one(x.r.pick(['จาก', 'ไปยัง']), x.r.pick(['From', 'To']))} ${o.one(x.bank2, o.bank2)} X${x.r.digits(4)}</span>` : '');
  return x.r.pick([
    () => table(x, [[t('วันที่', 'Date')], [t('เวลา', 'Time')], [t('รายการ', 'Description')], [t('ถอน', 'Withdrawal'), 1], [t('ฝาก', 'Deposit'), 1], [t('คงเหลือ', 'Balance'), 1], [t('ช่องทาง', 'Channel')]], [...(first ? [['', '', t('ยอดยกมา', 'Brought forward'), '', '', l.open, '']] : []), ...l.rows.map((r) => [r.date, r.time, r.k, r.out, r.inn, r.bal, o.one(...way())])]),
    () => table(x, [[t('วันที่', 'Date')], [t('รหัส', 'Code')], [t('รายละเอียด', 'Details')], [t('จำนวนเงิน', 'Amount'), 1], [t('คงเหลือ', 'Balance'), 1]], l.rows.map((r) => [r.date, r.code, `${r.k}<br>${peer()}`, `${r.sign < 0 ? '-' : '+'}${money(r.amt)}`, r.bal])),
    () => table(x, [[t('วันที่', 'Date')], [t('รายการ', 'Transaction')], [t('เลขที่เช็ค', 'Cheque no.')], [t('เดบิต', 'Debit'), 1], [t('เครดิต', 'Credit'), 1], [t('ยอดคงเหลือ', 'Balance'), 1]], [...l.rows.map((r) => [r.date, r.k, x.r.chance(0.15) ? x.r.digits(8) : '', r.out, r.inn, r.bal]), ['', `<b>${t('รวม', 'Total')}</b>`, '', l.out, l.inn, '']]),
  ])();
};
const statementFull = (x) => {
  lift(x); const o = setup(x), t = o.t, l = history(x, o, x.r.int(5, 24)), info = facts(x, account(x, o));
  const tot = facts(x, [[t('ยอดยกมา', 'Opening balance'), money(l.open)], [t('รวมฝาก', 'Total deposits'), money(l.inn)], [t('รวมถอน', 'Total withdrawals'), money(l.out)], [t('ยอดคงเหลือ', 'Closing balance'), money(l.close)]]);
  const who = panel(x, `<b>${o.name()}</b><br>${o.addr()}`), h = head(x, o, o.bank, title(x, o, ST), o.addr()), body = statementBody(x, o, l), end = x.r.chance(0.4) ? signs(x, [t('ผู้มีอำนาจลงนาม', 'Authorized signature')]) : '';
  return (x.r.chance(0.3) ? HALF : A4)(x, [h, ...x.r.pick([[who, info, tot, body], [info, body, tot], [`<div class="row"><div style="flex:1">${who}</div><div style="flex:1">${info}</div></div>`, body, tot], [info, tot, body]]), end, `<div class="s g" style="text-align:right">${t('หน้า', 'Page')} 1/${x.r.int(1, 9)}</div>`].join(gap(x)));
};
const statementNext = (x) => { // a later page: no title, only the account line and the table
  lift(x); const o = setup(x), t = o.t, l = history(x, o, x.r.int(12, 30));
  return (x.r.chance(0.35) ? HALF : A4)(x, `<div class="row s"><span>${o.bank}</span><span>${t('เลขที่บัญชี', 'Account no.')} ${x.acct()}</span><span>${t('หน้า', 'Page')} ${x.r.int(2, 9)}/9</span></div>${gap(x)}${statementBody(x, o, l, false)}${x.r.chance(0.4) ? `<div class="s g">${t('เอกสารนี้ออกโดยระบบอัตโนมัติ', 'This document is computer generated')}</div>` : ''}`);
};
const statementDays = (x) => { // unseen: entries grouped by day
  lift(x); const o = setup(x), t = o.t, l = history(x, o, x.r.int(7, 18)); let last = 0;
  const rows = l.rows.map((r) => `${r.day !== last && (last = r.day) ? `<div style="background:${x.mid};padding:5px 12px;margin-top:10px"><b>${o.date(r.day)}</b></div>` : ''}<div class="row" style="padding:7px 12px;border-bottom:1px solid #ddd"><span style="width:70px" class="g">${r.time}</span><span style="flex:1">${r.k}</span><span style="width:150px;text-align:right">${r.sign < 0 ? '-' : ''}${money(r.amt)}</span><span style="width:160px;text-align:right">${money(r.bal)}</span></div>`).join('');
  return A4(x, `<div class="row"><div data-title style="font-size:26px;font-weight:700">${title(x, o, ST)}</div><div>${o.bank}</div></div>${gap(x)}${grid(x, account(x, o), 2)}${gap(x)}${rows}<div class="row" style="padding:12px;font-weight:700"><span>${t('ยอดคงเหลือ', 'Closing balance')}</span><span>${money(l.close)}</span></div>`);
};
const PBG = (x) => x.r.pick([x.light, x.light, '#fff', '#fbf7ea', `linear-gradient(${x.r.int(0, 360)}deg,${x.light},#fff)`]);
const bookRows = (x, o, l) => {
  const t = o.t, mode = x.r.int(0, 3), sp = () => x.r.digits(x.r.int(3, 5)), star = (n) => (x.r.chance(0.15) ? '*' : '') + money(n);
  const cols = [[t('วันที่', 'DATE')], [t('รหัส', 'CODE')], [t('ถอน', 'WITHDRAWAL'), 1], [t('ฝาก', 'DEPOSIT'), 1], [t('คงเหลือ', 'BALANCE'), 1], [t('พนักงาน', 'TELLER')]];
  const rows = l.rows.map((r) => [r.date, r.code, r.out && star(r.out), r.inn && star(r.inn), star(r.bal), sp()]);
  const cut = (idx) => [idx.map((i) => cols[i]), rows.map((r) => idx.map((i) => r[i]))];
  if (mode === 3) return table(x, [cols[0], cols[1], [t('จำนวนเงิน', 'AMOUNT'), 1], cols[4]], l.rows.map((r) => [r.date, r.code, `${money(r.amt)}${r.sign < 0 ? '-' : '+'}`, star(r.bal)]), x.r.int(0, 5));
  return table(x, ...cut([[0, 1, 2, 3, 4, 5], [0, 1, 2, 3, 4], [5, 0, 1, 2, 3, 4]][mode]), x.r.int(0, 5));
};
const bookPage = (x) => { // printed rows that stop part-way down the page
  lift(x); const o = setup(x), l = history(x, o, x.r.int(1, 20)), w = x.r.int(720, 1050), h = Math.round(w * x.r.uniform(0.6, 0.95)), mono = x.r.chance(0.6) ? `font-family:${x.r.pick(V.MONO)},Sarabun;` : '';
  const ruled = x.r.chance(0.6) ? `repeating-linear-gradient(#fff0 0 ${x.r.int(26, 36)}px,${x.line} 36px 37px),` : '';
  const one = (rows) => `<div style="min-height:${h}px;padding:${x.r.int(16, 46)}px;${mono}">${bookRows(x, o, rows)}</div>`;
  const two = x.r.chance(0.35) ? `<div style="border-top:2px solid ${x.mid};box-shadow:0 -20px 24px -14px #0003"></div>${one(history(x, o, x.r.int(1, 12)))}` : '';
  return `<div class="doc" style="width:${w}px;background:${ruled}${PBG(x)};font-size:${x.r.int(14, 20)}px">${one(l)}${two}</div>`;
};
const bookFirst = (x) => { // the page that shows who owns the account
  lift(x); const o = setup(x), t = o.t, w = x.r.int(760, 1050), l = history(x, o, x.r.int(1, 8));
  const info = panel(x, x.r.pick([kv, (a) => a.map(([k, v]) => `<div>${k}&nbsp;&nbsp;<b>${v}</b></div>`).join('')])([...account(x, o).slice(0, 3), [t('ประเภทบัญชี', 'Account type'), t('ออมทรัพย์', 'Savings')], ...(x.r.chance(0.4) ? [[t('วันที่เปิดบัญชี', 'Opened'), o.date()]] : [])]));
  const brand = `<div style="display:flex;gap:12px;align-items:center">${logo(x, x.r.int(40, 80))}<div><b style="font-size:${x.r.int(20, 30)}px;color:${x.c}">${o.bank}</b><div>${t('สมุดคู่ฝาก', 'Passbook')}</div></div></div>`;
  const top = `<div style="min-height:${x.r.int(300, 520)}px;padding:${x.r.int(24, 48)}px">${shuffle(x, [brand, info]).join(gap(x, 20, 70))}${x.r.chance(0.6) ? signs(x, [t('ผู้มีอำนาจลงนาม', 'Authorized signature')]) : ''}</div>`;
  return `<div class="doc" style="width:${w}px;background:${PBG(x)};font-size:${x.r.int(15, 20)}px">${top}${x.r.chance(0.65) ? `<div style="border-top:2px solid ${x.mid};padding:30px;min-height:300px">${bookRows(x, o, l)}</div>` : ''}</div>`;
};
const bookWide = (x) => { // unseen: an open book turned sideways, both halves printed, row numbers in the fold
  lift(x); const o = setup(x), half = () => `<div style="flex:1;padding:26px 20px;font-family:${x.r.pick(V.MONO)},Sarabun">${bookRows(x, o, history(x, o, x.r.int(4, 14)))}</div>`;
  return `<div class="doc" style="width:1300px;min-height:${x.r.int(520, 700)}px;background:${PBG(x)};font-size:14px;display:flex">${half()}<div style="width:44px;background:linear-gradient(90deg,#0000,#0003,#0000);text-align:center" class="g s">${Array.from({ length: 16 }, (_, i) => i + 1).join('<br><br>')}</div>${half()}</div>`;
};

// ---------- credit card statement ----------
const SHOPS = [['ร้านหนังสือดาวเหนือ', 'NORTH STAR BOOKS'], ['ซูเปอร์มาร์เก็ตใบบัว', 'LOTUS LEAF MARKET'], ['ปั๊มน้ำมันก้อนเมฆ', 'CLOUD FUEL'], ['ร้านอาหารหิ่งห้อย', 'FIREFLY DINER'], ['โรงภาพยนตร์กระต่าย', 'RABBIT CINEMA'], ['ค่าสมาชิกรายเดือน', 'MONTHLY MEMBERSHIP'], ['ผ่อนชำระ 0% งวด 3/10', 'INSTALMENT 3/10']];
const creditPage = (form) => (x) => {
  lift(x); const o = setup(x), r = x.r, t = o.t, n = r.int(3, 18), no = `0000-00XX-XXXX-${r.digits(4)}`;
  const tx = Array.from({ length: n }, () => [r.int(1, 27), o.one(...r.pick(SHOPS)), r.int(5000, 900000) / 100]).sort((a, b) => a[0] - b[0]), tot = round2(tx.reduce((a, b) => a + b[2], 0)), prev = r.int(0, 30000);
  const key = [[t('ยอดเต็มจำนวน', 'Statement balance'), money(tot)], [t('ยอดชำระขั้นต่ำ', 'Minimum payment'), money(Math.max(200, Math.ceil(tot * 0.08)))], [t('วันสรุปยอดบัญชี', 'Statement date'), o.date()], [t('วันครบกำหนดชำระ', 'Payment due date'), o.date(x.d, x.mo + 1)]];
  const more = [[t('วงเงินสินเชื่อ', 'Credit limit'), money(r.int(3, 40) * 10000)], [t('ยอดคงค้างครั้งก่อน', 'Previous balance'), money(prev)], [t('ยอดชำระแล้ว', 'Payments'), money(prev)], [t('คะแนนสะสม', 'Reward points'), String(r.int(10, 90000))]];
  const T = title(x, o, CARD_T);
  const sum = r.pick([() => panel(x, facts(x, key)), () => table(x, key.map((k) => [k[0], 1]), [key.map((k) => `<b>${k[1]}</b>`)]), () => `<div style="display:grid;grid-template-columns:1fr 1fr;gap:10px">${key.map(([k, v]) => `<div style="background:${x.light};padding:12px"><div class="g s">${k}</div><b style="font-size:1.3em">${v}</b></div>`).join('')}</div>`])();
  const list = table(x, [[t('วันที่ใช้บัตร', 'Trans. date')], [t('วันที่บันทึก', 'Posting date')], [t('รายละเอียด', 'Description')], [t('จำนวนเงิน (บาท)', 'Amount (THB)'), 1]], [['', '', `${t('หมายเลขบัตร', 'Card no.')} ${no}`, ''], ...tx.map((a) => [`${pad(a[0])}/${pad(x.mo)}`, `${pad(a[0] + 1)}/${pad(x.mo)}`, a[1], a[2]]), ['', '', `<b>${t('รวม', 'Total')}</b>`, tot]]);
  const who = panel(x, `<b>${o.name()}</b><br>${o.addr()}`), stub = r.chance(0.6) ? `<div style="border-top:2px dashed #777;padding-top:12px"><b>${t('ใบนำฝากชำระเงิน', 'Payment slip')}</b><div class="row"><div>${t('หมายเลขบัตร', 'Card no.')} ${no}<br>${t('ยอดชำระ', 'Amount paid')} ................</div>${barcode(x, 260)}</div></div>` : '';
  if (form === 'unseen') return HALF(x, `<div style="display:flex;gap:30px"><div style="width:320px;background:${x.c};color:#fff;padding:24px"><b>${o.bank}</b><div data-title style="font-size:25px;font-weight:700;margin:14px 0">${T}</div>${key.map(([k, v]) => `<div class="s">${k}</div><b style="font-size:1.25em">${v}</b><br>`).join('')}</div><div style="flex:1">${who}${gap(x)}${list}</div></div>`);
  const h = head(x, o, o.bank, T, no);
  return (r.chance(0.2) ? HALF : A4)(x, r.pick([[h, who, sum, list, facts(x, more), stub], [h, `<div class="row"><div style="flex:1">${who}</div><div style="flex:1.2">${sum}</div></div>`, facts(x, more), list, stub], [h, sum, list, stub], [h, facts(x, more), who, sum, stub, list]]).filter(Boolean).join(gap(x)));
};

// ---------- payslip ----------
const INC = [['ค่าล่วงเวลา', 'Overtime'], ['ค่าตำแหน่ง', 'Position allowance'], ['ค่าคอมมิชชัน', 'Commission'], ['โบนัส', 'Bonus'], ['ค่าครองชีพ', 'Cost of living'], ['ค่าเดินทาง', 'Travel']], DED = [['ภาษีหัก ณ ที่จ่าย', 'Withholding tax'], ['กองทุนสำรองเลี้ยงชีพ', 'Provident fund'], ['เงินกู้พนักงาน', 'Staff loan'], ['ขาด/ลา/สาย', 'Absence']];
const payPage = (form) => (x) => {
  lift(x); const o = setup(x), r = x.r, t = o.t, base = r.int(12, 90) * 1000, val = (a) => (o.blank ? '' : a);
  const inc = [[t('เงินเดือน', 'Basic salary'), base], ...r.sample(INC, r.int(0, 5)).map((a) => [t(...a), r.int(2, 90) * 100])], ded = [[t('ประกันสังคม', 'Social security'), 875], ...r.sample(DED, r.int(0, 4)).map((a) => [t(...a), r.int(1, 40) * 100])];
  const si = inc.reduce((a, b) => a + b[1], 0), sd = ded.reduce((a, b) => a + b[1], 0), net = si - sd;
  const T = title(x, o, PAY_T);
  const who = [[t('รหัสพนักงาน', 'Employee ID'), o.no('', 5)], [t('ชื่อ-นามสกุล', 'Name'), o.name()], [t('ตำแหน่ง', 'Position'), o.v(o.one(...r.pick([['เจ้าหน้าที่บัญชี', 'Accountant'], ['พนักงานขาย', 'Sales'], ['โปรแกรมเมอร์', 'Programmer'], ['ช่างเทคนิค', 'Technician']])))], [t('แผนก', 'Department'), o.v(o.one(...r.pick([['บัญชี', 'Finance'], ['ขาย', 'Sales'], ['คลังสินค้า', 'Warehouse']])))], [t('งวดการจ่าย', 'Pay period'), o.month()], [t('วันที่จ่าย', 'Pay date'), o.date(28)]].slice(0, r.int(3, 6));
  const tb = (h, a, s) => table(x, [[h], [t('จำนวนเงิน', 'Amount'), 1]], [...a.map((b) => [b[0], val(b[1])]), [`<b>${t('รวม', 'Total')}</b>`, val(s)]]);
  const ytd = r.chance(0.5) ? facts(x, [[t('เงินได้สะสม', 'YTD income'), o.m(si * x.mo)], [t('ภาษีสะสม', 'YTD tax'), o.m(r.int(100, 3000) * x.mo)], [t('ประกันสังคมสะสม', 'YTD social security'), o.m(875 * x.mo)]]) : '';
  const bar = `<div class="row" style="${r.pick([`background:${x.c};color:#fff`, `border:2px solid ${x.c}`, `border-top:3px double #333;border-bottom:3px double #333`])};padding:9px 16px;font-weight:700"><span>${t('เงินรับสุทธิ', 'Net pay')}</span><span>${o.m(net)}</span></div>`;
  const e = r.chance(0.35) ? signs(x, [t('ลงชื่อผู้รับเงิน', 'Employee signature')]) : '';
  const cols = `<div style="display:flex;gap:${r.int(0, 26)}px;align-items:flex-start"><div style="flex:1">${tb(t('รายได้', 'Earnings'), inc, si)}</div><div style="flex:1">${tb(t('รายการหัก', 'Deductions'), ded, sd)}</div></div>`;
  if (form === 'unseen') return A4(x, `<div data-title style="font-size:30px;font-weight:700">${T}</div><div>${o.co}</div>${gap(x)}${grid(x, who, 3)}${gap(x)}${table(x, [[t('รหัส', 'Code')], [t('รายการ', 'Item')], ['+', 1], ['-', 1]], [...inc.map((a, i) => [`1${pad(i)}`, a[0], val(a[1]), '']), ...ded.map((a, i) => [`5${pad(i)}`, a[0], '', val(a[1])]), ['', `<b>${t('เงินรับสุทธิ', 'Net pay')}</b>`, val(net), '']], 3)}${e}`);
  if (form === 'phone') return `<div class="doc" style="width:600px;min-height:${r.int(820, 1100)}px;padding:30px;background:${r.pick([x.light, '#fff', '#f3f4f7'])};font-size:18px"><div data-title style="font-size:28px;font-weight:700;color:${x.c}">${T}</div><div class="g">${o.co}<br>${o.month()}</div><div style="background:${x.c};color:#fff;border-radius:${r.int(0, 22)}px;padding:20px;margin:18px 0">${t('เงินรับสุทธิ', 'Net pay')}<div style="font-size:36px;font-weight:700">${o.m(net)}</div></div>${[kv(who), kv(inc.map((a) => [a[0], o.m(a[1])])), kv(ded.map((a) => [a[0], '-' + o.m(a[1])]))].map((h) => `<div style="background:#fff;border-radius:14px;padding:16px;margin-bottom:12px;border:1px solid #e4e4e4">${h}</div>`).join('')}</div>`;
  if (form === 'carbon') return `<div class="doc" style="width:${r.int(1000, 1250)}px;min-height:${r.int(420, 600)}px;padding:26px 50px;background:${r.pick(['#fff', x.light, '#fdf3f5'])};font:${r.int(15, 18)}px ${r.pick(V.MONO)},Sarabun;border-left:2px dashed #aaa;border-right:2px dashed #aaa"><div class="row"><b>${o.co}</b><span data-title style="font-size:24px;font-weight:700">${T}</span></div>${grid(x, who, who.length)}${gap(x)}${cols}${gap(x)}${bar}${ytd}</div>`;
  return (r.chance(0.55) ? HALF : A4)(x, [head(x, o, o.co, T, r.chance(0.5) ? o.addr() : ''), panel(x, facts(x, who)), ...r.pick([[cols, bar, ytd], [bar, cols, ytd], [ytd, cols, bar], [tb(t('รายได้', 'Earnings'), inc, si), tb(t('รายการหัก', 'Deductions'), ded, sd), bar]]), e].filter(Boolean).join(gap(x)));
};

// ---------- cheque ----------
const chequePage = (form) => (x) => {
  lift(x); const o = setup(x), r = x.r, t = o.t, n = r.int(100, 900000), no = r.digits(8), W = r.int(1050, 1300), H = Math.round(W * r.uniform(0.38, 0.48));
  const hw = r.chance(0.55), h = (s) => (o.blank ? '' : hw ? `<span style="font-family:${x.hand};color:${x.ink};font-size:1.2em">${s}</span>` : `<b>${s}</b>`), f = (a, b, c = '') => `<div style="display:flex;align-items:flex-end;white-space:nowrap;margin-top:${r.int(12, 24)}px">${a}<span style="flex:1;border-bottom:1px solid #555;padding-left:12px;overflow:hidden">${b}</span>${c}</div>`;
  const brand = `<div style="display:flex;gap:10px;align-items:center">${logo(x, r.int(36, 60))}<b style="font-size:${r.int(20, 30)}px;color:${x.c}">${o.bank}</b></div>`, date = `<div>${t('วันที่', 'Date')} ${r.chance(0.4) ? `<span style="letter-spacing:9px;border:1px solid #777;padding:2px 6px">${o.blank ? '&nbsp;'.repeat(12) : pad(x.d) + pad(x.mo) + x.y}</span>` : h(o.date()) || '.................'}</div>`;
  const amt = `<span style="border:${r.int(1, 3)}px solid ${x.c};background:#fff9;padding:5px 16px;min-width:190px;margin-left:14px">฿ ${h(money(n))}</span>`, bg = r.pick([`repeating-linear-gradient(${r.int(0, 180)}deg,${x.light} 0 5px,${x.line} 5px 6px)`, `radial-gradient(circle,#fff,${x.light})`, x.light, `linear-gradient(90deg,${x.light},#fff,${x.mid})`]);
  const words = o.en ? r.pick(['One thousand baht only', 'Five hundred baht only', 'Twenty thousand baht only']) : L.bahtText(n), draft = form === 'draft' ? `<div style="text-align:center;font-weight:700;font-size:24px;color:${x.c}">${t('แคชเชียร์เช็ค', "CASHIER'S CHEQUE")}</div>` : '';
  const code = `<div style="position:absolute;left:0;right:0;bottom:0;background:#fffc;padding:10px 40px;font:22px monospace;letter-spacing:5px;white-space:nowrap;overflow:hidden">⑈${no}⑈ 000⑉0000⑆ ${x.acct().replace(/-/g, '')}⑈</div>`;
  const pay = f(t('จ่าย', 'Pay to'), h(r.chance(0.5) ? o.co2 : o.name()), r.pick(['', ' ' + t('หรือผู้ถือ', 'or bearer'), ' ' + t('หรือตามคำสั่ง', 'or order')])), sg = `<div style="display:flex;gap:20px">${r.chance(0.3) ? line(x, t('ลายมือชื่อ', 'Signature'), 200) : ''}${line(x, t('ลายมือชื่อผู้สั่งจ่าย', 'Authorized signature'), 240)}</div>`;
  const cross = r.chance(0.35) ? `<div style="position:absolute;left:${r.int(10, 40)}px;top:${r.int(10, 30)}px;border-top:3px solid #333;border-bottom:3px solid #333;transform:rotate(-30deg);padding:0 12px">${r.pick(['A/C PAYEE ONLY', '&amp; CO.', 'เข้าบัญชีผู้รับเท่านั้น'])}</div>` : '';
  if (form === 'unseen') return `<div class="doc" style="position:relative;width:${W}px;height:${H}px;padding:26px 40px;font-size:18px;background:${bg}"><div class="row"><div>${date}</div><div>${t('เลขที่', 'No.')} ${no}</div></div>${pay}<div class="row" style="align-items:center"><div style="flex:1">${f(t('จำนวนเงิน', 'Amount'), h(words))}</div>${amt}</div><div class="row" style="align-items:flex-end;margin-top:14px"><div>${brand}<div class="s">${x.acct()}</div></div>${sg}</div>${code}</div>`;
  const main = `<div style="flex:1;min-width:0">${draft}<div class="row">${shuffle(x, [brand, `<div>${date}<div>${t('เช็คเลขที่', 'Cheque no.')} ${no}</div></div>`]).join('')}</div>${pay}${r.chance(0.5) ? f(t('จำนวนเงิน', 'Amount'), h(words), amt) : f(t('จำนวนเงิน', 'Amount'), h(words)) + `<div style="margin-top:14px">${amt}</div>`}<div class="row" style="align-items:flex-end;margin-top:12px"><div>${o.co}<br>${x.acct()}</div>${sg}</div></div>`;
  const stub = r.chance(0.3) ? `<div style="width:190px;border-${r.pick(['left', 'right'])}:2px dashed #888;padding:0 12px" class="s">${no}<br><br>${t('วันที่', 'Date')} ........<br>${t('จ่าย', 'To')} ........<br>${t('จำนวน', 'Amount')} ......<br>${t('คงเหลือ', 'Balance')} ......</div>` : '';
  return `<div class="doc" style="position:relative;width:${W}px;height:${H}px;padding:${r.int(18, 34)}px 40px;font-size:${r.int(15, 20)}px;background:${bg};overflow:hidden">${cross}<div style="display:flex;gap:18px">${stub.includes('border-right') ? stub + main : main + stub}</div>${code}</div>`;
};

// ---------- withholding tax certificate ----------
const PAID = [['เงินเดือน ค่าจ้าง มาตรา 40 (1)', 'Salary, wages, section 40 (1)'], ['ค่าธรรมเนียม ค่านายหน้า มาตรา 40 (2)', 'Fees, commission, section 40 (2)'], ['ค่าลิขสิทธิ์ มาตรา 40 (3)', 'Royalties, section 40 (3)'], ['ดอกเบี้ย มาตรา 40 (4) (ก)', 'Interest, section 40 (4) (a)'], ['เงินปันผล มาตรา 40 (4) (ข)', 'Dividends, section 40 (4) (b)'], ['ค่าจ้างทำของ ค่าบริการ มาตรา 3 เตรส', 'Services, section 3 tredecim'], ['อื่น ๆ', 'Others']];
const whtPage = (form) => (x) => {
  lift(x); const o = setup(x), r = x.r, t = o.t, hit = r.pick([1, 5, 5]), amt = r.int(10, 900) * 100, tax = round2(amt * r.pick([0.01, 0.03, 0.05]));
  const tick = (on) => `<span style="display:inline-block;width:15px;height:15px;border:1.3px solid #222;margin:0 5px 0 12px;line-height:12px;text-align:center">${on && !o.blank ? '✓' : ''}</span>`;
  const T = title(x, o, WHT_T);
  const no = `<div class="s">${t('เล่มที่', 'Book no.')} ${o.no('', 3)}<br>${t('เลขที่', 'No.')} ${o.no('', 5)}</div>`, law = o.t('ตามมาตรา 50 ทวิ แห่งประมวลรัษฎากร', 'Section 50 bis of the Revenue Code');
  const copy = r.chance(0.7) ? `<div class="s">${r.pick([o.one('ฉบับที่ 1 (สำหรับผู้ถูกหักภาษี ณ ที่จ่าย ใช้แนบพร้อมกับแบบแสดงรายการภาษี)', 'Copy 1 (for the payee, to attach to the tax return)'), o.one('ฉบับที่ 2 (สำหรับผู้ถูกหักภาษี ณ ที่จ่าย เก็บไว้เป็นหลักฐาน)', 'Copy 2 (for the payee, to keep as evidence)'), o.one('ใบแทน', 'REPLACEMENT')])}</div>` : '';
  const top = r.pick([() => `<div class="row"><span></span><div style="text-align:center"><b data-title style="font-size:${r.int(19, 28)}px">${T}</b><br>${law}</div>${no}</div>`, () => `<div class="row"><div><b data-title style="font-size:${r.int(19, 28)}px">${T}</b><br>${law}</div>${no}</div>`])();
  const who = (a, n) => `<b>${a}</b><div class="row"><span>${t('ชื่อ', 'Name')} ${n}</span><span>${t('เลขประจำตัวผู้เสียภาษี', 'Tax ID')} ${o.tax()}</span></div><div>${t('ที่อยู่', 'Address')} ${o.addr()}</div>`;
  const a = who(t('ผู้มีหน้าที่หักภาษี ณ ที่จ่าย', 'Withholding agent'), o.v(o.co)), b = who(t('ผู้ถูกหักภาษี ณ ที่จ่าย', 'Payee'), r.chance(0.5) ? o.v(o.co2) : o.name());
  const seq = `<div>${t('ลำดับที่', 'Sequence')} ........ ${t('ในแบบ', 'in form')} ${['ภ.ง.ด.1ก', 'ภ.ง.ด.2', 'ภ.ง.ด.3', 'ภ.ง.ด.53'].map((f, i) => tick(i === 2) + o.one(f, 'P.N.D.' + [1, 2, 3, 53][i])).join('')}</div>`;
  const list = PAID.slice(0, r.int(5, 7)).map((p, i) => [`${i + 1}. ${o.lang === 'both' ? p[0] : o.one(...p)}`, i === hit ? o.date() : '', i === hit && !o.blank ? amt : '', i === hit && !o.blank ? tax : '']);
  const tb = table(x, [[t('ประเภทเงินได้พึงประเมินที่จ่าย', 'Type of income paid')], [t('วัน เดือน ปี ที่จ่าย', 'Date paid')], [t('จำนวนเงินที่จ่าย', 'Amount paid'), 1], [t('ภาษีที่หักและนำส่งไว้', 'Tax withheld'), 1]], [...list, [`<b>${t('รวม', 'Total')}</b>`, '', o.m(amt), o.m(tax)]], r.pick([1, 3, 5]));
  const how = `<div>${t('ผู้จ่ายเงิน', 'Payer')} ${[['หัก ณ ที่จ่าย', 'Withheld'], ['ออกให้ตลอดไป', 'Paid by payer'], ['ออกให้ครั้งเดียว', 'Paid once']].map((f, i) => tick(i === 0) + o.one(...f)).join('')}</div>`, sg = `<div class="row" style="align-items:flex-end"><div style="width:80px;height:80px;border:1px dashed #888;border-radius:50%;text-align:center;line-height:1.2;padding-top:24px" class="s g">${o.one('ประทับตรา', 'Seal')}</div>${line(x, t('ผู้มีหน้าที่หักภาษี ณ ที่จ่าย', 'Withholding agent'), 300)}</div>`;
  if (form === 'unseen') return HALF(x, `${top}<div style="display:flex;gap:20px">${[a, b].map((h) => `<div style="flex:1;border:1px solid #444;padding:10px">${h}</div>`).join('')}</div>${gap(x)}${tb}${how}${sg}`);
  const cell = r.int(0, 2), wrap = (p) => (cell === 0 ? `<div style="border:1px solid #333;margin-top:-1px;padding:${r.int(6, 14)}px">${p}</div>` : cell === 1 ? `<div style="border:1px solid #555;border-radius:${r.int(4, 14)}px;padding:10px;margin-top:8px">${p}</div>` : `<div style="padding:8px 0;border-bottom:1px solid #999">${p}</div>`);
  return A4(x, copy + [top, a, b, ...shuffle(x, [seq, tb]), ...shuffle(x, [how, sg])].map(wrap).join(''));
};

// ---------- transfer slip ----------
const slipPage = (form) => (x) => {
  lift(x); const o = setup(x), r = x.r, t = o.t, a = r.int(100, 5000000) / 100, mask = () => `xxx-x-x${r.digits(4)}-x`, ref = r.digits(r.int(12, 20));
  const T = o.one(r.pick(['โอนเงินสำเร็จ', 'ทำรายการสำเร็จ', 'โอนเงินเรียบร้อยแล้ว', 'ชำระเงินสำเร็จ', 'พร้อมเพย์สำเร็จ']), r.pick(['Transfer Successful', 'Transaction Completed', 'Payment Successful', 'Transfer Completed'])), when = `${o.date()} ${pad(r.int(0, 23))}:${pad(r.int(0, 59))}`;
  const from = [t('จาก', 'From'), `${o.name()}<br><span class="g">${o.bank} ${mask()}</span>`], to = [t('ไปยัง', 'To'), `${r.chance(0.3) ? o.co2 : o.name()}<br><span class="g">${o.bank2} ${mask()}</span>`], money_ = [t('จำนวนเงิน', 'Amount'), `<b style="font-size:1.5em">${money(a)}</b> ${o.one('บาท', 'THB')}`], rest = [[t('ค่าธรรมเนียม', 'Fee'), '0.00'], [t('เลขที่อ้างอิง', 'Reference no.'), ref], ...(r.chance(0.4) ? [[t('บันทึกช่วยจำ', 'Note'), o.one('ค่าอาหาร', 'Lunch')]] : [])];
  if (form === 'atm') { // paper slip from a machine
    const w = r.int(380, 520); return `<div class="doc" style="width:${w}px;padding:${r.int(20, 60)}px 26px;background:${r.pick(['#fff', '#f8f8f5'])};font:${r.int(16, 21)}px ${r.pick(V.MONO)},Sarabun;color:${r.pick(['#222', '#444', '#5a5670'])}"><div style="text-align:center">${o.bank}<br><span data-title style="font-size:1.3em">${o.one(r.pick(['โอนเงิน', 'ใบบันทึกรายการโอนเงิน', 'รายการโอนเงิน']), r.pick(['FUND TRANSFER', 'TRANSFER SLIP']))}</span></div>${gap(x)}${kv([[t('วันที่', 'DATE'), when], [t('เครื่อง', 'TERMINAL'), r.digits(6)], [t('จากบัญชี', 'FROM A/C'), mask()], [t('เข้าบัญชี', 'TO A/C'), mask()], [t('จำนวนเงิน', 'AMOUNT'), money(a)], ...(r.chance(0.5) ? [[t('ยอดเงินคงเหลือ', 'BALANCE'), money(r.int(1000, 90000))]] : []), [t('ลำดับ', 'SEQ'), r.digits(5)]], `line-height:${r.pick([1.5, 1.9])}`)}${gap(x)}<div style="text-align:center">${o.one('ขอบคุณที่ใช้บริการ', 'THANK YOU')}</div></div>`;
  }
  const mark = `<svg width="56" height="56" viewBox="0 0 48 48"><circle cx="24" cy="24" r="22" fill="${r.pick(['#1fa971', x.c, '#fff0'])}" stroke="#1fa971" stroke-width="2"/><path d="M13 25l8 8 15-17" fill="none" stroke="${r.pick(['#fff', '#9fe0c0'])}" stroke-width="4"/></svg>`;
  const brand = `<div style="display:flex;gap:10px;align-items:center">${logo(x, 44)}<b style="font-size:22px">${o.bank}</b></div>`, code = r.chance(0.7) ? `<div style="text-align:${r.pick(['center', 'right', 'left'])}">${qr(x, r.int(90, 170))}</div>` : '';
  const T2 = `<div data-title style="font-size:${r.int(22, 34)}px;font-weight:700">${T}</div><div class="g">${when}</div>`, H = r.int(620, 1150);
  if (form === 'unseen') return `<div class="doc" style="width:600px;min-height:${H}px;padding:34px;background:#20242c;color:#eee;font-size:18px">${brand}<div style="text-align:center;margin:26px 0">${mark}${T2}<div style="font-size:44px;font-weight:700">${money(a)}</div></div>${[from, to, ...rest].map(([k, v]) => `<div style="border-top:1px solid #444;padding:12px 0"><div class="s" style="opacity:.6">${k}</div>${v}</div>`).join('')}${code ? `<div style="background:#fff;display:inline-block;padding:10px">${code}</div>` : ''}</div>`;
  if (form === 'wide') return `<div class="doc" style="width:${r.int(900, 1200)}px;padding:34px;background:${r.pick(['#fff', x.light])};font-size:18px"><div class="row" style="align-items:center">${brand}${mark}</div>${T2}${gap(x)}<div class="row"><div style="flex:1">${kv([from, to])}</div><div style="flex:1">${kv([money_, ...rest])}</div></div>${code}</div>`;
  const stackRows = (rows) => rows.map(([k, v]) => `<div style="padding:${r.int(6, 14)}px 0"><div class="g s">${k}</div><div>${v}</div></div>`).join(''), body = r.pick([kv, stackRows])([from, to, money_, ...rest]);
  return `<div class="doc" style="width:600px;min-height:${H}px;padding:${r.int(20, 50)}px 34px;background:${r.pick(['#fff', x.light, `linear-gradient(${x.light},#fff)`, `linear-gradient(${x.mid},${x.light})`])};font-size:${r.int(16, 21)}px">${r.pick([[brand, T2, body, code], [`<div style="text-align:center">${mark}${T2}</div>`, body, code, brand], [T2, `<div style="font-size:40px;font-weight:700;color:${x.c}">${money(a)}</div>`, body, code], [code, brand, T2, body]]).join(gap(x))}</div>`;
};

const LAYOUTS = {
  transfer_slip: { train: [slipPage(), slipPage(), slipPage('wide'), slipPage('atm')], unseen: slipPage('unseen') },
  receipt: { train: [trade('receipt'), trade('receipt'), bookReceipt, utility(true), V.receipt], unseen: schoolReceipt },
  invoice: { train: [trade('invoice'), trade('invoice'), billing, utility(false), utility(false)], unseen: (x) => (x.r.chance(0.5) ? trade('invoice', 'striped')(x) : utility(false, 'two')(x)) },
  tax_invoice: { train: [trade('tax_invoice'), trade('tax_invoice'), trade('tax_invoice'), trade('tax_invoice'), shortTax], unseen: trade('tax_invoice', 'striped') },
  passbook: { train: [bookPage, bookPage, bookFirst], unseen: bookWide },
  cheque: { train: [chequePage(), chequePage(), chequePage('draft')], unseen: chequePage('unseen') },
  bank_statement: { train: [statementFull, statementFull, statementNext], unseen: statementDays },
  credit_card_statement: { train: [creditPage()], unseen: creditPage('unseen') },
  payslip: { train: [payPage(), payPage(), payPage('carbon'), payPage('phone')], unseen: payPage('unseen') },
  withholding_tax: { train: [whtPage()], unseen: whtPage('unseen') },
};

// ---------- watermarks, stamps and signatures: added after the layout, with the same chances for every type ----------
const WORDS = ['สำเนา', 'COPY', 'ต้นฉบับ', 'ORIGINAL', 'ตัวอย่าง', 'SAMPLE', 'ยกเลิก', 'VOID', 'ใช้ภายในเท่านั้น', 'SPECIMEN'], WORDS_UNSEEN = ['สำเนาถูกต้อง', 'DRAFT', 'CONFIDENTIAL', 'ฉบับร่าง'];
const STAMP = ['ตรวจสอบแล้ว', 'รับเอกสารแล้ว', 'CHECKED', 'RECEIVED', 'สำเนาถูกต้อง', 'APPROVED'];
function overlay(x, unseen, always) {
  const r = x.r, tint = r.pick(['#c02828', '#2a4fa8', '#666', '#999', x.c]), out = [];
  if (always || r.chance(0.2)) {
    const w = r.pick(unseen ? WORDS_UNSEEN : WORDS), a = r.pick([-45, -30, -30, -20, 0, 30]), o = r.int(6, 28) / 100;
    if (r.chance(0.6)) out.push(`<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;overflow:hidden"><span style="font-weight:700;font-size:${r.int(70, 170)}px;white-space:nowrap;transform:rotate(${a}deg) translate(${r.int(-60, 60)}px,${r.int(-90, 90)}px);color:${tint};opacity:${o}">${w}</span></div>`);
    else out.push(`<div style="position:absolute;inset:-20%;overflow:hidden;transform:rotate(${a}deg);color:${tint};opacity:${o};font-size:${r.int(22, 48)}px;line-height:${r.pick([2, 3, 4])};word-spacing:${r.int(20, 90)}px">${(w.replace(/ /g, '') + ' ').repeat(600)}</div>`);
  } else if (r.chance(0.08)) out.push(`<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;opacity:${r.int(5, 16) / 100}">${logo(x, r.int(260, 480))}</div>`);
  if (r.chance(0.15)) {
    const ink = r.pick(['#b3202a', '#27449b', '#5a3d99']), z = r.int(90, 170), pos = `position:absolute;left:${r.int(5, 75)}%;top:${r.int(10, 80)}%;transform:rotate(${r.int(-25, 25)}deg);opacity:${r.int(45, 90) / 100};color:${ink}`;
    out.push(r.pick([`<div style="${pos};width:${z}px;height:${z}px;border:4px double ${ink};border-radius:50%;display:flex;align-items:center;justify-content:center;text-align:center;font-weight:700;line-height:1.2">${r.pick(STAMP)}<br>${x.date()}</div>`, `<div style="${pos};border:3px solid ${ink};padding:6px 16px;font-weight:700;font-size:${r.int(18, 34)}px;white-space:nowrap">${r.pick(STAMP)}</div>`]));
  }
  if (r.chance(0.12)) out.push(`<div style="position:absolute;left:${r.int(10, 60)}%;top:${r.int(55, 85)}%;transform:rotate(${r.int(-15, 10)}deg) scale(${r.int(10, 18) / 10})">${L.signature(x) || L.signature(x)}</div>`);
  return out.length ? `<div style="position:absolute;inset:0;overflow:hidden;pointer-events:none">${out.join('')}</div>` : '';
}
const withOverlay = (x, html, unseen) => { const o = overlay(x, unseen, unseen && x.r.chance(0.3)); return o ? `<div class="doc" style="position:relative;width:max-content">${html}${o}</div>` : html; };

// Every title used above, for teaching the title readers.
const TITLES = {
  invoice: [...TITLE.invoice, ['ใบวางบิล/ใบแจ้งหนี้', 'BILLING NOTE / INVOICE'], ...Object.values(UTILITY).flatMap((u) => u.bill)],
  tax_invoice: [...TITLE.tax_invoice, ['ใบกำกับภาษีอย่างย่อ', 'TAX INVOICE (ABB)']],
  receipt: [...TITLE.receipt, ...Object.values(UTILITY).map((u) => u.paid)],
  bank_statement: ST, credit_card_statement: CARD_T, payslip: PAY_T, withholding_tax: WHT_T,
  transfer_slip: [['โอนเงินสำเร็จ', 'Transfer Successful'], ['ทำรายการสำเร็จ', 'Transaction Completed'], ['โอนเงินเรียบร้อยแล้ว', 'Transfer Completed'], ['ชำระเงินสำเร็จ', 'Payment Successful'], ['พร้อมเพย์สำเร็จ', 'Transfer Successful'], ['โอนเงิน', 'FUND TRANSFER'], ['รายการโอนเงิน', 'TRANSFER SLIP'], ['ใบบันทึกรายการโอนเงิน', 'TRANSFER SLIP']],
};

// Building blocks that round5.js uses too.
const parts = { gap, shuffle, sheet, A4, HALF, lift, grid, facts, panel, signs, pays, sale, history, trade, ST, CARD_T, SHOPS };
module.exports = { LAYOUTS, TITLES, setup, head, title, withOverlay, parts };
