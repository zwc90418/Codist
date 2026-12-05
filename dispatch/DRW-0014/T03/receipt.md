# DRW-0014 T03 收据 — 里程碑 ARCH 门与规模

> **A5 补记（post-hoc，2026-11-06）**：本收据由 M4 收口后的复跑生成，**不是施工当时写的**。
> `drawings/DRW-0014.md` 的 T03 在 `declarations.created` 里声明了本文件，但 M4 收口时
> 由 A6 直接产出 `docs/closure/M4.json`（59 条证据），A5（任务收据）没有派工，本文件直到
> 本轮 A5b 才存在。下面每条只写**本轮实测**的命令、退出码、输出摘要与时间；不回填
> “当时通过”，也不把复跑结论冒充施工当时的记录。

- **图纸**：`DRW-0014` rev1，schema `codist/drawing@6`；`drawing_hash = 16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`
  （注册事件 `drawing.validated` seq **173**）。
- **收口**：`M4` 已关闭，`milestone.closed` seq **174**，
  `evidence_digest = 23e55e4525e4e658707f8fd8268ad0c71865dee8af25d08c7c7dc812d1a1ad66`。
- **任务**：T03（kind `baseline`），判据 AC-110 / AC-121；REQ-91 / REQ-99。
- **执行时间**：2026-11-06T20:09:08+08:00（Asia/Shanghai）；解释器 `py -3` = Python 3.12.9；
  `$env:PYTHONPATH = F:\codist\src`；仓库根 `F:\codist`，HEAD `8b05603`。
- **复跑入口**：`py -3 dispatch/M4/A5/rerun_evidence.py --task T03`；
  原始输出（命令、退出码、原始 hash、工作树前后状态）在 `dispatch/M4/A5/logs/T03.log`。
## 1 证据逐条复跑（4 条）

命令原文取自 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`, `task=T03`）；
`{python}` 按仓库惯例换成 `py -3`。输出 sha256 是**本次复跑**的归一化 hash
（口径见 §4）；“与 closure”一列是拿它与 `closure.output_sha256` 逐字比较的结果。

| evidence | 命令原文 | expect_exit | closure.actual_exit | 本次复跑 exit | 输出 sha256（本次复跑，归一化） | 与 closure | 判定的 AC |
|---|---|---|---|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_milestone_arch_gate` | 0 | 0 | **0** | `e82ee73a65aa3966a1bb60932cbf9c0a4ef874ce0ce785de72bb4e00c793047c` | 一致 | AC-110 |
| C-02 | `py -3 -m unittest tests.test_milestone_scale` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-121 |
| C-03 | `py -3 -m codist.milestones check` | 0 | 0 | **0** | `20e93068f7614527ce01f714318f4e1e5ac4f8609ab1da4abb81523a42ce3df8` | 一致 | AC-110（门禁整轮） |
| C-04 | `py -3 -m codist.plan --check` | 0 | 0 | **0** | `8924caf6a60dd77e19023563e1b8228cb30298299d8fb553013fa3b6ed205470` | 一致 | AC-110（计划一致面） |


每条命令本次输出的首行/末行（完整内容见 `logs/T03.log`）：
- **C-01**（0.93s）：Ran 11 tests in 0.719s / OK
- **C-02**（0.26s）：Ran 14 tests in 0.001s / OK
- **C-03**（0.2s）：（无输出）
- **C-04**（0.14s）：docs\PROGRESS.md 与派生结果一致


## 2 `expected[]` 落点（图纸原文 + 本次实测）

| expected | 断言（图纸原文） | 落点 run | 本次实测 |
|---|---|---|---|
| X-01 | 无已注册 ARCH/pin 过期/未解除 hold 各自被拒并给码 | C-01 | exit **0** ✓（与 closure 一致） |
| X-02 | X% 或目标个数推出个数并记依据；X% 不是硬指标 | C-02 | exit **0** ✓（与 closure 一致） |
| X-03 | milestones check 退出 0：plan rev10 的 arch 引用与规模提示自洽 | C-03 | exit **0** ✓（与 closure 一致） |
| X-04 | plan --check 退出 0：计划与账本派生一致 | C-04 | exit **0** ✓（与 closure 一致） |

## 3 复跑方式（可直接粘贴）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'

# 本任务 4 条一次跑完，并把命令/退出码/原始 hash 落盘到 logs/T03.log
py -3 dispatch/M4/A5/rerun_evidence.py --task T03

# 或逐条（与 closure 的 cmd 逐字对应）
py -3 -m unittest tests.test_milestone_arch_gate
py -3 -m unittest tests.test_milestone_scale
py -3 -m codist.milestones check
py -3 -m codist.plan --check
```

## 4 差异 / 未验

- exit：4/4 与 closure 一致（全 0）。
- 输出 hash：4/4 与 closure 逐字一致。
- C-01 的测试输出里带 `E_MS_SCHEMA_NOT_REGISTERABLE …`（反例用例打印），随后 `Ran 11 tests … OK`；这是测试内反例，不是本命令失败。
- C-03/C-04 是只读门禁：命令前后 `git status --porcelain` 无变化。
- 未验：规模提示阈值（X%）的合理性是设计口径，不是本收据能判的。

---

本收据的表格由 `dispatch/M4/A5/build_receipts.py` 按 `logs/summary.json` 与 `docs/closure/M4.json` 生成（数字不手抄）；散文与判定是 A5b 施工会话写的。
