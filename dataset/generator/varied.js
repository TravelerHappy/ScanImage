// Randomly composed layouts, added so that models see far more variety than the fixed layouts in types.js.
// Block order, fonts, language, decoration and spacing all change from one document to the next.
// Bank and shop names are invented and the decorations are abstract; nothing copies a real brand.
const L = require('./lib');
const { kv, table, qr, barcode, signRow, money, pad } = L;

const MONO = ['VT323', 'ShareTechMono', 'CourierPrime', 'CutiveMono'];
const LATIN_BANK = ['Farsai', 'Tonkla', 'Hinghoi', 'Mekkhao', 'Platapian', 'Daonuea', 'Lukpong', 'Baibua', 'Kanghan', 'Hoisang'];
const EN = {
  'ใบแจ้งหนี้ / ใบวางบิล': 'INVOICE / BILLING NOTE', 'ใบแจ้งหนี้': 'INVOICE', 'ใบกำกับภาษีเต็มรูป': 'TAX INVOICE', 'ใบกำกับภาษี': 'TAX INVOICE',
  'เลขประจำตัวผู้เสียภาษี': 'Tax ID', 'ชื่อลูกค้า': 'Customer', 'ลูกค้า': 'Customer', 'ครบกำหนด': 'Due date', 'ลำดับ': 'No.', 'ราคาต่อหน่วย': 'Unit price', 'จำนวนเงินที่จ่าย': 'Amount paid', 'จำนวนเงิน': 'Amount',
  'มูลค่าก่อนภาษี': 'Subtotal', 'ภาษีมูลค่าเพิ่ม 7%': 'VAT 7%', 'รวมทั้งสิ้น': 'Grand total', 'ยอดที่ต้องชำระทั้งหมด': 'Total payment due', 'ยอดที่ต้องชำระ': 'Amount due', 'วิธีชำระเงิน': 'Payment', 'ผู้รับสินค้า': 'Received by', 'ผู้มีอำนาจลงนาม': 'Authorized signature',
  'รายการเดินบัญชีเงินฝาก': 'STATEMENT OF ACCOUNT', 'รายการเดินบัญชี': 'ACCOUNT STATEMENT', 'ใบแสดงรายการบัญชี': 'BANK STATEMENT', 'เลขที่บัญชี': 'Account no.', 'รอบบัญชี': 'Period', 'ยอดยกมา': 'Opening balance', 'เงินเข้ารวม': 'Total deposits', 'เงินออกรวม': 'Total withdrawals', 'ยอดคงเหลือ': 'Closing balance', 'ช่องทาง': 'Channel', 'เงินออก': 'Withdrawal', 'เงินเข้า': 'Deposit', 'คงเหลือ': 'Balance',
  'ใบแจ้งยอดบัญชีบัตรเครดิต': 'CREDIT CARD STATEMENT', 'ใบแจ้งยอดบัตรเครดิต': 'CREDIT CARD STATEMENT', 'หมายเลขบัตร': 'Card no.', 'ยอดชำระขั้นต่ำ': 'Minimum payment', 'วันครบกำหนดชำระ': 'Payment due date', 'วงเงินบัตร': 'Credit limit', 'วันที่ใช้': 'Trans. date', 'วันที่บันทึก': 'Post date',
  'สลิปเงินเดือน': 'PAY SLIP', 'ใบแจ้งเงินเดือน': 'PAY SLIP', 'ใบจ่ายเงินเดือน': 'PAYROLL SLIP', 'รหัสพนักงาน': 'Employee ID', 'รายได้สะสม': 'YTD income', 'รายได้': 'Earnings', 'รายการหัก': 'Deductions', 'เงินได้สุทธิ': 'Net pay', 'แผนก': 'Department', 'งวด': 'Pay period', 'เงินเดือน': 'Salary',
  'รายการ': 'Description', 'จำนวน': 'Qty', 'วันที่': 'Date', 'เลขที่': 'No.', 'รวม': 'Total', 'ถอน': 'Withdrawal', 'ฝาก': 'Deposit',
};
const enKeys = Object.keys(EN).sort((a, b) => b.length - a.length);
const maybeEnglish = (x, html, p = 0.2) => (x.r.chance(p) ? enKeys.reduce((h, k) => h.split(k).join(EN[k]), html) : html);
const shuffle = (x, a) => x.r.sample(a, a.length);
const gap = (x) => `<div style="height:${x.r.int(6, 34)}px"></div>`;

