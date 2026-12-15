# JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** สร้างโปรแกรม Python CLI สำหรับคำนวณ N-channel JFET Transfer Characteristic ตามสมการ Shockley, วาดกราฟ `ID (mA)` vs `VGS (V)`, และหา Self-Bias Q-point (`IDQ`, `VGSQ`, `VDSQ`) พร้อมตรวจหน่วยและขอบเขตแบบจำลอง

**Architecture:** แพ็กเกจ `jfet_analyzer` แยกโมดูลคำนวณบริสุทธิ์ (`model.py`, `self_bias.py`), ตัวบันทึกกราฟ (`plotting.py`), และ CLI บาง ๆ (`cli.py`, `__main__.py`) ค่า input จากผู้ใช้เป็น `mA`/`kΩ`/`V` ถูกแปลงเป็น SI ที่ขอบ `cli.py` เท่านั้น ฟังก์ชันคำนวณใช้พารามิเตอร์ที่ระบุหน่วยในชื่อ (`_a`, `_v`, `_ohm`) และคืนค่าเป็น dict

**Tech Stack:** Python 3.12, standard library (`argparse`, `math`, `pathlib`, `sys`), `matplotlib`

**Spec:** `docs/design.md`

## Global Constraints

- รันคำสั่งทั้งหมดจาก repo root `C:\Users\B6811549\Desktop\jfet-analyzer`
- ใช้ Git repository ใหม่ `jfet-analyzer` เท่านั้น ห้ามแตะ repository BJT เดิม
- ไม่ทำ MOSFET, P-channel JFET, AC analysis, Web UI/Flask, SPICE
- dependency ภายนอกมีเพียง `matplotlib`; ห้ามใช้ NumPy/SciPy/Pandas
- Input จากผู้ใช้: `IDSS` เป็น mA, `VP`/`VGS`/`VDD` เป็น V, `RD`/`RS` เป็น kΩ; แปลงเป็น SI (`A`, `Ω`, `V`) ที่ `cli.py` ก่อนเรียกฟังก์ชันคำนวณ; แสดงผล `ID` เป็น mA และแรงดันเป็น V
- `VP = VGS(off) < 0`; ต้องเป็นจำนวนจริง finite: `IDSS > 0`, `VP < 0`, `VDD > 0`, `RD > 0`, `RS > 0`
- สมการ Transfer: `ID = IDSS(1 − VGS/VP)^2` สำหรับ `VP < VGS ≤ 0`; `VGS ≤ VP` → `ID = 0`, status `CUTOFF`; `VGS > 0` → status `MODEL_LIMIT` ไม่คำนวณ `ID`
- ชุดจุดกราฟ 201 จุดตั้งแต่ `VP` ถึง `0 V` รวมปลายทั้งสองข้าง
- Self-Bias: `VGS = −ID·RS`, `VDS = VDD − ID(RD + RS)`; Bisection บน `[0, min(IDSS, −VP/RS)]` ด้วย `f(ID) = ID − IDSS(1 + ID·RS/VP)^2`, หยุดเมื่อ `hi − lo ≤ 1e-9 A` หรือครบ 60 รอบ
- ตรวจ Saturation: `VDS ≥ VGS − VP` โดยเผื่อ tolerance `1e-9 V`
- Status tokens: `OK`, `CUTOFF`, `MODEL_LIMIT`, `WARNING_MODEL_NOT_APPLICABLE`; exit codes: `0` = OK/CUTOFF, `1` = ERROR/MODEL_LIMIT (รวม argparse usage error), `2` = WARNING_MODEL_NOT_APPLICABLE
- กราฟบันทึกเป็น PNG ด้วย backend `Agg` เท่านั้น ห้ามเรียก `plt.show()`; แกน x = `VGS (V)`, แกน y = `ID (mA)`; ค่าเริ่มต้น `--out outputs/transfer_curve.png`
- CLI flags: `transfer --idss-ma --vp-v [--vgs-v] [--out]`; `selfbias --idss-ma --vp-v --vdd-v --rd-kohm --rs-kohm`
- ข้อความ CLI/status เป็นภาษาอังกฤษ เอกสารเป็นภาษาไทย
- ไม่ใช้ pytest framework ใน scope หลัก; ยืนยันด้วยคำสั่ง CLI จริงและ `python -c` checks แล้วบันทึกผลใน `docs/validation.md`
- ห้ามรายงานค่าของ J5 ว่าเป็น Q-point ที่ใช้ได้; ต้องมี warning เสมอ
- ทุก commit ต้องมีไฟล์ที่เกี่ยวข้องเท่านั้น และข้อความ commit ตามที่ระบุในแต่ละ Task

## Review Focus

