// Added in round 9. Water and electricity bills with everything such a bill says in its body (meter, readings, charges, due date), so a bill can be
// told from a paid receipt when the title is out of the picture. Watermarks of an invented agency, bank or company: a round emblem or its name repeated.
// All types get the same watermarks, so a watermark alone says nothing about the type. The other types reuse the training layouts of rounds 4 to 8
// with new data. effects.py photographs the files of this round from too near, from far away and from a normal distance.
// Which facts are on a bill is general knowledge. Positions, emblems, names and numbers are invented, no real bill was copied.
const L = require('./lib'), V = require('./varied'), R4 = require('./round4'), R5 = require('./round5'), R6 = require('./round6'), R7 = require('./round7'), R8 = require('./round8');
const { kv, table, qr, barcode, money, round2, pad, logo } = L, { setup, title } = R4;
const { gap, shuffle, sheet, A4, HALF, lift, grid, facts, panel, signs } = R4.parts;
const row = (cells, css = '') => `<div style="display:flex;${css}">${cells.join('')}</div>`, cell = (h, f = 1, css = '') => `<div style="flex:${f};min-width:0;${css}">${h}</div>`;

// ---------- watermarks ----------
// A round seal: rings, a ring of small shapes, and one invented picture in the middle.
function emblem(x, z, name) {
  const r = x.r, n = r.int(8, 40), id = `e${r.digits(6)}`, w = r.int(1, 4), shape = r.pick(['<circle cx="100" cy="14" r="4"/>', '<path d="M100 4 106 20H94z"/>', '<rect x="97" y="6" width="6" height="14"/>', '<path d="M92 16q8-14 16 0" fill="none" stroke="currentColor" stroke-width="3"/>']);
  const ring = Array.from({ length: n }, (_, i) => `<g transform="rotate(${(360 / n) * i} 100 100)">${shape}</g>`).join('');
  const core = r.pick([
    '<path d="M108 58 78 106h20l-8 38 34-52h-22z"/>', '<path d="M100 56c22 32 32 44 32 58a32 32 0 0 1-64 0c0-14 10-26 32-58z"/>', '<path d="M62 118q19-22 38 0t38 0M62 98q19-22 38 0t38 0M62 138q19-22 38 0t38 0" fill="none" stroke="currentColor" stroke-width="7"/>',
    '<path d="M100 56 112 88h34l-28 20 11 34-29-21-29 21 11-34-28-20h34z"/>', '<path d="M64 138V96l36-30 36 30v42h-24v-26H88v26z"/>', '<path d="M100 60v80M66 78l68 44M134 78l-68 44" stroke="currentColor" stroke-width="9"/>', '<circle cx="100" cy="100" r="34"/><circle cx="112" cy="90" r="26" fill="#fff"/>',
  ]);
  const text = r.chance(0.7) ? `<path id="${id}" d="M100 100m-62 0a62 62 0 1 1 124 0a62 62 0 1 1-124 0" fill="none"/><text font-size="15" font-weight="700"><textPath href="#${id}" startOffset="8%">${name}</textPath></text>` : '';
  return `<svg width="${z}" height="${z}" viewBox="0 0 200 200" fill="currentColor" style="flex:none"><circle cx="100" cy="100" r="96" fill="none" stroke="currentColor" stroke-width="${w}"/>${ring}<circle cx="100" cy="100" r="${r.int(74, 80)}" fill="none" stroke="currentColor" stroke-width="${w}"/>${text}<g transform="translate(100 100) scale(${r.int(9, 13) / 10}) translate(-100 -100)">${core}</g></svg>`;
}
const plainText = (s) => s.replace(/<[^>]*>/g, ' ').trim();
// Laid over the finished sheet. x.issuer is the agency on a bill, or else the bank or company of the document.
function marked(x, html) {
  const r = x.r; lift(x);
  if (!r.chance(0.5)) return html;
  const name = plainText(x.issuer || r.pick([x.bank, x.co])), tint = r.pick([x.c, x.c, '#777', '#2f6fb0', '#8a5a9c', '#3b8f5f', '#b9772c']), o = r.int(7, 26) / 100, a = r.pick([0, 0, -20, -30, -45, 20]), z = r.int(180, 620);
  const many = (item, n, css) => `<div style="position:absolute;inset:-25%;display:flex;flex-wrap:wrap;align-content:flex-start;justify-content:space-around;transform:rotate(${a}deg);${css}">${Array(n).fill(item).join('')}</div>`;
  const words = () => many(`<span style="white-space:nowrap">${name}</span>`, r.int(150, 420), `font-size:${r.int(12, 30)}px;font-weight:${r.pick([400, 700])};gap:${r.int(4, 46)}px ${r.int(14, 80)}px`);
  const seal = () => `<div style="position:absolute;left:${r.int(15, 85)}%;top:${r.int(12, 88)}%;transform:translate(-50%,-50%)">${emblem(x, z, name)}</div>`;
  const waves = () => { const s = r.int(16, 50); return `<svg style="position:absolute;inset:0" width="100%" height="100%"><defs><pattern id="w" width="${s * 2}" height="${s}" patternUnits="userSpaceOnUse"><path d="M0 ${s / 2}q${s / 2}-${s / 2} ${s} 0t${s} 0" fill="none" stroke="currentColor" stroke-width="${r.int(1, 3)}"/></pattern></defs><rect width="100%" height="100%" fill="url(#w)"/></svg>`; };
  const layers = r.pick([[seal], [seal], [words], [words, seal], [waves, seal], [() => many(emblem(x, r.int(60, 130), name), 80, `gap:${r.int(20, 90)}px`)]]);
  return `<div class="doc" style="position:relative;width:max-content">${html}<div style="position:absolute;inset:0;overflow:hidden;pointer-events:none;color:${tint};opacity:${o}">${layers.map((f) => f()).join('')}</div></div>`;
}

