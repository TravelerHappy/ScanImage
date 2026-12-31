"use strict";

const $ = (id) => document.getElementById(id);
const state = { file: null, url: null, answers: null, maxBytes: 10 * 1024 * 1024, sendBytes: 4e6, sendPixels: 16e6, busy: null };

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function chosenModel() {
  return document.querySelector('input[name="model"]:checked');
}

function updateButton() {
  const ready = state.file && chosenModel() && !state.busy;
  $("go").disabled = !ready;
  $("go").textContent = state.busy ? "กำลังตรวจ" : "ตรวจเอกสาร";
  let why = "";
  if (!document.querySelector('input[name="model"]:enabled')) why = "ยังไม่มีโมเดลที่พร้อมใช้";
  else if (!state.file) why = "เลือกรูปก่อน แล้วจึงกดตรวจ";
  $("why").textContent = why;
}

function hideResult() {
  $("result").hidden = true;
  $("result").replaceChildren();
}

function showError(message) {
  $("result").replaceChildren(el("p", message, "error"));
  $("result").hidden = false;
}

function clearFile() {
  if (state.busy) state.busy.abort();
  if (state.url) URL.revokeObjectURL(state.url);
  state.file = state.url = state.answers = null;
  $("file").value = "";
  $("preview").hidden = true;
  $("preview").removeAttribute("src");
  $("empty").hidden = false;
  $("clear").hidden = true;
  $("drop").classList.remove("filled");
  hideResult();
  updateButton();
}

function setFile(file) {
  clearFile();
  if (!file) return;
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
    showError("ไฟล์นี้ไม่ใช่รูป JPG, PNG หรือ WebP ถ้าเป็น PDF ให้ถ่ายภาพหน้าจอแล้วอัปโหลดแทน");
    return;
  }
  if (file.size > state.maxBytes) {
    showError("รูปใหญ่เกิน 10 MB ลองย่อรูปแล้วเลือกใหม่");
    return;
  }
  state.file = file;
  state.url = URL.createObjectURL(file);
  $("preview").src = state.url;
  $("preview").hidden = false;
  $("empty").hidden = true;
  $("clear").hidden = false;
  $("drop").classList.add("filled");
  updateButton();
}

function percent(p) {
  if (p > 0 && p < 0.01) return "น้อยกว่า 1%";
  if (p > 0.99 && p < 1) return "มากกว่า 99%";
  return Math.round(p * 100) + "%";
}

// รูปที่ใหญ่เกินกว่าที่เว็บรับได้ จะถูกย่อในเครื่องของผู้ใช้ก่อนส่ง
async function toSend(file) {
  if (file.size <= state.sendBytes) return file;
  const image = $("preview");
  await image.decode();
  const canvas = document.createElement("canvas");
  let scale = Math.min(1, Math.sqrt(state.sendPixels / (image.naturalWidth * image.naturalHeight)));
  for (const quality of [0.92, 0.85, 0.85, 0.8, 0.8]) {
    canvas.width = Math.floor(image.naturalWidth * scale);
    canvas.height = Math.floor(image.naturalHeight * scale);
    const pen = canvas.getContext("2d");
    pen.fillStyle = "white"; // ส่วนที่โปร่งใสเป็นกระดาษขาว
    pen.fillRect(0, 0, canvas.width, canvas.height);
    pen.drawImage(image, 0, 0, canvas.width, canvas.height);
    const small = await new Promise((done) => canvas.toBlob(done, "image/jpeg", quality));
    if (small && small.size <= state.sendBytes) return small;
    if (quality < 0.9) scale *= 0.8;
  }
  throw new Error();
}

// เหตุผลที่ตอบว่าไม่รู้จัก ชื่อตรงกับ why_unknown ใน web/predictor.py
const WHY = {
  other: "อาจไม่ใช่เอกสารใน 10 ประเภทที่เว็บนี้รู้จัก",
  low: "โมเดลมั่นใจไม่พอ ลองถ่ายให้เห็นชื่อเอกสารชัด ๆ ถ้ายังไม่รู้จัก อาจไม่ใช่เอกสารใน 10 ประเภท",
  alone: "มีโมเดลอื่นตอบไม่ตรงกับคำตอบนี้ ควรตรวจด้วยตาอีกครั้ง",
};
const GUESS = 0.25; // เมื่อไม่รู้จักเอกสาร จะบอกประเภทที่ใกล้เคียงก็ต่อเมื่อโมเดลมั่นใจตั้งแต่ค่านี้ขึ้นไป

