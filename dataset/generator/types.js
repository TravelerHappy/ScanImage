// One entry per document type. To drop a type, delete its entry; to add one, write a new entry.
// varied: a randomly composed layout (see varied.js), used for most training images.
// layouts: each function returns HTML. The LAST layout of every type is never used for training,
// only for the "unseen_layout" test split.
const L = require('./lib'), V = require('./varied');
const { kv, table, header, qr, barcode, signRow, ledger, page, money, round2, pad } = L;

// ---------- transfer slip ----------
function slipData(x) {
  const amt = x.r.chance(0.5) ? x.r.int(1, 90) * 50 : x.r.int(2000, 2000000) / 100;
  return {
    amt: money(amt), when: `${x.date()} ${x.r.pick(['', 'เวลา '])}${pad(x.r.int(0, 23))}:${pad(x.r.int(0, 59))} น.`, a: x.name(), b: x.r.chance(0.25) ? x.co : x.name(),
    aa: `xxx-x-x${x.r.digits(4)}-x`, ba: `xxx-x-x${x.r.digits(4)}-x`, ref: x.r.digits(8) + 'TX' + x.r.digits(8),
    ok: x.r.pick(['โอนเงินสำเร็จ', 'ทำรายการสำเร็จ', 'โอนเงินเรียบร้อย', 'Transfer Completed']), memo: x.r.pick(['', '', 'ค่าอาหาร', 'ค่าห้อง', 'คืนเงิน', 'ค่าของ']),
  };
}
const tick = (x) => `<svg width="48" height="48" viewBox="0 0 48 48" style="flex:none"><circle cx="24" cy="24" r="23" fill="${x.r.pick(['#1fa971', x.c, x.c2])}"/><path d="M13 25l8 8 15-17" fill="none" stroke="#fff" stroke-width="4"/></svg>`;
const party = (l, n, b, a) => `<div><span class="g s">${l}</span><br><b style="font-size:19px">${n}</b><div class="g">${b}<br>${a}</div></div>`;
const hr = (s = 'solid', c = '#ddd') => `<div style="border-top:1.5px ${s} ${c};margin:16px 0"></div>`;
const phone = (x, bg, body) => `<div class="doc" style="width:600px;min-height:${x.r.int(820, 1150)}px;padding:30px;background:${bg}">${body}</div>`;
const slip = [
  (x) => { const s = slipData(x); return phone(x, `linear-gradient(${x.r.int(0, 360)}deg,${x.c},${x.c2})`, `<div style="background:#fff;border-radius:${x.r.int(0, 28)}px;padding:30px"><div class="row" style="align-items:center"><b style="font-size:21px;color:${x.c}">${x.bank}</b>${tick(x)}</div><h1 style="font-size:28px">${s.ok}</h1><div class="g">${s.when}</div>${hr()}${party('จาก', s.a, x.bank, s.aa)}<div style="border-left:3px dotted ${x.c2};height:24px;margin:8px"></div>${party('ไปยัง', s.b, x.bank2, s.ba)}${hr()}<div class="row"><span>จำนวนเงิน</span><b style="font-size:32px">${s.amt} <small>บาท</small></b></div>${kv([['ค่าธรรมเนียม', '0.00 บาท'], ['เลขที่รายการ', s.ref]])}<div class="row" style="margin-top:18px"><span class="g">${s.memo}</span>${qr(x, x.r.int(100, 150))}</div></div>`); },
  (x) => { const s = slipData(x); return phone(x, x.paper, `<div class="row" style="background:${x.c};color:#fff;margin:-30px -30px 24px;padding:26px 30px"><b style="font-size:23px">${x.bank}</b><span>${s.when}</span></div><div style="text-align:center">${tick(x)}<h1 style="font-size:26px">${s.ok}</h1><div style="font-size:42px;font-weight:700;color:${x.c}">${s.amt}</div><div class="g">บาท</div></div>${hr('dashed', '#999')}${kv([['จาก', `<b>${s.a}</b>`], ['', `${x.bank} ${s.aa}`], ['ไปยัง', `<b>${s.b}</b>`], ['', `${x.bank2} ${s.ba}`], ['ค่าธรรมเนียม', '0.00'], ['รหัสอ้างอิง', s.ref], ...(s.memo ? [['บันทึก', s.memo]] : [])], 'line-height:2')}<div style="text-align:center;margin-top:24px">${qr(x, x.r.int(120, 180))}<div class="g s">สแกนเพื่อตรวจสอบสลิป</div></div>`); },
  (x) => { const s = slipData(x); return phone(x, x.light, `<div style="display:flex;gap:14px;align-items:center">${L.logo(x, 54)}<div><b style="font-size:20px">${x.bank}</b><div class="g s">${s.when}</div></div></div><h1 style="font-size:27px;margin:18px 0;color:${x.c}">${s.ok}</h1>${[party('ผู้โอน', s.a, x.bank, s.aa), party('ผู้รับเงิน', s.b, x.bank2, s.ba), `<div class="row"><span>จำนวน</span><b style="font-size:28px">${s.amt} บาท</b></div><div class="row g"><span>ค่าธรรมเนียม</span><span>0.00 บาท</span></div>`].map((h) => `<div style="background:#fff;border-radius:14px;padding:18px 22px;margin-bottom:14px">${h}</div>`).join('')}<div class="row" style="align-items:flex-end"><div class="g s">เลขที่อ้างอิง<br>${s.ref}<br>${s.memo}</div>${qr(x, 120)}</div>`); },
  (x) => { const s = slipData(x); const av = (n) => `<div style="width:62px;height:62px;border-radius:50%;background:${x.mid};color:${x.c};font-size:28px;text-align:center;line-height:62px;flex:none">${n[0]}</div>`; return phone(x, `linear-gradient(${x.light} 35%,#fff)`, `<div style="text-align:right;color:${x.c}"><b>${x.bank}</b></div><h1 style="font-size:30px;text-align:center;margin:20px 0">${s.amt} บาท</h1><div style="text-align:center">${s.ok}<br><span class="g">${s.when}</span></div>${hr()}<div style="display:flex;gap:18px;margin-bottom:26px">${av(s.a)}${party('จาก', s.a, x.bank, s.aa)}</div><div style="display:flex;gap:18px">${av(s.b)}${party('ถึง', s.b, x.bank2, s.ba)}</div>${hr()}<div style="display:flex;gap:22px">${qr(x, 140)}${kv([['รายการ', s.ref], ['ค่าธรรมเนียม', '0.00'], ['บันทึก', s.memo || '-']], 'flex:1')}</div>`); },
];

