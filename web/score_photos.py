"""ให้คะแนนภาพถ่ายเอกสารบนเครื่องนี้ ภาพไม่ออกจากเครื่อง และรายงานไม่มีชื่อไฟล์หรือเนื้อหาของภาพ

ใช้: python web/score_photos.py [โฟลเดอร์]   ถ้าไม่ใส่จะใช้ real-photos/photo-test
ในโฟลเดอร์ต้องมีโฟลเดอร์ย่อยตามประเภท เช่น 03_invoice หรือ invoice ชื่อโฟลเดอร์ย่อยคือคำตอบที่ถูก
ภาพทุกภาพผ่านขั้นตอนเดียวกับที่เว็บใช้ รายงานเป็นไฟล์ HTML ใน real-photos/scores ซึ่ง .gitignore กันไว้แล้ว
"""
import io
import re
import sys
import webbrowser
from datetime import datetime
from html import escape
from pathlib import Path

from app import BadImage, models as site_models, open_image
from predictor import CLASSES, OTHER, ROOT, level

PHOTOS = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
IDS = [c["id"] for c in CLASSES]
NAMES = [c["th"] for c in CLASSES] + ["เอกสารอื่น"]


def class_of(folder_name):
    """03_invoice หรือ invoice ได้ตำแหน่งของ invoice ถ้าไม่ใช่ชื่อประเภทได้ None"""
    name = re.sub(r"^\d+[ _-]*", "", folder_name.strip().lower())
    return IDS.index(name) if name in IDS else None


def find_photos(folder):
    """[(ตำแหน่งประเภท, ลำดับในโฟลเดอร์, ไฟล์)] เรียงตามประเภทแล้วตามชื่อไฟล์"""
    found = {}
    for sub in sorted(p for p in Path(folder).iterdir() if p.is_dir()):
        kind = class_of(sub.name)
        if kind is not None:
            found.setdefault(kind, []).extend(sorted(f for f in sub.rglob("*") if f.suffix.lower() in PHOTOS))
    return [(kind, n, f) for kind in sorted(found) for n, f in enumerate(found[kind], 1)]


def read(file):
    """เปิดภาพแบบเดียวกับเว็บ ภาพ HEIC จาก iPhone แปลงเป็น JPEG ในหน่วยความจำก่อน เพราะเว็บยังไม่รับ HEIC"""
    data = file.read_bytes()
    if file.suffix.lower() in (".heic", ".heif"):
        try:
            import pillow_heif
            out = io.BytesIO()
            pillow_heif.open_heif(io.BytesIO(data)).to_pillow().convert("RGB").save(out, "JPEG", quality=95)
        except Exception:
            raise BadImage("เปิดภาพ HEIC ไม่ได้") from None
        data = out.getvalue()
    return open_image(data)


def ask(models, image):
    """คำตอบของทุกโมเดลสำหรับภาพเดียว {ชื่อโมเดล: (ตำแหน่งคำตอบ, ความมั่นใจ, ระดับที่เว็บจะแสดง)}"""
    prepared = next(iter(models.values())).classifier.prepare(image)
    answers = {name: m.classifier.answer(*prepared) for name, m in models.items()}
    tops = {name: max(range(len(a)), key=lambda i: a[i]) for name, a in answers.items()}
    return {name: (tops[name], float(answers[name][tops[name]]), level(answers, name, m.threshold)) for name, m in models.items()}


def score(models, photos, say=print):
    """[(ตำแหน่งประเภท, ลำดับ, คำตอบจาก ask หรือ None ถ้าเปิดภาพไม่ได้)]"""
    rows = []
    for i, (kind, n, file) in enumerate(photos, 1):
        try:
            result = ask(models, read(file))
        except BadImage:
            result = None
        say(f"{i}/{len(photos)}  {file.parent.name}/{file.name}{'' if result else '  CANNOT OPEN'}")
        rows.append((kind, n, result))
    return rows


def share(part, whole):
    return f"{part}/{whole} ({100 * part / whole:.0f}%)" if whole else "-"


