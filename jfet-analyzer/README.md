# JFET Analyzer

เครื่องมือบรรทัดคำสั่ง (CLI) ภาษา Python สำหรับตรวจคำตอบการคำนวณ **N-channel JFET**
ทั้ง Transfer Characteristic และ Self-Bias Q-point ตามแบบจำลอง Shockley (DC, อุดมิติ)
พัฒนาขึ้นสำหรับ Lab 05 (ENG29 2121) — ตรวจคำตอบที่คำนวณด้วยมือ พร้อมแสดงกราฟ
และแจ้งเตือนเมื่ออยู่นอกขอบเขตของแบบจำลอง

## หน่วยที่ใช้ (สำคัญ)

| ปริมาณ | หน่วยที่ป้อนให้โปรแกรม | หน่วยภายใน (SI) | หน่วยที่แสดงผล |
|--------|------------------------|-------------------|-----------------|
| `IDSS`, `ID`, `IDQ` | mA | A | mA |
| `VP`, `VGS`, `VGSQ`, `VDD`, `VDS`, `VDSQ` | V | V | V |
| `RD`, `RS` | kΩ | Ω | — |

โปรแกรมรับค่าเป็น **mA / kΩ / V** ที่ขอบ CLI แล้วแปลงเป็น SI (`A`, `Ω`, `V`) ก่อนคำนวณทุกครั้ง
ห้ามนำค่าคนละหน่วยมาคูณกันโดยตรง (เช่น mA × Ω)

## ติดตั้งและรัน

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

`requirements.txt` มีเพียง `matplotlib` (ใช้บันทึกกราฟ PNG โดยไม่เปิดหน้าต่าง GUI)

### 1) Transfer Characteristic — กราฟ ID vs VGS

```powershell
python -m jfet_analyzer transfer --idss-ma <mA> --vp-v <V> [--vgs-v <V>] [--out <path.png>]
```

| Flag | ความหมาย | ตัวอย่าง |
|------|-----------|---------|
| `--idss-ma` | IDSS หน่วย mA (ต้อง > 0) | `8` |
| `--vp-v` | Pinch-off VP หน่วย V (ต้อง < 0) | `-4` |
| `--vgs-v` | Probe VGS หน่วย V (ไม่บังคับ) | `-2` |
| `--out` | ไฟล์กราฟ PNG (ค่าเริ่มต้น `outputs/transfer_curve.png`) | `outputs/transfer_curve.png` |

ถ้าไม่ใส่ `--vgs-v` โปรแกรมจะสร้างกราฟอย่างเดียว (201 จุดจาก VP ถึง 0 V)
ถ้าใส่ `--vgs-v` จะรายงาน `ID` ณ จุด probe ด้วย และ mark บนกราฟเมื่ออยู่ในช่วง `VP ≤ VGS ≤ 0`

**ตัวอย่างผลลัพธ์ (J3):**

```
Transfer Characteristic — N-channel JFET (Shockley)
  IDSS = 8.000 mA, VP = -4.000 V
  Probe VGS = -2.000 V -> ID = 2.000 mA
  Status: OK
  Plot: outputs/transfer_curve.png
```

ที่ `VGS = −2 V`: `ID = 8 mA × (1 − (−2)/(−4))² = 2 mA` ตรงกับสมการ Shockley

### 2) Self-Bias Q-point — IDQ, VGSQ, VDSQ

```powershell
python -m jfet_analyzer selfbias --idss-ma <mA> --vp-v <V> --vdd-v <V> --rd-kohm <kΩ> --rs-kohm <kΩ>
```

| Flag | ความหมาย | ตัวอย่าง |
|------|-----------|---------|
| `--idss-ma` | IDSS หน่วย mA (ต้อง > 0) | `8` |
| `--vp-v` | Pinch-off VP หน่วย V (ต้อง < 0) | `-4` |
| `--vdd-v` | แรงดันจ่าย VDD หน่วย V (ต้อง > 0) | `15` |
| `--rd-kohm` | ตัวต้านทานดเรน RD หน่วย kΩ (ต้อง > 0) | `2` |
| `--rs-kohm` | ตัวต้านทานซอร์ส RS หน่วย kΩ (ต้อง > 0) | `1` |

แก้สมการด้วยวิธี **Bisection** บนช่วง `[0, min(IDSS, −VP/RS)]` เพื่อหารากเดียวที่อยู่ใน
`VP ≤ VGS ≤ 0` แล้วคืน `IDQ`, `VGSQ`, `VDSQ` และตรวจเงื่อนไข Saturation `VDS ≥ VGS − VP`

**ตัวอย่างผลลัพธ์ (J4 — ปกติ):**

```
Self-Bias Q-Point — N-channel JFET
  IDQ  = 2.000 mA
  VGSQ = -2.000 V
  VDSQ = 9.000 V
  Check VGSQ + IDQ*RS = 0 : residual = 0.00e+00 V
  Check Shockley ID equation : residual = 1.43e-09 A
  Check VDSQ >= VGSQ - VP : PASS (limit 2.000 V)
  Status: OK
```

