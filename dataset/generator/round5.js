// Layouts added in round 5: denser Thai-style bank and credit card statements, sales documents that carry two titles,
// and an 11th group, "other", for documents outside the ten types and pictures that are not documents.
// Names, numbers and brands are invented. Every entry has { train: [...], unseen: fn }. The unseen layout is never used for training.
const L = require('./lib'), V = require('./varied'), R4 = require('./round4');
const { kv, table, qr, barcode, money, round2, pad, logo } = L, { setup, head, title } = R4;
const { gap, shuffle, sheet, A4, HALF, lift, grid, facts, panel, signs, pays, sale, history, trade, ST, CARD_T, SHOPS } = R4.parts;

// ---------- bank and credit card statements share every layout below; only their contents differ ----------
const BANK_T = [...ST, ['รายการเดินบัญชีเงินฝาก', 'DEPOSIT ACCOUNT STATEMENT'], ['รายการเดินบัญชีเงินฝากกระแสรายวัน', 'CURRENT ACCOUNT STATEMENT'], ['ใบแสดงรายการเดินบัญชี', 'STATEMENT OF ACCOUNT']];
const CREDIT_T = [...CARD_T, ['ใบแจ้งยอดค่าใช้จ่ายบัตรเครดิต', 'CREDIT CARD STATEMENT'], ['ใบแจ้งยอดบัญชีบัตรเครดิต / ใบแจ้งหนี้', 'CREDIT CARD STATEMENT']];
const OUT = [['โอนเงิน', 'Transfer'], ['ถอนเงินสด ATM', 'ATM withdrawal'], ['ชำระเงิน', 'Payment'], ['หักบัญชีอัตโนมัติ', 'Direct debit'], ['ค่าธรรมเนียม', 'Fee'], ['ซื้อผ่านบัตรเดบิต', 'Debit purchase'], ['ภาษีดอกเบี้ย', 'Interest tax']];
const IN = [['รับโอนเงิน', 'Transfer in'], ['ฝากเงินสด', 'Cash deposit'], ['รับโอนพร้อมเพย์', 'PromptPay in'], ['รับดอกเบี้ย', 'Interest'], ['เงินเดือน', 'Payroll'], ['ฝากเช็คเคลียริ่ง', 'Cheque clearing']];
const WAY = [['โมบายแบงก์กิ้ง', 'Mobile'], ['เอทีเอ็ม', 'ATM'], ['เคาน์เตอร์สาขา', 'Branch'], ['อินเทอร์เน็ต', 'Internet'], ['ระบบอัตโนมัติ', 'Auto'], ['เครื่องฝากเงิน', 'CDM']];
const NOTICE = [['โปรดตรวจสอบรายการ หากพบข้อผิดพลาดกรุณาแจ้งธนาคารภายใน 10 วัน', 'Please check the entries and report any error within 10 days.'], ['เอกสารนี้ออกโดยระบบคอมพิวเตอร์ ไม่ต้องมีลายมือชื่อ', 'Computer generated. No signature required.'], ['สอบถามข้อมูลเพิ่มเติมโทร 00-000-0000 ตลอด 24 ชั่วโมง', 'Call 00-000-0000, 24 hours a day.']];

function tight(x, cols, rows) { // small print with little space between the rows
  const r = x.r, pd = r.int(1, 5), k = r.int(0, 5), b = ['border:1px solid #888', 'border-bottom:1px solid #ddd', '', `border-left:1px solid ${x.c};border-right:1px solid ${x.c}`, 'border-bottom:1px dotted #999', `border:1px solid ${x.mid}`][k];
  const h = r.pick([`background:${x.c};color:#fff`, `background:${x.light};border:1px solid ${x.mid}`, 'border-top:1.5px solid #222;border-bottom:1.5px solid #222', 'background:#e8e8e8', `color:${x.c};border-bottom:2px solid ${x.c}`]), z = r.chance(0.35);
  const al = (c) => (c[1] ? 'n' : '');
  return `<table style="font-size:${r.pick([.72, .8, .88, 1])}em;line-height:1.25;${k === 3 ? `border-bottom:1px solid ${x.c}` : ''}"><tr>${cols.map((c) => `<th class="${al(c)}" style="padding:${pd + 2}px 6px;${h}">${c[0]}</th>`).join('')}</tr>${rows.map((q, i) => `<tr style="${z && i % 2 ? `background:${x.light}` : ''}">${q.map((v, j) => `<td class="${al(cols[j])}" style="padding:${pd}px 6px;${b}">${typeof v === 'number' ? money(v) : v || '&nbsp;'}</td>`).join('')}</tr>`).join('')}</table>`;
}
const pickCols = (cols, rows, order) => [order.map((i) => cols[i]), rows.map((q) => order.map((i) => q[i]))];

