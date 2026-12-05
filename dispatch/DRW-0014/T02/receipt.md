# DRW-0014 T02 收据 — 技术选型 / 造买 / 层声明

> **A5 补记（post-hoc，2026-11-06）**：本收据由 M4 收口后的复跑生成，**不是施工当时写的**。
> `drawings/DRW-0014.md` 的 T02 在 `declarations.created` 里声明了本文件，但 M4 收口时
> 由 A6 直接产出 `docs/closure/M4.json`（59 条证据），A5（任务收据）没有派工，本文件直到
> 本轮 A5b 才存在。下面每条只写**本轮实测**的命令、退出码、输出摘要与时间；不回填
> “当时通过”，也不把复跑结论冒充施工当时的记录。

- **图纸**：`DRW-0014` rev1，schema `codist/drawing@6`；`drawing_hash = 16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`
  （注册事件 `drawing.validated` seq **173**）。
- **收口**：`M4` 已关闭，`milestone.closed` seq **174**，
  `evidence_digest = 23e55e4525e4e658707f8fd8268ad0c71865dee8af25d08c7c7dc812d1a1ad66`。
- **任务**：T02（kind `baseline`），判据 AC-111 / AC-112 / AC-113；REQ-92 / REQ-93 / REQ-94。
- **执行时间**：2026-11-06T20:09:07+08:00（Asia/Shanghai）；解释器 `py -3` = Python 3.12.9；
  `$env:PYTHONPATH = F:\codist\src`；仓库根 `F:\codist`，HEAD `8b05603`。
- **复跑入口**：`py -3 dispatch/M4/A5/rerun_evidence.py --task T02`；
  原始输出（命令、退出码、原始 hash、工作树前后状态）在 `dispatch/M4/A5/logs/T02.log`。
## 1 证据逐条复跑（4 条）

命令原文取自 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`, `task=T02`）；
`{python}` 按仓库惯例换成 `py -3`。输出 sha256 是**本次复跑**的归一化 hash
（口径见 §4）；“与 closure”一列是拿它与 `closure.output_sha256` 逐字比较的结果。

| evidence | 命令原文 | expect_exit | closure.actual_exit | 本次复跑 exit | 输出 sha256（本次复跑，归一化） | 与 closure | 判定的 AC |
|---|---|---|---|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_arch_selection` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-111 |
| C-02 | `py -3 -m unittest tests.test_arch_build_buy` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-112 |
| C-03 | `py -3 -m unittest tests.test_arch_layers_declared` | 0 | 0 | **0** | `a281ffd96c892d8dddd3779131fa06043d96e9afe3af9a5fa81c60f23306c4e3` | 一致 | AC-113 |
| C-04 | `py -3 -m codist.arch check dispatch/M4/A2/ARCH-0001.rev4.md` | 0 | 0 | **0** | `20e93068f7614527ce01f714318f4e1e5ac4f8609ab1da4abb81523a42ce3df8` | 一致 | AC-111/112/113（rev4 候选整体） |


每条命令本次输出的首行/末行（完整内容见 `logs/T02.log`）：
- **C-01**（0.34s）：Ran 10 tests in 0.016s / OK
- **C-02**（0.35s）：Ran 8 tests in 0.032s / OK
- **C-03**（0.29s）：Ran 8 tests in 0.001s / OK
- **C-04**（0.15s）：（无输出）


## 2 `expected[]` 落点（图纸原文 + 本次实测）

| expected | 断言（图纸原文） | 落点 run | 本次实测 |
|---|---|---|---|
| X-01 | 缺项/na 无理由/未知或重复 point 被拒；11 项齐全样例通过 | C-01 | exit **0** ✓（与 closure 一致） |
| X-02 | 七键逐个缺即拒；完整造/买记录通过 | C-02 | exit **0** ✓（与 closure 一致） |
| X-03 | 模块落在未声明层即拒；声明扩展层后按声明判 | C-03 | exit **0** ✓（与 closure 一致） |
| X-04 | arch check 退出 0：M4.2 候选 rev4 的选型/造买/层声明形状自洽 | C-04 | exit **0** ✓（与 closure 一致） |

## 3 复跑方式（可直接粘贴）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'

# 本任务 4 条一次跑完，并把命令/退出码/原始 hash 落盘到 logs/T02.log
py -3 dispatch/M4/A5/rerun_evidence.py --task T02

# 或逐条（与 closure 的 cmd 逐字对应）
py -3 -m unittest tests.test_arch_selection
py -3 -m unittest tests.test_arch_build_buy
py -3 -m unittest tests.test_arch_layers_declared
py -3 -m codist.arch check dispatch/M4/A2/ARCH-0001.rev4.md
```

## 4 差异 / 未验

- exit：4/4 与 closure 一致（全 0）。
- 输出 hash：4/4 与 closure 逐字一致。
- C-04 校验的是候选 `dispatch/M4/A2/ARCH-0001.rev4.md`（图纸原文如此），不是已注册的 `arch/ARCH-0001.md`；后者由 T01/C-05 与 T08/C-02 覆盖。
- 未验：11 个设计点、造/买七键、层声明的**语义是否合适**属评审判断（M5），本收据只证机器门（AC-111/112/113 的测试与 `arch check` 退出 0）。

---

本收据的表格由 `dispatch/M4/A5/build_receipts.py` 按 `logs/summary.json` 与 `docs/closure/M4.json` 生成（数字不手抄）；散文与判定是 A5b 施工会话写的。
