# JFET Analyzer — Design Document

- **วิชา:** ENG29 2121 Computer Programming for Electrical Engineers — Lab 05
- **วันที่:** 2026-12-15
- **สถานะ:** ฉบับร่างสำหรับตรวจและอนุมัติโดยนักศึกษา (ยังไม่เริ่มเขียนโค้ด)

> **การอนุมัติก่อนเริ่มโค้ด:** หลังตรวจสอบเอกสารนี้ครบแล้ว ให้เติมข้อความ
> `Design reviewed and approved by me` พร้อมเหตุผลสั้น ๆ ในหัวข้อ “การอนุมัติ Design”
> ท้ายเอกสารนี้ก่อนเริ่มเขียนโค้ด

## 1. Problem Statement

**ผู้ใช้:** นักศึกษาหรือผู้ที่ศึกษา N-channel JFET ที่ต้องการตรวจคำตอบการคำนวณ Transfer Characteristic และ Self-Bias ด้วยมือ

**ปัญหา:** การคำนวณ N-channel JFET ด้วยมือมีโอกาสผิดพลาดได้ง่าย โดยเฉพาะเรื่องหน่วย (mA กับ kΩ เทียบกับ A กับ Ω) ช่วงเงื่อนไขของสมการ Shockley และการเลือกรากของสมการ Self-Bias

**เป้าหมาย:** โปรแกรม Python แบบ Command Line (CLI) ชื่อ **JFET Analyzer** ที่รับค่า `IDSS`, `VP`, `VGS` (สำหรับ Transfer Curve) และ `VDD`, `RD`, `RS` (สำหรับ Self-Bias) แล้วคำนวณ แสดงกราฟ บันทึกผล และแจ้งเตือนเมื่อค่าหรือสภาพการทำงานอยู่นอกขอบเขตของแบบจำลอง

**Goals**
- G1: คำนวณ Transfer Characteristic ตามสมการ Shockley และสร้างกราฟ `ID (mA)` vs `VGS (V)` ได้
- G2: หาจุดทำงาน Self-Bias Q-point (`IDQ`, `VGSQ`, `VDSQ`) และตรวจเงื่อนไข Saturation ได้
- G3: แจ้ง error/warning อย่างชัดเจนเมื่อ input ผิดหรือแบบจำลองใช้ไม่ได้

**Non-goals (Out-of-Scope)**
- ไม่ทำ MOSFET, P-channel JFET, AC analysis, Web UI/Flask, SPICE
- ไม่ทำ Q-point overlay บนกราฟ และไม่เปิด interactive GUI window
- ไม่ใช้ NumPy/SciPy/Pandas และไม่เพิ่ม dependency อื่นนอกจาก `matplotlib`

**Anti-goals (ถือว่าล้มเหลวถ้าเกิด)**
- รายงานค่าของกรณี J5 ว่าเป็น valid Q-Point โดยไม่มี warning
- รับ `VGS > 0` แล้วยังใช้สมการ Shockley ต่อ
- นำค่าคนละหน่วยมาคูณกันโดยไม่แปลง (เช่น mA × Ω ตรง ๆ)
- ใช้ repository ของ Lab BJT เดิมเป็นที่ส่งงาน Lab 05

## 2. Assumptions & Model Limits

- อุปกรณ์เป็น **N-channel JFET** และกำหนด `VP = VGS(off) < 0` (ไม่ใช้ convention ที่เป็นค่าบวก)
- ใช้แบบจำลอง Shockley แบบอุดมคติ ในบริเวณ Pinch-off/Saturation และ DC เท่านั้น
- `IG ≈ 0` และ Gate ต่อกราวด์ผ่าน `RG` ดังนั้น `VG ≈ 0`
- ค่า `IDSS` และ `VP` คงที่ ไม่คิดอุณหภูมิ ความคลาดเคลื่อนของอุปกรณ์ breakdown หรือ channel-length modulation
- วงจร Self-Bias: Drain ต่อ `RD` ไป `VDD`, Source ต่อ `RS` ลงกราวด์, Gate ต่อ `RG` ลงกราวด์
- ช่วงที่ใช้สมการ Shockley: `VP < VGS ≤ 0`; ที่ `VGS ≤ VP` เป็น Cutoff (`ID = 0`); ที่ `VGS > 0` อยู่นอกขอบเขตของ Lab
- ค่าตัวเลขทุกตัวต้องเป็นจำนวนจริง finite (ไม่รับ `NaN` / `inf`)