1. Input ที่ไม่ finite หรือผิดเงื่อนไขผ่าน CLI (`--idss-ma nan`, `--idss-ma 0`, `--vp-v 0`, `--vdd-v inf`) — คาดหวังข้อความ `Error:` และ exit 1 โดยไม่มี traceback ไม่มีผลลัพธ์ตัวเลข และไม่สร้างไฟล์กราฟ
2. ขาด argument ที่จำเป็นหรือระบุ subcommand ที่ไม่รู้จัก — คาดหวัง exit 1 (ไม่ใช่ exit 2 แบบ default ของ argparse) และไม่มี traceback
3. Probe ที่ `VGS < VP` หรือ `VGS = VP` — คาดหวัง `CUTOFF`, `ID = 0.000 mA`, exit 0, ยังบันทึกกราฟได้ และไม่ crash; probe นอกช่วงต้องไม่ถูกวาดนอกช่วงกราฟ
4. รัน `transfer` โดยไม่ใส่ `--vgs-v` — คาดหวังสร้างกราฟและ exit 0 โดยไม่มีบรรทัด `Probe VGS`/`Status`
5. `--out` ชี้ไปยัง directory ที่ยังไม่มี หรือไฟล์เดิมมีอยู่แล้ว — คาดหวังสร้าง parent directory ให้และเขียนทับไฟล์เดิมได้สำเร็จเป็น PNG ที่อ่านได้

---

### Task 1: Package scaffold + Transfer model

**Files:**
- Create: `jfet_analyzer/__init__.py`
- Create: `jfet_analyzer/model.py`

**Interfaces:**
- Consumes: ไม่มี (Task แรก)
- Produces:
  - `validate_device_params(idss_a: float, vp_v: float) -> None` — raise `ValueError` เมื่อค่าไม่ finite, `IDSS ≤ 0`, หรือ `VP ≥ 0`
  - `transfer_id(idss_a: float, vp_v: float, vgs_v: float) -> dict` — คืน `{"id_a": float | None, "status": str, "message": str}` โดย status เป็น `"OK"`, `"CUTOFF"`, หรือ `"MODEL_LIMIT"`

- [ ] **Step 1: สร้าง package และเขียน checks ที่ยัง fail (ยังไม่มี `model.py`)**

```powershell
python -c "from jfet_analyzer.model import transfer_id; print(transfer_id(0.008, -4.0, 0.0))"
```

Expected: FAIL ด้วย `ModuleNotFoundError: No module named 'jfet_analyzer.model'`

- [ ] **Step 2: สร้าง `jfet_analyzer/__init__.py` (ไฟล์ว่าง) และ `jfet_analyzer/model.py`**

Implement:
- `validate_device_params(idss_a, vp_v)` ตรวจ `math.isfinite` ของทั้งสองค่า, `idss_a > 0`, `vp_v < 0`; error message ต้องบอกชื่อพารามิเตอร์และเหตุผล (เช่น `"IDSS must be > 0"`, `"VP must be < 0 for N-channel JFET"`)
- `transfer_id(idss_a, vp_v, vgs_v)`:
  - เรียก `validate_device_params`; ตรวจ `math.isfinite(vgs_v)` ไม่ผ่านให้ raise `ValueError("VGS must be a finite number")`
  - `vgs_v <= vp_v` → `id_a = 0.0`, status `"CUTOFF"`, message อธิบายว่า cutoff
  - `vgs_v > 0` → `id_a = None`, status `"MODEL_LIMIT"`, message ระบุว่านอกช่วง `VP <= VGS <= 0`
  - กรณีอื่น (`vp_v < vgs_v <= 0`) → `id_a = idss_a * (1 - vgs_v / vp_v) ** 2`, status `"OK"`

- [ ] **Step 3: รัน checks ให้ผ่าน**

```powershell
python -c "from jfet_analyzer.model import transfer_id as t; r=t(0.008,-4.0,0.0); assert r['status']=='OK' and abs(r['id_a']-0.008)<1e-12, r; r=t(0.008,-4.0,-4.0); assert r['status']=='CUTOFF' and r['id_a']==0.0, r; r=t(0.008,-4.0,-5.0); assert r['status']=='CUTOFF' and r['id_a']==0.0, r; r=t(0.008,-4.0,-2.0); assert r['status']=='OK' and abs(r['id_a']-0.002)<1e-12, r; r=t(0.008,-4.0,0.5); assert r['status']=='MODEL_LIMIT' and r['id_a'] is None, r; print('transfer_id ok')"
python -c "from jfet_analyzer.model import validate_device_params, transfer_id
for args in [(0.008, 0.0), (0.008, 4.0), (0.0, -4.0), (-0.008, -4.0), (float('nan'), -4.0), (0.008, float('inf'))]:
    try:
        validate_device_params(*args)
        raise SystemExit(f'expected ValueError for {args}')
    except ValueError:
        pass
try:
    transfer_id(0.008, -4.0, float('inf'))
    raise SystemExit('expected ValueError for non-finite VGS')
except ValueError:
    pass
print('validation ok')"
```

Expected: `transfer_id ok` และ `validation ok`

- [ ] **Step 4: Commit**

```powershell
git add jfet_analyzer/__init__.py jfet_analyzer/model.py
git commit -m "feat: add JFET transfer model and validation"
```

---

### Task 2: Generate transfer curve points

**Files:**
- Modify: `jfet_analyzer/model.py`

