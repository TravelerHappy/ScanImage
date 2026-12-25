// Training layouts added in round 6: titles in pale letters on a dark band, blank forms, and more passbook pages.
// Names, numbers and brands are invented. There are only training images here: the round 5 test images stay as they are, so scores can be compared.
const L = require('./lib'), V = require('./varied'), R4 = require('./round4'), R5 = require('./round5');
const { kv, table, qr, money, logo } = L, { setup, title } = R4;
const { gap, shuffle, A4, HALF, lift, facts, panel, signs, pays, sale, history } = R4.parts;

const dark = (x) => x.r.pick(['#000', '#111', '#1d1d1f', '#2b2d33', x.c, x.c, x.c, `linear-gradient(90deg,${x.c},${x.c2})`, `hsl(${x.r.int(0, 359)},${x.r.int(40, 90)}%,${x.r.int(18, 38)}%)`]);
const pale = (x) => x.r.pick(['#fff', '#fff', '#fff', '#fff', '#fdf6d8', x.light]);

// Every type can carry this header, so a dark band says nothing about the type. Only the words do.
function band(x, o, who, title_, sub = '', bleed = 0) {
  const r = x.r, bg = dark(x), ink = pale(x), z = r.int(22, 42), up = r.int(8, 30), weight = r.pick([400, 700, 700]);
  const T = (css = '') => `<div data-title style="display:inline-block;font-size:${z}px;font-weight:${weight};line-height:1.3;${css}">${title_}</div>`;
  const lg = r.chance(0.6) ? logo(x, r.int(36, 72)) : '', W = (c = '') => `<div style="${c}"><b style="font-size:${r.int(16, 24)}px">${who}</b><div class="s">${sub}</div></div>`;
  const edge = bleed ? `margin:-${bleed}px -${x.padX}px 0;padding:${up + 8}px ${x.padX}px` : `padding:${up}px 24px`, round = r.pick([0, 0, r.int(4, 24)]);
  const copy = r.chance(0.5) ? `<div style="border:1.5px solid #222;padding:4px 14px;text-align:center" class="s">${o.t('ต้นฉบับ', 'Original')}<div style="height:${r.int(14, 34)}px"></div></div>` : '';
  return r.pick([
    () => `<div class="row" style="background:${bg};color:${ink};${edge};align-items:center">${shuffle(x, [W(), T()]).join('')}</div>`,
    () => `<div class="row" style="align-items:flex-start"><div style="display:flex;gap:12px">${lg}${W()}</div><div style="display:flex;align-items:stretch"><div style="background:${bg};color:${ink};padding:${up / 2}px ${r.int(24, 70)}px;text-align:center;border-radius:${round}px">${T()}</div>${copy}</div></div>`,
    () => `<div style="background:${bg};color:${ink};${edge};text-align:${r.pick(['center', 'left', 'right'])}">${T()}</div>${gap(x)}<div style="display:flex;gap:12px">${lg}${W()}</div>`,
    () => `<div style="display:flex;gap:12px;align-items:center">${lg}${W()}</div>${gap(x, 6, 18)}<div style="background:${bg};color:${ink};padding:${up / 3}px 18px;text-align:${r.pick(['center', 'left'])};border-radius:${round}px">${T()}</div>`,
    () => `<div class="row" style="align-items:center"><div style="background:${bg};color:${ink};padding:${up}px ${r.int(50, 90)}px ${up}px 26px;clip-path:polygon(0 0,100% 0,86% 100%,0 100%)">${T()}</div><div style="display:flex;gap:12px;text-align:right">${W()}${lg}</div></div>`,
    () => `<div style="text-align:center"><div style="display:inline-block;background:${bg};color:${ink};border-radius:${r.pick([0, 40])}px;padding:${up / 3}px ${r.int(26, 60)}px">${T()}</div></div>${gap(x)}${W()}`,
  ])();
}