สมการหลัก:

```
ID   = IDSS (1 − VGS / VP)^2
VGS  = −ID · RS
VDS  = VDD − ID (RD + RS)
เงื่อนไข Saturation ของ N-channel JFET: VDS ≥ VGS − VP
```

## 3. Functional Requirements

- **FR-01:** รับ `IDSS` (mA), `VP` (V), `VGS` probe (V) แล้วคำนวณ `ID` (mA) ตามสมการ Shockley โดยแยกสถานะ `OK`, `CUTOFF` (`VGS ≤ VP`, `ID = 0`) และ `MODEL_LIMIT` (`VGS > 0`)
- **FR-02:** สร้างชุดข้อมูล `VGS` ตั้งแต่ `VP` ถึง `0 V` (201 จุด) และบันทึกกราฟ `ID (mA)` vs `VGS (V)` พร้อมแกน หน่วย และจุดสำคัญเป็นไฟล์ PNG
- **FR-03:** รับ `IDSS`, `VP`, `VDD`, `RD`, `RS` แล้วแก้สมการ Self-Bias ด้วยวิธี Bisection เพื่อคืน `IDQ`, `VGSQ`, `VDSQ` และตรวจว่า `VGSQ = −IDQ·RS`
- **FR-04:** ตรวจเงื่อนไข `VDSQ ≥ VGSQ − VP` และรายงาน `WARNING_MODEL_NOT_APPLICABLE` แทนการบอกว่าเป็นผลสำเร็จเมื่อเงื่อนไขไม่ผ่าน
- **FR-05:** ตรวจสอบ input และขอบเขตแบบจำลอง แล้วรายงาน `ERROR` / `MODEL_LIMIT` โดยไม่แสดงผลลัพธ์ตัวเลขที่ทำให้เข้าใจผิด

## 4. Non-functional Requirements

- **NFR-01:** หน่วยชัดเจนทั้งระบบ — รับ `mA`, `kΩ`, `V` ที่ขอบโปรแกรม แปลงเป็น SI (`A`, `Ω`, `V`) ภายในก่อนคำนวณ และแสดงผลกลับเป็น `mA` / `V` โดยไม่ผสมหน่วย
- **NFR-02:** รันซ้ำได้ด้วยคำสั่งเดียว ใช้เฉพาะ Python standard library + `matplotlib` ไม่ต้องใช้อินเทอร์เน็ต และผลลัพธ์ไม่สุ่ม
- **NFR-03:** แยกโมดูลตามหน้าที่ และข้อความ error/warning ระบุสาเหตุชัดเจน

## 5. Input/Output Contract

### 5.1 หน่วย

| ปริมาณ | หน่วยที่ผู้ใช้ป้อน | หน่วยภายใน (SI) | หน่วยที่แสดงผล |
|---|---|---|---|
| `IDSS`, `ID`, `IDQ` | mA | A | mA |
| `VP`, `VGS`, `VGSQ`, `VDD`, `VDS`, `VDSQ` | V | V | V |
| `RD`, `RS` | kΩ | Ω | — |

กฎการแปลงที่ขอบโปรแกรม (`cli.py`):
- `idss_a = idss_ma / 1000`
- `rd_ohm = rd_kohm * 1000`, `rs_ohm = rs_kohm * 1000`
- `idq_ma = idq_a * 1000`

ทุกชื่อพารามิเตอร์ในฟังก์ชันคำนวณมีหน่วยต่อท้าย (`_a`, `_v`, `_ohm`) และห้ามนำค่าคนละหน่วยมาคูณกันตรง ๆ