function bankFacts(x, o, n) {
  const r = x.r, t = o.t, l = history(x, o, n), outs = l.rows.filter((a) => a.sign < 0).length, masked = r.chance(0.4) ? `xxx-x-x${r.digits(4)}-x` : x.acct();
  const peer = () => r.pick([`${o.one(r.pick(['จาก', 'โอนไป']), r.pick(['From', 'To']))} ${o.one(x.bank2, o.bank2)} X${r.digits(4)} ${r.chance(0.5) ? o.name() : ''}`, `Ref X${r.digits(4)}`, `${o.one('เลขที่อ้างอิง', 'Ref')} ${r.digits(8)}`, '', '']);
  const cols = [[t('วันที่', 'Date')], [t('เวลา', 'Time')], [t('รายการ', 'Description')], [t('ถอนเงิน', 'Withdrawal'), 1], [t('ฝากเงิน', 'Deposit'), 1], [t('คงเหลือ', 'Balance'), 1], [t('ช่องทาง', 'Channel')], [t('รายละเอียด', 'Details')], [t('จำนวนเงิน', 'Amount'), 1], [t('สาขา', 'Branch')], [t('เลขที่เช็ค', 'Cheque no.')], [t('รหัส', 'Code')]];
  const signed = r.int(0, 2), amount = (a) => (signed === 0 ? `${a.sign < 0 ? '-' : '+'}${money(a.amt)}` : signed === 1 ? `${money(a.amt)}${a.sign < 0 ? ' DR' : ' CR'}` : `<span style="color:${a.sign < 0 ? '#b3202a' : '#1b7f4b'}">${money(a.amt)}</span>`);
  const row = (a) => [a.date, a.time, o.one(...r.pick(a.sign < 0 ? OUT : IN)), a.out, a.inn, a.bal, o.one(...r.pick(WAY)), `<span class="s">${peer()}</span>`, amount(a), r.digits(4), r.chance(0.12) ? r.digits(8) : '', a.code];
  const order = r.pick([[0, 1, 2, 3, 4, 5, 6, 7], [0, 1, 2, 3, 4, 5, 6], [0, 11, 3, 4, 5, 9], [0, 2, 10, 3, 4, 5, 9], [0, 1, 2, 8, 5, 6, 7], [0, 2, 8, 5, 7], [0, 1, 11, 6, 8, 5, 7], [0, 2, 4, 3, 5, 9]]);
  const rows = l.rows.map(row), first = Array(12).fill(''); first[0] = l.rows[0].date; first[2] = t('ยอดยกมา', 'Brought forward'); first[5] = l.open;
  return {
    names: BANK_T, id: `${t('เลขที่บัญชี', 'Account no.')} ${masked}`, table: (top) => tight(x, ...pickCols(cols, top ? [first, ...rows] : rows, order)),
    key: [[t('ชื่อบัญชี', 'Account name'), o.name()], [t('เลขที่บัญชี', 'Account no.'), masked], [t('สาขา', 'Branch'), `${r.digits(4)} ${o.one('สายรุ้ง', 'Rainbow')}`], [t('ประเภทบัญชี', 'Account type'), t(...r.pick([['ออมทรัพย์', 'Savings'], ['กระแสรายวัน', 'Current'], ['เงินฝากออมทรัพย์', 'Savings']]))], [t('รอบระหว่างวันที่', 'Period'), `${o.date(1)} - ${o.date(28)}`], [t('สกุลเงิน', 'Currency'), 'THB']],
    sum: [[t('ยอดยกมา', 'Opening balance'), money(l.open)], [`${t('รวมถอนเงิน', 'Total withdrawals')} ${outs} ${o.one('รายการ', 'items')}`, money(l.out)], [`${t('รวมฝากเงิน', 'Total deposits')} ${n - outs} ${o.one('รายการ', 'items')}`, money(l.inn)], [t('ยอดคงเหลือยกไป', 'Closing balance'), money(l.close)]],
    more: '', stub: '',
  };
}
function cardFacts(x, o, n) {
  const r = x.r, t = o.t, no = r.pick([`0000 00XX XXXX ${r.digits(4)}`, `XXXX-XXXX-XXXX-${r.digits(4)}`, `0000-00**-****-${r.digits(4)}`]);
  const tx = Array.from({ length: n }, () => { const back = r.chance(0.08); return { d: r.int(1, 26), back, amt: r.chance(0.4) ? r.int(1, 60) * 50 : r.int(3000, 900000) / 100 }; }).sort((a, b) => a.d - b.d);
  const prev = r.int(0, 3000000) / 100, spent = round2(tx.reduce((a, b) => a + (b.back ? -b.amt : b.amt), 0)), total = round2(Math.max(spent, 0) + (r.chance(0.3) ? prev : 0)), dm = (d) => `${pad(d)}/${pad(x.mo)}${r.fixed ? `/${String(x.y).slice(2)}` : ''}`;
  r.fixed = r.chance(0.4);
  const cols = [[t('วันที่ใช้บัตร', 'Trans. date')], [t('วันที่บันทึกรายการ', 'Posting date')], [t('รายการ', 'Description')], [t('จำนวนเงิน (บาท)', 'Amount (THB)'), 1], [t('สกุลเงินต่างประเทศ', 'Foreign currency'), 1], [t('งวดที่', 'Instalment')], [t('ประเทศ', 'Country')]];
  const minus = r.chance(0.5), rows = tx.map((a) => [dm(a.d), dm(Math.min(28, a.d + r.int(0, 2))), a.back ? o.one('ชำระเงิน ขอบคุณ', 'PAYMENT - THANK YOU') : `${o.one(...r.pick(SHOPS))}${r.chance(0.3) ? ' BANGKOK TH' : ''}`, a.back ? (minus ? `-${money(a.amt)}` : `${money(a.amt)} CR`) : a.amt, !a.back && r.chance(0.15) ? `USD ${money(a.amt / 35)}` : '', !a.back && r.chance(0.2) ? `${pad(r.int(1, 9))}/10` : '', 'TH']);
  const line = (d, a) => ['', '', `<b>${d}</b>`, a, '', '', ''], order = r.pick([[0, 1, 2, 3], [1, 0, 2, 3], [0, 1, 2, 4, 3], [0, 2, 3], [0, 1, 2, 5, 3], [1, 0, 2, 6, 3]]);
  const list = [line(`${t('หมายเลขบัตร', 'Card no.')} ${no}`, ''), ...(r.chance(0.6) ? [line(t('ยอดคงค้างจากรอบก่อน', 'Previous balance'), prev)] : []), ...rows, line(t('ยอดรวม', 'Total'), total)];
  const least = money(Math.max(200, Math.ceil(total * 0.08))), due = o.date(x.d, x.mo + 1);
  const loan = r.chance(0.35) ? tight(x, [[t('รายการผ่อนชำระ', 'Instalment plan')], [t('งวดที่', 'No.')], [t('ยอดคงเหลือ', 'Remaining'), 1], [t('ยอดต่องวด', 'Per month'), 1]], Array.from({ length: r.int(1, 3) }, () => [o.one(...r.pick(SHOPS)), `${r.int(1, 9)}/10`, r.int(1000, 30000), r.int(300, 5000)])) : '';
  const points = r.chance(0.45) ? tight(x, [[t('คะแนนยกมา', 'Opening points'), 1], [t('คะแนนที่ได้รับ', 'Earned'), 1], [t('คะแนนที่ใช้', 'Redeemed'), 1], [t('คะแนนคงเหลือ', 'Points balance'), 1]], [[String(r.int(0, 9000)), String(r.int(0, 900)), String(r.int(0, 500)), String(r.int(500, 9900))]]) : '';
  const stub = `<div style="border-top:2px dashed #777;padding-top:12px"><div class="row"><b>${t('ใบแจ้งการชำระเงิน', 'Payment slip')}</b><span class="s">${t('โปรดนำเอกสารนี้ไปชำระที่เคาน์เตอร์', 'Bring this part to the counter')}</span></div><div class="row" style="align-items:center"><div>${t('หมายเลขบัตร', 'Card no.')} ${no}<br>${t('ยอดชำระเต็มจำนวน', 'Full amount')} ${money(total)}<br>${t('ยอดชำระขั้นต่ำ', 'Minimum payment')} ${least}</div><div>${qr(x, r.int(70, 110))}</div><div>${barcode(x, r.int(200, 300))}</div></div></div>`;
  return {
    names: CREDIT_T, id: `${t('หมายเลขบัตร', 'Card no.')} ${no}`, table: (top) => tight(x, ...pickCols(cols, top ? list : rows, order)),
    key: [[t('หมายเลขบัตร', 'Card no.'), no], [t('วันสรุปยอดบัญชี', 'Statement date'), o.date()], [t('วันครบกำหนดชำระ', 'Payment due date'), due], [t('วงเงินบัตรเครดิต', 'Credit limit'), money(r.int(3, 50) * 10000)], [t('วงเงินคงเหลือ', 'Available credit'), money(r.int(1, 30) * 7000)], [t('อัตราดอกเบี้ยต่อปี', 'Interest rate'), '16.00%']].slice(0, r.int(4, 6)),
    sum: [[t('ยอดที่ต้องชำระทั้งหมด', 'Total amount due'), money(total)], [t('ยอดชำระขั้นต่ำ', 'Minimum payment'), least], [t('วันครบกำหนดชำระ', 'Payment due date'), due], ...(r.chance(0.4) ? [[t('ยอดค้างชำระ', 'Overdue'), money(0)]] : [])],
    more: loan + gap(x, 4, 14) + points, stub: r.chance(0.6) ? stub : '',
  };
}
const boxes = (x, rows) => x.r.pick([
  () => table(x, rows.map((k) => [k[0], 1]), [rows.map((k) => `<b>${k[1]}</b>`)]),
  () => `<div style="display:flex;border:1.5px solid ${x.c}">${rows.map(([k, v]) => `<div style="flex:1;padding:8px 12px;border-right:1px solid ${x.mid}"><div class="s g">${k}</div><b>${v}</b></div>`).join('')}</div>`,
  () => panel(x, facts(x, rows)), () => `<div style="width:${x.r.int(380, 520)}px;margin-left:auto">${panel(x, kv(rows))}</div>`,
])();
const record = (make, form) => (x) => {
  lift(x); const o = setup(x), r = x.r, t = o.t, note = r.chance(0.6) ? `<div class="s g">${t(...r.pick(NOTICE))}</div>` : '', pageNo = `<div class="s g" style="text-align:right">${t('หน้า', 'Page')} ${r.int(1, 4)}/${r.int(4, 9)}</div>`;
  if (form === 'next') { // a later page, or a crop that shows only the table
    const f = make(x, o, r.int(8, 44)), bare = r.chance(0.35);
    return (r.chance(0.4) ? HALF : A4)(x, bare ? f.table(false) : [r.pick([`<div class="row s"><b>${o.bank}</b><span>${f.id}</span>${pageNo}</div>`, `<div class="s">${f.id}</div>`, pageNo]), f.table(false), r.chance(0.4) ? boxes(x, f.sum) : '', note].filter(Boolean).join(gap(x, 4, 20)));
  }
  if (form === 'app') { // a file made by a phone app
    const f = make(x, o, r.int(5, 22)), band = r.pick([`background:${x.c};color:#fff`, `background:linear-gradient(90deg,${x.c},${x.c2});color:#fff`, `background:${x.light}`, `border-bottom:4px solid ${x.c}`]), w = r.pick([r.int(620, 760), r.int(820, 1000)]);
    return `<div class="doc" style="width:${w}px;min-height:${Math.round(w * r.uniform(1.1, 1.6))}px;background:${x.paper};font-size:${r.int(13, 17)}px"><div class="row" style="${band};padding:${r.int(14, 34)}px 28px;align-items:center"><div style="display:flex;gap:10px;align-items:center">${logo(x, r.int(34, 54))}<b style="font-size:1.3em">${o.bank}</b></div><div data-title style="font-size:${r.int(20, 30)}px;font-weight:700;text-align:right;line-height:1.3">${title(x, o, f.names)}</div></div><div style="padding:${r.int(14, 30)}px 28px">${[`<b style="font-size:1.15em">${o.name()}</b><div class="s g">${o.addr()}</div>`, ...shuffle(x, [grid(x, f.key, r.int(2, 3)), boxes(x, f.sum)]), f.table(r.chance(0.7)), f.more, note].filter(Boolean).join(gap(x))}</div></div>`;
  }
  const f = make(x, o, form === 'side' ? r.int(8, 24) : r.int(6, 36)), who = `<b>${o.name()}</b><br>${o.addr()}`;
  if (form === 'side') // unseen: figures in a column on the right, title at the foot of that column
    return HALF(x, `<div style="display:flex;gap:24px"><div style="flex:1">${logo(x, 44)} <b>${o.bank}</b>${gap(x)}${f.table(true)}${note}</div><div style="width:300px;border-left:3px solid ${x.c};padding-left:18px"><div class="s">${who}</div>${[...f.sum, ...f.key.slice(0, 4)].map(([k, v]) => `<div style="margin-top:10px"><div class="s g">${k}</div><b>${v}</b></div>`).join('')}<div data-title style="margin-top:24px;font-size:24px;font-weight:700;line-height:1.3;color:${x.c}">${title(x, o, f.names)}</div></div></div>`);
  const h = head(x, o, o.bank, title(x, o, f.names), r.chance(0.6) ? o.addr() : ''), key = panel(x, facts(x, f.key)), two = `<div class="row" style="align-items:flex-start"><div style="flex:1">${r.chance(0.5) ? panel(x, who) : who}</div><div style="flex:1.1">${key}</div></div>`, sum = boxes(x, f.sum);
  const body = r.pick([[h, two, sum, f.table(true), f.more], [h, two, f.table(true), sum, f.more], [h, sum, two, f.more, f.table(true)], [two, h, f.table(true), sum], [h, key, f.table(true), sum]]);
  return (r.chance(0.2) ? HALF : A4)(x, [...(f.stub && r.chance(0.3) ? [f.stub, ...body] : [...body, f.stub]), note, pageNo].filter(Boolean).join(gap(x, 6, 22)));
};