// ---------- receipt ----------
function basket(x) {
  const items = x.r.sample(L.FOODS, x.r.int(2, 11)).map((n) => { const q = x.r.int(1, 4), p = x.r.int(5, 180); return { n, q, p, t: q * p }; });
  const total = items.reduce((a, i) => a + i.t, 0), cash = Math.ceil(total / 100) * 100 + x.r.pick([0, 0, 100]);
  return { items, total, cash, change: cash - total };
}
const SHOP = ['ครัวหมูกรอบ', 'มินิมาร์ทใบบัว', 'กาแฟหิ่งห้อย', 'ข้าวแกงป้าเมฆ', 'เบเกอรี่ก้อนเมฆ', 'ขายยาดาวเหนือ'];
const strip = (x, body, w = 480) => `<div class="doc" style="width:${w}px;padding:34px ${x.r.int(24, 40)}px;background:${x.paper};font-size:${x.r.int(16, 19)}px">${body}</div>`;
const RT = ['ใบเสร็จรับเงิน', 'ใบเสร็จรับเงิน', 'ใบเสร็จรับเงิน / RECEIPT', 'RECEIPT'];
const line = (x) => hr(x.r.pick(['dashed', 'dotted', 'solid']), '#555');
const receipt = [
  (x) => { const b = basket(x); return strip(x, `<div style="text-align:center">${x.r.chance(0.4) ? L.logo(x) : ''}<h1 style="font-size:26px">ร้าน${x.r.pick(SHOP)}</h1>${x.addr()}<br><b>${x.r.pick(RT)}</b></div>${line(x)}${kv([['เลขที่', 'R-' + x.r.digits(6)], ['วันที่', x.date()], ['พนักงาน', x.r.digits(3)]])}${line(x)}${b.items.map((i) => `<div class="row"><span>${i.q} x ${i.n}</span><span>${money(i.t)}</span></div>`).join('')}${line(x)}<div class="row" style="font-size:25px;font-weight:700"><span>รวม</span><span>${money(b.total)}</span></div>${kv([['เงินสด', money(b.cash)], ['เงินทอน', money(b.change)]])}${line(x)}<div style="text-align:center">ขอบคุณที่ใช้บริการ<br>${x.r.chance(0.6) ? barcode(x) : ''}</div>`); },
  (x) => { const b = basket(x); return strip(x, `<b>ร้าน${x.r.pick(SHOP)}</b><br><span class="s">${x.date()} ${pad(x.r.int(7, 22))}:${pad(x.r.int(0, 59))} #${x.r.digits(6)}</span><h1 style="font-size:22px;text-align:center">${x.r.pick(RT)}</h1>${line(x)}${b.items.map((i) => `<div>${i.n}</div><div class="row g"><span>&nbsp;&nbsp;${i.q} @ ${money(i.p)}</span><span>${money(i.t)}</span></div>`).join('')}${line(x)}${kv([['จำนวนชิ้น', b.items.reduce((a, i) => a + i.q, 0)], ['<b>ยอดสุทธิ</b>', `<b>${money(b.total)}</b>`], ['รับเงิน', money(b.cash)], ['ทอน', money(b.change)]])}${x.r.chance(0.5) ? `<div style="text-align:center;margin-top:18px">${qr(x, 130)}</div>` : ''}<div style="text-align:center">*** ขอบคุณค่ะ ***</div>`, x.r.int(420, 520)); },
  (x) => { const b = basket(x), h = (t) => `<span style="font-family:${x.hand};color:${x.ink};font-size:20px">${t}</span>`; const rows = b.items.map((i) => [h(i.q), h(i.n), h(money(i.p)), h(money(i.t))]); while (rows.length < 8) rows.push(['', '', '', '']); return `<div class="doc" style="width:800px;min-height:1080px;padding:44px;background:${x.r.pick([x.light, '#fff', '#fdf6d8'])}"><div class="row"><div><b style="font-size:20px">ร้าน${x.r.pick(SHOP)}</b><div class="g">${x.addr()}</div></div><div>เล่มที่ ${x.r.int(1, 40)} เลขที่ ${x.r.int(1, 50)}</div></div><h1 style="text-align:center;font-size:30px;color:${x.c}">ใบเสร็จรับเงิน</h1><p>วันที่ ${h(x.date())}<br>ได้รับเงินจาก ${h(x.name())}</p>${table(x, [['จำนวน'], ['รายการ'], ['หน่วยละ', 1], ['จำนวนเงิน', 1]], [...rows, ['', '<b>รวมเงิน</b>', '', h(money(b.total))]], 1)}<div style="margin-left:auto;width:260px">${signRow(x, ['ผู้รับเงิน'])}</div></div>`; },
  (x) => { const b = basket(x); return strip(x, `<div class="row" style="align-items:center">${L.logo(x)}<div style="text-align:right"><b>ร้าน${x.r.pick(SHOP)}</b><br>โทร ${x.phone()}</div></div>${line(x)}${kv([['ใบเสร็จรับเงินเลขที่', x.r.digits(8)], ['วันที่', x.date()]])}<div style="text-align:center;font-size:34px;font-weight:700;margin:14px 0">฿${money(b.total)}</div>${table(x, [['รายการ'], ['จน.', 1], ['รวม', 1]], b.items.map((i) => [i.n, String(i.q), i.t]), 4)}${line(x)}${kv([['ชำระโดย', 'เงินสด'], ['รับมา', money(b.cash)], ['เงินทอน', money(b.change)]])}`); },
];