### 5.2 Transfer Characteristic

| Input | หน่วย | เงื่อนไข |
|---|---|---|
| `--idss-ma` | mA | `> 0` |
| `--vp-v` | V | `< 0` |
| `--vgs-v` | V | ไม่บังคับ; เป็น probe point |
| `--out` | path | ไม่บังคับ; ค่าเริ่มต้น `outputs/transfer_curve.png` |

กติกา:
- `IDSS ≤ 0`, `VP ≥ 0`, ค่าที่ไม่ใช่ตัวเลข หรือไม่ finite → `ERROR` (exit 1) ไม่มีผลลัพธ์และไม่สร้างกราฟ
- `VGS > 0` → `MODEL_LIMIT` (exit 1) ไม่คำนวณ `ID` และไม่สร้างกราฟ
- `VGS ≤ VP` → `ID = 0`, status `CUTOFF` (exit 0) และยังสร้างกราฟได้
- `VP < VGS ≤ 0` → `ID = IDSS(1 − VGS/VP)^2`, status `OK` (exit 0)
- ที่ `VGS = 0` ต้องได้ `ID = IDSS` (J1); ที่ `VGS = VP` ต้องได้ `ID = 0` (J2)
- กราฟใช้ `VGS` 201 จุดแบบรวมปลายทั้งสองข้างตั้งแต่ `VP` ถึง `0 V`, แกน x เป็น `VGS (V)`, แกน y เป็น `ID (mA)`, มี grid, ทำเครื่องหมายที่ `VP` และ `VGS = 0` และทำเครื่องหมาย probe point ถ้ามีการระบุ `--vgs-v`
- การทำเครื่องหมาย probe บนกราฟทำเฉพาะเมื่อ `VP ≤ VGS ≤ 0` (รวมถึง `VGS = VP` ซึ่งอยู่ที่ปลายกราฟ `(VP, 0)`); ถ้า `VGS < VP` (Cutoff อยู่นอกช่วงที่พลอต) ให้รายงาน `ID = 0`, `CUTOFF` ทาง terminal และไม่วาด marker นอกช่วงกราฟ โดยกราฟยังคงช่วง `VP` ถึง `0 V` ตามเดิม
- ถ้า directory ของ `--out` ยังไม่มี ให้สร้างให้ และเขียนทับไฟล์เดิมถ้ามีอยู่แล้ว

CLI:
```
python -m jfet_analyzer transfer --idss-ma <mA> --vp-v <V> [--vgs-v <V>] [--out <path>]
```

### 5.3 Self-Bias

| Input | หน่วย | เงื่อนไข |
|---|---|---|
| `--idss-ma` | mA | `> 0` |
| `--vp-v` | V | `< 0` |
| `--vdd-v` | V | `> 0` |
| `--rd-kohm` | kΩ | `> 0` |
| `--rs-kohm` | kΩ | `> 0` |

วิธีแก้สมการ (คำนวณใน SI):
1. ตรวจ input; ถ้าผิด → `ERROR` (exit 1) ไม่มีผลลัพธ์
2. กำหนด `f(ID) = ID − IDSS(1 + ID·RS/VP)^2` และช่วงค้นหา `[lo, hi] = [0, min(IDSS, −VP/RS)]`
3. ปลายช่วงมี `f(lo) = −IDSS < 0` และ `f(hi) ≥ 0` จึงมีรากเดียวที่ให้ `VP ≤ VGS ≤ 0`
4. ทำ Bisection ซ้ำจน `(hi − lo) ≤ 1e-9 A` (~`1e-6 mA`) หรือครบ 60 รอบ
5. `IDQ = (lo + hi)/2`; `VGSQ = −IDQ·RS`; `VDSQ = VDD − IDQ(RD + RS)`
6. คำนวณ `residual_shockley_a = |IDQ − IDSS(1 − VGSQ/VP)^2|` (หน่วย A) และ `residual_selfbias_v = |VGSQ + IDQ·RS|` (หน่วย V) แล้วตรวจ `VDSQ ≥ VGSQ − VP` (เผื่อ tolerance `1e-9 V` กัน floating point)