// Printed forms often stack a small English label under the Thai one and leave the answers empty.
function goods(kind, names, some) { // some: how often the title sits on a dark band
  return (x) => {
    lift(x); const o = setup(x), r = x.r, t = o.t, paid = kind === 'receipt';
    if (r.chance(0.38)) { const line = r.chance(0.5); o.blank = true; o.v = () => (line ? '.'.repeat(r.int(10, 40)) : '&nbsp;'); o.m = () => ''; o.name = o.addr = o.date = o.tax = () => o.v(); o.no = () => o.v(); }
    const s = sale(x, o), key = dark(x), two = r.chance(0.55), lab = (th, en) => (two ? `<b>${th}</b><div style="font-size:.7em">${en}</div>` : t(th, en));
    const h = (r.chance(some) ? band : R4.head)(x, o, r.chance(0.12) ? '&nbsp;' : o.co, title(x, o, R5.spaced(x, names)), r.chance(0.8) ? `${o.addr()}<br>${t('เลขประจำตัวผู้เสียภาษี', 'Tax ID')} ${o.tax()}` : '', 24);
    const pairs = (rows) => rows.map(([k, v]) => `<div style="display:flex;gap:10px;margin:${r.int(2, 8)}px 0"><div style="width:42%">${k}</div><div>${r.pick([':', ''])} ${v}</div></div>`).join('');
    const cust = pairs([[lab('ชื่อลูกค้า', 'Customer Name'), o.v(o.co2)], [lab('เลขที่ผู้เสียภาษี', 'Tax ID'), o.tax()], [lab('ที่อยู่', 'Address'), o.addr()], ...(r.chance(0.3) ? [[lab('โทรศัพท์', 'Tel.'), o.v(x.phone())]] : [])]);
    const meta = pairs(r.sample([[lab('เลขที่', 'No.'), o.no('', 7)], [lab('วันที่', 'Issue Date'), o.date()], [lab('อ้างอิง', 'Reference'), o.no('', 5)], [lab('พนักงานขาย', 'Salesman'), o.name()], [lab('ชื่อโปรเจ็ค', 'Project Name'), o.v('-')], [lab('เงื่อนไขการชำระ', 'Payment Terms'), o.v('30')], [paid ? lab('ชำระโดย', 'Payment') : lab('ครบกำหนด', 'Due Date'), paid ? o.v('-') : o.date(x.d, x.mo + 1)]], r.int(2, 5)));
    const frame = r.pick([`border:${r.int(1, 3)}px solid #111`, `border:1px solid ${x.mid}`, `background:${x.light}`, '']), cell = (a, f) => `<div style="flex:${f};padding:8px 12px;${frame}">${a}</div>`;
    const info = r.chance(0.8) ? `<div style="display:flex;gap:${r.pick([0, 0, 14])}px">${shuffle(x, [cell(cust, 1.3), cell(meta, 1)]).join('')}</div>` : panel(x, cust + meta);
    const cols = [[lab('เลขที่', 'No.')], [lab('รายการ', 'Description')], [lab('จำนวน', 'Quantity'), 1], [lab('ราคา/หน่วย', 'Unit Price'), 1], ...(r.chance(0.4) ? [[lab('ส่วนลด', 'Discount'), 1]] : []), [lab('จำนวนเงิน', 'Amount'), 1]];
    const rows = s.items.slice(0, o.blank ? r.int(0, 1) : 8).map((i, k) => [String(k + 1), i[0], o.blank ? '' : String(i[1]), o.blank ? '' : money(i[2]), ...(cols.length === 6 ? [''] : []), o.blank ? '' : money(i[3])]);
    const open = r.chance(0.5), tall = open ? r.int(120, 420) : 0, pd = r.int(4, 10), line = r.pick(['#111', '#888', x.c, x.mid]);
    if (!open) while (rows.length < r.pick([3, 6, 10, 14])) rows.push(cols.map(() => ''));
    const th = r.chance(0.65) ? `background:${key};color:${pale(x)}` : `border-bottom:2px solid ${line};border-top:2px solid ${line}`;
    const grid = `border-left:1px solid ${line};border-right:1px solid ${line};${open ? '' : `border-bottom:1px solid ${line}`}`;
    const items = `<table style="border:1.5px solid ${line}"><tr>${cols.map((c, i) => `<th style="padding:${pd}px 9px;${th};text-align:${i === 1 ? 'left' : 'center'}">${c[0]}</th>`).join('')}</tr>${rows.map((q) => `<tr>${q.map((v, j) => `<td class="${cols[j][1] ? 'n' : ''}" style="padding:${pd}px 9px;${grid}">${v || '&nbsp;'}</td>`).join('')}</tr>`).join('')}${open ? `<tr>${cols.map(() => `<td style="${grid};height:${tall}px"></td>`).join('')}</tr>` : ''}</table>`;
    const total = [[lab('รวมเป็นเงิน', 'Total'), o.m(s.sub)], ...(r.chance(0.4) ? [[lab('หักส่วนลดพิเศษ', 'Special Discount'), o.blank ? '' : money(0)]] : []), ...(r.chance(0.7) ? [[lab('ภาษีมูลค่าเพิ่ม 7%', 'VAT 7%'), o.m(s.vat)]] : []), [lab('จำนวนเงินรวมทั้งสิ้น', 'Grand Total'), `<b>${o.m(s.total)}</b>`]];
    const last = r.chance(0.5) ? `background:${key};color:#fff` : '', sums = `<div style="width:${r.int(320, 440)}px;margin-left:auto">${total.map(([k, v], i) => `<div style="display:flex;align-items:stretch"><div style="flex:1;padding:4px 10px">${k}</div><div class="n" style="width:42%;border:1.5px solid ${line};padding:5px 10px;${i === total.length - 1 ? last : ''}">${v || '&nbsp;'}</div></div>`).join('')}</div>`;
    const box = (l) => `<span style="display:inline-block;width:15px;height:15px;border:1.5px solid #333;border-radius:${r.pick([0, 4])}px;margin:0 7px 0 14px"></span>${l}`;
    const how = r.chance(0.6) ? `<div><b>${t('การชำระเงิน', 'Conditions of Payments')}</b><div>${[t('เงินสด', 'Cash'), t('โอนเงิน', 'Bank Transfer'), t('เช็คธนาคาร', 'Cheque')].map(box).join('')}</div>${r.chance(0.5) ? `${t('รายละเอียด', 'Payment Detail')} ${'.'.repeat(40)}` : ''}</div>` : r.chance(0.4) ? `<div>${t('หมายเหตุ', 'Remarks')} ${'.'.repeat(r.int(20, 60))}</div>` : '';
    const who = paid ? [t('ผู้รับเงิน', 'Bill Receiver Signature'), t('ผู้มีอำนาจลงนาม', 'Authorized Signature')] : [t('ผู้รับสินค้า', 'Receiver Signature'), t('ผู้มีอำนาจลงนาม', 'Authorized Signature')];
    const seal = `<div style="flex:1;border:1.5px solid #333;text-align:center;color:#aaa;padding-top:34px">${t('ตราประทับบริษัท', 'Company Stamp')}</div>`;
    const foot = r.chance(0.5) ? `<div style="display:flex;min-height:110px">${[who[0], '', who[1]].map((l) => (l ? `<div style="flex:1;border:1.5px solid #333;text-align:center;padding:44px 8px 8px" class="s"><div style="border-top:1.5px dashed #333;margin:0 14px">${l}</div>${t('วันที่', 'Date')} ..................</div>` : seal)).join('')}</div>` : signs(x, r.chance(0.5) ? who : [who[1]]);
    const end = r.chance(0.3) ? `<div style="background:${key};height:${r.int(10, 26)}px;border-radius:0 0 8px 8px"></div>` : '';
    const low = r.chance(0.6) ? `<div class="row" style="align-items:flex-start"><div style="flex:1">${how}</div>${sums}</div>` : `${sums}${how}`;
    const sheet = (r.chance(0.15) ? HALF : A4)(x, [h, info, items, low, foot, paid || kind === 'other' || r.chance(0.6) ? '' : pays(x, o), end].filter(Boolean).join(gap(x, 6, 22)));
    return r.chance(0.12) ? `<div class="doc" style="background:${key};padding:${r.int(8, 34)}px;width:max-content">${sheet}</div>` : sheet; // a page drawn inside a dark frame
  };
}