// ---------- invoice and tax invoice: same building blocks on purpose, they look alike in real life ----------
function sale(x) {
  const items = x.r.sample(L.GOODS, x.r.int(1, 9)).map((n) => { const q = x.r.int(1, 40), p = x.r.int(10, 2500); return { n, q, p, t: q * p }; });
  const sub = items.reduce((a, i) => a + i.t, 0), vat = round2(sub * 0.07);
  return { items, sub, vat, total: round2(sub + vat) };
}
function sales(tax, only) {
  const parts = (x) => {
    const s = sale(x), no = (tax ? x.r.pick(['TX', 'TAX', 'IV']) : x.r.pick(['INV', 'IV', 'BL'])) + '-' + x.r.digits(5);
    const blank = Array(x.r.int(0, 6)).fill(['', '', '', '', '']);
    return {
      head: () => header(x, x.co, tax ? x.r.pick(['ใบกำกับภาษี', 'ใบกำกับภาษี', 'ใบกำกับภาษีเต็มรูป', 'ใบกำกับภาษี / ใบส่งของ']) : x.r.pick(['ใบแจ้งหนี้', 'ใบแจ้งหนี้', 'ใบแจ้งหนี้ / ใบวางบิล', 'ใบแจ้งหนี้ / ใบส่งของ']), tax ? 'TAX INVOICE' : 'INVOICE', `${x.addr()}<br>${x.r.chance(0.8) ? 'เลขประจำตัวผู้เสียภาษี ' + x.tax() : 'โทร ' + x.phone()}`),
      cust: `<b>${x.r.pick(['ลูกค้า', 'ชื่อลูกค้า', 'Customer'])}</b><br>${x.co2}<br>${x.addr()}${x.r.chance(0.7) ? '<br>เลขประจำตัวผู้เสียภาษี ' + x.tax() : ''}`,
      meta: [['เลขที่', no], ['วันที่', x.date()], ...(x.r.chance(0.4) ? [['อ้างอิง', 'PO-' + x.r.digits(4)]] : []), ...(x.r.chance(tax ? 0.5 : 0.7) ? [['<b>ครบกำหนด</b>', `<b>${x.date(x.d, x.mo + 1)}</b>`]] : [])],
      items: () => table(x, [['ลำดับ'], ['รายการ'], ['จำนวน', 1], ['ราคาต่อหน่วย', 1], ['จำนวนเงิน', 1]], [...s.items.map((i, k) => [String(k + 1), i.n, String(i.q), i.p, i.t]), ...blank]),
      sum: kv([['มูลค่าก่อนภาษี', money(s.sub)], ['ภาษีมูลค่าเพิ่ม 7%', money(s.vat)], [`<b style="font-size:19px">${x.r.pick(['รวมทั้งสิ้น', 'ยอดที่ต้องชำระ', 'จำนวนเงินรวม'])}</b>`, `<b style="font-size:19px">${money(s.total)}</b>`]], `width:360px;margin:16px 0 0 auto;padding:10px;background:${x.r.pick(['none', x.light])}`),
      foot: !x.r.chance(tax ? 0.5 : 0.7) ? (x.r.chance(0.5) ? '<p class="g">ได้รับสินค้าตามรายการข้างต้นไว้ถูกต้องแล้ว</p>' : '') : `<p style="padding:12px;border:1px solid ${x.mid}"><b>วิธีชำระเงิน</b><br>โอนเข้าบัญชี ${x.bank} เลขที่ ${x.acct()}</p>`,
      sign: () => signRow(x, x.r.pick([['ผู้รับสินค้า', 'ผู้มีอำนาจลงนาม'], ['ผู้รับสินค้า', 'ผู้ส่งสินค้า'], ['ผู้รับเอกสาร', 'ผู้มีอำนาจลงนาม'], ['ลงชื่อ', 'ลงชื่อ']])),
    };
  };
  if (only) return parts;
  return [
    (x) => { const p = parts(x); return page(x, `${p.head()}<div class="row" style="margin:24px 0"><div class="box" style="flex:1">${p.cust}</div>${kv(p.meta, 'width:280px;padding:12px;border:1px solid #999')}</div>${p.items()}${p.sum}${p.foot}${p.sign()}`); },
    (x) => { const p = parts(x); return page(x, `${p.head()}${kv(p.meta, 'width:300px;margin:18px 0 0 auto')}<div style="margin:18px 0">${p.cust}</div>${p.items()}<div class="row" style="align-items:flex-start"><div style="flex:1">${p.foot}</div>${p.sum}</div>${p.sign()}`); },
    (x) => { const p = parts(x); return page(x, `${p.head()}<div class="row" style="background:${x.light};padding:14px;margin:22px 0">${p.meta.map(([k, v]) => `<div><span class="g">${k}</span><br>${v}</div>`).join('')}</div>${p.cust}<div style="height:18px"></div>${p.items()}${p.sum}${p.sign()}${p.foot}`); },
    (x) => { const p = parts(x); return page(x, `${p.head()}<div style="display:flex;gap:26px;margin-top:28px"><div style="width:240px;border-right:2px solid ${x.c};padding-right:18px">${p.cust}<div style="height:22px"></div>${kv(p.meta)}<div style="height:22px"></div>${p.foot}</div><div style="flex:1">${p.items()}${p.sum}</div></div>${p.sign()}`); },
  ];
}