**Interfaces:**
- Consumes: `validate_device_params`, `transfer_id` จาก Task 1
- Produces: `generate_curve(idss_a: float, vp_v: float, n_points: int = 201) -> list[dict]` — คืน list ของ `{"vgs_v": float, "id_a": float}` จำนวน `n_points` จุด เรียงจาก `vp_v` ถึง `0.0` แบบรวมปลาย; raise `ValueError` ถ้า `n_points < 2`

- [ ] **Step 1: เขียน check ที่ยัง fail**

```powershell
python -c "from jfet_analyzer.model import generate_curve; print(generate_curve(0.008, -4.0))"
```

Expected: FAIL ด้วย `ImportError: cannot import name 'generate_curve'`

- [ ] **Step 2: เพิ่ม `generate_curve` ใน `jfet_analyzer/model.py`**

- เรียก `validate_device_params(idss_a, vp_v)`
- ตรวจ `isinstance(n_points, int)` และ `n_points >= 2`; ไม่ผ่านให้ raise `ValueError`
- สร้างจุด `vgs_i = vp_v + i * (0.0 - vp_v) / (n_points - 1)` สำหรับ `i = 0 .. n_points - 1`
- แต่ละจุดใช้ `id_a` จาก `transfer_id(idss_a, vp_v, vgs_i)["id_a"]` เพื่อให้กติกา cutoff/Shockley ตรงกัน

- [ ] **Step 3: รัน checks ให้ผ่าน**

```powershell
python -c "from jfet_analyzer.model import generate_curve as g; p=g(0.008,-4.0); assert len(p)==201; assert abs(p[0]['vgs_v']+4.0)<1e-12 and p[0]['id_a']==0.0; assert abs(p[-1]['vgs_v'])<1e-12 and abs(p[-1]['id_a']-0.008)<1e-12; assert abs(p[100]['vgs_v']+2.0)<1e-12 and abs(p[100]['id_a']-0.002)<1e-12; print('curve ok')
try:
    g(0.008,-4.0,n_points=1)
    raise SystemExit('expected ValueError')
except ValueError:
    pass"
```

Expected: `curve ok` (ไม่มี `SystemExit`)

- [ ] **Step 4: Commit**

```powershell
git add jfet_analyzer/model.py
git commit -m "feat: generate Shockley transfer curve points"
```

---

### Task 3: Save transfer curve PNG

**Files:**
- Create: `jfet_analyzer/plotting.py`
- Create: `requirements.txt` (บรรทัดเดียว: `matplotlib`)

**Interfaces:**
- Consumes: `generate_curve` (สำหรับ checks) และรูปแบบจุด `{"vgs_v", "id_a"}` จาก Task 2
- Produces: `save_transfer_plot(points: list[dict], out_path: str | Path, idss_ma: float, vp_v: float, probe_vgs_v: float | None = None) -> Path` — บันทึก PNG และคืน `Path` ของไฟล์

- [ ] **Step 1: เขียน check ที่ยัง fail**

```powershell
python -c "from jfet_analyzer.plotting import save_transfer_plot; print(save_transfer_plot)"
```

Expected: FAIL ด้วย `ModuleNotFoundError: No module named 'jfet_analyzer.plotting'`

- [ ] **Step 2: สร้าง `requirements.txt` และ `jfet_analyzer/plotting.py`**

Requirements ของฟังก์ชัน `save_transfer_plot`:
- ตั้ง backend `Agg` ก่อน import `pyplot` (`import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt`)
- แปลงจุดเป็น `x = [p["vgs_v"] ...]`, `y = [p["id_a"] * 1000.0 ...]` (mA)
- วาดเส้นกราฟ, `ax.set_xlabel("VGS (V)")`, `ax.set_ylabel("ID (mA)")`, title `"N-channel JFET Transfer Characteristic (Shockley)"`, เปิด grid, แสดง legend
- ทำเครื่องหมายจุด `(vp_v, 0.0)` และ `(0.0, idss_ma)` ด้วย marker/legend labels ที่แยกแยะได้ (เช่น `"VP"` และ `"IDSS"`)
- ถ้า `probe_vgs_v is not None` และ `vp_v <= probe_vgs_v <= 0.0`: คำนวณ `id_ma = idss_ma * (1 - probe_vgs_v / vp_v) ** 2` แล้ว mark จุด `(probe_vgs_v, id_ma)` และ label ว่าเป็น probe; ถ้า `probe_vgs_v` อยู่นอกช่วงนี้ให้ข้ามการ mark โดยไม่ error (กราฟยังคงช่วง `VP` ถึง `0`)
- `out_path = Path(out_path)`; `out_path.parent.mkdir(parents=True, exist_ok=True)`; บันทึกด้วย `fig.savefig(out_path, dpi=120, bbox_inches="tight")`; `plt.close(fig)`; คืน `out_path`
- ห้ามเรียก `plt.show()`

- [ ] **Step 3: รัน checks ให้ผ่าน**

