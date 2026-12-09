# ことばの使い方ラボ

Streamlit หน้าเดียวสำหรับค้นคำและวลีภาษาญี่ปุ่นจาก Jitendex พร้อมดูผลวิเคราะห์ประโยคจากหน้า App

## ความสามารถ

- **Dictionary Lookup** — ใช้ SudachiPy วิเคราะห์ข้อความและค้นคำ วลี รูปคำ และคำอ่านจาก Jitendex แสดงผลได้โดยไม่ต้องรอการวิเคราะห์ประโยค
- **ค้นหาด้วย Gemini** — เมื่อกดปุ่ม ระบบค้นข้อมูลคำศัพท์จาก Jitendex บน Turso แล้วแสดงคำแปล ความหมายของประโยค คำศัพท์ ไวยากรณ์ และ nuance
- **ดาวน์โหลด CSV** — ส่งออกผล Dictionary Lookup และผลวิเคราะห์จากหน้า App ได้

## เริ่มใช้งาน

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

## การตั้งค่า

ตั้งค่า `TURSO_DATABASE_URL` และ `TURSO_AUTH_TOKEN` ใน Streamlit Secrets เพื่อให้ Dictionary Lookup อ่าน Jitendex บน Turso ได้

ส่วน “ค้นหาด้วย Gemini” เรียก Backend ผ่าน `GAME_BACKEND_URL` ซึ่งค่าเริ่มต้นคือ Backend ของโปรเจ็กต์ ค่าการเชื่อมต่อบริการภายนอกต้องตั้งในฝั่ง Server และไม่ควรใส่ Credentials ลงใน Repository