// ---------- two titles on one sheet: the first title that is one of the ten types decides the class ----------
const PAIR = {
  invoice: [['ใบแจ้งหนี้/ใบกำกับภาษี', 'INVOICE / TAX INVOICE'], ['ใบแจ้งหนี้/ใบวางบิล', 'INVOICE / BILLING NOTE'], ['ใบวางบิล/ใบกำกับภาษี', 'BILLING NOTE / TAX INVOICE'], ['ใบวางบิล/ใบแจ้งหนี้', 'BILLING NOTE / INVOICE'], ['ใบแจ้งหนี้/ใบส่งของ', 'INVOICE / DELIVERY NOTE'], ['ใบส่งของ/ใบแจ้งหนี้', 'DELIVERY NOTE / INVOICE'], ['ใบส่งสินค้า/ใบแจ้งหนี้', 'DELIVERY ORDER / INVOICE'], ['ใบแจ้งหนี้/ใบเสร็จรับเงิน', 'INVOICE / RECEIPT'], ['ใบแจ้งหนี้/ใบส่งของ/ใบกำกับภาษี', 'INVOICE / DELIVERY NOTE / TAX INVOICE']],
  tax_invoice: [['ใบกำกับภาษี/ใบวางบิล', 'TAX INVOICE / BILLING NOTE'], ['ใบกำกับภาษี/ใบแจ้งหนี้', 'TAX INVOICE / INVOICE'], ['ใบกำกับภาษี/ใบเสร็จรับเงิน', 'TAX INVOICE / RECEIPT'], ['ใบกำกับภาษี/ใบส่งของ', 'TAX INVOICE / DELIVERY NOTE'], ['ใบส่งของ/ใบกำกับภาษี', 'DELIVERY NOTE / TAX INVOICE'], ['ใบส่งสินค้า/ใบกำกับภาษี', 'DELIVERY ORDER / TAX INVOICE'], ['ใบกำกับภาษี/ใบส่งสินค้า', 'TAX INVOICE / DELIVERY ORDER'], ['ใบกำกับภาษี/ใบเสร็จรับเงิน/ใบส่งของ', 'TAX INVOICE / RECEIPT / DELIVERY NOTE']],
  receipt: [['ใบเสร็จรับเงิน/ใบกำกับภาษี', 'RECEIPT / TAX INVOICE'], ['ใบเสร็จรับเงิน/ใบส่งของ', 'RECEIPT / DELIVERY NOTE'], ['ใบส่งของ/ใบเสร็จรับเงิน', 'DELIVERY NOTE / RECEIPT'], ['ใบเสร็จรับเงิน/ใบกำกับภาษี/ใบส่งของ', 'RECEIPT / TAX INVOICE / DELIVERY NOTE'], ['ใบเสร็จรับเงิน/ใบแจ้งหนี้', 'RECEIPT / INVOICE']],
};
// The same pair is written in different ways: one line, spaced, or one title per line.
const spaced = (x, list) => { const s = x.r.pick(['/', '/', ' / ', '/<br>', '<br>']); return list.map(([a, b]) => [a.split('/').join(s), s.includes('<br>') ? b.split(' / ').join('<br>') : b]); };
const pair = (kind) => (x) => trade(kind, '', spaced(x, PAIR[kind]))(x);
const pairSide = (kind) => (x) => { // unseen: title down a coloured strip, goods on the right
  lift(x); const o = setup(x), t = o.t, s = sale(x, o), paid = kind === 'receipt';
  return A4(x, `<div style="display:flex;gap:24px"><div style="width:270px;background:${x.light};padding:20px"><div data-title style="font-size:25px;font-weight:700;line-height:1.35;color:${x.c}">${title(x, o, spaced(x, PAIR[kind]))}</div>${gap(x)}${logo(x, 60)}<br><b>${o.co}</b><div class="s">${o.addr()}<br>${t('เลขประจำตัวผู้เสียภาษี', 'Tax ID')} ${o.tax()}</div>${gap(x)}<div class="s">${t('เลขที่', 'No.')} ${o.no('', 7)}<br>${t('วันที่', 'Date')} ${o.date()}</div></div><div style="flex:1"><b>${o.co2}</b><div class="s">${o.addr()}</div>${gap(x)}${table(x, [[t('รายการ', 'Description')], [t('จำนวน', 'Qty'), 1], [t('จำนวนเงิน', 'Amount'), 1]], s.items.map((i) => [i[0], String(i[1]), o.blank ? '' : i[3]]))}${gap(x)}${kv([[t('รวมเป็นเงิน', 'Subtotal'), o.m(s.sub)], [t('ภาษีมูลค่าเพิ่ม 7%', 'VAT 7%'), o.m(s.vat)], [`<b>${t('จำนวนเงินรวมทั้งสิ้น', 'Grand total')}</b>`, `<b>${o.m(s.total)}</b>`]])}${signs(x, [paid ? t('ผู้รับเงิน', 'Received by') : t('ผู้มีอำนาจลงนาม', 'Authorized signature')])}</div></div>`);
};

