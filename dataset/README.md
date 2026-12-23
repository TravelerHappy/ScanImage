# ชุดภาพเอกสารการเงินจำลอง 10 ประเภท

ภาพทั้งหมดสร้างด้วยโค้ด ชื่อคน บริษัท ธนาคาร และตัวเลขเป็นของสมมติ ไม่มีโลโก้จริงและไม่มีเอกสารของคนจริง

รุ่นที่ 2 (15,000 ภาพ) 70% ของภาพใช้หน้าตาที่สุ่มประกอบใหม่ทุกภาพ (`generator/varied.js` ในชื่อไฟล์เป็น `_LV`) ที่เหลือใช้หน้าตาแบบเดิม

## โฟลเดอร์ใน financial-documents

| โฟลเดอร์ | ภาพต่อประเภท | ใช้ทำอะไร |
|---|---|---|
| train | 1,200 | ให้ model เรียน |
| val | 100 | ลองปรับค่าระหว่างเทรน |
| test | 100 | วัดผลจริงตอนจบ (หน้าตาเดียวกับที่เคยเรียน) |
| test_unseen_layout | 100 | วัดผลกับหน้าตาที่ model ไม่เคยเห็น |

ข้างในแต่ละโฟลเดอร์แยกเป็นโฟลเดอร์ย่อยตามประเภท ส่วน labels.csv บอกคำตอบของทุกภาพ
(layout = แบบหน้าตา, look = screen ภาพหน้าจอ / scan ภาพสแกน / photo ภาพถ่าย)
ภาพเป็น JPG ด้านยาว 512 พิกเซล

ห้ามเอา test และ test_unseen_layout ไปใช้เทรนหรือปรับค่า ไม่อย่างนั้นคะแนนจะสูงเกินจริง

## สร้างใหม่ เพิ่ม หรือตัดประเภท

ต้องมี Node.js กับ Python และรันในโฟลเดอร์ generator

    npm install playwright && npx playwright install chromium
    pip install opencv-python-headless numpy
    node render.js clean --train 1200 --other 100
    python effects.py clean financial-documents

- เลือกบางประเภท: เติม `--types receipt,invoice,cheque` ท้ายคำสั่ง render.js
- ตัดประเภท: ลบบรรทัดของประเภทนั้นใน module.exports ท้ายไฟล์ types.js
- เพิ่มประเภท: เขียนหน้าตาอย่างน้อย 2 แบบใน types.js แล้วเพิ่มบรรทัดพร้อม varied ซึ่งเป็นหน้าตาแบบสุ่ม (แบบสุดท้ายจะเก็บไว้เป็น test_unseen_layout เสมอ)

ฟอนต์มาจาก Google Fonts (สัญญาอนุญาต OFL)