**ตัวอย่างผลลัพธ์ (J5 — เปลี่ยน VDD เหลือ 6 V, แบบจำลองใช้ไม่ได้):**

```
Self-Bias Q-Point — N-channel JFET
  IDQ  = 2.000 mA
  VGSQ = -2.000 V
  VDSQ = 0.000 V
  Check VDSQ >= VGSQ - VP : FAIL (limit 2.000 V)
  Status: WARNING_MODEL_NOT_APPLICABLE
  WARNING: VDSQ < VGSQ - VP; computed values are candidates from the saturation equations, NOT a valid Q-point
```

ค่า `IDQ`/`VGSQ` ของ J5 เท่ากับ J4 แต่ `VDSQ = 0 V < VGSQ − VP = 2 V`
โปรแกรมจึงแสดงค่า candidate พร้อม **Warning** ไม่ได้อ้างว่าเป็น Q-point ที่ใช้ได้

## รหัสสถานะและรหัสออก (Exit Code)

| สถานะ | ความหมาย | Exit code |
|--------|-----------|-----------|
| `OK` | คำนวณสำเร็จ อยู่ในขอบเขตแบบจำลอง | 0 |
| `CUTOFF` | `VGS ≤ VP` → `ID = 0` (กราฟยังสร้างได้) | 0 |
| `WARNING_MODEL_NOT_APPLICABLE` | คำนวณได้แต่ `VDS < VGS − VP` — ไม่ใช่ Q-point ที่ใช้ได้ | 2 |
| `ERROR` / `MODEL_LIMIT` | อินพุตผิด หรือ `VP ≥ 0` / `VGS > 0` — ไม่มีผลลัพธ์ | 1 |

## ข้อจำกัดของแบบจำลอง (Model Limits)

- ใช้ได้เฉพาะ **N-channel JFET** โดยกำหนด `VP = VGS(off) < 0`
- ใช้สมการ Shockley ในช่วง `VP < VGS ≤ 0` เท่านั้น; `VGS ≤ VP` เป็น cutoff (`ID = 0`); `VGS > 0` นอกขอบเขตของ Lab
- `IG ≈ 0`, Gate ต่อกราวด์ผ่าน `RG`
- ไม่คิดอุณหภูมิ ความคลาดเคลื่อนของอุปกรณ์ breakdown หรือ channel-length modulation
- **ไม่รองรับ:** MOSFET, P-channel JFET, AC analysis, Web UI/Flask, SPICE

## โครงสร้างโปรเจกต์

```
jfet-analyzer/
├── README.md
├── requirements.txt
├── .gitignore
├── jfet_analyzer/
│   ├── __init__.py
│   ├── __main__.py      # รันด้วย python -m jfet_analyzer
│   ├── cli.py           # argparse, แปลงหน่วย, แสดงผล, exit code
│   ├── model.py         # validate, สมการ Shockley, สร้างชุดจุดกราฟ
│   ├── self_bias.py     # bisection, Q-point, ตรวจ Saturation
│   └── plotting.py      # matplotlib บันทึกเป็น PNG (backend Agg)
├── docs/
│   ├── ideas.md         # Before AI + AI Review (ข้อตัดสินของนักศึกษา)
│   ├── design.md        # Requirements, data contract, architecture (ได้รับการอนุมัติแล้ว)
│   └── validation.md    # J1–J6: Input → Expected → Observed → PASS/FAIL
└── outputs/
    └── transfer_curve.png  # กราฟ Transfer Curve ที่สร้างจากโปรแกรมจริง
```

## การช่วยเหลือจาก AI และการตรวจโดยนักศึกษา

- **ส่วนที่ AI ช่วยร่าง:** สูตรสมการ Shockley / Self-Bias, โครงสร้างโมดูล CLI, ข้อความ error/warning, ร่างเอกสาร design/validation
- **ส่วนที่นักศึกษาตรวจสอบเอง:** การคำนวณอ้างอิงด้วยมือ (J3, J4), การรันคำสั่ง CLI จริงทุกกรณี, การยืนยันกราฟและหน่วยแกน, การตรวจว่า J5 ให้ Warning (ไม่ใช่ success ปลอม), การจัดเก็บเอกสารและการส่ง repository

## สร้าง repository ใหม่และส่งงาน

ห้ามใช้ repository BJT เดิม — ให้สร้าง repository ใหม่ชื่อ `jfet-analyzer` บน GitHub แล้ว:

```powershell
git remote add origin https://github.com/<USERNAME>/jfet-analyzer.git
git push -u origin main
git rev-parse HEAD
```

นำ **URL ของ repository** และ **Commit SHA** จาก `git rev-parse HEAD` ไปส่งใน Moodle
