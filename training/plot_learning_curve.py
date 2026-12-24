"""วาดกราฟ learning curve เป็นไฟล์ SVG จาก learning_curve.csv
ใช้: python plot_learning_curve.py <learning_curve.csv> <ไฟล์ผลลัพธ์ .svg>"""
import csv
import sys

NAMES = {"vit": ("ViT", "#257de0"), "svm_hog": ("SVM + HOG", "#f47230"), "rf_hog": ("Random Forest + HOG", "#00b894")}
PANELS = {"test": "ชุดทดสอบปกติ", "test_unseen_layout": "หน้าตาเอกสารที่ไม่เคยเห็น"}
IMAGES = 12000
W, H, LEFT, TOP, PLOT_W, PLOT_H, STEP = 1080, 500, 64, 118, 400, 300, 510
LOW, HIGH, GOAL = 40, 100, 90
INK, SOFT, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"


def text(x, y, s, size=14, color=SOFT, anchor="start", weight=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'


def main(source, target):
    with open(source, newline="") as fh:
        value = {(r["model"], int(r["train_share_percent"]), r["split"]): 100 * float(r["accuracy"]) for r in csv.DictReader(fh)}
    shares = sorted({k[1] for k in value})
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Sarabun, \'Noto Sans Thai\', Tahoma, sans-serif">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           text(LEFT - 40, 34, "ภาพเทรนมากขึ้นช่วยให้แม่นขึ้นแค่ไหน", 20, INK, weight=700)]
    x = LEFT - 40
    for name, color in NAMES.values():  # คำอธิบายสี
        out += [f'<line x1="{x}" x2="{x + 22}" y1="60" y2="60" stroke="{color}" stroke-width="2"/><circle cx="{x + 11}" cy="60" r="4.5" fill="{color}"/>', text(x + 30, 65, name, 14, INK)]
        x += 60 + 8.2 * len(name)
    for p, (split, title) in enumerate(PANELS.items()):
        x0 = LEFT + p * STEP
        px = lambda share: x0 + 20 + (PLOT_W - 40) * share / 100
        py = lambda v: TOP + PLOT_H * (HIGH - v) / (HIGH - LOW)
        out.append(text(x0, TOP - 14, title, 15, INK, weight=700))
        for v in range(LOW, HIGH + 1, 20):
            out += [f'<line x1="{x0}" x2="{x0 + PLOT_W}" y1="{py(v):.1f}" y2="{py(v):.1f}" stroke="{GRID}"/>', text(x0 - 8, py(v) + 5, f"{v}%", 13, anchor="end")]
        out += [f'<line x1="{x0}" x2="{x0 + PLOT_W}" y1="{py(GOAL):.1f}" y2="{py(GOAL):.1f}" stroke="{SOFT}" stroke-width="1.5" stroke-dasharray="6 4"/>', text(x0 + 4, py(GOAL) - 6, "เป้า 90%", 13)]
        for s in shares:
            out += [text(px(s), TOP + PLOT_H + 22, f"{s}%", 13, anchor="middle"), text(px(s), TOP + PLOT_H + 40, f"{IMAGES * s // 100:,} ภาพ", 12, anchor="middle")]
        for m, (_, color) in NAMES.items():
            pts = [(px(s), py(value[m, s, split])) for s in shares]
            out.append(f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}" fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
            out += [f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4.5" fill="{color}" stroke="#fff" stroke-width="2"/>' for a, b in pts]
            out.append(text(pts[-1][0] + 10, pts[-1][1] + 5, f"{value[m, shares[-1], split]:.1f}%", 14, INK))
    out += [text(LEFT - 40, H - 14, "แกนนอนคือสัดส่วนของภาพเทรนที่ใช้ แกนตั้งคือความแม่นยำกับภาพ 1,000 ภาพที่ไม่ได้ใช้เทรน แกนตั้งเริ่มที่ 40%", 13), "</svg>"]
    with open(target, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out))


if __name__ == "__main__":
    main(*sys.argv[1:3])
