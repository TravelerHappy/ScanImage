"""เว็บ ScanImage: รับรูป 1 รูป แล้วตอบว่าเป็นเอกสารการเงินประเภทไหน

เรื่องความเป็นส่วนตัว: รูปอยู่ในหน่วยความจำเท่านั้น เว็บรับเนื้อรูปตรง ๆ
แทนฟอร์มอัปโหลดปกติ เพราะฟอร์มปกติจะพักไฟล์ใหญ่ไว้บนดิสก์ชั่วคราว
ที่อยู่ของผู้ใช้ (IP) ไม่ถูกเขียนลง log ใช้นับจำนวนครั้งในหน่วยความจำเท่านั้น (limits.py)

เปิดได้ 2 แบบ: บนเครื่องตัวเองด้วย start-web.bat หรือบน Vercel ซึ่งส่งไฟล์ใน public/ ให้เอง และเรียกไฟล์นี้เฉพาะ /api/
"""
import io
import logging
import os
import sys
import time
import warnings
from pathlib import Path

import anyio
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps

ON_VERCEL = "VERCEL" in os.environ
if ON_VERCEL:  # มี 1 คอร์และโควตาเวลา CPU ต่อเดือน การแบ่งงานหลายเธรดใช้ CPU เพิ่มเกือบเท่าตัวโดยไม่เร็วขึ้น ต้องตั้งก่อนโหลด numpy
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")

import cv2  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))  # บน Vercel ไฟล์นี้ถูกเรียกจากโฟลเดอร์นอก
from limits import Visits  # noqa: E402
from predictor import CLASSES, ask_all, load_models, why_unknown  # noqa: E402

if ON_VERCEL:
    cv2.setNumThreads(1)

MAX_BYTES = 10 * 1024 * 1024  # ไฟล์ที่ผู้ใช้เลือกได้
SEND_BYTES = 4_000_000  # ไฟล์ที่ส่งมาถึงเว็บได้ Vercel รับไม่เกิน 4.5 MB รูปที่ใหญ่กว่านี้หน้าเว็บจะย่อก่อนส่ง
MAX_PIXELS = 60_000_000  # กันรูปที่ไฟล์เล็กแต่ขยายแล้วกินหน่วยความจำมาก
LEAST_SIDE = 200  # ด้านยาวของรูปสั้นกว่านี้ ตัวหนังสือบนเอกสารอ่านไม่ออกแล้ว
MOST_LONG = 12  # รูปที่ยาวเป็นแถบเกินกี่เท่าของความกว้าง เมื่อย่อแล้วจะไม่เหลืออะไรให้อ่าน
KEEP_PIXELS = 16_000_000  # รูปละเอียดกว่านี้ถูกย่อทันทีที่เปิด รูปจากกล้องมือถือทั่วไป (12 ล้านจุด) ไม่ถูกย่อ
MOST_INSIDE = 8  # จำนวนรูปที่รับไว้พร้อมกัน รวมรูปที่กำลังตรวจ เกินนี้ให้รอแล้วลองใหม่
PUBLIC = Path(__file__).parent.parent / "public"

log = logging.getLogger("scanimage")
app = FastAPI(title="ScanImage", docs_url=None, redoc_url=None, openapi_url=None)
models = load_models()
visits = Visits(most=40, seconds=600)
one_at_a_time = anyio.CapacityLimiter(1)  # ตรวจทีละรูป รูปอื่นรอคิว หน่วยความจำจึงไม่พุ่ง
inside = 0


class BadImage(Exception):
    """รูปใช้ไม่ได้ ข้อความในนี้แสดงให้ผู้ใช้เห็น"""


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store" if request.url.path.startswith("/api/") else "no-cache"
    return response


