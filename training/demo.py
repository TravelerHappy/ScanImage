"""ลองรันการเทรนทุกขั้นด้วยภาพชุดเล็ก (ราว 700 ภาพ) เพื่อดูว่าเครื่องพร้อมและทุกคำสั่งทำงานต่อกันได้ ก่อนเทรนชุดเต็มที่ใช้หลายชั่วโมง
ใช้: python demo.py [โฟลเดอร์ทำงาน]   ถ้าไม่ระบุจะใช้โฟลเดอร์ demo
ต้องมี Node.js, `npm install playwright && npx playwright install chromium` ใน dataset/generator และ `pip install -r requirements.txt`
โมเดลที่ได้อ่านเอกสารยังไม่แม่น เพราะเรียนน้อยมาก และไม่ทับโมเดลที่เว็บใช้ ทุกอย่างอยู่ในโฟลเดอร์ทำงาน ลบทิ้งได้"""
import csv
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
GENERATOR = HERE.parent / "dataset" / "generator"


def run(folder, *command):
    print(">", *command, flush=True)
    t = time.time()
    subprocess.run([str(c) for c in command], cwd=folder, check=True)
    print(f"  {time.time() - t:.0f} วินาที", flush=True)


def main(work="demo"):
    work = Path(work).resolve()
    clean, data, again, titles, prep, runs, models = (work / n for n in ("clean", "images", "second-photos", "titles", "prep", "runs", "models"))
    if clean.exists():
        sys.exit(f"มีโฟลเดอร์ {clean} อยู่แล้ว ลบ {work} ก่อน หรือใส่ชื่อโฟลเดอร์อื่นต่อท้ายคำสั่ง")
    models.mkdir(parents=True)
    node, py = (lambda *a: run(GENERATOR, "node", *a)), (lambda *a: run(HERE, sys.executable, *a))
    node("render.js", clean, "--train", 40, "--other", 8)
    node("render.js", clean, "--train", 40, "--other", 8, "--round", 5, "--types", "other")
    node("render.js", clean, "--train", 40, "--other", 8, "--round", 9, "--types", "invoice,receipt", "--check", 0)  # บิลค่าน้ำค่าไฟ
    run(GENERATOR, sys.executable, "effects.py", clean, data)
    run(GENERATOR, sys.executable, "effects.py", clean, again, "--again")
    (data / "kinds.csv").write_bytes((clean / "kinds.csv").read_bytes())
    node("describe.js", data / "info.csv")
    node("titles.js", titles, "--n", 600)
    node("titles.js", titles, "--n", 300, "--round", 5)
    py("train_finder.py", clean, prep, runs, 3)
    py("export_onnx.py", runs, models)
    py("prepare.py", data, prep, again)
    py("prepare_lines.py", titles, prep)
    py("train_classic.py", prep, runs)
    py("pack.py", runs, models)
    py("train_reader.py", prep, runs, 4)
    py("train_vit.py", prep, runs, "--epochs", 6)
    py("train_orient.py", data, prep, runs, 3)
    py("train_bill.py", data, prep, runs)
    py("export_onnx.py", runs, models)
    py("evaluate.py", data, models, work / "results")
    with open(data / "labels.csv", newline="") as fh:
        first = next(r for r in csv.DictReader(fh) if r["split"] == "test")
    py("predict.py", models, data / first["file"])
    print("ครบทุกขั้นแล้ว เครื่องนี้พร้อมเทรนชุดเต็มตาม training/README.md")


if __name__ == "__main__":
    main(*sys.argv[1:2])