def tables(models, rows):
    """ตารางในรายงาน [(หัวข้อ, หัวตาราง, แถว)]"""
    done = [r for r in rows if r[2]]
    overall = [[m.name, share(sum(r[2][name][0] == r[0] for r in done), len(done)),
                share(sum(r[2][name][2] == "unknown" for r in done), len(done)),
                share(sum(r[2][name][0] != r[0] and r[2][name][2] != "unknown" for r in done), len(done))]
               for name, m in models.items()]
    kinds = sorted({r[0] for r in done})
    by_type = [[NAMES[k], *(share(sum(r[2][name][0] == k for r in done if r[0] == k), sum(r[0] == k for r in done)) for name in models)] for k in kinds]

    def cell(kind, answer):
        top, sure, shown = answer
        return f"{'ถูก' if top == kind else 'ผิด'}: {NAMES[top]} {100 * sure:.0f}%{' [ไม่รู้จัก]' if shown == 'unknown' else ''}"
    photos = [[f"{kind + 1:02d} ภาพที่ {n}", NAMES[kind], *([cell(kind, result[name]) for name in models] if result else ["เปิดภาพไม่ได้"] * len(models))] for kind, n, result in rows]
    names = [m.name for m in models.values()]
    return [("ภาพรวม", ["โมเดล", "ตอบถูก", "ขึ้นว่าไม่รู้จัก", "ผิดโดยไม่ขึ้นว่าไม่รู้จัก"], overall),
            ("ตอบถูกแยกตามประเภท", ["ประเภท", *names], by_type),
            ("ทุกภาพ", ["ภาพ", "ประเภทที่ถูก", *names], photos)]


PAGE = """<!doctype html><html lang="th"><meta charset="utf-8"><title>คะแนนภาพถ่าย</title>
<style>body{font:16px/1.6 Sarabun,"Leelawadee UI",Tahoma,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#222}
table{border-collapse:collapse;width:100%;margin-bottom:2rem}th,td{border:1px solid #ccc;padding:.35rem .6rem;text-align:left}th{background:#f1f3f6}
td:first-child{white-space:nowrap}.bad{background:#fdecea}textarea{width:100%;height:9rem}button{font:inherit;padding:.5rem 1.2rem}</style>
<h1>คะแนนภาพถ่าย</h1><p>HEAD</p>
<p><button onclick="t.select();document.execCommand('copy');this.textContent='คัดลอกแล้ว'">คัดลอกผลเพื่อส่งในแชท</button></p>BODY
<h2>ข้อความที่จะคัดลอก</h2><textarea id="t" readonly>TEXT</textarea></html>"""


def report(models, rows, now):
    """คืน (HTML, ข้อความล้วน) ไม่มีชื่อไฟล์และไม่มีภาพ"""
    lost = sum(r[2] is None for r in rows)
    head = f"วัดเมื่อ {now:%d/%m/%Y %H:%M} จาก {len(rows) - lost} ภาพ" + (f" เปิดไม่ได้ {lost} ภาพ" if lost else "")
    parts, text = [], [head]
    for title, columns, lines in tables(models, rows):
        body = "".join("<tr>" + "".join(f"<td{' class=bad' if str(c).startswith('ผิด:') else ''}>{escape(str(c))}</td>" for c in line) + "</tr>" for line in lines)
        parts.append(f"<h2>{title}</h2><table><tr>{''.join(f'<th>{escape(c)}</th>' for c in columns)}</tr>{body}</table>")
        text += ["", title, " | ".join(columns), *(" | ".join(map(str, line)) for line in lines)]
    text = "\n".join(text)
    return PAGE.replace("HEAD", head).replace("BODY", "".join(parts)).replace("TEXT", escape(text)), text


def main(argv):
    folder = Path(argv[1]) if len(argv) > 1 else ROOT / "real-photos" / "photo-test"
    if not folder.is_dir():
        print(f"Folder not found: {folder}")
        return 1
    photos = find_photos(folder)
    if not photos:
        print(f"No photos found in {folder}\nPut them in the folder of their type, for example 03_invoice.")
        return 1
    models = {name: m for name, m in site_models.items() if m.ready}
    if len(models) < len(site_models):
        print("Some models could not be loaded, so the scores would be wrong. See the messages above.")
        return 1
    page, _ = report(models, score(models, photos), datetime.now())
    out = ROOT / "real-photos" / "scores" / f"score-{datetime.now():%Y%m%d-%H%M%S}.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    print(f"\nDone. Report: {out}")
    webbrowser.open(out.as_uri())
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # ชื่อไฟล์ภาษาไทยไม่ทำให้โปรแกรมหยุดบนหน้าต่างที่แสดงภาษาไทยไม่ได้
    sys.exit(main(sys.argv))