// ---------- passbook ----------
const pbRows = (x, l) => [['', 'ยอดยกมา', '', '', l.open], ...l.rows.map((r) => [r.date, r.t, r.out, r.inn, r.bal])];
const PB = [['วันที่'], ['รายการ'], ['ถอน', 1], ['ฝาก', 1], ['คงเหลือ', 1]];
const pbInfo = (x) => kv([['ชื่อบัญชี', x.name()], ['เลขที่บัญชี', x.acct()], ['สาขา', L.MONTHS[x.mo - 1] + 'บุรี'], ['ประเภท', 'ออมทรัพย์']], `font-size:20px;background:#fff;border:1px solid ${x.c};padding:14px 18px;margin-top:26px`);
const fold = `box-shadow:inset 0 -46px 40px -34px #0003`;
const lined = (x) => { // ruled pages are common but not universal, so stripes must not give the type away
  const h = x.r.int(24, 40);
  return x.r.chance(0.5) ? `repeating-linear-gradient(#fff0 0 ${h}px,${x.line} ${h}px ${2 * h}px)` : 'linear-gradient(#fff0,#fff0)';
};
const pbHead = (x) => `<div style="display:flex;gap:12px;align-items:center">${L.logo(x)}<div><b style="font-size:22px;color:${x.c}">${x.bank}</b><div class="g">สมุดบัญชีเงินฝาก${x.r.pick(['', 'ออมทรัพย์', ' SAVINGS'])}</div></div></div>`;
const passbook = [
  (x) => { const l = ledger(x, x.r.int(3, 13)); return `<div class="doc" style="width:900px;background:${x.light}"><div style="height:560px;padding:44px;${fold};border-bottom:2px solid ${x.mid}">${pbHead(x)}${pbInfo(x)}<p class="g" style="margin-top:80px">ผู้มีอำนาจลงนาม ........................</p></div><div style="height:600px;padding:36px 44px;background:${lined(x)}">${table(x, PB, pbRows(x, l))}</div></div>`; },
  (x) => { const l = ledger(x, x.r.int(4, 14)); return `<div class="doc" style="width:900px;height:${x.r.int(560, 680)}px;padding:32px 40px;background:${lined(x)},${x.light}"><div class="row g"><span>${x.bank}</span><span>${x.acct()}</span></div>${table(x, PB, pbRows(x, l))}</div>`; },
  (x) => { const a = ledger(x, x.r.int(8, 13)), b = ledger(x, x.r.int(1, 10)); const half = (l, e) => `<div style="height:600px;padding:34px 44px;background:${lined(x)};${e}">${table(x, PB, pbRows(x, l), 2)}</div>`; return `<div class="doc" style="width:900px;background:${x.light}">${half(a, fold)}${half(b, `border-top:2px solid ${x.mid}`)}</div>`; },
  (x) => { const l = ledger(x, x.r.int(5, 12)); return `<div class="doc" style="width:1300px;height:640px;display:flex;background:${x.light}"><div style="width:560px;padding:40px;box-shadow:inset -40px 0 36px -30px #0003">${pbHead(x)}${pbInfo(x)}</div><div style="flex:1;padding:34px;background:${lined(x)}">${table(x, PB, pbRows(x, l))}</div></div>`; },
];