def open_image(data: bytes) -> Image.Image:
    """แปลงข้อมูลที่อัปโหลดเป็นรูป RGB ที่ตั้งตรงแล้ว"""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            image = Image.open(io.BytesIO(data), formats=["JPEG", "PNG", "WEBP"])
            pixels = image.width * image.height
            if pixels > MAX_PIXELS:
                raise BadImage("รูปมีความละเอียดสูงเกินไป ลองย่อรูปแล้วเลือกใหม่")
            short, long = sorted(image.size)
            if long < LEAST_SIDE:
                raise BadImage(f"รูปเล็กเกินไป ({image.width}×{image.height} จุด) ตัวหนังสืออ่านไม่ออก ลองใช้รูปต้นฉบับหรือถ่ายใหม่")
            if long > MOST_LONG * short:
                raise BadImage("รูปยาวหรือแคบเกินไป ลองตัดให้เหลือเฉพาะช่วงที่เห็นชื่อเอกสารแล้วเลือกใหม่")
            if image.mode.startswith("I"):  # PNG ขาวดำ 16 บิตจากเครื่องสแกน ถ้าแปลงตรง ๆ จะกลายเป็นสีขาวทั้งรูป
                image = Image.fromarray((np.asarray(image) >> 8).astype(np.uint8))
            if pixels > KEEP_PIXELS:
                k = (KEEP_PIXELS / pixels) ** 0.5
                small = max(1, int(image.width * k)), max(1, int(image.height * k))
                image.draft("RGB", (image.width // 2, image.height // 2))  # JPEG เปิดที่ครึ่งขนาดได้เลยโดยไม่ต้องขยายเต็มก่อน
                if image.mode == "P":
                    image = image.convert("RGBA")
                image.thumbnail(small)
            image = ImageOps.exif_transpose(image)
            if image.has_transparency_data:
                image = image.convert("RGBA")
                paper = Image.new("RGBA", image.size, "white")
                image = Image.alpha_composite(paper, image)
            return image.convert("RGB")
    except BadImage:
        raise
    except Exception:
        # ไม่ส่งรายละเอียดต่อ เพื่อไม่ให้เนื้อหาของรูปหลุดไปใน log
        raise BadImage("เปิดรูปนี้ไม่ได้ ไฟล์อาจเสีย หรือไม่ใช่ JPG, PNG หรือ WebP") from None


def classify(data: bytes) -> dict:
    """คำตอบของทุกโมเดล หน้าเว็บแสดงเฉพาะโมเดลที่เลือก เปลี่ยนโมเดลแล้วจึงไม่ต้องส่งรูปเดิมมาตรวจซ้ำ"""
    image = open_image(data)
    start = time.perf_counter()
    answers = ask_all(models, image)
    elapsed = time.perf_counter() - start

    every = {name: a[0] for name, a in answers.items()}

    def tell(name, probabilities, level, bill):
        order = sorted(range(len(CLASSES)), key=lambda i: -probabilities[i])
        return {
            "model_name": models[name].name,
            "level": level,
            "why": why_unknown(every, name, models[name].threshold) if level == "unknown" else None,
            "bill": bill,
            "predictions": [{**CLASSES[i], "probability": float(probabilities[i])} for i in order],
        }
    return {"milliseconds": max(1, round(elapsed * 1000)), "answers": {name: tell(name, *a) for name, a in answers.items()}}


def visitor(request: Request) -> str:
    """ที่อยู่ของผู้ใช้ บน Vercel อยู่ใน x-forwarded-for ซึ่ง Vercel เขียนทับเอง ผู้ใช้จึงปลอมไม่ได้"""
    if ON_VERCEL:
        return request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return request.client.host if request.client else ""


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


@app.get("/api/models")
def list_models():
    return {
        "max_bytes": MAX_BYTES,
        "send_bytes": SEND_BYTES,
        "send_pixels": KEEP_PIXELS,
        "classes": CLASSES,
        "models": [
            {"id": m.id, "name": m.name, "summary": m.summary, "ready": m.ready,
             "accuracy": m.accuracy, "unseen_accuracy": m.unseen_accuracy}
            for m in models.values()
        ],
    }


@app.post("/api/predict")
async def predict(request: Request):
    global inside
    if not any(m.ready for m in models.values()):
        return error(503, "ยังไม่มีโมเดลที่พร้อมใช้")
    if inside >= MOST_INSIDE:
        return error(503, "ตอนนี้มีคนใช้หลายคน รอสักครู่แล้วกดตรวจอีกครั้ง")
    if not visits.allow(visitor(request)):
        return error(429, "ตรวจหลายรูปติดกันเกินไป พักสัก 10 นาทีแล้วลองใหม่")
    inside += 1
    try:
        data = bytearray()
        async for chunk in request.stream():
            data += chunk
            if len(data) > SEND_BYTES:
                return error(413, "รูปใหญ่เกินไป ลองย่อรูปแล้วเลือกใหม่")
        if not data:
            return error(400, "ยังไม่ได้เลือกรูป")
        return await anyio.to_thread.run_sync(classify, bytes(data), limiter=one_at_a_time)
    except BadImage as problem:
        return error(400, str(problem))
    except Exception as problem:
        log.error("ตรวจรูปไม่สำเร็จ ชนิดปัญหา %s", type(problem).__name__)
        return error(500, "ระบบมีปัญหา ลองใหม่อีกครั้ง")
    finally:
        inside -= 1


if PUBLIC.is_dir():  # บน Vercel ไม่มีโฟลเดอร์นี้ เพราะ Vercel ส่งหน้าเว็บให้เอง
    app.mount("/", StaticFiles(directory=PUBLIC, html=True), name="public")

if __name__ == "__main__":
    import threading
    import webbrowser

    import uvicorn

    if "--open" in sys.argv:  # ถึงบรรทัดนี้โมเดลโหลดเสร็จแล้ว รออีก 1 วินาทีให้เว็บเริ่มรับ แล้วจึงเปิดเบราว์เซอร์
        threading.Timer(1, webbrowser.open, ["http://127.0.0.1:8000"]).start()
    # 127.0.0.1 คือเปิดได้จากเครื่องนี้เท่านั้น ส่วน access_log ปิดไว้เพราะเก็บ IP ของผู้ใช้
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False)
