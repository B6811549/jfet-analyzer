# ENG29 2121 — Lab 06 FET Bias & Q-Point Analyzer

เว็บแอปแบบ standalone สำหรับวิเคราะห์จุดทำงานดีซีของ FET (N-channel JFET, d-MOSFET และ e-MOSFET) ครอบคลุมชุดทดสอบ **EE01–EE09** พร้อมกราฟถ่ายโอน กราฟโหลดไลน์ และแผนภาพวงจร SVG แบบเรียลไทม์

ไฟล์แอปอยู่ใน [`web/index.html`](web/index.html) เป็น HTML/CSS/JavaScript ล้วน ไม่ต้องใช้ build step, npm หรือ dependencies ใด ๆ

## เปิดใช้งาน

เปิดไฟล์ `web/index.html` ในเบราว์เซอร์ได้โดยตรง หรือรันผ่าน local web server:

```powershell
cd C:\path\to\jfet-analyzer
python -m http.server 8000
```

แล้วเปิด `http://127.0.0.1:8000/web/`

## ความสามารถ

- Preset ครบทั้ง 9 กรณีของ Lab 06: **EE01–EE09**
- รองรับ JFET (Shockley), d-MOSFET (Shockley) และ e-MOSFET (Square-law)
- รองรับไบอัส Fixed, Self-Bias, Voltage-Divider และ Drain-to-Gate Feedback
- เลือกรากทางฟิสิกส์ของสมการอย่างแม่นยำ
- แสดง Q-point: `IDQ`, `VGSQ`, `VDSQ` พร้อมแรงดันโหนด `VG`, `VS`, `VD`
- ตรวจสถานะการทำงาน `ACTIVE` / `TRIODE` / `CUTOFF` และคำเตือนภาษาไทย
- ตรวจสอบอินพุตที่ไม่ถูกต้องก่อนคำนวณ
- **Graph A:** Transfer Characteristic + Bias Line
- **Graph B:** DC Load Line พร้อมจุด Q
- แผนภาพวงจร SVG ปรับตามตระกูล FET และรูปแบบไบอัส
- UI ภาษาไทย รองรับหน้าจอ Desktop และ Mobile

## ค่าอ้างอิงที่ตรวจสอบแล้ว

| Case | ตระกูล | ไบอัส | IDQ (mA) | VGSQ (V) | VDSQ (V) |
| --- | --- | --- | ---: | ---: | ---: |
| EE01 | JFET | Fixed | 2.000 | −2.000 | 11.000 |
| EE02 | JFET | Self-Bias | 2.000 | −2.000 | 9.000 |
| EE03 | JFET | Voltage-Divider | 4.127 | −1.127 | 6.746 |
| EE04 | d-MOSFET | Fixed | 12.500 | 1.000 | 8.750 |
| EE05 | d-MOSFET | Self-Bias | 2.000 | −2.000 | 9.000 |
| EE06 | d-MOSFET | Voltage-Divider | 11.266 | 0.747 | 7.114 |
| EE07 | e-MOSFET | Fixed | 4.000 | 4.000 | 7.000 |
| EE08 | e-MOSFET | Voltage-Divider | 2.000 | 4.000 | 10.000 |
| EE09 | e-MOSFET | Drain-to-Gate Feedback | 4.000 | 4.000 | 4.000 |

## โครงสร้างโปรเจกต์

```text
web/index.html   ตัวแอปทั้งหมด (UI, สมการ, กราฟ SVG, แผนภาพวงจร)
README.md        เอกสารประกอบ
```

## Repository

- GitHub: <https://github.com/B6811549/jfet-analyzer>
- โค้ด Python CLI เวอร์ชันก่อนหน้าอยู่ใน branch `legacy-lab5`