```powershell
python -c "import tempfile; from pathlib import Path; from jfet_analyzer.model import generate_curve; from jfet_analyzer.plotting import save_transfer_plot as s; pts=generate_curve(0.008,-4.0); d=Path(tempfile.mkdtemp()); p=d/'nested'/'curve.png'; out=s(pts,p,8.0,-4.0,probe_vgs_v=-2.0); assert out==p and p.exists() and p.read_bytes().startswith(b'\x89PNG'), out; out2=s(pts,p,8.0,-4.0,probe_vgs_v=-5.0); assert out2==p and p.exists(); out3=s(pts,p,8.0,-4.0); assert out3==p and p.exists(); print('plot ok', p)"
```

Expected: `plot ok <temp path>` (ผ่านทั้ง probe ในช่วง, probe นอกช่วง, และไม่ใส่ probe; มีการสร้าง nested directory และเขียนทับไฟล์เดิม)

- [ ] **Step 4: Commit**

```powershell
git add jfet_analyzer/plotting.py requirements.txt
git commit -m "feat: save transfer characteristic plot as PNG"
```

---

### Task 4: Self-bias solver and saturation check

**Files:**
- Create: `jfet_analyzer/self_bias.py`

**Interfaces:**
- Consumes: `validate_device_params` จาก Task 1
- Produces:
  - `validate_bias_params(idss_a: float, vp_v: float, vdd_v: float, rd_ohm: float, rs_ohm: float) -> None`
  - `solve_self_bias(idss_a: float, vp_v: float, vdd_v: float, rd_ohm: float, rs_ohm: float, tol_a: float = 1e-9, max_iterations: int = 60) -> dict` — คืน keys: `idq_a`, `vgsq_v`, `vdsq_v`, `status`, `saturation_ok`, `vds_limit_v`, `residual_shockley_a`, `residual_selfbias_v`, `message`

- [ ] **Step 1: เขียน check ที่ยัง fail**

```powershell
python -c "from jfet_analyzer.self_bias import solve_self_bias; print(solve_self_bias(0.008,-4.0,15.0,2000.0,1000.0))"
```

Expected: FAIL ด้วย `ModuleNotFoundError: No module named 'jfet_analyzer.self_bias'`

- [ ] **Step 2: สร้าง `jfet_analyzer/self_bias.py`**

Implement:
- `validate_bias_params`: เรียก `validate_device_params(idss_a, vp_v)` แล้วตรวจ `vdd_v`, `rd_ohm`, `rs_ohm` ว่าทั้งหมด finite และ `> 0`; raise `ValueError` ที่ระบุชื่อพารามิเตอร์เมื่อไม่ผ่าน
- `solve_self_bias`:
  1. เรียก `validate_bias_params`
  2. `lo = 0.0`; `hi = min(idss_a, -vp_v / rs_ohm)`
  3. ฟังก์ชันภายใน `f(x) = x - idss_a * (1 + x * rs_ohm / vp_v) ** 2`
  4. Bisection: ทำซ้ำไม่เกิน `max_iterations`; ถ้า `hi - lo <= tol_a` ให้หยุด; `mid = (lo + hi) / 2.0`; ถ้า `f(mid) < 0` ให้ `lo = mid` ไม่อย่างนั้นให้ `hi = mid`
  5. `idq_a = (lo + hi) / 2.0`; `vgsq_v = -idq_a * rs_ohm`; `vdsq_v = vdd_v - idq_a * (rd_ohm + rs_ohm)`
  6. `vds_limit_v = vgsq_v - vp_v`; `saturation_ok = vdsq_v >= vds_limit_v - 1e-9`
  7. `residual_shockley_a = abs(idq_a - idss_a * (1 - vgsq_v / vp_v) ** 2)`; `residual_selfbias_v = abs(vgsq_v + idq_a * rs_ohm)`
  8. `status = "OK"` ถ้า `saturation_ok` เป็นจริง ไม่อย่างนั้นเป็น `"WARNING_MODEL_NOT_APPLICABLE"`
  9. `message`: กรณี OK = `"Saturation condition satisfied: VDSQ >= VGSQ - VP"`; กรณี warning = `"VDSQ < VGSQ - VP; computed values are candidates from the saturation equations, NOT a valid Q-point"`

- [ ] **Step 3: รัน checks ให้ผ่าน (J4, J5 และ invalid inputs)**

```powershell
python -c "from jfet_analyzer.self_bias import solve_self_bias as s; r=s(0.008,-4.0,15.0,2000.0,1000.0); assert r['status']=='OK' and r['saturation_ok'] is True; assert abs(r['idq_a']-0.002)<1e-8; assert abs(r['vgsq_v']+2.0)<1e-5; assert abs(r['vdsq_v']-9.0)<1e-5; assert abs(r['vds_limit_v']-2.0)<1e-5; assert r['residual_selfbias_v']<1e-12; assert r['residual_shockley_a']<1e-8; print('J4 solver ok', r)"
python -c "from jfet_analyzer.self_bias import solve_self_bias as s; r=s(0.008,-4.0,6.0,2000.0,1000.0); assert r['status']=='WARNING_MODEL_NOT_APPLICABLE' and r['saturation_ok'] is False; assert abs(r['idq_a']-0.002)<1e-8 and abs(r['vgsq_v']+2.0)<1e-5 and abs(r['vdsq_v']-0.0)<1e-5; assert abs(r['vds_limit_v']-2.0)<1e-5; assert 'NOT a valid Q-point' in r['message']; print('J5 solver ok', r)"
python -c "from jfet_analyzer.self_bias import solve_self_bias as s
cases=[(0.008,0.0,15.0,2000.0,1000.0),(0.0,-4.0,15.0,2000.0,1000.0),(0.008,-4.0,0.0,2000.0,1000.0),(0.008,-4.0,15.0,0.0,1000.0),(0.008,-4.0,15.0,2000.0,0.0),(0.008,-4.0,float('nan'),2000.0,1000.0),(0.008,-4.0,15.0,float('inf'),1000.0)]
for c in cases:
    try:
        s(*c); raise SystemExit(f'expected ValueError for {c}')
    except ValueError: pass
print('bias validation ok')"
```