// ---------- water and electricity bills ----------
const PLACE = [['เมืองสายรุ้ง', 'Rainbow City'], ['เมืองก้อนเมฆ', 'Cloud City'], ['แสงหิ่งห้อย', 'Firefly'], ['ลุ่มน้ำดาวเหนือ', 'North Star Basin'], ['เขตใบบัว', 'Lotus District'], ['เกาะปลาวาฬ', 'Whale Island'], ['ทุ่งกังหันลม', 'Windmill Field'], ['เทศบาลจันทร์เสี้ยว', 'Crescent Town']];
const KIND = {
  power: { who: ['การไฟฟ้า', 'Electricity Authority'], unit: ['หน่วย', 'kWh'], bill: [['ใบแจ้งค่าไฟฟ้า', 'ELECTRICITY BILL'], ['ใบแจ้งหนี้ค่าไฟฟ้า', 'ELECTRICITY INVOICE'], ['บิลค่าไฟฟ้า', 'ELECTRICITY BILL'], ['ใบแจ้งค่าไฟฟ้า/ใบแจ้งหนี้', 'ELECTRICITY BILL / INVOICE'], ['หนังสือแจ้งค่าไฟฟ้า', 'ELECTRICITY CHARGE NOTICE']], paid: [['ใบเสร็จรับเงินค่าไฟฟ้า', 'ELECTRICITY RECEIPT'], ['ใบเสร็จรับเงิน', 'RECEIPT'], ['ใบเสร็จรับเงินค่าไฟฟ้า/ใบกำกับภาษี', 'ELECTRICITY RECEIPT / TAX INVOICE']],
    user: ['หมายเลขผู้ใช้ไฟฟ้า', 'Electricity user no.'], meter: ['รหัสเครื่องวัดไฟฟ้า', 'Electric meter no.'], sort: ['ประเภทผู้ใช้ไฟฟ้า', 'User type'], kinds: [['บ้านอยู่อาศัย', 'Residential'], ['กิจการขนาดเล็ก', 'Small business'], ['อัตราตามช่วงเวลา', 'Time of use']], used: ['จำนวนหน่วยที่ใช้', 'Units used'],
    fee: [['ค่าพลังงานไฟฟ้า', 'Energy charge'], ['ค่าบริการรายเดือน', 'Monthly service charge'], ['ค่าไฟฟ้าผันแปร (Ft)', 'Fuel adjustment (Ft)']], sum: ['รวมเงินค่าไฟฟ้า', 'Total electricity charge'], old: ['ค่าไฟฟ้าค้างชำระ', 'Electricity charge overdue'], cut: ['หากไม่ชำระภายในกำหนด จะงดจ่ายไฟฟ้า', 'Power will be cut off if the bill is not paid in time'], past: ['ประวัติการใช้ไฟฟ้า', 'Electricity use history'] },
  water: { who: ['การประปา', 'Waterworks Authority'], unit: ['ลบ.ม.', 'm³'], bill: [['ใบแจ้งค่าน้ำประปา', 'WATER BILL'], ['ใบแจ้งหนี้ค่าน้ำประปา', 'WATER INVOICE'], ['บิลค่าน้ำประปา', 'WATER BILL'], ['ใบแจ้งค่าน้ำประปา/ใบแจ้งหนี้', 'WATER BILL / INVOICE'], ['หนังสือแจ้งค่าน้ำประปา', 'WATER CHARGE NOTICE']], paid: [['ใบเสร็จรับเงินค่าน้ำประปา', 'WATER RECEIPT'], ['ใบเสร็จรับเงิน', 'RECEIPT'], ['ใบเสร็จรับเงินค่าน้ำประปา/ใบกำกับภาษี', 'WATER RECEIPT / TAX INVOICE']],
    user: ['เลขที่ผู้ใช้น้ำ', 'Water user no.'], meter: ['หมายเลขมาตรวัดน้ำ', 'Water meter no.'], sort: ['ขนาดมาตรวัดน้ำ', 'Meter size'], kinds: [['1/2 นิ้ว', '1/2 inch'], ['3/4 นิ้ว', '3/4 inch'], ['1 นิ้ว', '1 inch']], used: ['ปริมาณน้ำที่ใช้', 'Water used'],
    fee: [['ค่าน้ำประปา', 'Water charge'], ['ค่าบริการทั่วไป', 'General service charge'], ['ค่าน้ำดิบ', 'Raw water charge']], sum: ['รวมเงินค่าน้ำประปา', 'Total water charge'], old: ['ค่าน้ำประปาค้างชำระ', 'Water charge overdue'], cut: ['หากไม่ชำระภายในกำหนด จะระงับการใช้น้ำ', 'Water will be shut off if the bill is not paid in time'], past: ['ประวัติการใช้น้ำ', 'Water use history'] },
};
const bill = (kind, paid, form) => {
  const draw = (x) => {
    lift(x); const o = setup(x), r = x.r, t = o.t, u = KIND[kind], T = (a) => t(...a), place = r.pick(PLACE), who = o.en ? `${place[1]} ${u.who[1]}` : `${u.who[0]}${place[0]}`; x.issuer = who;
    const prev = r.int(100, 9000), used = r.int(5, 780), blank = r.chance(0.05); if (blank) { o.blank = true; o.v = () => '.'.repeat(r.int(10, 30)); o.m = () => ''; }
    // the printed values of a pre-printed form are in another font, a little off their place
    const print = form === 'form' || r.chance(0.35), font = r.pick(V.MONO), dx = r.int(-6, 10), dy = r.int(-5, 5), p = (s) => (print ? `<span style="font-family:${font},Sarabun;position:relative;left:${dx}px;top:${dy}px;color:${print ? '#222' : 'inherit'}">${s}</span>` : s), num = (n) => p(blank ? '' : money(n)), two = (a) => (r.chance(0.25) && !o.en ? `${a[0]}<br><span class="s g">${a[1]}</span>` : T(a));
    const f = u.fee.slice(0, r.int(2, 3)).map((a, i) => [two(a), i ? r.int(-3000, 9000) / 100 : round2(used * r.int(280, 520) / 100)]), base = round2(f.reduce((a, b) => a + b[1], 0)), less = r.chance(0.3) ? round2(base * r.pick([.05, .1, .2])) : 0, vat = round2((base - less) * .07), now = round2(base - less + vat), old = !paid && r.chance(0.35) ? r.int(20000, 200000) / 100 : 0, total = round2(now + old), due = o.date(r.int(1, 28), x.mo + 1);
    const name = paid ? u.paid : u.bill, Tt = (z) => `<div data-title style="display:inline-block;font-size:${z}px;font-weight:700;line-height:1.35;color:${r.pick([x.c, '#222', x.c])}">${title(x, o, name)}</div>`, note = !paid && r.chance(0.35) ? `<div class="s">(${t('ไม่ใช่ใบเสร็จรับเงิน', 'This is not a receipt')})</div>` : '';
    const mark = r.chance(0.6) ? `<div style="color:${x.c}">${emblem(x, r.int(46, 90), who)}</div>` : logo(x, r.int(40, 70)), W = `<div><b style="font-size:${r.int(16, 24)}px">${who}</b><div class="g s">${r.chance(0.6) ? o.addr() : ''} ${r.chance(0.4) ? `${t('เลขประจำตัวผู้เสียภาษี', 'Tax ID')} ${o.tax()}` : ''}</div></div>`;
    const wide = [() => row([mark, cell(W), `<div style="text-align:right">${Tt(r.int(20, 32))}${note}</div>`], 'gap:14px;align-items:center')], top = r.pick([...(form === 'strip' ? [] : wide), () => `<div style="text-align:center"><div style="display:inline-block">${mark}</div>${W}${Tt(r.int(22, 36))}${note}</div>`, () => `<div style="background:${x.c};padding:12px 18px;display:flex;justify-content:space-between;align-items:center;color:#fff"><b>${who}</b><div data-title style="font-size:${r.int(20, 30)}px;font-weight:700">${title(x, o, name)}</div></div>${note}`, () => `${row([mark, cell(W)], 'gap:12px;align-items:center')}<div style="border-top:3px solid ${x.c};margin:8px 0"></div>${Tt(r.int(22, 34))}${note}`])();
    const ids = [[two(u.user), p(o.no('', r.int(9, 12)))], [two(u.meter), p(o.no('', 8))], [two(['ประจำเดือน', 'Bill month']), p(o.month())], [two(['วันที่จดเลขอ่าน', 'Meter reading date']), p(o.date())], [two(u.sort), p(o.one(...r.pick(u.kinds)))], [two(['เส้นทางการจดหน่วย', 'Reading route']), p(o.no('', 6))], [paid ? two(['เลขที่ใบเสร็จรับเงิน', 'Receipt no.']) : two(['เลขที่ใบแจ้งหนี้', 'Invoice no.']), p(o.no('', 10))]];
    const cust = `${r.chance(0.5) ? `${two(paid ? ['ได้รับเงินจาก', 'Received from'] : ['ชื่อผู้ใช้และสถานที่ใช้', 'Customer and premises'])}<br>` : ''}${p(o.name())}<br>${p(o.addr())}`;
    const meter = form === 'strip' ? kv([[two(['เลขอ่านครั้งหลัง', 'Present reading']), p(blank ? '' : String(prev + used))], [two(['เลขอ่านครั้งก่อน', 'Previous reading']), p(blank ? '' : String(prev))], [`${two(u.used)} (${o.one(...u.unit)})`, p(blank ? '' : String(used))]]) : table(x, [[two(['เลขอ่านครั้งหลัง', 'Present reading']), 1], [two(['เลขอ่านครั้งก่อน', 'Previous reading']), 1], [`${two(u.used)} (${o.one(...u.unit)})`, 1]], [blank ? ['', '', ''] : [p(String(prev + used)), p(String(prev)), p(String(used))]]);
    const lines = [...f, ...(less ? [[two(['ส่วนลด', 'Discount']), -less]] : []), [two(u.sum), round2(base - less)], [two(['ภาษีมูลค่าเพิ่ม 7%', 'VAT 7%']), vat], [two(kind === 'power' ? ['รวมเงินค่าไฟฟ้าเดือนปัจจุบัน', 'Total for this month'] : ['รวมเงินเดือนปัจจุบัน', 'Total for this month']), now], ...(old ? [[two(u.old), old]] : [])].map((a) => [a[0], num(a[1])]);
    const big = [paid ? two(['รวมเงินที่ชำระแล้ว', 'Total amount paid']) : two(['รวมเงินที่ต้องชำระทั้งสิ้น', 'Total amount due']), `<b style="font-size:${r.int(110, 170) / 100}em">${num(total)}</b>`];
    const fees = r.pick([() => table(x, [[t('รายการ', 'Description')], [t('จำนวนเงิน (บาท)', 'Amount (Baht)'), 1]], [...lines, big]), () => kv([...lines, big]), () => panel(x, kv([...lines, big]))])();
    const last = paid
      ? r.pick([() => panel(x, `<b>${t('ได้รับชำระเงินเรียบร้อยแล้ว', 'Payment received with thanks')}</b><br>${t('วันที่รับชำระ', 'Date paid')} ${p(o.date())}`), () => panel(x, kv([[two(['วันที่ชำระเงิน', 'Payment date']), p(o.date())], [two(['ชำระโดย', 'Paid by']), p(o.one(...r.pick([['เงินสด', 'Cash'], ['หักบัญชีธนาคาร', 'Bank debit'], ['บัตรเครดิต', 'Credit card']])))]])), () => `<div>${t('ได้รับเงินตามรายการข้างต้นไว้ถูกต้องแล้ว', 'The above amount has been received')} ${p(o.date())}</div>`])()
      : r.pick([() => `<div style="border:2px solid ${x.c};padding:10px 16px" class="row"><b>${t('กรุณาชำระเงินภายในวันที่', 'Please pay by')} ${p(due)}</b><b style="font-size:1.3em">${num(total)}</b></div>`, () => panel(x, kv([[two(['วันครบกำหนดชำระ', 'Due date']), `<b>${p(due)}</b>`], [two(['จำนวนเงินที่ต้องชำระ', 'Amount due']), num(total)]])), () => `<div style="background:${x.light};padding:10px 14px"><b>${t('โปรดชำระเงินภายใน', 'Pay before')} ${p(due)}</b><div class="s">${T(u.cut)}</div></div>`])();
    const past = r.chance(0.4) ? `<div class="s"><b>${T(u.past)}</b>${table(x, [[t('วันที่จดเลขอ่าน', 'Reading date')], [`${T(u.used)}`, 1]], Array.from({ length: r.int(3, 6) }, (_, i) => [p(o.date(r.int(1, 28), ((x.mo + 10 - i) % 12) + 1)), p(String(r.int(5, 780)))]))}</div>` : '';
    const foot = paid ? (r.chance(0.75) ? signs(x, r.pick([[t('ผู้รับเงิน', 'Received by')], [t('ผู้เก็บเงิน', 'Collector'), t('หัวหน้าการเงิน', 'Head of finance')]])) : '')
      : `${r.chance(0.6) ? `<div class="s">${r.pick([T(u.cut), t('ชำระได้ที่เคาน์เตอร์บริการ ธนาคาร หรือแอปพลิเคชัน', 'Pay at service counters, banks or by app'), t('หากชำระแล้วขออภัยมา ณ ที่นี้', 'Please ignore this notice if you have paid')])}</div>` : ''}${r.chance(0.6) ? `<div style="border-top:2px dashed #888;margin-top:16px;padding-top:12px" class="row"><div class="s">${t('ส่วนสำหรับการชำระเงิน', 'Payment slip')}<br>Ref.1 ${r.digits(12)} &nbsp; Ref.2 ${r.digits(10)}<br>${t('จำนวนเงินที่ต้องชำระ', 'Amount due')} ${money(total)}</div>${r.pick([() => barcode(x, r.int(200, 320)), () => qr(x, r.int(80, 130))])()}</div>` : ''}`;
    const J = (a) => a.filter(Boolean).join(gap(x, 4, 20)), some = r.sample(ids, r.int(4, 7));
    if (form === 'check') // measured once: a landscape card, the reading on a coloured band in the middle, charges as chips
      return `<div class="doc" style="width:${r.int(1050, 1240)}px;background:${x.paper};font-size:${r.int(15, 18)}px;padding:26px 30px">${row([cell(`<div>${Tt(26)}</div>${note}<div class="s">${who}</div>`, 1.1), cell(cust, 1.2), cell(last, 1.3)], 'gap:24px;align-items:flex-start')}<div style="background:${x.c};color:#fff;margin:16px -30px;padding:12px 30px;display:flex;justify-content:space-between">${[...some.slice(0, 3), [T(u.used), `${blank ? '' : used} ${o.one(...u.unit)}`]].map((q) => `<div><div class="s">${q[0]}</div><b>${q[1].replace(/color:#222/g, 'color:#fff')}</b></div>`).join('')}</div><div style="display:grid;grid-template-columns:repeat(3,1fr);gap:10px">${[...lines, big].map((q) => `<div style="border:1px solid ${x.mid};border-radius:10px;padding:8px 12px"><div class="s">${q[0]}</div><div style="text-align:right">${q[1]}</div></div>`).join('')}</div>${foot}</div>`;
    if (form === 'strip') return sheet(x, r.int(380, 600), r.int(700, 1200), J([top, ...r.pick([[cust, kv(some)], [kv(some), cust]]), ...shuffle(x, [meter, past]), ...r.pick([[fees, last], [last, fees]]), foot]));
    if (form === 'two') { const a = [panel(x, cust), panel(x, kv(some)), meter, past], b = [last, fees]; return (r.chance(0.6) ? HALF : A4)(x, `${top}${gap(x)}${row(r.pick([(m, n) => [m, n], (m, n) => [n, m]])(cell(J(a), 1.1), cell(J(b), 1)), 'gap:22px')}${foot}`); }
    if (form === 'form') { const g = `border:1px solid ${x.c}`, bx = (q) => `<div style="${g};padding:5px 10px"><div class="s" style="color:${x.c}">${q[0]}</div><div style="min-height:1.5em;text-align:${r.pick(['left', 'center'])}">${q[1]}</div></div>`;
      return (r.chance(0.5) ? HALF : A4)(x, `${top}${gap(x, 6, 16)}<div style="${g};padding:8px 12px">${cust}</div><div style="display:grid;grid-template-columns:repeat(${r.int(3, 4)},1fr)">${shuffle(x, [...some, [two(['เลขอ่านครั้งหลัง', 'Present reading']), p(blank ? '' : String(prev + used))], [two(['เลขอ่านครั้งก่อน', 'Previous reading']), p(blank ? '' : String(prev))], [two(u.used), p(blank ? '' : String(used))]]).map(bx).join('')}</div>${row([cell(table(x, [[t('รายการ', 'Description')], [t('บาท', 'Baht'), 1]], [...lines, big]), 1.4), cell(last + past, 1)], 'gap:12px;margin-top:10px')}${foot}`); }
    return A4(x, J([top, ...r.pick([[panel(x, cust), facts(x, some)], [grid(x, some, 3), cust]]), meter, ...shuffle(x, [fees, last]), past, foot])); // full page
  };
  return Object.assign(draw, { bill: kind });
};

// What a bill or its receipt is for, also for the bills of round 4, whose sheets carry one of these names.
const billKind = (type, html) => (!['invoice', 'receipt'].includes(type) ? '' : /การไฟฟ้าเมืองสายรุ้ง|Rainbow City Electricity/.test(html) ? 'power' : /การประปาเมืองก้อนเมฆ|Cloud City Waterworks/.test(html) ? 'water' : '');

// ---------- the sheets of this round ----------
const FORMS = ['strip', 'two', 'form', 'page'], both = (paid, forms) => forms.flatMap((f) => [bill('power', paid, f), bill('water', paid, f)]);
const mix = (...f) => (x) => { const g = x.r.pick(f), html = g(x); x.kind = g.bill; return html; };
const before = (t) => [R4, R5, R6, R7, R8].flatMap((R) => (R.LAYOUTS[t] ? R.LAYOUTS[t].train : []));
const LAYOUTS = {
  invoice: { train: [...both(false, FORMS), ...both(false, ['strip']), bill('power', false, 'two'), mix(...before('invoice')), mix(...before('invoice'))], check: mix(...both(false, ['check'])) },
  receipt: { train: [...both(true, FORMS), mix(...before('receipt')), mix(...before('receipt')), mix(...before('receipt'))], check: mix(...both(true, ['check'])) },
  ...Object.fromEntries(['tax_invoice', 'passbook', 'cheque', 'bank_statement', 'credit_card_statement', 'payslip', 'withholding_tax', 'transfer_slip', 'other'].map((t) => [t, { train: [mix(...before(t))], check: R8.LAYOUTS[t] && R8.LAYOUTS[t].check }])),
};
for (const [t, set] of Object.entries(LAYOUTS)) { // the watermark is part of the sheet, so render.js needs no other step
  const wrap = (f) => (x) => { const html = f(x); x.kind = f.bill || x.kind || billKind(t, html); return marked(x, html); };
  set.train = set.train.map(wrap); if (set.check) set.check = wrap(set.check);
}
// Images per class: [train, val, test, test_unseen_layout, check]
const TRAIN = { invoice: 1300, receipt: 700, tax_invoice: 450, passbook: 350, cheque: 250, bank_statement: 400, credit_card_statement: 400, payslip: 300, withholding_tax: 300, transfer_slip: 300, other: 250 };
const COUNTS = Object.fromEntries(Object.keys(LAYOUTS).map((k) => [k, [TRAIN[k], 20, 40, 0, LAYOUTS[k].check ? 40 : 0]]));
const TITLES = { ...R8.TITLES, invoice: [...KIND.power.bill, ...KIND.water.bill, ['ใบแจ้งหนี้', 'INVOICE']], receipt: [...KIND.power.paid, ...KIND.water.paid] };

module.exports = { LAYOUTS, COUNTS, TITLES, billKind, marked };
