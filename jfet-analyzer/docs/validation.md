# JFET Analyzer — Validation Evidence

ทดสอบยืนยันด้วยคำสั่ง CLI จริงจาก `python -m jfet_analyzer` (ไม่ได้แต่งตัวเลขหรือใช้ภาพกราฟแทนผลคำนวณ)

อุปกรณ์อ้างอิงที่ใช้ทดสอบ: `IDSS = 8 mA`, `VP = −4 V` (N-channel JFET)

---

## ตารางผลการทดสอบ J1–J6

| Case | Input / คำสั่งที่รัน | Expected (อ้างอิงสมการ / คำนวณมือ) | Observed (ผลรันจริง + exit code) | PASS/FAIL |
|------|---------------------|-------------------------------------|-----------------------------------|-----------|
| J1 | `transfer --idss-ma 8 --vp-v -4 --vgs-v 0` | ที่ `VGS = 0`, `ID = IDSS = 8 mA`, status `OK`, exit 0 | `Probe VGS = 0.000 V -> ID = 8.000 mA`, `Status: OK`, `exit=0` | PASS |
| J2 | `transfer --idss-ma 8 --vp-v -4 --vgs-v -4` | ที่ `VGS = VP`, `ID = 0` (cutoff), status `CUTOFF`, exit 0 | `Probe VGS = -4.000 V -> ID = 0.000 mA`, `Status: CUTOFF`, `exit=0` | PASS |
| J3 | `transfer --idss-ma 8 --vp-v -4 --vgs-v -2` | `ID = 8 mA × (1 − (−2)/(−4))² = 8 mA × 0.5² = 2 mA`, status `OK`, exit 0 | `Probe VGS = -2.000 V -> ID = 2.000 mA`, `Status: OK`, `exit=0` | PASS |
| J4 | `selfbias --idss-ma 8 --vp-v -4 --vdd-v 15 --rd-kohm 2 --rs-kohm 1` | `IDQ = 2 mA`, `VGSQ = −2 V`, `VDSQ = 9 V`, `VDSQ ≥ VGSQ − VP` (9 ≥ 2), status `OK`, exit 0 | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `PASS (limit 2.000 V)`, `Status: OK`, `exit=0` | PASS |
| J5 | `selfbias --idss-ma 8 --vp-v -4 --vdd-v 6 --rd-kohm 2 --rs-kohm 1` | `IDQ = 2 mA`, `VGSQ = −2 V` (เท่ากับ J4), `VDSQ = 0 V < VGSQ − VP = 2 V` → แบบจำลองใช้ไม่ได้, status `WARNING_MODEL_NOT_APPLICABLE`, exit 2 | `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 0.000 V`, `FAIL (limit 2.000 V)`, `Status: WARNING_MODEL_NOT_APPLICABLE`, `WARNING: ... NOT a valid Q-point`, `exit=2` | PASS |
| J6a | `selfbias --idss-ma 8 --vp-v 4 --vdd-v 15 --rd-kohm 2 --rs-kohm 1` | `VP ≥ 0` → `Error`, ไม่มีผลลัพธ์ตัวเลข, exit 1 | `Error: VP must be < 0 for N-channel JFET`, `exit=1` | PASS |
| J6b | `transfer --idss-ma 8 --vp-v -4 --vgs-v 1` | `VGS > 0` → `MODEL_LIMIT`, ไม่คำนวณ `ID`, ไม่สร้างกราฟ, exit 1 | `Error: MODEL_LIMIT: VGS (1 V) > 0 V: outside the V_P <= V_GS <= 0 model range`, `exit=1` | PASS |

---

## การคำนวณอ้างอิงด้วยมือ

### J3 — Transfer (Shockley สมการกำลังสอง)

```
ID = IDSS × (1 − VGS / VP)²
   = 8 mA × (1 − (−2 V) / (−4 V))²
   = 8 mA × (1 − 0.5)²
   = 8 mA × 0.25
   = 2 mA
```

ผลรันจริง: `ID = 2.000 mA` → ตรงกัน → PASS

### J4 — Self-Bias Q-point (เลือกรากที่เป็น physical root)

สมการคู่:
```
VGS = −ID × RS
ID  = IDSS × (1 − VGS / VP)²
```

แทน `VGS = −ID × RS` (RS = 1 kΩ, VP = −4 V, IDSS = 8 mA), ใช้ ID เป็นหน่วย mA:

```
ID = 8 × (1 − (−ID × 1) / (−4))²
ID = 8 × (1 − ID/4)²
```

ขยาย:
```
ID = 8 × (1 − ID/2 + ID²/16)
ID = 8 − 4·ID + ID²/2
0 = ID²/2 − 5·ID + 8
ID² − 10·ID + 16 = 0
```

รากของสมการกำลังสอง: `ID = (10 ± √(100 − 64)) / 2 = (10 ± 6) / 2`
- รากที่ 1: `ID = 8 mA` → `VGS = −8 mA × 1 kΩ = −8 V` ซึ่ง `< VP (−4 V)` → **ใช้ไม่ได้** (outside cutoff range)
- รากที่ 2: `ID = 2 mA` → `VGS = −2 mA × 1 kΩ = −2 V` ซึ่งอยู่ในช่วง `−4 V ≤ VGS ≤ 0 V` → **physical root**

ดังนั้นเลือก `IDQ = 2 mA`, `VGSQ = −2 V`

```
VDSQ = VDD − IDQ(RD + RS) = 15 − 2 mA × (2 kΩ + 1 kΩ) = 15 − 6 = 9 V
```

ตรวจ Saturation: `VDSQ ≥ VGSQ − VP` → `9 V ≥ (−2) − (−4) = 2 V` → ผ่าน → status `OK`

ผลรันจริง: `IDQ = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `PASS (limit 2.000 V)` → ตรงกัน → PASS

หมายเหตุ: J4 กับ J5 ให้ `IDQ`/`VGSQ` เท่ากัน (ขึ้นกับ IDSS, VP, RS เท่านั้น) แต่ `VDSQ` ต่างกันเพราะ VDD ต่างกัน (15 V vs 6 V) — J5 ได้ `VDSQ = 0 V < 2 V` จึงแจ้ง Warning แทนการอ้างว่าเป็น Q-point ที่ใช้ได้

---

## หมายเหตุ

- ทุกกรณีรันจากคำสั่ง CLI จริง บันทึกผลจาก terminal ตรง ๆ ไม่ได้แต่งตัวเลข
- กราฟ `outputs/transfer_curve.png` สร้างจากคำสั่ง `transfer --idss-ma 8 --vp-v -4 --vgs-v -2` (มีแกน VGS (V), ID (mA), จุด VP, IDSS และ probe)
- ค่าที่แสดงมีเศษจาก floating point เล็กน้อย (เช่น residual Shockley `1.43e-09 A`) ซึ่งอยู่ในเกณฑ์ยอมรับได้