Expected: `J4 solver ok ...`, `J5 solver ok ...`, `bias validation ok`

- [ ] **Step 4: Commit**

```powershell
git add jfet_analyzer/self_bias.py
git commit -m "feat: solve self-bias Q-point with bisection and model check"
```

---

### Task 5: CLI `transfer` subcommand

**Files:**
- Create: `jfet_analyzer/cli.py`
- Create: `jfet_analyzer/__main__.py`

**Interfaces:**
- Consumes: `validate_device_params`, `transfer_id`, `generate_curve` (Task 1–2); `save_transfer_plot` (Task 3)
- Produces:
  - `main(argv: list[str] | None = None) -> int` — คืน exit code; `__main__.py` ทำ `raise SystemExit(main())`
  - CLI: `python -m jfet_analyzer transfer --idss-ma <mA> --vp-v <V> [--vgs-v <V>] [--out <path>]`

- [ ] **Step 1: เขียน check ที่ยัง fail**

```powershell
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v 0
```

Expected: FAIL (ยังไม่มี `jfet_analyzer/__main__.py` / `cli.py`)

- [ ] **Step 2: สร้าง `jfet_analyzer/cli.py` และ `jfet_analyzer/__main__.py`**

Requirements ของ CLI:
- ใช้ `argparse` แบบ subparsers (`dest="command"`, required) โดยใช้ subclass ของ `ArgumentParser` ที่ override `error(self, message)` ให้พิมพ์ usage ไป `sys.stderr` และ `self.exit(1, f"error: {message}\n")` เพื่อให้ usage error เป็น exit 1
- subcommand `transfer` มี arguments: `--idss-ma` (float, required), `--vp-v` (float, required), `--vgs-v` (float, optional), `--out` (default `"outputs/transfer_curve.png"`)
- แปลง `idss_a = args.idss_ma / 1000.0`; ส่งค่า SI เข้า `transfer_id` / `generate_curve`; ส่ง `args.idss_ma`, `args.vp_v`, `probe_vgs_v=args.vgs_v` เข้า `save_transfer_plot`
- ลำดับการทำงาน: ตรวจ/คำนวณ probe (ถ้ามี) → ถ้า `status == "MODEL_LIMIT"` พิมพ์ `Error: MODEL_LIMIT: <message>` ไป `sys.stderr` แล้ว return 1 โดยไม่สร้างกราฟและไม่พิมพ์ค่า `ID` → สร้าง curve → บันทึกกราฟ → พิมพ์ผล → return 0
- จับ `(ValueError, OSError)` แล้วพิมพ์ `Error: <message>` ไป `sys.stderr`, return 1 (ไม่มี traceback)
- รูปแบบ stdout ที่ต้องได้:
  - บรรทัดแรก: `Transfer Characteristic — N-channel JFET (Shockley)`
  - บรรทัดถัดไป: `  IDSS = {idss_ma:.3f} mA, VP = {vp_v:.3f} V`
  - ถ้ามี probe:
    - `  Probe VGS = {vgs_v:.3f} V -> ID = {id_ma:.3f} mA` (กรณี CUTOFF ใช้ `0.000`)
    - `  Status: {status}` (`OK` หรือ `CUTOFF`)
  - ถ้าไม่มี probe: `  Curve: {len(points)} points, VGS from {vp_v:.3f} V to 0.000 V`
  - บรรทัดสุดท้าย: `  Plot: {saved_path.as_posix()}`
- `__main__.py`: `from .cli import main` และ `raise SystemExit(main())`

- [ ] **Step 3: รัน checks ให้ผ่าน**

```powershell
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v 0 --out outputs/_check_j1.png; "exit=$LASTEXITCODE"
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v -4 --out outputs/_check_j2.png; "exit=$LASTEXITCODE"
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v -2 --out outputs/_check_j3.png; "exit=$LASTEXITCODE"
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v -5 --out outputs/_check_cutoff.png; "exit=$LASTEXITCODE"
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --out outputs/_check_curve.png; "exit=$LASTEXITCODE"
Remove-Item outputs/_should_not_exist.png, outputs/_x.png -ErrorAction SilentlyContinue; python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v 0.5 --out outputs/_should_not_exist.png; "exit=$LASTEXITCODE"; Test-Path outputs/_should_not_exist.png
python -m jfet_analyzer transfer --idss-ma nan --vp-v -4 --out outputs/_x.png; "exit=$LASTEXITCODE"
python -m jfet_analyzer transfer --idss-ma 8; "exit=$LASTEXITCODE"
python -m jfet_analyzer bogus; "exit=$LASTEXITCODE"
```