ผลลัพธ์ (structured output):
`IDQ (mA)`, `VGSQ (V)`, `VDSQ (V)`, `status`, `saturation_ok`, `vds_limit_v` (= `VGSQ − VP`), `residual_shockley_a`, `residual_selfbias_v`, `message`

> หมายเหตุ: `residual_shockley_a` ใช้วัดความคลาดเคลื่อนของสมการ Shockley (หน่วย A) ส่วน `residual_selfbias_v` ใช้วัดความคลาดเคลื่อนของความสัมพันธ์ `VGSQ = −IDQ·RS` (หน่วย V ซึ่งมีค่าใกล้ศูนย์เพราะคำนวณจากสมการนั้นโดยตรง) — ทั้งสองค่าต้องแสดงแยกกันในผลลัพธ์

| เงื่อนไข | Status | การแสดงผล | Exit code |
|---|---|---|---|
| Saturation ผ่าน | `OK` | แสดง Q-point + หลักฐานการตรวจ | 0 |
| Saturation ไม่ผ่าน (เช่น J5) | `WARNING_MODEL_NOT_APPLICABLE` | แสดงค่าที่คำนวณได้ในฐานะ **candidate จากสมการ Saturation** พร้อมเหตุผลว่า `VDSQ < VGSQ − VP` และย้ำว่าไม่ใช่ valid Q-Point | 2 |

CLI:
```
python -m jfet_analyzer selfbias --idss-ma <mA> --vp-v <V> --vdd-v <V> --rd-kohm <kΩ> --rs-kohm <kΩ>
```

### 5.4 Exit Codes และรูปแบบผลลัพธ์

| Exit code | ความหมาย |
|---|---|
| 0 | `OK` หรือ `CUTOFF` (คำนวณสำเร็จและผลอยู่ในขอบเขตแบบจำลอง) |
| 1 | `ERROR` / `MODEL_LIMIT` (input ผิด, ค่านอกช่วง, หรือ argument ไม่ครบ; override `ArgumentParser.error()` ให้ exit 1) |
| 2 | `WARNING_MODEL_NOT_APPLICABLE` (คำนวณได้แต่แบบจำลองไม่ครอบคลุม) |

ข้อความ CLI และ status token เป็นภาษาอังกฤษ ส่วนเอกสารเป็นภาษาไทย ตัวอย่างรูปแบบผลลัพธ์ (ค่าใน `<...>` เป็น placeholder):

```
$ python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v -2
Transfer Characteristic — N-channel JFET (Shockley)
  IDSS = 8.000 mA, VP = -4.000 V
  Probe VGS = -2.000 V -> ID = <value> mA
  Status: OK
  Plot: outputs/transfer_curve.png
```

```
$ python -m jfet_analyzer selfbias --idss-ma 8 --vp-v -4 --vdd-v 15 --rd-kohm 2 --rs-kohm 1
Self-Bias Q-Point — N-channel JFET
  IDQ  = <value> mA
  VGSQ = <value> V
  VDSQ = <value> V
  Check VGSQ + IDQ*RS = 0 : residual = <value> V
  Check Shockley ID equation : residual = <value> A
  Check VDSQ >= VGSQ - VP : PASS (limit <value> V)
  Status: OK
```

กรณี warning ต้องแสดงค่า candidate เช่นเดียวกัน แต่เปลี่ยนส่วนตรวจเป็น `FAIL` และเพิ่มข้อความ `WARNING: ... NOT a valid Q-point` อย่างชัดเจน

## 6. Architecture

### 6.1 วงจร N-channel JFET Self-Bias