function showResult(data) {
  const box = $("result");
  const parts = [];
  const unknown = data.level === "unknown";
  const guess = !unknown || data.predictions[0].probability >= GUESS;
  if (unknown) parts.push(el("p", `ไม่รู้จักเอกสารนี้แน่ชัด ${WHY[data.why] || "ควรตรวจด้วยตาอีกครั้ง"}`, "flag"));
  if (guess) {
    parts.push(el("p", unknown ? "ใกล้เคียงที่สุดคือ" : "เอกสารนี้น่าจะเป็น", "muted"));
    const more = (language) => data.predictions[0][language] + (data.bill ? ` (${data.bill[language]})` : ""); // เช่น ใบแจ้งหนี้ (บิลค่าไฟฟ้า)
    parts.push(el("p", more("th"), "answer"));
    parts.push(el("p", more("en"), "muted"));
  } else parts.push(el("p", "ไม่มีประเภทไหนใกล้เคียงพอที่จะบอกได้", "muted"));
  if (data.level === "unsure") parts.push(el("p", "มีโมเดลอื่นที่ตอบต่างจากนี้", "muted"));

  const list = el("ul", undefined, "bars");
  for (const item of data.predictions.slice(0, 3)) {
    const row = el("li");
    const bar = el("i");
    bar.style.setProperty("--p", item.probability * 100 + "%");
    row.append(el("span", item.th), el("b", percent(item.probability)), bar);
    list.append(row);
  }
  if (guess) parts.push(list);
  parts.push(el("p", `ตรวจด้วย ${data.model_name} ใช้เวลา ${data.milliseconds} มิลลิวินาที รวมทุกโมเดล เปอร์เซ็นต์คือความมั่นใจของโมเดล ไม่ใช่โอกาสที่จะถูก และเทียบข้ามโมเดลไม่ได้`, "muted"));
  box.replaceChildren(...parts);
  box.hidden = false;
  box.focus({ preventScroll: true });
  box.scrollIntoView({ block: "nearest" });
}

function showChosen() {
  showResult({ milliseconds: state.answers.milliseconds, ...state.answers.answers[chosenModel().value] });
}

async function loadModels() {
  const response = await fetch("/api/models");
  if (!response.ok) throw new Error();
  const data = await response.json();
  state.maxBytes = data.max_bytes;
  state.sendBytes = data.send_bytes;
  state.sendPixels = data.send_pixels;

  $("models").replaceChildren(...data.models.map((model) => {
    const label = el("label", undefined, "model");
    const input = el("input");
    input.type = "radio";
    input.name = "model";
    input.value = model.id;
    input.disabled = !model.ready;
    input.addEventListener("change", () => {
      hideResult(); // ผลเดิมเป็นของโมเดลก่อนหน้า ถ้ากำลังตรวจอยู่ ผลที่ได้จะแสดงตามโมเดลที่เลือกล่าสุด
      updateButton();
    });
    const notes = [model.ready ? model.summary : "ยังไม่พร้อมใช้ เพราะโหลดไฟล์โมเดลไม่ได้"];
    if (model.ready && model.accuracy !== null) {
      notes.push(`ภาพจำลองแบบที่เคยเรียน ถูก ${Math.round(model.accuracy * 100)}% แบบที่ไม่เคยเห็น ถูก ${Math.round(model.unseen_accuracy * 100)}%`);
    }
    label.append(input, el("strong", model.name), ...notes.map((note) => el("small", note)));
    return label;
  }));
  const first = document.querySelector('input[name="model"]:enabled');
  if (first) first.checked = true;

  $("classes").replaceChildren(...data.classes.map((c) => {
    const row = el("li", c.th);
    row.append(el("small", c.en));
    return row;
  }));
  updateButton();
}

$("file").addEventListener("change", (event) => setFile(event.target.files[0]));
$("clear").addEventListener("click", () => { clearFile(); $("file").focus(); });

for (const name of ["dragenter", "dragover"]) {
  $("drop").addEventListener(name, (event) => { event.preventDefault(); $("drop").classList.add("over"); });
}
for (const name of ["dragleave", "drop"]) {
  $("drop").addEventListener(name, () => $("drop").classList.remove("over"));
}
$("drop").addEventListener("drop", (event) => { event.preventDefault(); setFile(event.dataTransfer.files[0]); });
// วางรูปพลาดกรอบแล้วเบราว์เซอร์จะไม่เปิดรูปแทนหน้าเว็บ
for (const name of ["dragover", "drop"]) window.addEventListener(name, (event) => event.preventDefault());

$("form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!state.file || !chosenModel() || state.busy) return;
  hideResult();
  if (state.answers) { // รูปนี้ทุกโมเดลตรวจไว้แล้วตั้งแต่ครั้งแรก
    showChosen();
    return;
  }
  const controller = new AbortController();
  state.busy = controller;
  updateButton();
  try {
    let body;
    try {
      body = await toSend(state.file);
    } catch {
      if (!controller.signal.aborted) showError("เปิดรูปนี้ไม่ได้ ไฟล์อาจเสีย ลองใช้รูปอื่น");
      return;
    }
    // ส่งเฉพาะเนื้อรูป ไม่ส่งชื่อไฟล์ เพราะชื่อไฟล์อาจมีข้อมูลส่วนตัว
    const response = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/octet-stream" },
      body,
      signal: controller.signal,
    });
    const data = await response.json().catch((problem) => { if (controller.signal.aborted) throw problem; return {}; });
    if (response.ok && data.answers) {
      state.answers = data;
      showChosen();
    } else showError(data.error || "ระบบมีปัญหา ลองใหม่อีกครั้ง");
  } catch (error) {
    if (error.name !== "AbortError") showError("ติดต่อระบบไม่ได้ ตรวจอินเทอร์เน็ตแล้วลองใหม่ ถ้าเปิดเว็บจากเครื่องตัวเอง ดูว่าหน้าต่างสีดำยังเปิดอยู่");
  } finally {
    state.busy = null;
    updateButton();
  }
});

loadModels().catch(() => {
  $("models").replaceChildren(el("p", "โหลดรายชื่อโมเดลไม่ได้ ลองเปิดหน้านี้ใหม่", "error"));
});