Expected:
- J1: exit 0; มี `IDSS = 8.000 mA, VP = -4.000 V`, `Probe VGS = 0.000 V -> ID = 8.000 mA`, `Status: OK`, `Plot: outputs/_check_j1.png`
- J2: exit 0; `Probe VGS = -4.000 V -> ID = 0.000 mA`, `Status: CUTOFF`, มีไฟล์ `outputs/_check_j2.png`
- J3: exit 0; `Probe VGS = -2.000 V -> ID = 2.000 mA`, `Status: OK`
- cutoff probe `-5`: exit 0; `ID = 0.000 mA`, `Status: CUTOFF`, มีไฟล์ `outputs/_check_cutoff.png`
- ไม่มี probe: exit 0; `Curve: 201 points, VGS from -4.000 V to 0.000 V`, `Plot: outputs/_check_curve.png`; ไม่มี `Probe VGS` และไม่มี `Status:`
- `--vgs-v 0.5`: exit 1; stderr มี `MODEL_LIMIT`; ไม่มีบรรทัด `ID =`; `Test-Path` คืน `False`
- `--idss-ma nan`: exit 1; stderr ขึ้นต้น `Error:`; ไม่มี traceback; ไม่มีไฟล์ `outputs/_x.png`
- ขาด `--vp-v`: exit 1; stderr มี usage/error; ไม่มี traceback
- `bogus`: exit 1; stderr มี error; ไม่มี traceback

```powershell
Remove-Item outputs/_check_*.png -ErrorAction SilentlyContinue
```

- [ ] **Step 4: Commit**

```powershell
git add jfet_analyzer/cli.py jfet_analyzer/__main__.py
git commit -m "feat: add transfer subcommand to CLI"
```

---

### Task 6: CLI `selfbias` subcommand

**Files:**
- Modify: `jfet_analyzer/cli.py`

**Interfaces:**
- Consumes: `solve_self_bias` (Task 4); `main`, parser และ error handling จาก Task 5
- Produces: CLI `python -m jfet_analyzer selfbias --idss-ma <mA> --vp-v <V> --vdd-v <V> --rd-kohm <kΩ> --rs-kohm <kΩ>`

- [ ] **Step 1: เขียน check ที่ยัง fail**

```powershell
python -m jfet_analyzer selfbias --idss-ma 8 --vp-v -4 --vdd-v 15 --rd-kohm 2 --rs-kohm 1
```

Expected: FAIL (ยังไม่มี subcommand `selfbias`; exit 1)

- [ ] **Step 2: เพิ่ม subparser `selfbias` และ branch ใน `main()` ของ `jfet_analyzer/cli.py`**

Requirements:
- arguments (float, required ทั้งหมด): `--idss-ma`, `--vp-v`, `--vdd-v`, `--rd-kohm`, `--rs-kohm`
- แปลง `idss_a = args.idss_ma / 1000.0`, `rd_ohm = args.rd_kohm * 1000.0`, `rs_ohm = args.rs_kohm * 1000.0`; `vdd_v` และ `vp_v` เป็น V อยู่แล้ว
- เรียก `solve_self_bias(idss_a, vp_v, vdd_v, rd_ohm, rs_ohm)`
- จับ `ValueError` แล้วพิมพ์ `Error: <message>` ไป `sys.stderr`, return 1
- รูปแบบ stdout ที่ต้องได้:
  - `Self-Bias Q-Point — N-channel JFET`
  - `  IDQ  = {idq_ma:.3f} mA`
  - `  VGSQ = {vgsq_v:.3f} V`
  - `  VDSQ = {vdsq_v:.3f} V`
  - `  Check VGSQ + IDQ*RS = 0 : residual = {residual_selfbias_v:.2e} V`
  - `  Check Shockley ID equation : residual = {residual_shockley_a:.2e} A`
  - `  Check VDSQ >= VGSQ - VP : {PASS|FAIL} (limit {vds_limit_v:.3f} V)` — ใช้ `PASS` เมื่อ `saturation_ok` เป็นจริง ไม่อย่างนั้น `FAIL`
  - `  Status: {status}`
  - ถ้า status เป็น `WARNING_MODEL_NOT_APPLICABLE` เพิ่มบรรทัด `  WARNING: {message}` (message จาก `solve_self_bias` ที่มีข้อความ `NOT a valid Q-point`)
- return 0 เมื่อ status `OK`; return 2 เมื่อ status `WARNING_MODEL_NOT_APPLICABLE`

- [ ] **Step 3: รัน checks ให้ผ่าน (J4, J5, J6)**

