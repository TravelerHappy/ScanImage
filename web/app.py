"""เว็บ ScanImage: รับรูป 1 รูป แล้วตอบว่าเป็นเอกสารการเงินประเภทไหน

เรื่องความเป็นส่วนตัว: รูปอยู่ในหน่วยความจำเท่านั้น เว็บรับเนื้อรูปตรง ๆ
แทนฟอร์มอัปโหลดปกติ เพราะฟอร์มปกติจะพักไฟล์ใหญ่ไว้บนดิสก์ชั่วคราว
"""
import io
import logging
import time
import warnings
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageOps
from starlette.concurrency import run_in_threadpool

from predictor import CLASSES, ask_all, load_models

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 60_000_000  # กันรูปที่ไฟล์เล็กแต่ขยายแล้วกินหน่วยความจำมาก
STATIC = Path(__file__).parent / "static"

log = logging.getLogger("scanimage")
app = FastAPI(title="ScanImage", docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=STATIC), name="static")
models = load_models()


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
            if image.width * image.height > MAX_PIXELS:
                raise BadImage("รูปมีความละเอียดสูงเกินไป ลองย่อรูปแล้วเลือกใหม่")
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


def classify(model, data: bytes) -> dict:
    image = open_image(data)
    start = time.perf_counter()
    probabilities, level, bill = ask_all(models, model, image)
    elapsed = time.perf_counter() - start
    order = sorted(range(len(CLASSES)), key=lambda i: -probabilities[i])
    return {
        "model": model.id,
        "model_name": model.name,
        "milliseconds": max(1, round(elapsed * 1000)),
        "level": level,
        "bill": bill,
        "predictions": [{**CLASSES[i], "probability": float(probabilities[i])} for i in order],
    }


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse({"error": message}, status_code=status)


@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")


@app.get("/api/models")
def list_models():
    return {
        "max_bytes": MAX_BYTES,
        "classes": CLASSES,
        "models": [
            {"id": m.id, "name": m.name, "summary": m.summary, "ready": m.ready,
             "accuracy": m.accuracy, "unseen_accuracy": m.unseen_accuracy}
            for m in models.values()
        ],
    }


@app.post("/api/predict")
async def predict(request: Request, model: str):
    chosen = models.get(model)
    if chosen is None:
        return error(404, "ไม่มีโมเดลนี้")
    if not chosen.ready:
        return error(503, "โมเดลนี้ยังไม่พร้อมใช้ เลือกโมเดลอื่นก่อน")

    data = bytearray()
    async for chunk in request.stream():
        data += chunk
        if len(data) > MAX_BYTES:
            return error(413, "รูปใหญ่เกิน 10 MB ลองย่อรูปแล้วเลือกใหม่")
    if not data:
        return error(400, "ยังไม่ได้เลือกรูป")

    try:
        return await run_in_threadpool(classify, chosen, bytes(data))
    except BadImage as problem:
        return error(400, str(problem))
    except Exception as problem:
        log.error("ตรวจรูปไม่สำเร็จ โมเดล %s ชนิดปัญหา %s", chosen.id, type(problem).__name__)
        return error(500, "ระบบมีปัญหา ลองใหม่อีกครั้ง")


if __name__ == "__main__":
    import uvicorn

    # 127.0.0.1 คือเปิดได้จากเครื่องนี้เท่านั้น
    uvicorn.run(app, host="127.0.0.1", port=8000)