// ---------- cheque ----------
function chequeData(x) {
  const n = x.r.pick([x.r.int(1, 99) * 1000, x.r.int(500, 250000)]);
  const hand = x.r.chance(0.6), h = (t) => (hand ? `<span style="font-family:${x.hand};color:${x.ink};font-weight:400;font-size:24px">${t}</span>` : `<b>${t}</b>`);
  return { n: h('฿ ' + money(n)), txt: h(L.bahtText(n)), to: h(x.r.chance(0.5) ? x.co : x.name()), date: h(x.date()), no: x.r.digits(8), ac: x.acct() };
}
const chequeBg = (x) => x.r.pick([`repeating-radial-gradient(circle at ${x.r.int(0, 100)}% ${x.r.int(90, 140)}%,${x.light} 0 7px,${x.line} 7px 9px)`, `repeating-linear-gradient(${x.r.int(20, 160)}deg,${x.light} 0 6px,${x.line} 6px 8px)`, `linear-gradient(${x.light},${x.mid})`]);
const micr = (c) => `<div style="position:absolute;left:0;right:0;bottom:0;background:#fff;padding:12px 46px;font:23px monospace;letter-spacing:6px;white-space:nowrap">⑈${c.no}⑈ 000⑉0000⑆ ${c.ac.replace(/-/g, '')}⑈</div>`;
const fill = (label, v, end = '') => `<div style="display:flex;align-items:flex-end;margin-top:22px;white-space:nowrap">${label}<span style="flex:1;border-bottom:1px solid #555;padding-left:14px">${v}</span>${end}</div>`;
const amount = (x, v) => `<span style="border:2px solid ${x.c};background:#fff;padding:5px 20px;margin-left:20px;font-size:22px">${v}</span>`;
const signLine = (x) => `<div style="width:300px;text-align:center">${L.signature(x)}<div style="border-top:1px solid #555">ลายมือชื่อผู้สั่งจ่าย</div></div>`;
const ch = (x, body) => `<div class="doc" style="position:relative;width:1200px;height:${x.r.int(500, 560)}px;padding:34px 46px;font-size:19px;background:${chequeBg(x)}">${body}</div>`;
const bankTop = (x) => `<div style="display:flex;gap:12px;align-items:center">${L.logo(x)}<b style="font-size:26px;color:${x.c}">${x.bank}</b></div>`;
const cheque = [
  (x) => { const c = chequeData(x); return ch(x, `<div class="row">${bankTop(x)}<div class="n">เช็คเลขที่ ${c.no}<br>วันที่ ${c.date}</div></div>${fill('จ่าย', c.to, 'หรือผู้ถือ')}${fill('จำนวนเงิน', c.txt, amount(x, c.n))}<div class="row" style="margin-top:26px;align-items:flex-end"><div>เลขที่บัญชี ${c.ac}<br>${x.co2}</div>${signLine(x)}</div>${micr(c)}`); },
  (x) => { const c = chequeData(x); return ch(x, `<div class="row"><div>วันที่ ${c.date}</div>${bankTop(x)}</div>${fill('จ่าย / PAY', c.to, 'หรือตามคำสั่ง')}${fill('บาท / BAHT', c.txt)}<div class="row" style="margin-top:24px;align-items:flex-end"><div>${amount(x, c.n)}<br><br>${c.ac}</div>${signLine(x)}</div>${micr(c)}`); },
  (x) => { const c = chequeData(x); return ch(x, `<div style="position:absolute;left:0;top:0;bottom:0;width:210px;border-right:2px dashed #888;padding:30px 18px;background:#fff8" class="s">ต้นขั้วเช็ค<br>เลขที่ ${c.no}<br><br>วันที่ ............<br>จ่าย ............<br>จำนวน .........</div><div style="margin-left:200px"><div class="row">${bankTop(x)}<div>วันที่ ${c.date}</div></div>${fill('จ่าย', c.to, 'หรือผู้ถือ')}${fill('จำนวนเงิน', c.txt, amount(x, c.n))}<div style="display:flex;justify-content:flex-end;margin-top:20px">${signLine(x)}</div></div>${micr(c).replace('left:0', 'left:210px')}`); },
  (x) => { const c = chequeData(x); return ch(x, `<div style="text-align:center"><b style="font-size:26px;color:${x.c}">${x.bank}</b></div><div class="row"><span>${c.no}</span>${amount(x, c.n)}</div>${fill('วันที่', c.date)}${fill('จ่ายให้แก่', c.to)}${fill('จำนวนเงินเป็นตัวอักษร', c.txt)}<div class="row" style="margin-top:14px;align-items:flex-end">${signLine(x)}<div>${x.co2}<br>${c.ac}</div></div>${micr(c)}`); },
];

// ---------- bank statement ----------
function stmt(x) {
  const l = ledger(x, x.r.int(8, 26));
  const cards = [['ยอดยกมา', l.open], ['เงินเข้ารวม', l.inn], ['เงินออกรวม', l.out], ['ยอดคงเหลือ', l.close]];
  return {
    head: () => header(x, x.bank, x.r.pick(['รายการเดินบัญชี', 'รายการเดินบัญชีเงินฝาก', 'ใบแสดงรายการบัญชี']), 'ACCOUNT STATEMENT', x.addr()),
    who: `<b>${x.name()}</b><br>${x.addr()}`, info: [['เลขที่บัญชี', x.acct()], ['ประเภท', 'ออมทรัพย์'], ['รอบบัญชี', `${x.date(1)} - ${x.date(28)}`]],
    cards: `<div class="row" style="margin:20px 0">${cards.map((c) => `<div style="flex:1;border:1px solid ${x.mid};padding:12px"><span class="g s">${c[0]}</span><br><b style="font-size:19px">${money(c[1])}</b></div>`).join('')}</div>`,
    list: cards.map((c) => [c[0], money(c[1])]),
    rows: () => table(x, [['วันที่'], ['รายการ'], ['ช่องทาง'], ['เงินออก', 1], ['เงินเข้า', 1], ['คงเหลือ', 1]], [['', 'ยอดยกมา', '', '', '', l.open], ...l.rows.map((r) => [r.date, r.t, x.r.pick(['แอป', 'ATM', 'สาขา', 'ระบบ']), r.out, r.inn, r.bal])]),
  };
}
const statement = [
  (x) => { const s = stmt(x); return page(x, `${s.head()}<div class="row" style="margin-top:22px"><div>${s.who}</div>${kv(s.info, 'width:370px')}</div>${s.cards}${s.rows()}`); },
  (x) => { const s = stmt(x); return page(x, `${s.head()}<div class="box" style="margin:22px 0">${s.who}${kv(s.info)}</div>${s.rows()}${kv(s.list, 'width:340px;margin:20px 0 0 auto')}`); },
  (x) => { const s = stmt(x); return page(x, `${s.head()}<div class="row" style="background:${x.light};padding:12px;margin:20px 0">${s.info.map(([k, v]) => `<div><span class="g">${k}</span><br>${v}</div>`).join('')}</div>${s.who}<div style="height:16px"></div>${s.rows()}${s.cards}`); },
  (x) => { const s = stmt(x); return page(x, `${s.head()}<div style="display:flex;gap:22px;margin-top:24px"><div style="width:230px;background:${x.light};padding:16px">${s.who}<br><br>${[...s.info, ...s.list].map(([k, v]) => `<div class="g s">${k}</div><div style="margin-bottom:10px">${v}</div>`).join('')}</div><div style="flex:1" class="s">${s.rows()}</div></div>`); },
];