```mermaid
flowchart TD
    VDD["+VDD"] --> RD["RD"]
    RD --> D["Drain<br/>Q1 (N-JFET)"]
    D -->|Channel| S["Source"]
    S --> RS["RS"]
    RS --> GND["GND"]
    G["Gate"] --> RG["RG"]
    RG --> GND
    G -.->|IG ≈ 0| D
    classDef jfet fill:#e1f5e1,stroke:#333,stroke-width:2px
    class D,S,G jfet
```

- **VDD → RD → Drain**: แรงดันจ่ายผ่านตัวต้านทานดเรนเข้าขั้วดเรนของ JFET
- **Source → RS → GND**: ขั้วซอร์สต่อลงกราวด์ผ่านตัวต้านทานซอร์ส (เกิด \(V_S = I_D R_S\))
- **Gate → RG → GND**: ขั้วเกตต่อลงกราวด์ผ่านตัวต้านทานเกต กระแสเกต \(I_G \approx 0\) ดังนั้น \(V_G \approx 0\)
- **ผล**: \(V_{GS} = V_G - V_S = -I_D R_S\) เป็นค่าลบ ทำให้ JFET ทำงานในช่วงหนีบ (pinch-off/saturation)

### 6.2 Data Flow / Module Diagram

```mermaid
flowchart LR
    UI["User Inputs<br/>CLI / Notebook"] --> VAL["Validate<br/>Units / Ranges<br/>Error → result"]
    VAL --> TM["Transfer Model<br/>ID(VGS) Curve"]
    VAL --> SB["Self-Bias Solver<br/>Q-point · Region Check"]
    TM --> RES["Results<br/>Table + Plot<br/>Valid / Warning"]
    SB --> RES
    RES --> SV["Student Verify<br/>Equation + Cases"]
```

- **User Inputs**: รับ `IDSS`, `VP`, `VDD`, `RD`, `RS`, `VGS probe` (หน่วย mA / kΩ / V)
- **Validate**: ตรวจหน่วยและช่วงค่า (`IDSS > 0`, `VP < 0`, ฯลฯ) ถ้าผิดให้ `Error` และหยุดทันที
- **Transfer Model**: คำนวณ \(I_D = I_{DSS}(1 - V_{GS}/V_P)^2\) สร้างชุดจุดกราฟจาก \(V_P\) ถึง \(0\)
- **Self-Bias Solver**: แก้สมการ \(V_{GS} = -I_D R_S\) ร่วมกับสมการ Shockley ด้วย Bisection เลือกรากที่อยู่ในช่วง \(V_P \le V_{GS} \le 0\)
- **Results**: แสดงตาราง `IDQ`, `VGSQ`, `VDSQ` และบันทึกกราฟ `ID (mA)` vs `VGS (V)` พร้อมสถานะ `OK / CUTOFF / WARNING`
- **Student Verify**: นักศึกษาตรวจสมการและกรณีทดสอบ (J1–J6) บันทึกใน `docs/validation.md`

| Module | ความรับผิดชอบ | ฟังก์ชันหลัก (input → output) |
|---|---|---|
| `jfet_analyzer/model.py` | validate พารามิเตอร์อุปกรณ์, คำนวณ Transfer, สร้างชุดจุดกราฟ | `validate_device_params(idss_a, vp_v)`; `transfer_id(idss_a, vp_v, vgs_v)` → dict `{id_a, status, message}`; `generate_curve(idss_a, vp_v, n_points=201)` → list ของ `{vgs_v, id_a}` |
| `jfet_analyzer/self_bias.py` | validate พารามิเตอร์ไบอัส, Bisection, Q-point, ตรวจ Saturation | `validate_bias_params(idss_a, vp_v, vdd_v, rd_ohm, rs_ohm)`; `solve_self_bias(...)` → dict `{idq_a, vgsq_v, vdsq_v, status, saturation_ok, vds_limit_v, residual_shockley_a, residual_selfbias_v, message}` |
| `jfet_analyzer/plotting.py` | วาดกราฟ Transfer Curve และบันทึก PNG โดยไม่เปิดหน้าต่าง GUI | `save_transfer_plot(points, out_path, idss_ma, vp_v, probe_vgs_v=None)` → `Path` ของไฟล์ที่บันทึก |
| `jfet_analyzer/cli.py` | parse arguments, แปลงหน่วย, เรียกโมดูล, พิมพ์ผล, จัดการ warning/error และ exit code | `main(argv=None)` → exit code |
| `jfet_analyzer/__main__.py` | entry point ให้รันด้วย `python -m jfet_analyzer` | เรียก `cli.main()` |

