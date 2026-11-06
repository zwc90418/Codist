# DRW-0014 T04 收据 — 影响面记录与 diff

> **A5 补记（post-hoc，2026-11-06）**：本收据由 M4 收口后的复跑生成，**不是施工当时写的**。
> `drawings/DRW-0014.md` 的 T04 在 `declarations.created` 里声明了本文件，但 M4 收口时
> 由 A6 直接产出 `docs/closure/M4.json`（59 条证据），A5（任务收据）没有派工，本文件直到
> 本轮 A5b 才存在。下面每条只写**本轮实测**的命令、退出码、输出摘要与时间；不回填
> “当时通过”，也不把复跑结论冒充施工当时的记录。

- **图纸**：`DRW-0014` rev1，schema `codist/drawing@6`；`drawing_hash = 16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`
  （注册事件 `drawing.validated` seq **173**）。
- **收口**：`M4` 已关闭，`milestone.closed` seq **174**，
  `evidence_digest = 23e55e4525e4e658707f8fd8268ad0c71865dee8af25d08c7c7dc812d1a1ad66`。
- **任务**：T04（kind `baseline`），判据 AC-117 / AC-118；REQ-97。
- **执行时间**：2026-11-06T20:09:10+08:00（Asia/Shanghai）；解释器 `py -3` = Python 3.12.9；
  `$env:PYTHONPATH = F:\codist\src`；仓库根 `F:\codist`，HEAD `8b05603`。
- **复跑入口**：`py -3 dispatch/M4/A5/rerun_evidence.py --task T04`；
  原始输出（命令、退出码、原始 hash、工作树前后状态）在 `dispatch/M4/A5/logs/T04.log`。
## 1 证据逐条复跑（3 条）

命令原文取自 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`, `task=T04`）；
`{python}` 按仓库惯例换成 `py -3`。输出 sha256 是**本次复跑**的归一化 hash
（口径见 §4）；“与 closure”一列是拿它与 `closure.output_sha256` 逐字比较的结果。

| evidence | 命令原文 | expect_exit | closure.actual_exit | 本次复跑 exit | 输出 sha256（本次复跑，归一化） | 与 closure | 判定的 AC |
|---|---|---|---|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_arch_impact` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-117 |
| C-02 | `py -3 -m unittest tests.test_arch_impact_diff` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-118 |
| C-03 | `py -3 -m codist.impact status` | 0 | 0 | **0** | `1b33083f209519baf53a15bb25f8d4e9988912ae325b6d0a920a30f5d552a05a` | 一致 | AC-117（状态面） |


每条命令本次输出的首行/末行（完整内容见 `logs/T04.log`）：
- **C-01**（0.34s）：Ran 19 tests in 0.074s / OK
- **C-02**（0.4s）：Ran 16 tests in 0.146s / OK
- **C-03**（0.22s）：生效点 seq=171 / 当前对 PRD-0001.rev19__ARCH-0001.rev4：等级 minor（自举，不参与阻塞） / affected.components: —


## 2 `expected[]` 落点（图纸原文 + 本次实测）

| expected | 断言（图纸原文） | 落点 run | 本次实测 |
|---|---|---|---|
| X-01 | (prd_rev,arch_rev) 成对、最新一条生效；缺记录 major；非法等级拒 | C-01 | exit **0** ✓（与 closure 一致） |
| X-02 | 候选集由确定性 diff 算出；人可加宽不能删；篡改即拒 | C-02 | exit **0** ✓（与 closure 一致） |
| X-03 | impact status 退出 0：给出当前对的等级与 hold 状态 | C-03 | exit **0** ✓（与 closure 一致） |

## 3 复跑方式（可直接粘贴）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'

# 本任务 3 条一次跑完，并把命令/退出码/原始 hash 落盘到 logs/T04.log
py -3 dispatch/M4/A5/rerun_evidence.py --task T04

# 或逐条（与 closure 的 cmd 逐字对应）
py -3 -m unittest tests.test_arch_impact
py -3 -m unittest tests.test_arch_impact_diff
py -3 -m codist.impact status
```

## 4 差异 / 未验

- exit：3/3 与 closure 一致（全 0）。
- 输出 hash：3/3 与 closure 逐字一致。
- C-03 `impact status` 本次输出首行是“生效点 seq=171 / 当前对 PRD-0001.rev19__ARCH-0001.rev4：等级 minor（自举，不参与阻塞）”，与 closure 同形。
- 未验：等级判定（major/minor）的语义归属评审；本收据只证记录可查询、diff 确定性测试通过。

---

本收据的表格由 `dispatch/M4/A5/build_receipts.py` 按 `logs/summary.json` 与 `docs/closure/M4.json` 生成（数字不手抄）；散文与判定是 A5b 施工会话写的。