// ---------- credit card statement ----------
function card(x) {
  const n = x.r.int(3, 16);
  const tx = Array.from({ length: n }, () => { const d = x.r.int(1, 26); return [`${pad(d)}/${pad(x.mo)}`, `${pad(d + 1)}/${pad(x.mo)}`, x.r.pick(['ร้านหนังสือ', 'ซูเปอร์มาร์เก็ต', 'ปั๊มน้ำมัน', 'ตั๋วรถไฟ', 'ร้านอาหาร', 'ค่าสมาชิกรายเดือน', 'ร้านรองเท้า', 'โรงภาพยนตร์']) + x.r.pick(['ดาวเหนือ', 'ใบบัว', 'กระต่าย', 'ก้อนเมฆ', '']), x.r.int(5000, 450000) / 100]; }).sort((a, b) => (a[0] < b[0] ? -1 : 1));
  const tot = round2(tx.reduce((a, t) => a + t[3], 0));
  const no = `0000 00XX XXXX ${x.r.digits(4)}`;
  const boxes = [['ยอดที่ต้องชำระทั้งหมด', money(tot)], ['ยอดชำระขั้นต่ำ', money(Math.max(200, Math.ceil(tot * 0.08)))], ['วันครบกำหนดชำระ', x.date(x.r.int(5, 25), x.mo + 1)], ['วงเงินบัตร', money(x.r.int(3, 30) * 10000)]];
  return {
    no, boxes, who: `${x.name()}<br>${x.addr()}`,
    head: () => header(x, x.bank, x.r.pick(['ใบแจ้งยอดบัตรเครดิต', 'ใบแจ้งยอดบัญชีบัตรเครดิต']), 'CREDIT CARD STATEMENT', 'หมายเลขบัตร ' + no),
    art: `<div style="width:270px;height:165px;border-radius:14px;background:linear-gradient(${x.r.int(0, 360)}deg,${x.c},${x.c2});color:#fff;padding:20px;flex:none"><div style="width:42px;height:30px;background:#e2c777;border-radius:5px"></div><div style="margin-top:28px">${no}</div></div>`,
    grid: `<div style="display:flex;border:2px solid ${x.c};margin:22px 0">${boxes.map((b) => `<div style="flex:1;padding:12px;border-right:1px solid ${x.mid}"><span class="g s">${b[0]}</span><br><b style="font-size:19px">${b[1]}</b></div>`).join('')}</div>`,
    rows: () => table(x, [['วันที่ใช้'], ['วันที่บันทึก'], ['รายการ'], ['จำนวนเงิน (บาท)', 1]], [...tx, ['', '', '<b>รวม</b>', tot]]),
    stub: `<div style="border-top:2px dashed #777;margin-top:${x.r.int(30, 120)}px;padding-top:14px"><b>ส่วนสำหรับชำระเงิน</b><div class="row"><div>หมายเลขบัตร ${no}<br>ยอดชำระ ................ บาท</div>${barcode(x)}</div></div>`,
  };
}
const credit = [
  (x) => { const c = card(x); return page(x, `${c.head()}<div class="row" style="margin-top:22px"><div>${c.who}</div>${c.art}</div>${c.grid}${c.rows()}${c.stub}`); },
  (x) => { const c = card(x); return page(x, `${c.head()}<div class="row" style="margin:22px 0"><div>${c.who}</div>${kv(c.boxes, `width:400px;background:${x.light};padding:14px`)}</div>${c.rows()}${c.stub}`); },
  (x) => { const c = card(x); return page(x, `${c.head()}${c.grid}${c.who}<div style="height:16px"></div>${c.rows()}`); },
  (x) => { const c = card(x); return page(x, `${c.head()}<div style="display:flex;gap:24px;margin-top:24px"><div style="flex:1">${c.who}<div style="height:14px"></div>${c.rows()}</div><div style="width:270px">${c.art}${kv(c.boxes.map(([k, v]) => [`<span class="s">${k}</span>`, `<b>${v}</b>`]), 'margin-top:16px;line-height:2')}</div></div>${c.stub}`); },
];