// ---------- other: documents outside the ten types ----------
const sep = (s) => s.split(',').map((q) => q.split('|'));
const GOODS_T = sep('ใบเสนอราคา|QUOTATION,ใบเสนอราคา|PRICE QUOTATION,ใบสั่งซื้อ|PURCHASE ORDER,ใบสั่งซื้อสินค้า|PURCHASE ORDER,ใบส่งของ|DELIVERY NOTE,ใบส่งสินค้า|DELIVERY ORDER,ใบลดหนี้|CREDIT NOTE,ใบเพิ่มหนี้|DEBIT NOTE,ใบเบิกสินค้า|STOCK REQUISITION,ใบจองสินค้า|RESERVATION FORM,ใบสำคัญจ่าย|PAYMENT VOUCHER,ใบเบิกเงิน|PAYMENT REQUEST');
const FORM_T = sep('ใบสมัครงาน|APPLICATION FORM,ใบสมัครสมาชิก|MEMBERSHIP FORM,แบบฟอร์มลงทะเบียน|REGISTRATION FORM,คำขอเปิดบัญชีเงินฝาก|ACCOUNT OPENING FORM,ใบสมัครบัตรเครดิต|CREDIT CARD APPLICATION,ใบสั่งซื้อผ่อนชำระ|INSTALMENT ORDER FORM,ใบลาพักร้อน|LEAVE FORM,หนังสือยินยอม|CONSENT FORM,แบบประเมินความพึงพอใจ|FEEDBACK FORM,แบบยื่นรายการภาษี|TAX RETURN FORM,ใบเคลมประกัน|INSURANCE CLAIM FORM,ใบตรวจรับงาน|INSPECTION REPORT,แบบคำร้องทั่วไป|GENERAL REQUEST');
const PROSE_T = sep('สัญญาเช่าบ้าน|RENTAL AGREEMENT,สัญญาจ้างงาน|EMPLOYMENT CONTRACT,หนังสือมอบอำนาจ|POWER OF ATTORNEY,หนังสือรับรองเงินเดือน|SALARY CERTIFICATE,หนังสือรับรองบริษัท|COMPANY CERTIFICATE,ประกาศ|ANNOUNCEMENT,บันทึกข้อความ|MEMORANDUM,รายงานการประชุม|MINUTES OF MEETING,กรมธรรม์ประกันภัย|INSURANCE POLICY,ใบรับประกันสินค้า|WARRANTY CARD,เงื่อนไขการใช้บริการ|TERMS OF SERVICE,ข่าวประชาสัมพันธ์|PRESS RELEASE');
const LIST_T = sep('ตารางเรียน|TIMETABLE,ใบรายงานผลการเรียน|TRANSCRIPT,รายการสินค้าคงเหลือ|STOCK REPORT,ใบราคาสินค้า|PRICE LIST,รายชื่อผู้เข้าร่วม|ATTENDANCE LIST,ตารางเวรทำงาน|WORK SCHEDULE,งบทดลอง|TRIAL BALANCE,รายงานยอดขาย|SALES REPORT,ผลการตรวจสุขภาพ|HEALTH CHECK REPORT');
const LATE_T = sep('ใบขอซื้อ|PURCHASE REQUISITION,ใบรับสินค้า|GOODS RECEIVED NOTE,สัญญากู้ยืมเงิน|LOAN AGREEMENT,ใบแจ้งซ่อม|REPAIR REQUEST,ใบรับรองแพทย์|MEDICAL CERTIFICATE,หนังสือเชิญประชุม|INVITATION LETTER,ใบคืนสินค้า|RETURN NOTE,แบบขอสินเชื่อ|LOAN APPLICATION'); // unseen titles, test only
const WORDS = 'บริษัท,ผู้ให้เช่า,ผู้เช่า,ตกลง,ดังต่อไปนี้,ภายใน,กำหนดเวลา,โดยไม่มีเงื่อนไข,ตามที่ระบุไว้,ในเอกสารฉบับนี้,ทั้งสองฝ่าย,รับทราบ,และยินยอม,ให้ดำเนินการ,ตามระเบียบ,ของสำนักงาน,ซึ่งมีผลบังคับใช้,ตั้งแต่วันที่,ลงนาม,เป็นต้นไป,ในกรณีที่,เกิดความเสียหาย,ต้องแจ้งให้ทราบ,เป็นลายลักษณ์อักษร,ล่วงหน้า,ไม่น้อยกว่า,สามสิบวัน,พนักงาน,ทุกท่าน,ขอความร่วมมือ,ปฏิบัติตาม,อย่างเคร่งครัด,กิจกรรม,ประจำปี,จัดขึ้น,ณ ห้องประชุม,ชั้นสอง,ผู้สนใจ,สามารถติดต่อ,สอบถาม,รายละเอียด,เพิ่มเติม,ได้ที่,ฝ่ายบุคคล,จึงเรียนมา,เพื่อโปรดพิจารณา'.split(',');
const WORDS_EN = 'the company,agrees to,provide,the service,within,thirty days,of the date,stated above,both parties,accept,the terms,and conditions,in writing,before,any change,is made,the tenant,shall keep,the property,in good order,employees,are invited,to join,the annual event,in the main hall,for more details,please contact,the office,during,working hours,this letter,confirms that,the holder,has completed,the course,with regard to,our meeting,last week'.split(',');
const prose = (x, o, n) => Array.from({ length: n }, () => x.r.pick(o.en ? WORDS_EN : WORDS)).join(o.en ? ' ' : x.r.pick(['', ' ', '']));
const paras = (x, o, n) => Array.from({ length: n }, (_, i) => `<p style="margin:${x.r.int(4, 14)}px 0;text-indent:${x.r.pick([0, 0, 40])}px">${x.r.chance(0.3) ? `${o.one('ข้อ', 'Clause')} ${i + 1}. ` : ''}${prose(x, o, x.r.int(8, 45))}</p>`).join('');
const tick = (on) => `<span style="display:inline-block;width:14px;height:14px;border:1.3px solid #333;margin:0 5px 0 10px;line-height:11px;text-align:center">${on ? '✓' : ''}</span>`;