```powershell
python -m jfet_analyzer selfbias --idss-ma 8 --vp-v -4 --vdd-v 15 --rd-kohm 2 --rs-kohm 1; "exit=$LASTEXITCODE"
python -m jfet_analyzer selfbias --idss-ma 8 --vp-v -4 --vdd-v 6 --rd-kohm 2 --rs-kohm 1; "exit=$LASTEXITCODE"
python -m jfet_analyzer selfbias --idss-ma 8 --vp-v 4 --vdd-v 15 --rd-kohm 2 --rs-kohm 1; "exit=$LASTEXITCODE"
python -m jfet_analyzer selfbias --idss-ma 8 --vp-v -4 --vdd-v nan --rd-kohm 2 --rs-kohm 1; "exit=$LASTEXITCODE"
python -m jfet_analyzer selfbias --idss-ma 8 --vp-v -4 --vdd-v 15 --rd-kohm 2 --rs-kohm 0; "exit=$LASTEXITCODE"
```

Expected:
- J4: exit 0; `IDQ  = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 9.000 V`, `Check VDSQ >= VGSQ - VP : PASS (limit 2.000 V)`, `Status: OK`; ไม่มีบรรทัด `WARNING:`
- J5: exit 2; `IDQ  = 2.000 mA`, `VGSQ = -2.000 V`, `VDSQ = 0.000 V`, `Check VDSQ >= VGSQ - VP : FAIL (limit 2.000 V)`, `Status: WARNING_MODEL_NOT_APPLICABLE`, มีบรรทัด `WARNING:` ที่มี `NOT a valid Q-point`
- `--vp-v 4`: exit 1; stderr ขึ้นต้น `Error:`; ไม่มีบรรทัดผลลัพธ์ตัวเลข; ไม่มี traceback
- `--vdd-v nan`: exit 1; stderr ขึ้นต้น `Error:`; ไม่มี traceback
- `--rs-kohm 0`: exit 1; stderr ขึ้นต้น `Error:`; ไม่มี traceback

- [ ] **Step 4: Commit**

```powershell
git add jfet_analyzer/cli.py
git commit -m "feat: add selfbias subcommand with model-validity warning"
```

---

### Task 7: Final artifact, README, validation evidence

**Files:**
- Create: `README.md`
- Create: `docs/validation.md`
- Create: `outputs/transfer_curve.png` (สร้างจากคำสั่งจริง ไม่ได้เขียนมือ)

**Interfaces:**
- Consumes: CLI ทั้งหมดจาก Task 5–6
- Produces: หลักฐานการรัน J1–J6 และเอกสารประกอบการส่ง

- [ ] **Step 1: สร้างกราฟหลักจากคำสั่งตัวอย่าง**

```powershell
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v -2; "exit=$LASTEXITCODE"
```

Expected: exit 0, `Status: OK`, `Plot: outputs/transfer_curve.png`, มีไฟล์ `outputs/transfer_curve.png` ที่เป็น PNG และเปิดดูแล้วเห็นแกน `VGS (V)`, `ID (mA)`, grid, จุด `VP`, `IDSS`, probe

- [ ] **Step 2: รัน J1–J6 จริงและเก็บ observed output**

```powershell
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v 0; "exit=$LASTEXITCODE"
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v -4; "exit=$LASTEXITCODE"
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v -2; "exit=$LASTEXITCODE"
python -m jfet_analyzer selfbias --idss-ma 8 --vp-v -4 --vdd-v 15 --rd-kohm 2 --rs-kohm 1; "exit=$LASTEXITCODE"
python -m jfet_analyzer selfbias --idss-ma 8 --vp-v -4 --vdd-v 6 --rd-kohm 2 --rs-kohm 1; "exit=$LASTEXITCODE"
python -m jfet_analyzer selfbias --idss-ma 8 --vp-v 4 --vdd-v 15 --rd-kohm 2 --rs-kohm 1; "exit=$LASTEXITCODE"
python -m jfet_analyzer transfer --idss-ma 8 --vp-v -4 --vgs-v 1; "exit=$LASTEXITCODE"
```

Expected: J1 exit 0 (`ID=8.000 mA`, `OK`); J2 exit 0 (`ID=0.000 mA`, `CUTOFF`); J3 exit 0 (`ID=2.000 mA`, `OK`); J4 exit 0 (`IDQ=2.000 mA`, `VGSQ=-2.000 V`, `VDSQ=9.000 V`, `OK`); J5 exit 2 (`IDQ=2.000 mA`, `VGSQ=-2.000 V`, `VDSQ=0.000 V`, `WARNING_MODEL_NOT_APPLICABLE`); J6 selfbias `--vp-v 4` exit 1; J6 transfer `--vgs-v 1` exit 1 (`MODEL_LIMIT`)
- ถ้าผล observed ไม่ตรง Expected: ห้ามเขียน PASS ปลอม; แก้โค้ด รันใหม่ จนตรง
- คำสั่ง J3 จะทิ้ง `outputs/transfer_curve.png` เป็นกราฟหลักล่าสุดที่มี probe `-2 V`

- [ ] **Step 3: เขียน `docs/validation.md` จากผลรันจริง**

