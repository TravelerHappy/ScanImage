// Shared helpers: seeded randomness, invented data, and HTML building blocks.
function rng(seed) {
  let h = 2166136261;
  for (const c of seed) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  const next = () => {
    h = (h + 0x6d2b79f5) | 0;
    let t = Math.imul(h ^ (h >>> 15), 1 | h);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const r = {
    next,
    int: (a, b) => a + Math.floor(next() * (b - a + 1)),
    pick: (a) => a[Math.floor(next() * a.length)],
    chance: (p) => next() < p,
    digits: (n) => Array.from({ length: n }, () => Math.floor(next() * 10)).join(''),
    sample: (a, n) => {
      const c = [...a];
      for (let i = c.length - 1; i > 0; i--) { const j = Math.floor(next() * (i + 1)); [c[i], c[j]] = [c[j], c[i]]; }
      return c.slice(0, n);
    },
  };
  return r;
}

const FONTS = ['Sarabun', 'Prompt', 'Kanit', 'Mitr', 'K2D', 'Niramit', 'ChakraPetch', 'Taviraj', 'Trirong', 'BaiJamjuree'];
const HAND = ['Mali', 'Sriracha', 'Itim'];
const BANKS = ['ฟ้าใส', 'ต้นกล้า', 'หิ่งห้อย', 'เมฆขาว', 'ปลาตะเพียน', 'ดาวเหนือ', 'ลูกโป่ง', 'ใบบัว', 'กังหันลม', 'หอยสังข์'].map((x) => 'ธนาคาร' + x);
const FIRST = ['สมมติ', 'จำลอง', 'ทดสอบ', 'ตัวอย่าง', 'มานี', 'ปิติ', 'ชูใจ', 'วีระ', 'มานะ', 'ดวงแก้ว', 'เพชร', 'จันทร์'];
const LAST = ['ใบไม้ผลิ', 'ฟ้าคราม', 'ทรายทอง', 'เมฆลอย', 'น้ำค้างแข็ง', 'ดาวกระจาย', 'ลมหนาว', 'ภูเขาหิมะ', 'คลื่นซัด', 'รุ้งเจ็ดสี'];
const COMPANIES = ['ส้มจี๊ดเทรดดิ้ง', 'ปลาวาฬบิน', 'กระต่ายหมายจันทร์', 'เต่าติดปีก', 'ช้างแคระโลจิสติกส์', 'มะม่วงกวนดิจิทัล', 'หมีขาวทะเลทราย', 'เรือใบกระดาษ', 'ไดโนเสาร์น้อย', 'แมวเก้าหาง'];
const ROADS = ['สายรุ้ง', 'ก้อนเมฆ', 'ดอกแดนดิไลออน', 'หิ่งห้อยพัฒนา', 'จันทร์เสี้ยว', 'ทะเลดาว'];
const GOODS = ['กระดาษ A4', 'หมึกพิมพ์', 'แฟ้มเอกสาร', 'ปากกาลูกลื่น', 'โต๊ะทำงาน', 'เก้าอี้สำนักงาน', 'ค่าบริการติดตั้ง', 'สายไฟ', 'หลอดไฟ LED', 'กล่องพัสดุ', 'ค่าออกแบบ', 'ค่าขนส่ง', 'น้ำดื่ม', 'เมาส์ไร้สาย', 'คีย์บอร์ด', 'ค่าบำรุงรักษา', 'เทปกาว', 'ถุงมือผ้า'];
const FOODS = ['ข้าวกะเพรา', 'ต้มยำกุ้ง', 'ชาไทยเย็น', 'ข้าวเปล่า', 'ผัดไทย', 'ส้มตำ', 'ไก่ย่าง', 'กาแฟเย็น', 'น้ำเปล่า', 'ขนมปัง', 'นมสด', 'ไข่ไก่', 'สบู่', 'แชมพู', 'บะหมี่', 'ลูกอม'];
const MONTHS = ['มกราคม', 'กุมภาพันธ์', 'มีนาคม', 'เมษายน', 'พฤษภาคม', 'มิถุนายน', 'กรกฎาคม', 'สิงหาคม', 'กันยายน', 'ตุลาคม', 'พฤศจิกายน', 'ธันวาคม'];
const MSHORT = ['ม.ค.', 'ก.พ.', 'มี.ค.', 'เม.ย.', 'พ.ค.', 'มิ.ย.', 'ก.ค.', 'ส.ค.', 'ก.ย.', 'ต.ค.', 'พ.ย.', 'ธ.ค.'];

const money = (n) => n.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const round2 = (n) => Math.round(n * 100) / 100;
const pad = (n) => String(n).padStart(2, '0');

function bahtText(n) { // whole baht, below one million
  const D = ['', 'หนึ่ง', 'สอง', 'สาม', 'สี่', 'ห้า', 'หก', 'เจ็ด', 'แปด', 'เก้า'];
  const U = ['', 'สิบ', 'ร้อย', 'พัน', 'หมื่น', 'แสน'];
  const s = String(n);
  let out = '';
  for (let i = 0; i < s.length; i++) {
    const d = +s[i], p = s.length - 1 - i;
    if (!d) continue;
    if (p === 1) out += (d === 1 ? '' : d === 2 ? 'ยี่' : D[d]) + 'สิบ';
    else if (p === 0 && d === 1 && s.length > 1) out += 'เอ็ด';
    else out += D[d] + U[p];
  }
  return out + 'บาทถ้วน';
}

// Everything random about one document that is not its layout.
function context(seed) {
  const r = rng(seed);
  const hue = r.int(0, 359), mono = r.chance(0.2), sat = mono ? 0 : r.int(35, 75), lum = r.int(22, 42);
  const y = r.int(2566, 2569), mo = r.int(1, 12), d = r.int(1, 28);
  const fmt = r.int(0, 2);
  const date = (dd = d, mm = mo, yy = y) => {
    if (mm > 12) { mm -= 12; yy++; }
    return [`${pad(dd)}/${pad(mm)}/${yy}`, `${dd} ${MSHORT[mm - 1]} ${yy}`, `${pad(dd)}-${pad(mm)}-${yy}`][fmt];
  };
  const name = () => r.pick(['นาย', 'นาง', 'นางสาว', '']) + r.pick(FIRST) + ' ' + r.pick(LAST);
  const [bank, bank2] = r.sample(BANKS, 2);
  const [co, co2] = r.sample(COMPANIES, 2).map((x) => r.pick(['บริษัท ', 'บจก. ']) + x + ' จำกัด');
  return {
    r, y, mo, d, date, bank, bank2, co, co2, name,
    c: `hsl(${hue},${sat}%,${lum}%)`, c2: `hsl(${(hue + r.int(20, 60)) % 360},${sat}%,${lum + 20}%)`,
    light: `hsl(${hue},${mono ? 0 : 45}%,94%)`, mid: `hsl(${hue},${mono ? 0 : 35}%,78%)`,
    line: `hsla(${hue},${mono ? 0 : 35}%,${r.int(62, 78)}%,.45)`,
    paper: r.pick(['#fff', '#fff', '#fff', '#fdfcf6', '#f8f8f8']),
    font: r.pick(FONTS), hand: r.pick(HAND), fs: r.int(14, 18), padX: r.int(40, 80),
    addr: () => `${r.int(1, 999)}/${r.int(1, 99)} ถนน${r.pick(ROADS)} กรุงเทพฯ 00000`,
    // Branch 000, tax id 0-0000 and card 0000 are never issued, so nothing here can be a real number.
    acct: () => `000-${r.digits(1)}-${r.digits(5)}-${r.digits(1)}`,
    tax: () => `0-0000-${r.digits(5)}-${r.digits(2)}-${r.digits(1)}`,
    phone: () => `00-000-${r.digits(4)}`,
    ink: r.pick(['#1b3a8f', '#222', '#24459e']),
  };
}

const kv = (rows, style = '') => `<div style="${style}">${rows.map(([k, v]) => `<div class="row"><span class="g">${k}</span><span class="n">${v}</span></div>`).join('')}</div>`;

// cols: [label, isNumber]; the look is random and shared by every document type.
function table(x, cols, rows, look = x.r.int(0, 5)) {
  const tint = x.r.chance(0.18) ? `background:${x.r.pick([x.light, x.mid, `hsl(${x.r.int(0, 359)},70%,80%)`])};` : '';
  const cell = (i) => (cols[i][1] ? 'n' : '');
  const head = [
    `background:${x.c};color:#fff`, `background:${x.light};border:1px solid ${x.c}`,
    `border-top:2px solid ${x.c};border-bottom:2px solid ${x.c}`, `background:#eee;border:1px solid #777`, `border-bottom:1px solid #333`, `color:${x.c};border:1px solid #222`,
  ][look];
  const body = [`border-bottom:1px solid #ddd`, `border:1px solid ${x.c}`, '', `border:1px solid #777`, `border-bottom:1px dotted #aaa`, 'border-left:1px solid #222;border-right:1px solid #222'][look];
  const zebra = look === 2;
  const pd = x.r.int(4, 9);
  return `<table style="${tint}${look === 5 ? 'border-bottom:1px solid #222' : ''}"><tr>${cols.map((c, i) => `<th class="${cell(i)}" style="padding:${pd}px 9px;${head}">${c[0]}</th>`).join('')}</tr>${rows.map((row, k) => `<tr style="${zebra && k % 2 ? `background:${x.light}` : ''}">${row.map((v, i) => `<td class="${cell(i)}" style="padding:${pd}px 9px;${body}">${typeof v === 'number' ? money(v) : v || '&nbsp;'}</td>`).join('')}</tr>`).join('')}</table>`;
}

function logo(x, size = 46) { // an abstract mark, not modelled on any brand
  const r = x.r, shape = r.pick([
    '<circle cx="20" cy="20" r="18"/>', '<rect x="3" y="3" width="34" height="34" rx="8"/>', '<path d="M20 2 38 36H2z"/>',
    '<path d="M20 1 38 11v18L20 39 2 29V11z"/>', '<path d="M2 20a18 18 0 0 1 36 0v18H20A18 18 0 0 1 2 20z"/>']);
  return `<svg width="${size}" height="${size}" viewBox="0 0 40 40" style="flex:none"><g fill="${x.c}">${shape}</g><circle cx="${r.int(12, 28)}" cy="${r.int(15, 27)}" r="${r.int(4, 8)}" fill="#fff" opacity=".85"/></svg>`;
}

function header(x, who, title, sub, extra = '') {
  const L = x.r.chance(0.75) ? logo(x, x.r.int(40, 70)) : '';
  const T = `<div data-title style="font-size:${x.r.int(24, 38)}px;font-weight:700;line-height:1.3;color:${x.r.chance(0.6) ? x.c : '#222'}">${title}</div>`;
  const S = sub && x.r.chance(0.7) ? `<div class="g">${sub}</div>` : '';
  const W = `<div><b style="font-size:20px">${who}</b><div class="g">${extra}</div></div>`;
  switch (x.r.int(0, 4)) {
    case 0: return `<div class="row"><div style="display:flex;gap:14px">${L}${W}</div><div style="text-align:right">${T}${S}</div></div>`;
    case 1: return `<div style="text-align:center">${L}${W}${T}${S}</div>`;
    case 2: return `<div class="row" style="background:${x.c};color:#fff;margin:-50px -${x.padX}px 0;padding:28px ${x.padX}px"><div><b style="font-size:20px">${who}</b><div class="s">${extra}</div></div><div data-title style="font-size:28px;font-weight:700;text-align:right">${title}</div></div>`;
    case 3: return `<div class="row" style="border-bottom:${x.r.int(1, 6)}px solid ${x.c};padding-bottom:14px"><div>${T}${S}</div><div style="display:flex;gap:14px;text-align:right">${W}${L}</div></div>`;
    default: return `<div style="display:flex;gap:14px">${L}${W}</div><div style="text-align:center;border:1.5px solid ${x.c};margin-top:16px;padding:6px">${T}${S}</div>`;
  }
}

function qr(x, size) { // random dots with finder squares; it does not encode anything
  let s = '';
  const f = (a, b) => `<path d="M${a} ${b}h7v7h-7z"/><path fill="#fff" d="M${a + 1} ${b + 1}h5v5h-5z"/><path d="M${a + 2} ${b + 2}h3v3h-3z"/>`;
  for (let j = 0; j < 25; j++) for (let i = 0; i < 25; i++) if (x.r.chance(0.5) && !((i < 8 || i > 16) && j < 8) && !(i < 8 && j > 16)) s += `M${i} ${j}h1v1h-1z`;
  return `<svg width="${size}" height="${size}" viewBox="0 0 25 25" shape-rendering="crispEdges"><path d="${s}"/>${f(0, 0)}${f(18, 0)}${f(0, 18)}</svg>`;
}
function barcode(x, w = 240, h = 54) {
  let p = 0, s = '';
  while (p < w - 4) { const b = x.r.int(1, 4); s += `M${p} 0h${b}v${h}h-${b}z`; p += b + x.r.int(1, 4); }
  return `<svg width="${w}" height="${h}"><path d="${s}"/></svg>`;
}
function signature(x) {
  if (x.r.chance(0.35)) return '';
  let p = `M5 ${x.r.int(20, 35)}`, a = 5;
  for (let i = 0; i < x.r.int(4, 8); i++) { p += ` q${x.r.int(4, 12)} ${x.r.int(-34, 34)} ${x.r.int(12, 22)} ${x.r.int(-6, 6)}`; a += 18; }
  return `<svg width="170" height="54" viewBox="0 -10 170 70" style="display:block;margin:0 auto -8px"><path d="${p}" fill="none" stroke="${x.ink}" stroke-width="2.2"/></svg>`;
}
const signRow = (x, labels) => `<div style="display:flex;justify-content:space-around;margin-top:${x.r.int(40, 90)}px;text-align:center;align-items:flex-end">${labels.map((l) => `<div style="width:230px">${signature(x)}<div style="border-top:1px dotted #333;padding-top:4px">${l}</div></div>`).join('')}</div>`;

// A bank account history shared by the passbook and the statement.
function ledger(x, n) {
  const kinds = [['ถอนเงินสด', -1], ['โอนออก', -1], ['ชำระค่าไฟฟ้า', -1], ['ชำระค่าโทรศัพท์', -1], ['ซื้อสินค้า', -1], ['รับโอน', 1], ['ฝากเงินสด', 1], ['เงินเดือน', 1], ['ดอกเบี้ย', 1]];
  let bal = x.r.int(3000, 60000) + x.r.int(0, 99) / 100, inn = 0, out = 0;
  const open = bal, rows = [];
  let day = 1;
  for (let i = 0; i < n; i++) {
    let [t, sign] = x.r.pick(kinds);
    let amt = t === 'ดอกเบี้ย' ? x.r.int(100, 9000) / 100 : t === 'เงินเดือน' ? x.r.int(15, 50) * 1000 : x.r.chance(0.5) ? x.r.int(1, 60) * 100 : x.r.int(5000, 300000) / 100;
    if (sign < 0 && amt > bal) { t = 'ฝากเงินสด'; sign = 1; }
    bal = round2(bal + sign * amt);
    if (sign > 0) inn += amt; else out += amt;
    day = Math.min(28, day + x.r.int(0, Math.max(1, Math.floor(40 / n))));
    rows.push({ date: `${pad(day)}/${pad(x.mo)}`, t, out: sign < 0 ? amt : '', inn: sign > 0 ? amt : '', bal });
  }
  return { open: round2(open), rows, inn: round2(inn), out: round2(out), close: bal };
}

const page = (x, body, w = 1000, h = 1414) => `<div class="doc" style="width:${w}px;min-height:${h}px;padding:50px ${x.padX}px;background:${x.paper}">${body}</div>`;

module.exports = { FONTS, HAND, BANKS, GOODS, FOODS, MONTHS, money, round2, pad, bahtText, context, kv, table, logo, header, qr, barcode, signature, signRow, ledger, page };