const goodsOther = (x) => trade('other', '', GOODS_T)(x);
const ASK = [['ชื่อ-นามสกุล', 'Full name'], ['วันเดือนปีเกิด', 'Date of birth'], ['ที่อยู่ปัจจุบัน', 'Address'], ['โทรศัพท์', 'Telephone'], ['อีเมล', 'Email'], ['อาชีพ', 'Occupation'], ['สถานที่ทำงาน', 'Workplace'], ['รายได้ต่อเดือน', 'Monthly income'], ['สถานภาพ', 'Marital status'], ['บุคคลอ้างอิง', 'Reference'], ['รุ่นสินค้า', 'Model'], ['จำนวนงวด', 'Instalments'], ['เหตุผล', 'Reason'], ['ตั้งแต่วันที่', 'From date'], ['ถึงวันที่', 'To date'], ['หมายเลขสมาชิก', 'Member no.'], ['การศึกษา', 'Education']];
const SECTION = [['ข้อมูลผู้สมัคร', 'Applicant'], ['ข้อมูลส่วนตัว', 'Personal details'], ['รายละเอียดการสั่งซื้อ', 'Order details'], ['เงื่อนไข', 'Conditions'], ['สำหรับเจ้าหน้าที่', 'Office use only'], ['เอกสารที่ต้องแนบ', 'Attachments']];
const formSheet = (names, wide) => (x) => { // questions with room for the answers
  lift(x); const o = setup(x), r = x.r, t = o.t, empty = r.chance(0.6), look = r.int(0, 3), hand = r.chance(0.5);
  const val = (s) => (empty ? '' : hand ? `<span style="font-family:${x.hand};color:${x.ink}">${s}</span>` : s), sample = () => r.pick([o.name(), o.date(), r.digits(r.int(3, 9)), prose(x, o, 1)]);
  const ask = (q) => { const l = t(...q); return look === 0 ? `<div style="display:flex;gap:6px"><span>${l}</span><span style="flex:1;border-bottom:1px dotted #444">${val(sample())}</span></div>` : look === 1 ? `<div><div class="s g">${l}</div><div style="border:1px solid #888;min-height:${r.int(24, 36)}px;padding:2px 8px">${val(sample())}</div></div>` : look === 2 ? `<div>${l} ${empty ? '.'.repeat(r.int(24, 60)) : val(sample())}</div>` : `<div style="border:1px solid ${x.mid};display:flex"><span style="background:${x.light};padding:5px 9px;width:42%">${l}</span><span style="padding:5px 9px">${val(sample())}</span></div>`; };
  const part = (s) => { const bar = r.pick([`background:${x.c};color:#fff;padding:4px 12px`, `background:${x.light};padding:4px 12px`, `border-bottom:2px solid ${x.c}`, 'font-weight:700']);
    const body = r.pick([0, 0, 1, 2]) === 0 ? `<div style="display:grid;grid-template-columns:repeat(${r.int(1, wide ? 3 : 2)},1fr);gap:${r.int(6, 14)}px 18px">${r.sample(ASK, r.int(3, 9)).map(ask).join('')}</div>` : r.chance(0.5) ? r.sample(ASK, r.int(3, 6)).map((q) => `<div>${tick(!empty && r.chance(0.4))} ${t(...q)}</div>`).join('') : table(x, [[t('ลำดับ', 'No.')], [t('รายการ', 'Item')], [t('รุ่น', 'Model')], [t('หมายเหตุ', 'Remarks')]], Array.from({ length: r.int(2, 6) }, (_, i) => [String(i + 1), empty ? '' : o.one(r.pick(L.GOODS), 'Item'), empty ? '' : r.digits(4), '']));
    return `<div><div style="${bar};margin-bottom:8px">${t(...s)}</div>${body}</div>`; };
  const seq = r.sample(SECTION, r.int(2, 4)).map(part), end = r.chance(0.7) ? `<p class="s">${prose(x, o, r.int(12, 50))}</p>` : '', photo = r.chance(0.25) ? `<div style="width:90px;height:110px;border:1px solid #777;margin-left:auto;text-align:center;padding-top:36px" class="s g">${o.one('ติดรูปถ่าย', 'Photo')}</div>` : '';
  const h = head(x, o, r.chance(0.5) ? o.co : o.bank, title(x, o, names), r.chance(0.5) ? o.addr() : ''), sg = signs(x, [t('ผู้ยื่นคำขอ', 'Applicant'), ...(r.chance(0.5) ? [t('เจ้าหน้าที่', 'Officer')] : [])]);
  return wide ? HALF(x, `<div style="display:flex;gap:26px"><div style="flex:1">${h}${gap(x)}${seq.slice(0, 1).join('')}${sg}</div><div style="flex:1.2;border-left:1px dashed #999;padding-left:26px">${seq.slice(1).join(gap(x))}${end}</div></div>`) : A4(x, [h, photo, ...seq, end, sg].filter(Boolean).join(gap(x)));
};
const proseSheet = (names) => (x) => { // letters, contracts, certificates
  lift(x); const o = setup(x), r = x.r, t = o.t, T = title(x, o, names), h = r.pick([() => head(x, o, o.co, T, r.chance(0.6) ? o.addr() : ''), () => `<div style="text-align:center">${r.chance(0.5) ? logo(x, r.int(50, 90)) + '<br>' : ''}<span data-title style="font-size:${r.int(22, 36)}px;font-weight:700">${T}</span></div>`])();
  const meta = r.chance(0.6) ? `<div style="text-align:${r.pick(['right', 'left'])}">${t('วันที่', 'Date')} ${o.date()}</div>` : '', to = r.chance(0.5) ? `<div>${t('เรื่อง', 'Subject')} ${prose(x, o, 3)}<br>${t('เรียน', 'Dear')} ${o.name()}</div>` : '';
  const frame = r.chance(0.12) ? `border:${r.int(4, 12)}px double ${x.c};` : '', cols = r.chance(0.12) ? 'column-count:2;column-gap:30px' : '';
  return (r.chance(0.2) ? HALF : A4)(x, `<div style="${frame}${frame ? 'padding:30px' : ''}">${[h, meta, to, `<div style="${cols}">${paras(x, o, r.int(2, 11))}</div>`, r.chance(0.75) ? signs(x, r.pick([[t('ลงชื่อ', 'Signed')], [t('ผู้ให้สัญญา', 'First party'), t('ผู้รับสัญญา', 'Second party')], [t('พยาน', 'Witness'), t('ผู้มีอำนาจลงนาม', 'Authorized signature')]])) : ''].filter(Boolean).join(gap(x))}</div>`);
};
const listSheet = (names) => (x) => { // timetables, reports and other tables
  lift(x); const o = setup(x), r = x.r, t = o.t, n = r.int(3, 7), cols = [[t('ลำดับ', 'No.')], ...r.sample([['วันจันทร์', 'Mon'], ['วันอังคาร', 'Tue'], ['วันพุธ', 'Wed'], ['วิชา', 'Subject'], ['คะแนน', 'Score'], ['เกรด', 'Grade'], ['รหัสสินค้า', 'SKU'], ['ชื่อสินค้า', 'Product'], ['คงเหลือ', 'On hand'], ['หน่วยนับ', 'Unit'], ['ราคาขาย', 'Price'], ['ผู้รับผิดชอบ', 'Owner'], ['ผลตรวจ', 'Result'], ['ค่าปกติ', 'Normal range'], ['หมายเหตุ', 'Remarks']], n).map((c) => [t(...c), r.chance(0.3) ? 1 : 0])];
  const kinds = cols.map(() => r.int(0, 4)), cell = (k) => [() => r.digits(r.int(1, 4)), () => o.one(r.pick(L.GOODS), r.pick(['Paper', 'Cable', 'Desk', 'Lamp'])), () => prose(x, o, 1), () => r.pick(['A', 'B+', 'C', '✓', '-', '']), () => `${pad(r.int(8, 18))}:00`][k]();
  const rows = Array.from({ length: r.int(4, 28) }, (_, i) => cols.map((_c, j) => (j ? cell(kinds[j]) : String(i + 1))));
  return (r.chance(0.4) ? HALF : A4)(x, [head(x, o, o.co, title(x, o, names), r.chance(0.5) ? o.addr() : ''), r.chance(0.5) ? facts(x, [[t('วันที่', 'Date'), o.date()], [t('จัดทำโดย', 'Prepared by'), o.name()]]) : '', (r.chance(0.5) ? tight : table)(x, cols, rows), r.chance(0.3) ? `<p>${prose(x, o, 12)}</p>` : '', r.chance(0.4) ? signs(x, [t('ผู้จัดทำ', 'Prepared by')]) : ''].filter(Boolean).join(gap(x)));
};
const MENU = [['เมนูอาหาร', 'MENU'], ['โปรโมชั่นพิเศษ', 'SPECIAL OFFER'], ['ตั๋วเข้าชม', 'ADMISSION TICKET'], ['คูปองส่วนลด', 'DISCOUNT COUPON'], ['ขอเชิญร่วมงาน', 'YOU ARE INVITED'], ['บัตรโดยสาร', 'BOARDING PASS']];
const leaflet = (x) => { // menus, tickets, posters
  lift(x); const o = setup(x), r = x.r, big = `<div data-title style="font-size:${r.int(40, 90)}px;font-weight:700;line-height:1.2;text-align:${r.pick(['center', 'left'])}">${title(x, o, MENU)}</div>`, bg = r.pick([x.c, `linear-gradient(${r.int(0, 360)}deg,${x.c},${x.c2})`, x.light, x.mid, '#fff', '#1d1d1f']), dark = [x.c, '#1d1d1f'].includes(bg) || bg.startsWith('linear');
  const items = r.sample(L.FOODS, r.int(4, 14)).map((f) => `<div class="row" style="padding:${r.int(4, 10)}px 0"><span>${f}</span><span>${r.int(2, 40) * 10}${r.pick(['', '.-', ' ฿'])}</span></div>`).join('');
  const w = r.pick([r.int(600, 900), r.int(1000, 1300)]), art = V.scene(x, w, r.int(160, 420));
  return `<div class="doc" style="width:${w}px;min-height:${Math.round(w * r.uniform(0.4, 1.5))}px;background:${bg};color:${dark ? '#fff' : '#222'};font-size:${r.int(18, 28)}px">${r.chance(0.6) ? art : ''}<div style="padding:${r.int(24, 60)}px">${big}${r.pick([`<div style="columns:${w > 950 ? 2 : 1};column-gap:50px">${items}</div>`, `<p>${prose(x, o, r.int(5, 20))}</p>`, `<div class="row" style="align-items:center"><div>${o.date()}<br>${o.name()}<br>${o.one('ที่นั่ง', 'Seat')} ${r.int(1, 40)}${r.pick(['A', 'B', 'C'])}</div>${r.chance(0.5) ? barcode(x) : qr(x, 130)}</div>`])}</div></div>`;
};
const chat = (x) => { // a phone or computer screen that is not a payment
  lift(x); const o = setup(x), r = x.r, w = r.pick([600, 600, r.int(1000, 1280)]), dark = r.chance(0.25);
  const bubble = () => { const me = r.chance(0.5); return `<div style="display:flex;justify-content:${me ? 'flex-end' : 'flex-start'};margin:12px 0"><div style="max-width:70%;padding:10px 16px;border-radius:18px;background:${me ? x.c2 : dark ? '#3a3d44' : '#fff'};color:${me || dark ? '#fff' : '#222'}">${prose(x, o, r.int(1, 8))}</div></div>`; };
  const post = () => `<div style="background:${dark ? '#2b2d33' : '#fff'};margin:14px 0;padding:14px"><b>${o.name()}</b><p>${prose(x, o, r.int(4, 20))}</p>${r.chance(0.6) ? V.scene(x, w - 90, r.int(120, 320)) : ''}</div>`;
  const f = r.pick([bubble, bubble, post]);
  return `<div class="doc" style="width:${w}px;min-height:${r.int(620, 1150)}px;background:${dark ? '#1b1c20' : x.light};color:${dark ? '#eee' : '#222'};font-size:${r.int(16, 21)}px"><div style="background:${x.c};color:#fff;padding:18px 24px;font-weight:700">${r.pick([o.name(), o.co])}</div><div style="padding:14px 24px">${Array.from({ length: r.int(3, 12) }, f).join('')}</div></div>`;
};
const picture = (x) => { // no document at all: scenery, still life, plain shapes
  lift(x); const r = x.r, w = r.int(700, 1200), h = Math.round(w * r.pick([0.66, 0.75, 1, 1.33])), col = () => `hsl(${r.int(0, 359)},${r.int(5, 80)}%,${r.int(12, 88)}%)`;
  const mode = r.int(0, 3); let s = '';
  if (mode < 2) s = V.scene(x, w, h);
  else {
    for (let i = r.int(4, 40); i > 0; i--) { const a = r.int(-60, w), b = r.int(-60, h), z = r.int(20, mode === 2 ? 420 : 160); s += r.pick([`<ellipse cx="${a}" cy="${b}" rx="${z}" ry="${z * r.uniform(.4, 1)}" fill="${col()}"/>`, `<rect x="${a}" y="${b}" width="${z}" height="${z * r.uniform(.3, 2)}" rx="${r.int(0, 30)}" fill="${col()}" transform="rotate(${r.int(0, 90)} ${a} ${b})"/>`, `<path d="M${a} ${b}q${z} ${-z} ${z * 2} 0t${z} ${z}z" fill="${col()}"/>`]); }
    s = `<svg width="${w}" height="${h}" style="display:block;filter:blur(${mode === 2 ? r.int(0, 14) : r.int(0, 3)}px)"><rect width="100%" height="100%" fill="${col()}"/>${s}</svg>`;
  }
  return `<div class="doc" style="position:relative;width:${w}px;height:${h}px;background:${col()}">${s}${r.chance(0.25) ? `<div style="position:absolute;left:${r.int(5, 50)}%;top:${r.int(5, 80)}%;font-size:${r.int(30, 80)}px;font-weight:700;color:#fff">${prose(x, setup(x), 1)}</div>` : ''}</div>`;
};
const lateOther = (x) => x.r.pick([trade('other', 'striped', LATE_T), formSheet(LATE_T, true), formSheet(LATE_T, true), proseSheet(LATE_T), listSheet(LATE_T)])(x);