ต้องมี:
- ตารางคอลัมน์ `Case | Input / คำสั่งที่รัน | Expected (อ้างอิงสมการ/คำนวณมือ) | Observed (ผลรันจริง + exit code) | PASS/FAIL` อย่างน้อย 6 แถว: J1, J2, J3, J4, J5, J6 (แยก J6a `VP ≥ 0` และ J6b `VGS > 0` ได้)
- การแทนค่าคำนวณมือ Transfer (J3): `ID = 8 mA × (1 − (−2 V)/(−4 V))^2 = 8 mA × (0.5)^2 = 2 mA`
- การคำนวณมือ Self-Bias (J4): แทน `VGS = −ID·RS` ในสมการ Shockley ได้ `ID = 8(1 − ID/4)^2` (ID เป็น mA, RS = 1 kΩ) → `ID^2 − 10·ID + 16 = 0` → ราก `ID = 2 mA` และ `ID = 8 mA`; ตรวจ `VGS = −ID·RS`: ราก 2 mA → `VGS = −2 V` อยู่ในช่วง `−4 V ≤ VGS ≤ 0` (physical root), ราก 8 mA → `VGS = −8 V < VP` ใช้ไม่ได้; ดังนั้น `IDQ = 2 mA`, `VGSQ = −2 V`, `VDSQ = 15 − 2 mA × (2 kΩ + 1 kΩ) = 9 V`, `VGSQ − VP = 2 V`, `9 V ≥ 2 V` → Saturation OK
- J5: ใช้ `IDQ`/`VGSQ` เดิม แต่ `VDSQ = 6 − 2 mA × 3 kΩ = 0 V < VGSQ − VP = 2 V` → ต้องเป็น `WARNING_MODEL_NOT_APPLICABLE` (exit 2) และแสดง candidate values ไม่ใช่ valid Q-point
- ระบุว่า J4 กับ J5 มี `IDQ`/`VGSQ` เท่ากัน แต่ `VDSQ` ต่างกัน
- บันทึกหลักฐานการรันจริง (ข้อความ output ที่คัดลอกมาจาก terminal) และ exit codes; ห้ามใช้ภาพกราฟแทนผลคำนวณ
- ระบุว่านักศึกษาต้องตรวจสอบการแทนค่าและผลรันด้วยตนเองก่อนส่ง (ไม่ลงนามแทนนักศึกษา)

- [ ] **Step 4: เขียน `README.md`**

ต้องมี:
- ชื่อโปรเจกต์และคำอธิบายสั้น ๆ ว่าเป็น N-channel JFET Transfer Curve + Self-Bias Q-point CLI
- วิธีติดตั้ง: `python -m venv .venv`, `.\.venv\Scripts\Activate.ps1`, `python -m pip install -r requirements.txt`
- คำสั่งรันทั้งสอง subcommand พร้อมคำอธิบาย flag และหน่วย (`mA`, `kΩ`, `V`)
- ตัวอย่าง input/output จริงจาก Task 7 Step 2 (ทั้ง Transfer J3 และ Self-Bias J4/J5 warning)
- กติกาหน่วย: input `mA`, `kΩ`, `V`; ภายในเป็น SI; output `mA`, `V`
- สรุป status tokens, exit codes และข้อจำกัดของแบบจำลอง (`VP < 0`, `VP ≤ VGS ≤ 0`, Saturation `VDS ≥ VGS − VP`, ไม่มี AC/MOSFET/Web/SPICE)
- โครงสร้างโปรเจกต์และลิงก์ไป `docs/design.md`, `docs/validation.md`, `outputs/transfer_curve.png`
- ส่วน "AI Assistance" ระบุว่าส่วนใด AI ช่วยร่าง (สูตร ฟังก์ชัน CLI เอกสาร) และส่วนใดนักศึกษาตรวจสอบเอง (การคำนวณมือ การรัน CLI จริง การตรวจกราฟและผลลัพธ์)

- [ ] **Step 5: ตรวจสภาพ repo และ commit**

```powershell
git status --short
git add README.md docs/validation.md outputs/transfer_curve.png
git commit -m "docs: add README and validation evidence"
git log --oneline -7
```

Expected: ไม่มีไฟล์ `_check_*` หรือไฟล์ชั่วคราวค้างอยู่; มี commit ครบตาม Task 1–7; `git status` สะอาด

- [ ] **Step 6: ขั้นตอนของนักศึกษาก่อนส่ง (ไม่ทำแทน)**

- เปิด `README.md`, `docs/validation.md`, `docs/design.md`, `docs/ideas.md` ตรวจและแก้ให้เป็นคำของตนเอง
- ตรวจกราฟ `outputs/transfer_curve.png` ด้วยตาและยืนยันหน่วย/จุดสำคัญ
- สร้าง GitHub repository ใหม่ชื่อ `jfet-analyzer` (ห้ามใช้ repo BJT เดิม) แล้วรัน:
  ```powershell
  git remote add origin https://github.com/<USERNAME>/jfet-analyzer.git
  git push -u origin main
  git rev-parse HEAD
  ```
- นำ URL และ Commit SHA ไปส่งใน Moodle