// ---------- decoration ----------
function pattern(x, colour) { // faint line art behind a slip
  const s = x.r.int(24, 90), k = x.r.int(0, 5);
  const art = [
    `<path d="M0 ${s / 2}q${s / 4}-${s / 3} ${s / 2} 0t${s / 2} 0"/>`, `<circle cx="${s / 2}" cy="${s / 2}" r="${s / 3}"/>`,
    `<path d="M0 ${s}Q${s / 2} ${s / 2} ${s} 0M0 ${s / 2}Q${s / 4} ${s / 4} ${s / 2} 0M${s / 2} ${s}Q${s * .75} ${s * .75} ${s} ${s / 2}"/>`,
    `<path d="M0 0l${s} ${s}M${s} 0L0 ${s}"/>`, `<path d="M${s / 2} 4l${s / 3} ${s / 2}-${s / 3} ${s / 3}-${s / 3}-${s / 3}z"/>`,
    `<path d="M${s / 2} ${s}C0 ${s * .7} 0 ${s * .3} ${s / 2} 0 ${s} ${s * .3} ${s} ${s * .7} ${s / 2} ${s}zM${s / 2} 0v${s}"/>`][k];
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${s}" height="${s}"><g fill="none" stroke="${colour}" stroke-width="${x.r.int(1, 3)}">${art}</g></svg>`;
  return `url('data:image/svg+xml,${encodeURIComponent(svg)}')`;
}
function scene(x, w, h) { // a colourful banner of hills, trees, balloons, snow or city blocks
  const r = x.r, hue = r.int(0, 359), col = (a, l) => `hsl(${(hue + a) % 360},${r.int(45, 85)}%,${l}%)`;
  let s = `<defs><linearGradient id="g" x2="${r.int(0, 1)}" y2="1"><stop stop-color="${col(0, r.int(28, 60))}"/><stop offset="1" stop-color="${col(50, r.int(60, 88))}"/></linearGradient></defs><rect width="${w}" height="${h}" fill="url(#g)"/>`;
  for (let i = r.int(0, 3); i > 0; i--) s += `<path d="M0 ${r.int(h * .3, h)}Q${r.int(0, w)} ${r.int(0, h)} ${w} ${r.int(h * .3, h)}V${h}H0z" fill="${col(r.int(0, 120), r.int(35, 85))}" opacity=".7"/>`;
  for (let i = r.int(0, 30); i > 0; i--) s += `<circle cx="${r.int(0, w)}" cy="${r.int(0, h)}" r="${r.int(1, 5)}" fill="#fff" opacity=".8"/>`;
  for (let i = r.int(0, 6); i > 0; i--) {
    const a = r.pick([r.int(0, w * .28), r.int(w * .7, w)]), b = r.int(h * .3, h), z = r.int(18, 60), c = col(r.int(80, 280), r.int(30, 65));
    s += r.pick([`<path d="M${a} ${b - z}l${z / 2} ${z}h-${z}z" fill="${c}"/><path d="M${a} ${b - z * 1.5}l${z / 3} ${z * .8}h-${z / 1.5}z" fill="${c}"/>`, `<circle cx="${a}" cy="${b}" r="${z / 2}" fill="${c}"/><circle cx="${a}" cy="${b - z * .6}" r="${z / 3}" fill="${c}"/>`,
      `<rect x="${a}" y="${b}" width="${z}" height="${z}" fill="${c}"/><path d="M${a + z / 2} ${b}v${z}M${a} ${b + z / 3}h${z}" stroke="#fff" stroke-width="4"/>`, `<ellipse cx="${a}" cy="${b}" rx="${z / 2}" ry="${z / 1.6}" fill="${c}"/><path d="M${a} ${b + z / 1.6}v${z}" stroke="#fff"/>`]);
  }
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="display:block">${s}</svg>`;
}
const latin = (x) => `${LATIN_BANK[L.BANKS ? Math.max(0, L.BANKS.indexOf(x.bank)) : 0]}${x.r.pick(['', ' Bank', ' NEXT', ' Pay'])}`;
const round = (x, z, square = 50) => { // avatar or app icon
  const bg = x.r.pick([x.c, x.c2, x.mid, '#2a9bd6', '#444', `linear-gradient(135deg,${x.c},${x.c2})`]);
  const mark = x.r.pick(['<circle cx="20" cy="15" r="7"/><path d="M7 36a13 13 0 0 1 26 0z"/>', '<path d="M20 6 34 32H6z"/>', '<path d="M8 12h24v16H8z"/>', '<circle cx="20" cy="20" r="10"/>', '<path d="M8 30V14l12-7 12 7v16z"/>', '<path d="M10 28q10-24 20 0z"/>']);
  return `<div style="width:${z}px;height:${z}px;border-radius:${square}%;background:${bg};flex:none;overflow:hidden"><svg width="${z}" height="${z}" viewBox="0 0 40 40" fill="#fff">${mark}</svg></div>`;
};

// ---------- transfer slip ----------
function slip(x) {
  const r = x.r, W = 600, bill = r.chance(0.4), en = r.chance(0.15);
  const t = (th, e) => (en ? e : th);
  const amt = money(r.chance(0.6) ? r.int(1, 200) * 10 : r.int(1000, 3000000) / 100), when = `${x.date()} ${r.pick(['-', '', 'เวลา'])} ${pad(r.int(0, 23))}:${pad(r.int(0, 59))}`;
  const okText = bill ? t(r.pick(['จ่ายบิลสำเร็จ', 'ชำระบิลสำเร็จ', 'รายการชำระบิลสำเร็จ', 'ชำระเงินสำเร็จ', 'เติมเงินสำเร็จ']), 'Payment Successful') : t(r.pick(['โอนเงินสำเร็จ', 'ทำรายการสำเร็จ', 'โอนเงินเรียบร้อย', 'รายการโอนเงินสำเร็จ', 'โอนสำเร็จ']), 'Transfer Successful');
  const green = r.pick(['#1fa971', '#6cbe2c', x.c, x.c, '#0b8f4d']), title = r.pick([green, x.c, '#222']);
  const tickS = r.int(40, 72);
  const tick = `<svg width="${tickS}" height="${tickS}" viewBox="0 0 48 48" style="flex:none"><circle cx="24" cy="24" r="23" fill="${green}"/><path d="M13 25l8 8 15-17" fill="none" stroke="#fff" stroke-width="4"/></svg>`;
  const lab = `color:${r.pick([x.c, '#2a9bd6', '#777', '#999', x.c2])};font-size:${r.int(14, 20)}px`;
  const nameS = r.int(17, 25), masked = () => r.pick([`xxx-x-x${r.digits(4)}-x`, `XXX-X-XX${r.digits(3)}-X`, `x-${r.digits(4)}`, `xxx-xxx-${r.digits(4)}`]);
  const who = (name, bank, code = masked()) => `<b style="font-size:${nameS}px">${name}</b><div class="g">${r.chance(0.8) ? bank + '<br>' : ''}${code}</div>`;
  const target = bill ? [r.pick([x.co, 'ร้าน' + r.pick(['ครัวหมูกรอบ', 'กาแฟหิ่งห้อย', 'ข้าวแกงป้าเมฆ', 'ถุงเงินใบบัว'])]), r.pick(['', x.bank2]), r.pick(['', r.digits(15)])] : [x.name(), x.bank2];
  const icon = r.pick(['round', 'round', 'square', 'none']), z = r.int(44, 72);
  const ic = () => (icon === 'none' ? '' : round(x, z, icon === 'round' ? 50 : 22));
  const row = (l, h) => `<div style="display:flex;gap:18px;align-items:flex-start">${ic()}<div style="flex:1"><div style="${lab}">${l}</div>${h}</div></div>`;
  const from = row(t(r.pick(['จาก', 'ผู้โอน', 'จากบัญชี']), 'From'), who(x.name(), x.bank)), to = row(t(r.pick(['ไปยัง', 'ถึง', 'ผู้รับเงิน', 'ไปที่']), 'To'), who(...target));
  const sep = r.pick([
    `<div style="height:${r.int(16, 50)}px;margin-left:${z / 2}px;border-left:2px ${r.pick(['solid', 'dotted'])} #bbb"></div>`,
    `<div style="margin:4px 0 4px ${z / 2 - 11}px;width:24px;height:24px;border-radius:50%;background:#aebdcc;color:#fff;text-align:center;line-height:20px">⌄</div>`,
    `<div style="border-top:1.5px solid #ddd;margin:${r.int(10, 26)}px 0"></div>`, gap(x)]);
  const parties = r.chance(0.12) ? `<div class="row">${from}${to}</div>` : `${from}${sep}${to}`;
  const bigS = r.int(26, 46), unit = t('บาท', 'THB');
  const amountMid = `<div style="text-align:center"><div class="g">${t('จำนวนเงิน', 'Amount')}</div><b style="font-size:${bigS}px;color:${r.pick(['#111', x.c])}">${amt}</b>${r.chance(0.5) ? ` ${unit}` : ''}</div>`;
  const rowS = r.int(16, 24), detail = (rows) => `<div style="font-size:${rowS}px;line-height:${r.pick([1.5, 1.8, 2.1])}">${rows.map(([k, v]) => `<div class="row"><span style="${r.chance(0.5) ? '' : 'color:#666'}">${k}</span><span>${v}</span></div>`).join('')}</div>`;
  const amountRow = [t('จำนวนเงิน', 'Amount'), `<b style="font-size:${Math.min(bigS, 34)}px">${amt}</b> ${unit}`], fee = [t('ค่าธรรมเนียม', 'Fee'), `0.00 ${unit}`], date = [t('วันที่ทำรายการ', 'Date'), when];
  const ref = r.digits(r.int(10, 20)), codes = bill ? [['รหัสร้านค้า', r.digits(12)], ['รหัสธุรกรรม', r.digits(14)], ['หมายเลขอ้างอิง', r.digits(10)]].slice(0, r.int(0, 3)) : [];
  const amountTop = r.chance(0.4), dateTop = r.chance(0.6);
  const facts = detail([...codes, ...(amountTop ? [] : [amountRow]), ...(r.chance(0.8) ? [fee] : []), ...(dateTop ? [] : [date]), ...(r.chance(0.3) ? [[t('บันทึกช่วยจำ', 'Note'), r.pick(['ค่าอาหาร', 'ค่าห้อง', '-', 'ค่าของ'])]] : [])]);
  const refLine = r.chance(0.7) ? `<div class="g s">${t(r.pick(['รหัสอ้างอิง', 'เลขที่รายการ']), 'Ref.')} ${ref}</div>` : '';
  const qrAt = r.pick(['top', 'bottom', 'bottom', 'corner', 'none']), code = qr(x, qrAt === 'top' ? r.int(90, 130) : r.int(120, 210));
  const centre = r.chance(0.5);
  const head = centre
    ? `<div style="text-align:center">${tick}<div style="font-size:${r.int(18, 32)}px;font-weight:${r.pick([400, 700])};color:${title}">${okText}</div>${dateTop ? `<div class="g">${when}</div>` : ''}${refLine}</div>`
    : `<div style="display:flex;gap:16px;align-items:center">${tick}<div style="flex:1"><div style="font-size:${r.int(24, 38)}px;font-weight:700;line-height:1.3;color:${title}">${okText}</div>${dateTop ? `<div class="g">${when}</div>` : ''}${refLine}</div>${qrAt === 'top' ? code : ''}</div>`;
  const bottom = qrAt === 'bottom' ? `<div style="text-align:center">${r.chance(0.5) ? '<b>QR Code</b>' : ''}<div class="g s">${r.pick(['สแกน QR เพื่อตรวจสอบรายการ', 'สแกนตรวจสอบสลิป', ''])}</div>${code}</div>` : qrAt === 'corner' ? `<div class="row" style="align-items:flex-end"><div class="g s">${r.pick(['ผู้รับเงินสามารถสแกนคิวอาร์โค้ดนี้<br>เพื่อตรวจสอบสถานะรายการ', ''])}</div>${code}</div>` : '';
  const split = r.pick(['line', 'space', 'panel']);
  const blocks = [head, ...(amountTop ? [amountMid] : []), ...(r.chance(0.12) ? [facts, parties] : [parties, facts]), ...(bottom ? [bottom] : [])];
  const inner = blocks.map((b, i) => (split === 'panel' && i ? `<div style="background:#fffd;border-radius:${r.int(0, 18)}px;padding:16px 20px;margin-top:14px">${b}</div>` : `${i ? (split === 'line' ? `<div style="border-top:1.5px solid #e2e2e2;margin:${r.int(12, 26)}px 0"></div>` : gap(x)) : ''}${b}`)).join('');
  const brand = `<div style="display:flex;gap:12px;align-items:center;justify-content:${r.pick(['center', 'flex-start', 'flex-end'])}">${L.logo(x, r.int(40, 66))}<div style="line-height:1.15"><b style="font-size:${r.int(22, 34)}px">${latin(x)}</b>${r.chance(0.6) ? `<br>${x.bank.replace('ธนาคาร', '')}` : ''}</div></div>`;
  const base = r.pick(['#fff', x.light, '#fff', `linear-gradient(${r.int(0, 360)}deg,#fff,${x.light})`]), H = r.int(640, 1150), zoom = r.pick([1, 1.15, 1.3]);
  const deco = r.chance(0.6) ? pattern(x, r.pick([x.line, `${x.mid}`, '#e6e9ee'])) + ',' : '';
  const kind = r.pick(['banner', 'banner', 'card', 'card', 'plain']);
  const foot = r.chance(0.25) ? `<div style="margin-top:20px;text-align:center;color:${x.c}">${brand}</div>` : r.chance(0.15) ? `<div style="margin:20px -30px 0">${scene(x, W, r.int(80, 170))}</div>` : '';
  if (kind === 'card') {
    const m = r.int(16, 44), dark = r.chance(0.7);
    return `<div class="doc" style="width:${W}px;min-height:${H}px;padding:${r.int(24, 80)}px ${m}px;background:${deco}${dark ? r.pick([x.c, `linear-gradient(${x.c},${x.c2})`, x.c2]) : x.mid}">${r.chance(0.5) ? `<div style="color:${dark ? '#fff' : x.c};margin-bottom:18px">${brand}</div>` : ''}<div style="background:${r.chance(0.3) ? deco : ''}#fff;border-radius:${r.int(0, 36)}px;padding:${r.int(22, 36)}px"><div style="zoom:${zoom}">${inner}</div>${foot.includes('<svg width="600"') ? '' : foot}</div></div>`;
  }
  const hh = r.int(80, 190);
  const top = kind === 'banner'
    ? `<div style="position:relative;margin:0 -30px 18px;color:#fff">${r.chance(0.6) ? scene(x, W, hh) : `<div style="height:${hh}px;background:${x.c}"></div>`}<div style="position:absolute;inset:0;padding:0 30px;display:flex;align-items:center;justify-content:${r.pick(['center', 'flex-start'])};text-shadow:0 1px 4px #0006">${brand}</div></div>`
    : `<div style="color:${x.c};margin:26px 0">${brand}</div>`;
  return `<div class="doc" style="width:${W}px;min-height:${H}px;padding:0 30px 26px;background:${deco}${base}">${top}<div style="zoom:${zoom}">${inner}</div>${foot}</div>`;
}

// ---------- receipt from a till ----------
const FOOD_EN = ['ICED TEA', 'FRIED RICE', 'CHICKEN WING', 'NOODLE SOUP', 'LATTE', 'WATER 600ML', 'MILK 1L', 'BREAD', 'EGG TART', 'PORK BUN', 'SPRING ROLL', 'MANGO JUICE', 'BEEF BOWL', 'TOAST', 'PLASTIC BAG', 'COLA CAN', 'SALAD', 'PIZZA S', 'TOFU CRISPY', 'STEAMED FISH'];
const SHOP_EN = ['HAPPY CLOUD CAFE', 'PAPER BOAT MART', 'LITTLE DINO FOOD', 'NINE TAIL CAT', 'BLUE KITE STORE', 'MOON RABBIT DINER'];
const SHOP_TH = ['ครัวหมูกรอบ', 'มินิมาร์ทใบบัว', 'กาแฟหิ่งห้อย', 'ข้าวแกงป้าเมฆ', 'เบเกอรี่ก้อนเมฆ', 'ขายยาดาวเหนือ'];
function receipt(x) {
  const r = x.r, en = r.chance(0.45), w = r.int(300, 560), fs = r.int(15, 23), font = r.chance(0.6) ? r.pick(MONO) : x.font;
  const ink = r.pick(['#222', '#333', '#111', '#555', '#4a4a66', '#6b6480', '#777']);
  const unit = r.pick([1, 1, 1, 100]), m = (n) => (unit === 100 ? (n * 100).toLocaleString(r.pick(['en-US', 'de-DE'])) : money(n)), t = (th, e) => (en ? e : th);
  const sepK = r.int(0, 5), sep = () => `<div style="margin:${r.int(3, 12)}px 0;overflow:hidden;white-space:nowrap;line-height:1">${sepK < 3 ? '-=*'[sepK].repeat(90) : `<div style="border-top:${r.int(1, 2)}px ${['solid', 'dashed', 'double'][sepK - 3]} ${ink}"></div>`}</div>`;
  const items = r.sample(en ? FOOD_EN : L.FOODS, r.pick([r.int(1, 4), r.int(3, 9), r.int(8, 16)])).map((n) => { const q = r.int(1, 5), p = r.int(5, 250); return { n, q, p, t: q * p }; });
  const sum = items.reduce((a, i) => a + i.t, 0), tax = Math.round(sum * r.pick([7, 10])) / 100, total = sum + tax, cash = Math.ceil(total / 100) * 100;
  const R = (a, b, s = '') => `<div class="row" style="${s}"><span>${a}</span><span style="white-space:nowrap">${b}</span></div>`;
  const style = r.int(0, 4);
  const lines = items.map((i) => [
    R(`${i.q} ${i.n}`, m(i.t)), `<div>${i.n}</div>` + R(`&nbsp;&nbsp;${i.q} x ${m(i.p)}`, m(i.t)), R(i.n, `${i.q}&nbsp;&nbsp;&nbsp;${m(i.p)}&nbsp;&nbsp;&nbsp;${m(i.t)}`), R(i.n, m(i.t)), R(`${i.q} x ${i.n}`, `${m(i.t)}${r.chance(0.5) ? ' V' : ''}`)][style]).join('');
  const shop = en ? r.pick(SHOP_EN) : 'ร้าน' + r.pick(SHOP_TH);
  const headLines = [en ? 'Rainbow Road ' + r.int(1, 99) : x.addr(), t('โทร ', 'TEL ') + x.phone(), 'TAX ID ' + x.tax(), 'POS#' + r.digits(5), t('ใบเสร็จรับเงิน/ใบกำกับภาษีอย่างย่อ', 'RECEIPT')];
  const al = r.pick(['center', 'center', 'left']);
  const top = `<div style="text-align:${al}">${r.chance(0.3) ? L.logo(x, r.int(40, 90)) : ''}<div style="font-size:${r.pick([1, 1.2, 1.5])}em;font-weight:${r.pick([400, 700])}">${shop}</div>${headLines.filter(() => r.chance(0.65)).join('<br>')}</div>`;
  const meta = [[t('เลขที่', 'Bill No'), r.digits(8)], [t('วันที่', 'Date'), `${x.date()} ${pad(r.int(7, 22))}:${pad(r.int(0, 59))}`], [t('พนักงาน', 'Cashier'), r.digits(3)], [t('โต๊ะ', 'Table'), r.int(1, 40)]].filter(() => r.chance(0.6)).map((a) => R(...a)).join('');
  const bigT = `font-size:${r.pick([1, 1.2, 1.5])}em;font-weight:${r.pick([400, 700])}`;
  const totals = [R(t('รวม', 'SUBTOTAL'), m(sum)), ...(r.chance(0.6) ? [R(t('ภาษี', 'TAX'), m(tax))] : []), ...(r.chance(0.25) ? [R(t('ค่าบริการ', 'SERVICE'), m(0))] : []), R(t(r.pick(['ยอดสุทธิ', 'รวมทั้งสิ้น']), r.pick(['TOTAL', 'GRAND TOTAL'])), m(total), bigT), ...(r.chance(0.8) ? [R(t('เงินสด', 'CASH'), m(cash)), R(t('เงินทอน', 'CHANGE'), m(cash - total))] : []), ...(r.chance(0.3) ? [R(t('จำนวนชิ้น', 'TOTAL QTY'), items.reduce((a, i) => a + i.q, 0))] : [])].join('');
  const indent = r.chance(0.25) ? `padding-left:${r.int(40, 130)}px` : '';
  const member = r.chance(0.25) ? sep() + R(t('แต้มสมาชิก', 'POINTS'), `+${r.int(1, 90)}&nbsp;&nbsp;${r.int(0, 9)}&nbsp;&nbsp;${r.int(90, 900)}`) + Array.from({ length: r.int(0, 4) }, () => R(t('คูปองใบบัว', 'COUPON'), `${r.int(1, 99)}&nbsp;&nbsp;0&nbsp;&nbsp;${r.digits(6)}`)).join('') : '';
  const tail = `<div style="text-align:center">${r.pick(['*** ขอบคุณค่ะ ***', 'ขอบคุณที่ใช้บริการ', 'THANK YOU', 'THANK YOU<br>PLEASE COME AGAIN', ''])}<br>${r.pick(['', '', barcode(x, Math.min(240, w - 80)), qr(x, r.int(90, 150))])}</div>`;
  const stamp = r.chance(0.18) ? `<div style="position:absolute;right:4px;top:0;bottom:0;width:30px;writing-mode:vertical-rl;color:${x.c2};font:700 24px Trirong;white-space:nowrap;overflow:hidden;opacity:.8">${(r.pick(SHOP_EN) + ' ● ').repeat(12)}</div>` : '';
  const mark = r.chance(0.12) ? `<div style="position:absolute;left:30%;top:${r.int(5, 60)}%;opacity:.25">${L.logo(x, r.int(120, 220))}</div>` : '';
  return `<div class="doc" style="position:relative;width:${w}px;padding:${r.pick([14, 30, 60, 160])}px ${stamp ? 44 : r.int(12, 34)}px ${r.pick([10, 30, 70])}px;background:${r.pick(['#fff', '#fdfdfb', '#f7f7fa', '#fbf8ef'])};font-family:${font},Sarabun;font-size:${fs}px;line-height:${r.pick([1.05, 1.2, 1.4])};color:${ink}">${mark}${stamp}${top}${sep()}${meta}${meta ? sep() : ''}${lines}${sep()}<div style="${indent}">${totals}</div>${member}${sep()}${tail}</div>`;
}

// ---------- the A4 types: same parts, random order, spacing and page shape ----------
const THAI_DIGITS = '๐๑๒๓๔๕๖๗๘๙';
const thaiDigits = (html) => html.replace(/>([^<]*)/g, (m) => m.replace(/&[a-z]+;|\d/g, (d) => (d.length > 1 ? d : THAI_DIGITS[+d])));
const notes = (x, w) => (x.r.chance(0.06) ? Array.from({ length: x.r.int(3, 9) }, (_, i) => `<div style="position:absolute;left:${x.r.int(20, w - 60)}px;top:${x.r.int(20, 900)}px;width:40px;height:40px;border-radius:50%;background:${x.r.pick(['#e11', '#e11', x.c2])};color:#fff;text-align:center;line-height:40px">${i + 1}</div>`).join('') : ''); // numbered dots, as in how-to guides
const pageOf = (x, body, land) => { if (x.r.chance(0.1)) body = thaiDigits(body); const frame = x.r.chance(0.12) ? `outline:${x.r.int(1, 4)}px solid ${x.r.pick(['#333', x.c])};outline-offset:-${x.r.int(8, 22)}px;` : ''; const w = land ? x.r.int(1050, 1300) : x.r.int(800, 1050); return `<div class="doc" style="${frame}position:relative;width:${w}px;min-height:${Math.round(w * (land ? x.r.pick([0.55, 0.7]) : x.r.pick([1.2, 1.414, 1.414])))}px;padding:${x.r.int(26, 70)}px ${x.padX}px;font-size:${x.r.int(13, 19)}px;line-height:${x.r.pick([1.3, 1.5, 1.7])};background:${x.r.chance(0.12) ? pattern(x, '#eef0f3') + ',' : ''}${x.paper}">${maybeEnglish(x, body)}${notes(x, w)}</div>`; };
const box = (x, h) => x.r.pick([h, `<div style="background:${x.r.pick([x.mid, `hsl(${x.r.int(0, 359)},60%,82%)`])};border-radius:${x.r.int(0, 22)}px;padding:14px 18px">${h}</div>`, `<div class="box">${h}</div>`, `<div style="background:${x.light};padding:12px 16px">${h}</div>`, `<div style="border:1px solid ${x.c};border-radius:12px;padding:12px 16px">${h}</div>`]);
const pairs = (x, rows) => x.r.pick([
  () => kv(rows), () => kv(rows, `width:${x.r.int(300, 460)}px;margin-left:${x.r.pick(['0', 'auto'])}`),
  () => rows.map(([k, v]) => `<div><span class="g">${k}</span>&nbsp;&nbsp;${v}</div>`).join(''),
  () => `<div class="row">${rows.map(([k, v]) => `<div><span class="g s">${k}</span><br>${v}</div>`).join('')}</div>`,
  () => `<div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 30px">${rows.map(([k, v]) => `<div class="row"><span class="g">${k}</span><span>${v}</span></div>`).join('')}</div>`])();
const stack = (x, parts) => parts.filter(Boolean).join(gap(x));
const beside = (x, a, b) => (x.r.chance(0.5) ? `<div class="row"><div style="flex:1">${a}</div><div style="flex:1">${b}</div></div>` : `${a}${gap(x)}${b}`);

const invoice = (parts) => (x) => { const p = parts(x); const who = box(x, p.cust), meta = box(x, pairs(x, p.meta)); return pageOf(x, stack(x, [p.head(), ...(x.r.chance(0.6) ? [beside(x, ...shuffle(x, [who, meta]))] : shuffle(x, [who, meta])), p.items(), p.sum, ...shuffle(x, [p.foot, p.sign()])])); };
const statement = (stmt) => (x) => { const s = stmt(x); return pageOf(x, stack(x, [s.head(), beside(x, ...shuffle(x, [box(x, s.who), box(x, pairs(x, s.info))])), ...x.r.pick([[s.cards, s.rows()], [s.rows(), s.cards], [s.rows(), pairs(x, s.list)], [pairs(x, s.list), s.rows()], [s.rows()]])]), x.r.chance(0.12)); };
const credit = (card) => (x) => { const c = card(x); const sum = x.r.pick([c.grid, box(x, pairs(x, c.boxes))]); return pageOf(x, stack(x, [c.head(), ...x.r.pick([[beside(x, c.who, x.r.chance(0.4) ? c.art : ''), sum], [sum, c.who], [beside(x, c.who, sum)]]), c.rows(), x.r.chance(0.6) ? c.stub : ''])); };
const payslip = (pay, signs) => (x) => {
  const p = pay(x), t = (h, rows, s) => table(x, [[h], ['บาท', 1]], [...rows, ['<b>รวม</b>', s]]);
  const body = x.r.pick([() => p.two(), () => `${t('รายได้', p.inc, p.si)}${gap(x)}${t('รายการหัก', p.ded, p.sd)}`, () => `<div class="row" style="align-items:flex-start;gap:${x.r.int(0, 40)}px"><div style="flex:1">${t('รายได้', p.inc, p.si)}</div><div style="flex:1">${t('รายการหัก', p.ded, p.sd)}</div></div>`,
    () => `<div class="row" style="align-items:flex-start"><div style="flex:1">${kv([['<b>รายได้</b>', ''], ...p.inc.map(([a, b]) => [a, money(b)]), ['<b>รวมรายได้</b>', `<b>${money(p.si)}</b>`]])}</div><div style="flex:1">${kv([['<b>รายการหัก</b>', ''], ...p.ded.map(([a, b]) => [a, money(b)]), ['<b>รวมรายการหัก</b>', `<b>${money(p.sd)}</b>`]])}</div></div>`])();
  const ytd = x.r.chance(0.3) ? table(x, [['รายได้สะสม', 1], ['ภาษีสะสม', 1], ['ประกันสังคมสะสม', 1]], [[p.si * x.mo, x.r.int(100, 4000) * x.mo, 875 * x.mo]]) : '';
  const bank = x.r.chance(0.4) ? `<p class="g">โอนเข้าบัญชี ${x.bank} ${x.acct()}</p>` : '';
  return pageOf(x, stack(x, [p.head(), box(x, pairs(x, p.who)), body, ...(x.r.chance(0.5) ? [ytd, p.bar] : [p.bar, ytd]), bank, x.r.chance(0.5) ? signs(x) : '']), x.r.chance(0.6));
};
const passbook = (pb) => (x) => {
  const n = x.r.int(3, 22), w = x.r.int(700, 1000), look = x.r.int(0, 4), print = x.r.chance(0.5) ? `font-family:${x.r.pick(MONO)},Sarabun` : '';
  const art = x.r.chance(0.5) ? pattern(x, x.line) + ',' : '';
  const heads = x.r.pick([['วันที่', 'รายการ', 'ถอน', 'ฝาก', 'คงเหลือ'], ['วันที่', 'รหัส', 'ถอนเงิน', 'ฝากเงิน', 'ยอดคงเหลือ'], ['DATE', 'CODE', 'WITHDRAWAL', 'DEPOSIT', 'BALANCE'], ['วัน เดือน ปี', 'รายการ', 'จำนวนเงินถอน', 'จำนวนเงินฝาก', 'คงเหลือ']]), codes = x.r.chance(0.5);
  let data = pb.rows(x, L.ledger(x, n)).map((r) => [r[0], codes && r[0] ? x.r.pick(['CSH', 'TRF', 'ATM', 'INT', 'NBK', 'SDW']) : r[1], ...r.slice(2)]), cols = heads.map((h, i) => [h, i > 1 ? 1 : 0]);
  if (x.r.chance(0.35)) { cols = [['#'], ...cols]; data = data.map((r, i) => [String(i + 1), ...r]); }
  if (x.r.chance(0.35)) { cols = [...cols, [x.r.pick(['พนักงาน', 'TELLER', 'สาขา'])]]; data = data.map((r) => [...r, x.r.digits(4)]); }
  const rows = table(x, cols, data, look);
  const sheet = `<div style="padding:${x.r.int(20, 50)}px;${print}">${rows}</div>`, blank = `<div style="height:${x.r.int(80, 420)}px;border-bottom:2px solid ${x.mid};box-shadow:inset 0 -26px 30px -26px #0004;padding:30px">${x.r.chance(0.5) ? pb.head(x) : ''}${x.r.chance(0.5) ? pb.info(x) : ''}</div>`;
  return `<div class="doc" style="width:${w}px;min-height:${x.r.int(450, 1100)}px;background:${art}${x.r.pick([x.light, x.light, '#fff', '#fbf7ea'])};font-size:${x.r.int(14, 19)}px">${x.r.pick([blank + sheet, sheet, sheet + blank, `<div style="padding:16px 40px 0" class="row g"><span>${x.bank}</span><span>${x.acct()}</span></div>` + sheet, `<div style="padding:${x.r.int(10, 60)}px 40px 0">${pb.head(x)}</div>` + sheet, sheet + `<div style="text-align:center" class="g">${x.r.int(1, 24)}</div>`])}</div>`;
};
const cheque = (c) => (x) => {
  const d = c.data(x), w = x.r.int(1050, 1250), h = x.r.int(470, 580);
  const top = shuffle(x, [c.bankTop(x), `<div>${x.r.pick(['เช็คเลขที่', 'No.', ''])} ${d.no}</div>`, `<div>${x.r.pick(['วันที่', 'DATE', 'วันที่ / DATE'])} ${d.date}</div>`]);
  const amt = c.amount(x, d.n), up = x.r.chance(0.5);
  const low = shuffle(x, [`<div>${up ? '' : amt + '<br><br>'}${x.r.chance(0.7) ? d.ac : ''}<br>${x.r.chance(0.6) ? x.co2 : ''}</div>`, c.signLine(x)]);
  const cross = x.r.chance(0.3) ? `<div style="position:absolute;left:30px;top:20px;width:150px;border-top:3px double #444;border-bottom:3px double #444;transform:rotate(-32deg);text-align:center">A/C PAYEE ONLY</div>` : '';
  return `<div class="doc" style="position:relative;width:${w}px;height:${h}px;padding:${x.r.int(24, 44)}px 46px;font-size:${x.r.int(16, 21)}px;background:${x.r.chance(0.4) ? pattern(x, x.line) + ',' + x.light : c.bg(x)}">${cross}<div class="row">${top.join('')}</div>${c.fill(x.r.pick(['จ่าย', 'จ่าย / PAY', 'PAY TO']), d.to, x.r.pick(['หรือผู้ถือ', 'OR BEARER', '']))}${c.fill(x.r.pick(['จำนวนเงิน', 'บาท / BAHT', 'ตัวอักษร']), d.txt, up ? amt : '')}<div class="row" style="margin-top:${x.r.int(16, 34)}px;align-items:flex-end">${low.join('')}</div>${c.micr(d)}</div>`;
};
const withholding = (wht) => (x) => {
  const w = wht(x), parts = [w.title, w.a, w.b, ...shuffle(x, [w.forms, w.table()]), ...shuffle(x, [w.how, w.sign()])];
  const s = x.r.int(0, 2), body = parts.map((p, i) => (s === 0 ? `<div style="padding:${x.r.int(8, 20)}px 16px;border:1px solid #333;margin-top:-1px">${p}</div>` : s === 1 ? `<div style="${i ? `border:1px solid #555;border-radius:${x.r.int(0, 14)}px;margin-top:10px` : ''};padding:12px 16px">${p}</div>` : `<div style="padding:10px 0">${p}</div>`)).join('');
  return pageOf(x, body);
};

module.exports = { scene, MONO, headBox: box, slip, receipt, invoice, statement, credit, payslip, passbook, cheque, withholding };
