# DRW-0014 T07 收据 — 契约版本化与 3×4×4 矩阵

> **A5 补记（post-hoc，2026-11-06）**：本收据由 M4 收口后的复跑生成，**不是施工当时写的**。
> `drawings/DRW-0014.md` 的 T07 在 `declarations.created` 里声明了本文件，但 M4 收口时
> 由 A6 直接产出 `docs/closure/M4.json`（59 条证据），A5（任务收据）没有派工，本文件直到
> 本轮 A5b 才存在。下面每条只写**本轮实测**的命令、退出码、输出摘要与时间；不回填
> “当时通过”，也不把复跑结论冒充施工当时的记录。

- **图纸**：`DRW-0014` rev1，schema `codist/drawing@6`；`drawing_hash = 16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`
  （注册事件 `drawing.validated` seq **173**）。
- **收口**：`M4` 已关闭，`milestone.closed` seq **174**，
  `evidence_digest = 23e55e4525e4e658707f8fd8268ad0c71865dee8af25d08c7c7dc812d1a1ad66`。
- **任务**：T07（kind `baseline`），判据 AC-124 / AC-125；REQ-101。
- **执行时间**：2026-11-06T20:09:17+08:00（Asia/Shanghai）；解释器 `py -3` = Python 3.12.9；
  `$env:PYTHONPATH = F:\codist\src`；仓库根 `F:\codist`，HEAD `8b05603`。
- **复跑入口**：`py -3 dispatch/M4/A5/rerun_evidence.py --task T07`；
  原始输出（命令、退出码、原始 hash、工作树前后状态）在 `dispatch/M4/A5/logs/T07.log`。
## 1 证据逐条复跑（2 条）

命令原文取自 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`, `task=T07`）；
`{python}` 按仓库惯例换成 `py -3`。输出 sha256 是**本次复跑**的归一化 hash
（口径见 §4）；“与 closure”一列是拿它与 `closure.output_sha256` 逐字比较的结果。

| evidence | 命令原文 | expect_exit | closure.actual_exit | 本次复跑 exit | 输出 sha256（本次复跑，归一化） | 与 closure | 判定的 AC |
|---|---|---|---|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_arch_schema_versions` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-124 |
| C-02 | `py -3 -m unittest tests.test_impact_matrix` | 0 | 0 | **0** | `f3a7f2e2b6065225efb043bb5313fdb703398fb1454b33297f18ed9e7f51501a` | 一致 | AC-125 |


每条命令本次输出的首行/末行（完整内容见 `logs/T07.log`）：
- **C-01**（0.18s）：Ran 16 tests in 0.001s / OK
- **C-02**（1.96s）：Ran 17 tests in 1.767s / OK


## 2 `expected[]` 落点（图纸原文 + 本次实测）

| expected | 断言（图纸原文） | 落点 run | 本次实测 |
|---|---|---|---|
| X-01 | arch@3/plan-milestones@2/impact@1/placeholder@1 形状生效；旧版只读兼容 | C-01 | exit **0** ✓（与 closure 一致） |
| X-02 | 每个新码可执行 fix；抽掉判据码消失；矩阵覆盖三档×四通道×制品类型 | C-02 | exit **0** ✓（与 closure 一致） |

## 3 复跑方式（可直接粘贴）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'

# 本任务 2 条一次跑完，并把命令/退出码/原始 hash 落盘到 logs/T07.log
py -3 dispatch/M4/A5/rerun_evidence.py --task T07

# 或逐条（与 closure 的 cmd 逐字对应）
py -3 -m unittest tests.test_arch_schema_versions
py -3 -m unittest tests.test_impact_matrix
```

## 4 差异 / 未验

- exit：2/2 与 closure 一致（全 0）。
- 输出 hash：2/2 与 closure 逐字一致。
- C-02 与 T05/C-03、T08/C-01 是同一条命令（`tests.test_impact_matrix`）；三处 hash 相同是因为口径相同、输入相同，不是复制粘贴。
- 未验：3×4×4 矩阵的**完备性**（是否还有未枚举的组合）属评审判断；本收据只证已枚举组合的测试通过。

---

本收据的表格由 `dispatch/M4/A5/build_receipts.py` 按 `logs/summary.json` 与 `docs/closure/M4.json` 生成（数字不手抄）；散文与判定是 A5b 施工会话写的。