หลักการออกแบบ:
- ฟังก์ชันคำนวณใน `model.py` และ `self_bias.py` เป็น pure function ไม่พิมพ์ผลและไม่รู้จัก argparse
- การแปลงหน่วยและข้อความแสดงผลอยู่ใน `cli.py` เท่านั้น
- `plotting.py` ใช้ `matplotlib` แบบบันทึกไฟล์ (Agg backend) ไม่เรียก `plt.show()`

## 7. Acceptance Criteria

| ID | กรณี | Expected Behavior |
|---|---|---|
| AC-01 | J1: `IDSS = 8 mA`, `VP = −4 V`, `VGS = 0 V` | `ID = IDSS` (8 mA), status `OK`, exit 0 |
| AC-02 | J2: ใช้ค่าเดิม, `VGS = VP` | `ID = 0`, status `CUTOFF`, exit 0 |
| AC-03 | J3: ใช้ค่าเดิม, `VGS = −2 V` | `ID` ตรงกับผลแทนค่าในสมการ Shockley ที่คำนวณด้วยมือ |
| AC-04 | J4: `VDD = 15 V`, `RD = 2 kΩ`, `RS = 1 kΩ`, `IDSS = 8 mA`, `VP = −4 V` | ได้ Q-point ที่ทำให้ `VGSQ = −IDQ·RS` และสมการ Shockley เป็นจริงภายใน tolerance, `VDSQ ≥ VGSQ − VP`, status `OK`, exit 0 |
| AC-05 | J5: เปลี่ยนเฉพาะ `VDD = 6 V` จาก J4 | status `WARNING_MODEL_NOT_APPLICABLE`, แสดง candidate values พร้อมเหตุผลว่าเงื่อนไข Saturation ไม่ผ่าน, exit 2; `IDQ`/`VGSQ` เท่ากับ J4 แต่ `VDSQ` ต่างจาก J4 |
| AC-06 | J6: `VP ≥ 0` หรือ `VGS > 0` | แสดง `ERROR` หรือ `MODEL_LIMIT` ที่เหมาะสม, ไม่มีผลลัพธ์ตัวเลข, exit 1 |
| AC-07 | การสร้างกราฟ | มีไฟล์ `outputs/transfer_curve.png` ที่มีแกน `VGS (V)` และ `ID (mA)`, ช่วง `VP` ถึง `0 V`, จุดสำคัญครบ |

## 8. Verification Plan

- สร้าง `docs/validation.md` และรันอย่างน้อย 4 Cases; แผนคือทำครบ **J1–J6** เพื่อให้ครอบคลุม Transfer, Self-Bias ปกติ และ Warning/Error
- แต่ละแถวบันทึก `Case | Input/คำสั่งที่รัน | Expected (คำนวณมือ/สมการ) | Observed (ผลรันจริง) | PASS/FAIL`
- ต้องแสดงการแทนค่าในสมการอย่างน้อย 1 กรณี Transfer (J3) และ 1 กรณี Self-Bias (J4)
- อธิบายการเลือกรากของ Self-Bias ว่าทำไมจึงเป็น physical root (`VP ≤ VGS ≤ 0`) และตรวจ `VGSQ = −IDQ·RS`
- ใช้ผลรันจริงจาก CLI ไม่ใช้ภาพกราฟที่วาดแทนผลคำนวณ
- ไม่ใช้ pytest framework ใน scope หลัก (ใบงานไม่บังคับ); ใช้เวลาไปกับการตรวจสอบด้วยมือและหลักฐานการรันจริง

## 9. Design Decisions

