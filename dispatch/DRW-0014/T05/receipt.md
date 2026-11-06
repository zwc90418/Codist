# DRW-0014 T05 收据 — 三档处置 / 四通道 / 四阻塞点

> **A5 补记（post-hoc，2026-11-06）**：本收据由 M4 收口后的复跑生成，**不是施工当时写的**。
> `drawings/DRW-0014.md` 的 T05 在 `declarations.created` 里声明了本文件，但 M4 收口时
> 由 A6 直接产出 `docs/closure/M4.json`（59 条证据），A5（任务收据）没有派工，本文件直到
> 本轮 A5b 才存在。下面每条只写**本轮实测**的命令、退出码、输出摘要与时间；不回填
> “当时通过”，也不把复跑结论冒充施工当时的记录。

- **图纸**：`DRW-0014` rev1，schema `codist/drawing@6`；`drawing_hash = 16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`
  （注册事件 `drawing.validated` seq **173**）。
- **收口**：`M4` 已关闭，`milestone.closed` seq **174**，
  `evidence_digest = 23e55e4525e4e658707f8fd8268ad0c71865dee8af25d08c7c7dc812d1a1ad66`。
- **任务**：T05（kind `baseline`），判据 AC-119 / AC-120；REQ-98。
- **执行时间**：2026-11-06T20:09:11+08:00（Asia/Shanghai）；解释器 `py -3` = Python 3.12.9；
  `$env:PYTHONPATH = F:\codist\src`；仓库根 `F:\codist`，HEAD `8b05603`。
- **复跑入口**：`py -3 dispatch/M4/A5/rerun_evidence.py --task T05`；
  原始输出（命令、退出码、原始 hash、工作树前后状态）在 `dispatch/M4/A5/logs/T05.log`。
## 1 证据逐条复跑（4 条）

命令原文取自 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`, `task=T05`）；
`{python}` 按仓库惯例换成 `py -3`。输出 sha256 是**本次复跑**的归一化 hash
（口径见 §4）；“与 closure”一列是拿它与 `closure.output_sha256` 逐字比较的结果。

| evidence | 命令原文 | expect_exit | closure.actual_exit | 本次复跑 exit | 输出 sha256（本次复跑，归一化） | 与 closure | 判定的 AC |
|---|---|---|---|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_arch_impact_gate` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-119 |
| C-02 | `py -3 -m unittest tests.test_arch_unblock` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-120 |
| C-03 | `py -3 -m unittest tests.test_impact_matrix` | 0 | 0 | **0** | `f3a7f2e2b6065225efb043bb5313fdb703398fb1454b33297f18ed9e7f51501a` | 一致 | AC-119/120（矩阵回归） |
| C-04 | `py -3 -m codist.impact status` | 0 | 0 | **0** | `1b33083f209519baf53a15bb25f8d4e9988912ae325b6d0a920a30f5d552a05a` | 一致 | AC-119（状态面） |


每条命令本次输出的首行/末行（完整内容见 `logs/T05.log`）：
- **C-01**（0.88s）：Ran 10 tests in 0.597s / OK
- **C-02**（1.28s）：Ran 16 tests in 1.079s / OK
- **C-03**（2.0s）：Ran 17 tests in 1.790s / OK
- **C-04**（0.28s）：生效点 seq=171 / 当前对 PRD-0001.rev19__ARCH-0001.rev4：等级 minor（自举，不参与阻塞） / affected.components: —


## 2 `expected[]` 落点（图纸原文 + 本次实测）

| expected | 断言（图纸原文） | 落点 run | 本次实测 |
|---|---|---|---|
| X-01 | 三档 × 四点正反例；已完工图豁免、重开后恢复阻塞 | C-01 | exit **0** ✓（与 closure 一致） |
| X-02 | 四条通道各自可解除；独立任务只放行自身；越权通道拒 | C-02 | exit **0** ✓（与 closure 一致） |
| X-03 | 矩阵覆盖三档 × 四通道 × 四制品类型，接线与码表投影 | C-03 | exit **0** ✓（与 closure 一致） |
| X-04 | impact status 退出 0：hold 状态可查询 | C-04 | exit **0** ✓（与 closure 一致） |

## 3 复跑方式（可直接粘贴）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'

# 本任务 4 条一次跑完，并把命令/退出码/原始 hash 落盘到 logs/T05.log
py -3 dispatch/M4/A5/rerun_evidence.py --task T05

# 或逐条（与 closure 的 cmd 逐字对应）
py -3 -m unittest tests.test_arch_impact_gate
py -3 -m unittest tests.test_arch_unblock
py -3 -m unittest tests.test_impact_matrix
py -3 -m codist.impact status
```

## 4 差异 / 未验

- exit：4/4 与 closure 一致（全 0）。
- 输出 hash：4/4 与 closure 逐字一致。
- C-03 的测试输出里带一行 `E_IMPACT_HOLD /milestone_close: …major…`（反例用例打印），随后 `Ran 17 tests … OK`；不是命令失败。
- 未验：`dispatch_arch_pin.py` 不在 ARCH rev4 的 `modules[]` 里（图纸 §2 已如实登记），该 ARCH 缺口归 M5 / ARCH rev5，本收据不伪造模块归属。

---

本收据的表格由 `dispatch/M4/A5/build_receipts.py` 按 `logs/summary.json` 与 `docs/closure/M4.json` 生成（数字不手抄）；散文与判定是 A5b 施工会话写的。