// ---------- passbook pages ----------
const CODES = ['CSH', 'TRF', 'ATM', 'INT', 'NBK', 'SDW', 'IPS', 'BSD', 'CDM', 'FEE', 'XFR', 'MOB', 'B1', 'C2', 'D7'];
const waves = (x) => { // the fine security pattern of a passbook, drawn from random curves
  const r = x.r, n = r.int(5, 16), a = r.int(6, 40), w = r.int(80, 260), hue = r.int(0, 359); let p = '';
  for (let i = 0; i < n; i++) p += `<path d="M0 ${i * 9}q${w / 4} ${-a} ${w / 2} 0t${w / 2} 0" fill="none" stroke="hsl(${hue},45%,${r.int(70, 86)}%)" stroke-width="1"/>`;
  return `url('data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${n * 9}">${p}</svg>`)}')`;
};
const bookPage = (x) => {
  lift(x); const o = setup(x), r = x.r, t = o.t, w = r.int(720, 1150), font = r.chance(0.65) ? `font-family:${r.pick(V.MONO)},Sarabun;` : '', faint = r.pick(['#222', '#222', '#444', '#555a70', '#3a3f66']);
  const bg = `${r.chance(0.55) ? waves(x) + ',' : ''}${r.pick([x.light, x.light, '#fff', '#fbf7ea', `linear-gradient(${r.int(0, 360)}deg,${x.light},#fff,${x.light})`])}`;
  const star = r.pick(['', '', '*', '**', '***']), sign = r.int(0, 2), order = r.pick([[0, 1, 2, 3, 4, 5], [0, 1, 2, 3, 4], [0, 1, 6, 4], [0, 1, 6, 4, 5], [5, 0, 1, 2, 3, 4], [0, 1, 3, 2, 4, 5], [0, 7, 1, 2, 3, 4]]);
  const names = [t('วันที่', 'DATE'), t(...r.pick([['รายการ', 'ITEM'], ['รหัส', 'CODE'], ['คำย่อ', 'CODE']])), t(...r.pick([['ถอน', 'WITHDRAWAL'], ['เงินถอน', 'WITHDRAWALS'], ['จำนวนเงินถอน', 'WITHDRAWAL']])), t(...r.pick([['ฝาก', 'DEPOSIT'], ['เงินฝาก', 'DEPOSITS'], ['จำนวนเงินฝาก', 'DEPOSIT']])), t(...r.pick([['คงเหลือ', 'BALANCE'], ['ยอดคงเหลือ', 'BALANCE']])), t(...r.pick([['พนักงาน', 'TELLER'], ['ผู้ทำรายการ', 'TELLER'], ['สาขา', 'BRANCH']])), t('ถอน/ฝาก', 'WITHDRAWAL/DEPOSIT'), t('สาขา', 'BRANCH')];
  const wide = [1.2, 0.8, 1.4, 1.4, 1.6, 0.8, 1.7, 0.7], cols = order.map((i) => `${wide[i]}fr`).join(' '), numbered = r.chance(0.3), many = r.int(10, 26), lh = r.int(24, 36);
  const headStyle = r.pick([`background:${dark(x)};color:#fff`, `background:${x.mid}`, `border-bottom:2px solid ${x.c};color:${x.c}`, `border:1px solid ${x.c};color:${x.c}`, `background:#fff9;border-bottom:1px solid #777`]);
  const rule = r.pick([`border-right:1px solid ${x.mid}`, '', `border-right:1px dashed ${x.mid}`]), under = r.pick(['', `border-bottom:1px solid ${x.mid}`, `border-bottom:1px dotted ${x.c}`]);
  const part = (head, k, shift) => { // rows are printed over the ruled page, often a little out of place
    const l = history(x, o, k), row = (q, i) => { const v = q && [q.date, r.pick(CODES), q.out && star + money(q.out), q.inn && star + money(q.inn), star + money(q.bal), r.digits(r.int(3, 6)), star + money(q.amt) + (sign === 0 ? (q.sign < 0 ? '-' : '+') : sign === 1 ? (q.sign < 0 ? ' W' : ' D') : ''), r.digits(4)];
      return `<div style="display:grid;grid-template-columns:${numbered ? '30px ' : ''}${cols};height:${lh}px;line-height:${lh}px;${under}">${numbered ? `<span class="g s">${i + 1}</span>` : ''}${order.map((c) => `<span style="${rule};padding:0 7px;white-space:nowrap;overflow:visible;text-align:${[2, 3, 4, 6].includes(c) ? 'right' : 'left'}"><span style="position:relative;top:${shift}px;color:${faint}">${v ? v[c] || '' : ''}</span></span>`).join('')}</div>`; };
    const first = r.chance(0.3) ? r.int(1, Math.max(1, many - k)) : 0, rows = Array.from({ length: Math.max(many, k + first) }, (_, i) => row(i >= first ? l.rows[i - first] : null, i));
    return `${head ? `<div style="display:grid;grid-template-columns:${numbered ? '30px ' : ''}${cols};${headStyle};font-weight:${r.pick([400, 700])}">${numbered ? '<span></span>' : ''}${order.map((c) => `<span style="padding:5px 7px;text-align:center;line-height:1.2">${names[c]}</span>`).join('')}</div>` : ''}<div style="${font}">${rows.join('')}</div>`;
  };
  const pad_ = r.int(10, 40), shift = r.int(-7, 7), who = `<div style="padding:${r.int(14, 40)}px ${pad_ + 10}px;min-height:${r.int(150, 420)}px">${shuffle(x, [`<div style="display:flex;gap:12px;align-items:center">${logo(x, r.int(36, 70))}<b style="font-size:${r.int(18, 28)}px;color:${x.c}">${o.bank}</b></div>`, `<div style="${font}">${[[t('ชื่อบัญชี', 'ACCOUNT NAME'), o.name()], [t('เลขที่บัญชี', 'ACCOUNT NO.'), x.acct()], [t('สาขา', 'BRANCH'), r.digits(4)]].map(([k, v]) => `<div>${k}&nbsp; ${v}</div>`).join('')}</div>`]).join(gap(x))}</div>`;
  const body = (k, head = true) => `<div style="padding:${r.int(8, 30)}px ${pad_}px">${part(head, k, shift)}</div>`, fold = `<div style="height:${r.int(16, 40)}px;background:linear-gradient(#0000,#0003,#0000)"></div>`;
  const line = `<div class="row s g" style="padding:8px ${pad_}px 0"><span>${o.bank}</span><span>${x.acct()}</span></div>`, no = `<div class="s g" style="text-align:center;padding:4px">${r.int(1, 24)}</div>`;
  const html = r.pick([() => body(r.int(2, many)), () => line + body(r.int(2, many)) + no, () => who + fold + body(r.int(1, 14)), () => body(many) + fold + body(r.int(1, 12), r.chance(0.5)), () => body(r.int(3, many)) + no])();
  return `<div class="doc" style="width:${w}px;background:${bg};font-size:${r.int(13, 19)}px">${html}</div>`;
};

// ---------- the same dark bands on types that are not about goods, so a band never hints at a sale ----------
const plainSheet = (kind) => (x) => {
  lift(x); const o = setup(x), r = x.r, t = o.t, l = history(x, o, r.int(5, 20)), card = kind === 'credit_card_statement';
  const names = R4.TITLES[kind], due = l.out + 500, h = band(x, o, kind === 'payslip' ? o.co : o.bank, title(x, o, names), o.addr(), 24);
  if (kind === 'payslip') { const pay = r.int(12, 90) * 1000, tax = r.int(1, 30) * 100, a = [[t('เงินเดือน', 'Basic salary'), pay], [t('ค่าล่วงเวลา', 'Overtime'), r.int(2, 60) * 100], [t('ค่าเดินทาง', 'Travel'), r.int(2, 30) * 100]], sum = a.reduce((p, q) => p + q[1], 0);
    return (r.chance(0.5) ? HALF : A4)(x, [h, panel(x, facts(x, [[t('ชื่อ-นามสกุล', 'Name'), o.name()], [t('รหัสพนักงาน', 'Employee ID'), o.no('', 5)], [t('งวดการจ่าย', 'Pay period'), o.month()]])), table(x, [[t('รายได้', 'Earnings')], [t('จำนวนเงิน', 'Amount'), 1], [t('รายการหัก', 'Deductions')], [t('จำนวนเงิน', 'Amount'), 1]], a.map((q, i) => [q[0], o.m(q[1]), [t('ประกันสังคม', 'Social security'), t('ภาษีหัก ณ ที่จ่าย', 'Withholding tax'), ''][i], i === 0 ? o.m(875) : i === 1 ? o.m(tax) : ''])), kv([[`<b>${t('เงินรับสุทธิ', 'Net pay')}</b>`, `<b>${o.m(sum - 875 - tax)}</b>`]]), signs(x, [t('ผู้รับเงิน', 'Employee signature')])].join(gap(x))); }
  const rows = l.rows.map((q) => (card ? [q.date, q.date, o.one(...r.pick(R4.parts.SHOPS)), q.amt] : [q.date, q.k, q.out, q.inn, q.bal]));
  const cols = card ? [[t('วันที่ใช้บัตร', 'Trans. date')], [t('วันที่บันทึก', 'Posting date')], [t('รายการ', 'Description')], [t('จำนวนเงิน', 'Amount'), 1]] : [[t('วันที่', 'Date')], [t('รายการ', 'Description')], [t('ถอนเงิน', 'Withdrawal'), 1], [t('ฝากเงิน', 'Deposit'), 1], [t('คงเหลือ', 'Balance'), 1]];
  const key = card ? [[t('หมายเลขบัตร', 'Card no.'), `XXXX-XXXX-XXXX-${r.digits(4)}`], [t('ยอดที่ต้องชำระทั้งหมด', 'Total amount due'), money(due)], [t('ยอดชำระขั้นต่ำ', 'Minimum payment'), money(Math.max(200, Math.ceil(due * 0.08)))], [t('วันครบกำหนดชำระ', 'Payment due date'), o.date(x.d, x.mo + 1)]] : [[t('ชื่อบัญชี', 'Account name'), o.name()], [t('เลขที่บัญชี', 'Account no.'), x.acct()], [t('ยอดยกมา', 'Opening balance'), money(l.open)], [t('ยอดคงเหลือ', 'Closing balance'), money(l.close)]];
  return A4(x, [h, `<b>${o.name()}</b><br>${o.addr()}`, panel(x, facts(x, key)), table(x, cols, rows), card && r.chance(0.4) ? qr(x, 90) : ''].filter(Boolean).join(gap(x)));
};

const ONE = {
  invoice: [['ใบแจ้งหนี้', 'INVOICE'], ['ใบแจ้งหนี้', 'INVOICE'], ['ใบวางบิล', 'BILLING NOTE'], ['ใบแจ้งค่าบริการ', 'SERVICE INVOICE']],
  tax_invoice: [['ใบกำกับภาษี', 'TAX INVOICE'], ['ใบกำกับภาษี', 'TAX INVOICE'], ['ใบกำกับภาษีเต็มรูป', 'FULL TAX INVOICE']],
  receipt: [['ใบเสร็จรับเงิน', 'RECEIPT'], ['ใบเสร็จรับเงิน', 'OFFICIAL RECEIPT']],
  other: [['ใบเสนอราคา', 'QUOTATION'], ['ใบสั่งซื้อ', 'PURCHASE ORDER'], ['ใบส่งของ', 'DELIVERY NOTE'], ['ใบลดหนี้', 'CREDIT NOTE'], ['ใบสำคัญจ่าย', 'PAYMENT VOUCHER']],
};
const PAIR = Object.fromEntries(['invoice', 'tax_invoice', 'receipt'].map((k) => [k, R5.TITLES[k]]));
const LAYOUTS = {
  invoice: { train: [goods('invoice', ONE.invoice, 0.5), goods('invoice', ONE.invoice, 0.5), goods('invoice', PAIR.invoice, 0.5)] },
  tax_invoice: { train: [goods('tax_invoice', ONE.tax_invoice, 0.5), goods('tax_invoice', PAIR.tax_invoice, 0.5)] },
  receipt: { train: [goods('receipt', ONE.receipt, 0.6), goods('receipt', PAIR.receipt, 0.6)] },
  other: { train: [goods('other', ONE.other, 0.6)] },
  passbook: { train: [bookPage] },
  bank_statement: { train: [plainSheet('bank_statement')] }, credit_card_statement: { train: [plainSheet('credit_card_statement')] }, payslip: { train: [plainSheet('payslip')] },
};
// Images per class: [train, val, test, test_unseen_layout]
const COUNTS = { invoice: [900, 0, 0, 0], tax_invoice: [760, 0, 0, 0], receipt: [400, 0, 0, 0], other: [160, 0, 0, 0], passbook: [600, 0, 0, 0], bank_statement: [60, 0, 0, 0], credit_card_statement: [60, 0, 0, 0], payslip: [60, 0, 0, 0] };
const TITLES = { ...Object.fromEntries(['invoice', 'tax_invoice', 'receipt'].map((k) => [k, [...ONE[k], ...PAIR[k]]])), other: R5.TITLES.other, bank_statement: R5.TITLES.bank_statement, credit_card_statement: R5.TITLES.credit_card_statement, payslip: R4.TITLES.payslip };

module.exports = { LAYOUTS, COUNTS, TITLES, band };