| ประเด็น | ทางเลือกที่พิจารณา | ที่เลือก | เหตุผล |
|---|---|---|---|
| บทบาทของ `VGS` | A) probe ของ Transfer เท่านั้น; B) solve `RS` จาก `VGS`; C) ตรวจ consistency | A | กันระบบ overdetermined เพราะ Self-Bias กำหนด `VGS = −ID·RS` เอง และตรงกับ J1–J5 |
| หน่วย | A) รับ mA/kΩ/V แปลง SI ภายใน; B) SI ตลอด; C) รับหน่วยต่อช่อง | A | ตรงกับตัวอย่างในใบงานและแยกการแปลงหน่วยไว้ที่ขอบโปรแกรม |
| แสดงผล J5 | A) candidate + warning; B) warning อย่างเดียว; C) error | A | ตรวจเทียบค่ามือได้ แต่ไม่รายงานเป็น valid Q-Point |
| รูปแบบโปรแกรม | A) CLI 2 คำสั่งย่อย; B) CLI คำสั่งเดียว; C) Notebook | A | แยกกรณีทดสอบและรันซ้ำได้ง่าย |
| วิธีแก้สมการ | A) Bisection; B) quadratic + กรองราก; C) grid scan | A | มีรากเดียวในช่วงฟิสิกส์ อธิบายง่าย |
| กราฟ | A) Transfer Curve อย่างเดียว; B) overlay Q; C) flag `--plot` | A | พอต่อเวลา 3 ชั่วโมงและตรงกับ minimum features |
| โครงสร้างโค้ด | A) package แยกโมดูล; B) ไฟล์เดียว; C) `src/` แบบตัวอย่าง | A | ตรงกับ Architecture Diagram และตรวจแยกส่วนได้ง่าย |

## 10. Deliverables & Repository Layout

ใช้ Git repository ใหม่ชื่อ `jfet-analyzer` แยกจาก repo BJT เดิม:

```
jfet-analyzer/
├── README.md
├── requirements.txt          # matplotlib
├── .gitignore
├── jfet_analyzer/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   ├── model.py
│   ├── self_bias.py
│   └── plotting.py
├── docs/
│   ├── ideas.md              # Before AI + AI Review
│   ├── design.md             # เอกสารนี้ + Diagram + การอนุมัติ
│   └── validation.md         # J1–J6: Input → Expected → Observed → PASS/FAIL
└── outputs/
    └── transfer_curve.png    # ไฟล์กราฟที่สร้างจากโปรแกรม
```

`README.md` ต้องมีวิธีติดตั้ง/รันคำสั่ง ตัวอย่าง input/output หน่วยที่ใช้ ข้อจำกัดของแบบจำลอง และระบุส่วนที่ AI ช่วยกับส่วนที่นักศึกษาตรวจสอบเอง

## 11. Time Guardrail (คาบ 3 ชั่วโมง)

- Step 3–4: ตรวจ/อนุมัติ `design.md` และ Diagram — ประมาณ 25 นาที
- Step 5: Transfer Model + กราฟ — ประมาณ 40 นาที
- Step 6: Self-Bias Solver + Warning — ประมาณ 30 นาที
- Step 7: รัน J1–J6 และเขียน `validation.md` — ประมาณ 25 นาที
- Step 8: README, commit, push, ส่ง Moodle — ประมาณ 15 นาที
- ถ้าเวลาไม่พอ: คง core features ตาม AC-01 ถึง AC-07 และไม่เพิ่มฟีเจอร์ใหม่นอกเหนือ design นี้

## 12. การอนุมัติ Design

> **Design reviewed and approved by me** — เหตุผล: ขอบเขตแยก Transfer Curve กับ Self-Bias ชัดเจน หน่วยและเงื่อนไขของแบบจำลองถูกกำหนดไว้ครบ รวมถึงกรณี Warning/Error ทำให้ตรวจสอบย้อนหลังได้ และทำเสร็จได้ภายในเวลา 3 ชั่วโมง