// ---------- payslip ----------
function pay(x) {
  const base = x.r.int(15, 70) * 1000;
  const inc = [['เงินเดือน', base], ...x.r.sample([['ค่าล่วงเวลา', x.r.int(1, 50) * 100], ['ค่าเดินทาง', x.r.int(5, 30) * 100], ['ค่าตำแหน่ง', x.r.int(1, 8) * 1000], ['โบนัส', x.r.int(1, 30) * 1000], ['ค่าอาหาร', x.r.int(5, 20) * 100]], x.r.int(0, 4))];
  const ded = [['ประกันสังคม', 875], ...x.r.sample([['ภาษีหัก ณ ที่จ่าย', x.r.int(100, 4000)], ['กองทุนสำรองเลี้ยงชีพ', round2(base * 0.03)], ['ขาด/สาย', x.r.int(1, 9) * 100], ['เงินกู้สวัสดิการ', x.r.int(5, 30) * 100]], x.r.int(0, 3))];
  const si = inc.reduce((a, i) => a + i[1], 0), sd = round2(ded.reduce((a, i) => a + i[1], 0));
  const n = Math.max(inc.length, ded.length) + x.r.int(0, 3);
  const e = ['', ''];
  return {
    inc, ded, si, sd, net: money(si - sd),
    head: () => header(x, x.co, x.r.pick(['สลิปเงินเดือน', 'ใบแจ้งเงินเดือน', 'ใบจ่ายเงินเดือน']), 'PAY SLIP', x.addr()),
    who: [['รหัสพนักงาน', 'EMP-' + x.r.digits(4)], ['ชื่อ', x.name()], ['แผนก', x.r.pick(['บัญชี', 'ขาย', 'ไอที', 'คลังสินค้า', 'บุคคล'])], ['งวด', `${L.MONTHS[x.mo - 1]} ${x.y}`]],
    two: () => table(x, [['รายได้'], ['จำนวนเงิน', 1], ['รายการหัก'], ['จำนวนเงิน', 1]], [...Array.from({ length: n }, (_, i) => [...(inc[i] || e), ...(ded[i] || e)]), ['<b>รวมรายได้</b>', si, '<b>รวมรายการหัก</b>', sd]]),
    bar: `<div class="row" style="${x.r.chance(0.5) ? `background:${x.c};color:#fff` : `border:2px solid ${x.c}`};padding:12px 20px;margin-top:18px;font-size:22px;font-weight:700"><span>เงินได้สุทธิ</span><span>${money(si - sd)} บาท</span></div>`,
    base,
  };
}
const flat = (rows) => `<div class="row box" style="margin:18px 0">${rows.map(([k, v]) => `<div><span class="g s">${k}</span><br><b>${v}</b></div>`).join('')}</div>`;
const payslip = [
  (x) => { const p = pay(x); return page(x, `${p.head()}${flat(p.who)}${p.two()}${p.bar}<p class="g">โอนเข้าบัญชี ${x.bank} ${x.acct()}</p>`, 1100, x.r.int(600, 760)); },
  (x) => { const p = pay(x); const t = (h, r, s) => table(x, [[h], ['บาท', 1]], [...r, ['<b>รวม</b>', s]]); return page(x, `${p.head()}${kv(p.who, 'margin:20px 0')}${t('รายได้', p.inc, p.si)}<div style="height:18px"></div>${t('รายการหัก', p.ded, p.sd)}${p.bar}${x.r.chance(0.5) ? signRow(x, ['ผู้รับเงิน']) : ''}`, 800, x.r.int(900, 1130)); },
  (x) => { const p = pay(x); return page(x, `${p.head()}${kv(p.who, `width:420px;margin:18px 0`)}${p.two()}${table(x, [['รายได้สะสม', 1], ['ภาษีสะสม', 1], ['ประกันสังคมสะสม', 1], ['เงินได้สุทธิ', 1]], [[p.si * x.mo, x.r.int(100, 4000) * x.mo, 875 * x.mo, `<b>${p.net}</b>`]])}${signRow(x, ['ฝ่ายบุคคล', 'พนักงาน'])}`, 1100, x.r.int(680, 800)); },
  (x) => { const p = pay(x); return page(x, `${p.head()}<div style="display:flex;gap:24px;margin-top:24px"><div style="width:250px;background:${x.light};padding:18px">${p.who.map(([k, v]) => `<div class="g s">${k}</div><b>${v}</b><br>`).join('')}<div class="g s" style="margin-top:20px">เงินได้สุทธิ</div><b style="font-size:26px;color:${x.c}">${p.net}</b></div><div style="flex:1">${p.two()}</div></div>`, 1100, x.r.int(560, 700)); },
];