const both = (make) => ({ train: [record(make), record(make), record(make, 'next'), record(make, 'app')], unseen: record(make, 'side') });
const LAYOUTS = {
  bank_statement: both(bankFacts), credit_card_statement: both(cardFacts),
  ...Object.fromEntries(Object.keys(PAIR).map((k) => [k, { train: [pair(k)], unseen: pairSide(k) }])),
  other: { train: [goodsOther, goodsOther, goodsOther, formSheet(FORM_T), formSheet(FORM_T), formSheet(FORM_T, true), proseSheet(PROSE_T), proseSheet(PROSE_T), listSheet(LIST_T), leaflet, chat, picture], unseen: lateOther },
};
// Images per class: [train, val, test, test_unseen_layout]
const COUNTS = { bank_statement: [800, 100, 100, 100], credit_card_statement: [800, 100, 100, 100], invoice: [470, 60, 60, 60], tax_invoice: [470, 60, 60, 60], receipt: [460, 60, 60, 60], other: [2400, 200, 200, 200] };
// Titles for the title readers. LATE_T is left out, so the unseen test stays unseen.
const TITLES = { ...PAIR, bank_statement: BANK_T, credit_card_statement: CREDIT_T, other: [...GOODS_T, ...FORM_T, ...PROSE_T, ...LIST_T, ...MENU] };

module.exports = { LAYOUTS, COUNTS, TITLES, spaced };