// ---------- withholding tax certificate ----------
const WHT = ['เงินเดือน ค่าจ้าง ตามมาตรา 40 (1)', 'ค่าธรรมเนียม ค่านายหน้า ตามมาตรา 40 (2)', 'ค่าแห่งลิขสิทธิ์ ตามมาตรา 40 (3)', 'ดอกเบี้ย ตามมาตรา 40 (4) (ก)', 'เงินปันผล ตามมาตรา 40 (4) (ข)', 'ค่าจ้างทำของ ค่าบริการ ตามมาตรา 3 เตรส', 'อื่น ๆ (ระบุ) ....................'];
function wht(x) {
  const hit = x.r.pick([1, 5, 5, 5]), amt = x.r.int(10, 900) * 100, t = round2(amt * 0.03);
  const box = (on) => `<span style="display:inline-block;width:16px;height:16px;border:1.4px solid #222;margin:0 5px 0 14px;vertical-align:-2px;line-height:13px;text-align:center">${on ? 'x' : ''}</span>`;
  const id = () => x.tax().replace(/-/g, '').split('').map((d) => `<span style="border:1px solid #444;padding:0 5px">${d}</span>`).join('');
  const who = (l, n) => `<div class="row"><b>${l}</b><span class="s">เลขประจำตัวผู้เสียภาษี ${id()}</span></div>ชื่อ ${n}<br>ที่อยู่ ${x.addr()}`;
  const rows = WHT.map((w, i) => [`${i + 1}. ${w}`, i === hit ? x.date() : '', i === hit ? amt : '', i === hit ? t : '']);
  const forms = ['ภ.ง.ด.1ก', 'ภ.ง.ด.2', 'ภ.ง.ด.3', 'ภ.ง.ด.53'], fi = x.r.int(0, 3);
  return {
    title: `<div style="text-align:center;position:relative"><b style="font-size:${x.r.int(21, 26)}px">หนังสือรับรองการหักภาษี ณ ที่จ่าย</b><br>ตามมาตรา 50 ทวิ แห่งประมวลรัษฎากร<span class="s" style="position:absolute;right:0;top:0">เล่มที่ ${x.r.digits(3)}<br>เลขที่ ${x.r.digits(4)}</span></div>`,
    a: who('ผู้มีหน้าที่หักภาษี ณ ที่จ่าย', x.co), b: who('ผู้ถูกหักภาษี ณ ที่จ่าย', x.r.chance(0.5) ? x.co2 : x.name()),
    forms: 'แบบยื่น' + forms.map((f, i) => box(i === fi) + f).join(''),
    table: () => table(x, [['ประเภทเงินได้พึงประเมินที่จ่าย'], ['วันที่จ่าย'], ['จำนวนเงินที่จ่าย', 1], ['ภาษีที่หักไว้', 1]], [...rows, ['<b>รวมเงินที่จ่ายและภาษีที่หักนำส่ง</b>', '', amt, t]], x.r.pick([1, 3])),
    how: 'ผู้จ่ายเงิน' + ['หัก ณ ที่จ่าย', 'ออกให้ตลอดไป', 'ออกให้ครั้งเดียว'].map((f, i) => box(i === 0) + f).join(''),
    sign: () => `<div style="text-align:center">ขอรับรองว่าข้อความและตัวเลขข้างต้นถูกต้องตรงกับความจริงทุกประการ</div>${signRow(x, ['ผู้จ่ายเงิน'])}`,
  };
}
const form = (x, parts, copy = true) => page(x, `${copy && x.r.chance(0.7) ? `<div class="s">ฉบับที่ ${x.r.int(1, 2)} สำหรับผู้ถูกหักภาษี ณ ที่จ่าย</div>` : ''}<div style="border:${x.r.pick([1, 2])}px solid #333">${parts.map((p, i) => `<div style="padding:12px 16px;${i ? 'border-top:1px solid #333' : ''}">${p}</div>`).join('')}</div>`);
const withholding = [
  (x) => { const w = wht(x); return form(x, [w.title, w.a, w.b, w.forms, w.table(), w.how, w.sign()]); },
  (x) => { const w = wht(x); return page(x, `${w.title}${[w.a, w.b, w.forms].map((p) => `<div class="box" style="margin-top:12px">${p}</div>`).join('')}<div style="height:14px"></div>${w.table()}<p>${w.how}</p>${w.sign()}`); },
  (x) => { const w = wht(x); return form(x, [w.title, w.a, w.b, w.table(), w.forms, w.how, w.sign()], false); },
  (x) => { const w = wht(x); return form(x, [w.title, w.forms, `${w.a}<div style="border-top:1px dotted #333;margin:10px 0"></div>${w.b}`, w.table(), w.sign(), w.how]); },
];

module.exports = {
  transfer_slip: { th: 'สลิปโอนเงิน', layouts: slip, varied: V.slip },
  receipt: { th: 'ใบเสร็จรับเงิน', layouts: receipt, varied: V.receipt },
  invoice: { th: 'ใบแจ้งหนี้', layouts: sales(false), varied: V.invoice(sales(false, true)) },
  tax_invoice: { th: 'ใบกำกับภาษี', layouts: sales(true), varied: V.invoice(sales(true, true)) },
  passbook: { th: 'หน้าสมุดบัญชีเงินฝาก', layouts: passbook, varied: V.passbook({ cols: PB, rows: pbRows, head: pbHead, info: pbInfo }) },
  cheque: { th: 'เช็คธนาคาร', layouts: cheque, varied: V.cheque({ data: chequeData, bg: chequeBg, micr, fill, amount, signLine, bankTop }) },
  bank_statement: { th: 'รายการเดินบัญชี (Statement)', layouts: statement, varied: V.statement(stmt) },
  credit_card_statement: { th: 'ใบแจ้งยอดบัตรเครดิต', layouts: credit, varied: V.credit(card) },
  payslip: { th: 'สลิปเงินเดือน', layouts: payslip, varied: V.payslip(pay, (x) => signRow(x, ['ผู้รับเงิน'])) },
  withholding_tax: { th: 'หนังสือรับรองหักภาษี ณ ที่จ่าย', layouts: withholding, varied: V.withholding(wht) },
};
