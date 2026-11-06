# DRW-0014 T08 收据 — 集成与整轮离线复跑

> **A5 补记（post-hoc，2026-11-06）**：本收据由 M4 收口后的复跑生成，**不是施工当时写的**。
> `drawings/DRW-0014.md` 的 T08 在 `declarations.created` 里声明了本文件，但 M4 收口时
> 由 A6 直接产出 `docs/closure/M4.json`（59 条证据），A5（任务收据）没有派工，本文件直到
> 本轮 A5b 才存在。下面每条只写**本轮实测**的命令、退出码、输出摘要与时间；不回填
> “当时通过”，也不把复跑结论冒充施工当时的记录。

- **图纸**：`DRW-0014` rev1，schema `codist/drawing@6`；`drawing_hash = 16f0e1f93447ecc9579ea9bbad3e6e34c1e55f912e02494cc2d8d9210bb7d9c6`
  （注册事件 `drawing.validated` seq **173**）。
- **收口**：`M4` 已关闭，`milestone.closed` seq **174**，
  `evidence_digest = 23e55e4525e4e658707f8fd8268ad0c71865dee8af25d08c7c7dc812d1a1ad66`。
- **任务**：T08（kind `integration`），判据 AC-125（复跑收口；本任务不独占 AC）；REQ-101。
- **执行时间**：2026-11-06T20:09:19+08:00（Asia/Shanghai）；解释器 `py -3` = Python 3.12.9；
  `$env:PYTHONPATH = F:\codist\src`；仓库根 `F:\codist`，HEAD `8b05603`。
- **复跑入口**：`py -3 dispatch/M4/A5/rerun_evidence.py --task T08`；
  原始输出（命令、退出码、原始 hash、工作树前后状态）在 `dispatch/M4/A5/logs/T08.log`。
## 1 证据逐条复跑（15 条）

命令原文取自 `docs/closure/M4.json` 的 `evidence[]`（`drawing=DRW-0014`, `task=T08`）；
`{python}` 按仓库惯例换成 `py -3`。输出 sha256 是**本次复跑**的归一化 hash
（口径见 §4）；“与 closure”一列是拿它与 `closure.output_sha256` 逐字比较的结果。

| evidence | 命令原文 | expect_exit | closure.actual_exit | 本次复跑 exit | 输出 sha256（本次复跑，归一化） | 与 closure | 判定的 AC |
|---|---|---|---|---|---|---|---|
| C-01 | `py -3 -m unittest tests.test_impact_matrix` | 0 | 0 | **0** | `f3a7f2e2b6065225efb043bb5313fdb703398fb1454b33297f18ed9e7f51501a` | 一致 | AC-125（复跑收口） |
| C-02 | `py -3 -m codist.arch check arch/ARCH-0001.md` | 0 | 0 | **0** | `20e93068f7614527ce01f714318f4e1e5ac4f8609ab1da4abb81523a42ce3df8` | 一致 | 整轮门禁·ARCH |
| C-03 | `py -3 -m codist.arch rebuild` | 0 | 0 | **0** | `cbe7353af0a2131384bce6be715af9de2e46b408d3caea08fcdee7a70640b4f3` | 一致 | 整轮门禁·rebuild |
| C-04 | `py -3 -m codist.milestones check` | 0 | 0 | **0** | `20e93068f7614527ce01f714318f4e1e5ac4f8609ab1da4abb81523a42ce3df8` | 一致 | 整轮门禁·里程碑 |
| C-05 | `py -3 -m codist.plan --check` | 0 | 0 | **0** | `8924caf6a60dd77e19023563e1b8228cb30298299d8fb553013fa3b6ed205470` | 一致 | 整轮门禁·计划 |
| C-06 | `py -3 -m codist.impact status` | 0 | 0 | **0** | `1b33083f209519baf53a15bb25f8d4e9988912ae325b6d0a920a30f5d552a05a` | 一致 | 整轮门禁·影响面 |
| C-07 | `py -3 -m codist.prd_revision scan` | 0 | 0 | **0** | `2ed5f77373483850fa35189e06bbf92f8a80d7ddcb216e091178d8ff7b96ac34` | 一致 | 整轮门禁·PRD 升版 |
| C-08 | `py -3 -m codist.claims check --strict` | 0 | 0 | **0** | `20e93068f7614527ce01f714318f4e1e5ac4f8609ab1da4abb81523a42ce3df8` | 一致 | 整轮门禁·来源认领 |
| C-09 | `py -3 -m codist.sources check` | 0 | 0 | **0** | `9ce27850406442dad0d3569ad3c689578373570969777195209167c8e151eb09` | 一致 | 整轮门禁·锚点 |
| C-10 | `py -3 -m codist.ledger verify --full` | 0 | 0 | **0** | `20e93068f7614527ce01f714318f4e1e5ac4f8609ab1da4abb81523a42ce3df8` | 一致 | 整轮门禁·账本 |
| C-11 | `py -3 -m codist.drawing check --stage list drawings/DRW-0014.md` | 0 | 0 | **0** | `2ed5f77373483850fa35189e06bbf92f8a80d7ddcb216e091178d8ff7b96ac34` | 一致 | 整轮门禁·图纸 list |
| C-12 | `py -3 -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json` | 0 | 0 | **0** | `51d26df1c528ffeac305cd47eead8b365bf0805bc04add1ef5ba2bfdb6d80962` | 一致 | 整轮门禁·占位 |
| C-13 | `py -3 -m codist.review_debt check` | 0 | 0 | **0** | `7c5090851ce6e3032c740f8676e00e9ce3dca7e4b589d706076c8863b0743a31` | 一致 | 整轮门禁·债务 |
| C-14 | `py -3 -m unittest discover -s tests -t .` | 0 | 0 | **0** | `a6d7f5e0bfdcca542e7bfa4b3818e58446f3a3abc068f83319948202c495f506` | **不一致**（见 §4） | 整轮门禁·全量 |
| C-15 | `py -3 -m codist.prd check prd/PRD-0001.md` | 0 | 0 | **0** | `ed3d3b5bbd699dc40e04821b50465d98746e243c656562f4f200200ce7e74c49` | 一致 | 整轮门禁·PRD |


每条命令本次输出的首行/末行（完整内容见 `logs/T08.log`）：
- **C-01**（2.0s）：Ran 17 tests in 1.778s / OK
- **C-02**（0.21s）：（无输出）
- **C-03**（0.18s）：已写 arch/REGISTRY.json：2 个 revision，0 个孤儿快照（不删）
- **C-04**（0.18s）：（无输出）
- **C-05**（0.19s）：docs\PROGRESS.md 与派生结果一致
- **C-06**（0.27s）：生效点 seq=171 / 当前对 PRD-0001.rev19__ARCH-0001.rev4：等级 minor（自举，不参与阻塞） / affected.components: —
- **C-07**（0.43s）：pass
- **C-08**（0.21s）：（无输出）
- **C-09**（0.21s）：codist：全部章节都有判定
- **C-10**（0.12s）：（无输出）
- **C-11**（0.28s）：pass
- **C-12**（0.14s）：此处待开发：ARCH ARCH-0001 rev4 尚未评审。当前为占位，需要一次人工评审，由督导组织；评审结论落 reviews/ARCH-0001.rev4.review.json，或在后续里程碑由机器化评审替代。
- **C-13**（0.17s）：评审债务清单可用：15 条，未清 15 条
- **C-14**（166.53s）：Ran 2104 tests in 165.830s / OK
- **C-15**（0.25s）：11 条 `E_AC_UNREACHABLE`（`severity=warn`），末行 `]`，exit 0


## 2 `expected[]` 落点（图纸原文 + 本次实测）

| expected | 断言（图纸原文） | 落点 run | 本次实测 |
|---|---|---|---|
| X-01 | AC-125 矩阵复跑退出 0（覆盖性收口，不新增独占认领） | C-01 | exit **0** ✓（与 closure 一致） |
| X-02 | arch check 退出 0：已注册 ARCH rev4 正文与 pin 自洽 | C-02 | exit **0** ✓（与 closure 一致） |
| X-03 | arch rebuild 退出 0：索引与事件+快照一致 | C-03 | exit **0** ✓（与 closure 一致） |
| X-04 | milestones check 退出 0：plan rev10 的 arch 引用自洽 | C-04 | exit **0** ✓（与 closure 一致） |
| X-05 | plan --check 退出 0 | C-05 | exit **0** ✓（与 closure 一致） |
| X-06 | impact status 退出 0：等级与 hold 可查询 | C-06 | exit **0** ✓（与 closure 一致） |
| X-07 | prd_revision scan 退出 0：无未处置影响面 | C-07 | exit **0** ✓（与 closure 一致） |
| X-08 | claims check --strict 退出 0 | C-08 | exit **0** ✓（与 closure 一致） |
| X-09 | sources check 退出 0 | C-09 | exit **0** ✓（与 closure 一致） |
| X-10 | ledger verify --full 退出 0 | C-10 | exit **0** ✓（与 closure 一致） |
| X-11 | 本图 stage list 退出 0（注册后由督导复跑 full） | C-11 | exit **0** ✓（与 closure 一致） |
| X-12 | show 退出 0：提示词返回当前会话 | C-12 | exit **0** ✓（与 closure 一致） |
| X-13 | review_debt check 退出 0：清单覆盖全部已注册图纸 | C-13 | exit **0** ✓（与 closure 一致） |
| X-14 | 全量 unittest discover 退出 0：整轮离线可复跑 | C-14 | exit **0** ✓（与 closure 一致） |
| X-15 | prd check 退出 0：PRD rev19 正文/追溯一致 | C-15 | exit **0** ✓（与 closure 一致） |

## 3 复跑方式（可直接粘贴）

```powershell
$env:PYTHONPATH=(Resolve-Path .).Path + '\src'

# 本任务 15 条一次跑完，并把命令/退出码/原始 hash 落盘到 logs/T08.log
py -3 dispatch/M4/A5/rerun_evidence.py --task T08

# 或逐条（与 closure 的 cmd 逐字对应）
py -3 -m unittest tests.test_impact_matrix
py -3 -m codist.arch check arch/ARCH-0001.md
py -3 -m codist.arch rebuild
py -3 -m codist.milestones check
py -3 -m codist.plan --check
py -3 -m codist.impact status
py -3 -m codist.prd_revision scan
py -3 -m codist.claims check --strict
py -3 -m codist.sources check
py -3 -m codist.ledger verify --full
py -3 -m codist.drawing check --stage list drawings/DRW-0014.md
py -3 -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json
py -3 -m codist.review_debt check
py -3 -m unittest discover -s tests -t .
py -3 -m codist.prd check prd/PRD-0001.md

# 派工单 §2.5 额外门禁（不在 42 条 evidence 内）
py -3 -m codist.sources check --prd prd/PRD-0001.md
```

## 4 差异 / 未验

- exit：15/15 与 closure 一致（全 0）。
- 输出 hash：14/15 与 closure 逐字一致；**C-14 全量 discover 不一致**（closure `8e79b0ff…` vs 本次 `a6d7f5e0…`），已复现并定位（`logs/c14-normalized-diff.txt`）：在 `8b4ce6d`（M4 收口提交）的干净克隆里复跑 2035 条，exit 0 且归一化 hash 与 closure **逐字相同**（`8e79b0ff…` / `a7c7311a…`）；当前树 2104 条连跑两次同为 `a6d7f5e0…`。两边归一化输出**只差 3 行**，都是“进度点串 + 固定消息”，点串分别多 26 / 23 / 20 个点（合计 **+69** = 新增用例数），消息尾巴逐字相同，**没有任何 finding 行差异**。所以差异由 `16d479b` 新增的 69 条测试的进度点造成，判据 exit 0 / `OK` 一致。
- C-15 `prd check` 输出 11 条 `E_AC_UNREACHABLE`（`severity=warn`，exit 仍 0）；这是 M1 起既有的告警集合，与本图无关。closure 只记退出码，本收据如实抄回输出首行。
- C-03 `arch rebuild` 写 `arch/REGISTRY.json`，但命令前后工作树无变化（字节相同）。
- 时序同 T06/C-05：C-13 的 `review_debt check` 在债务清单改动前跑（15 条），改动后最终验证为 16 条。
- 派工单 §2.5 额外要求的 `sources check --prd` **不在** 42 条 evidence 里（T08/C-09 只跑 `sources check`）；本次按 `sources check --prd prd/PRD-0001.md` 复跑 exit 0，见 §5 与 `logs/gates.log`。注意 `--prd` 必须带 PRD 路径，裸 `--prd` 会被 argparse 退 2。

## 5 整轮门禁本次输出摘要

| 门禁命令 | 本次 exit | 摘要 |
|---|---|---|
| `py -3 -m codist.arch check arch/ARCH-0001.md` | **0** | （无输出） |
| `py -3 -m codist.arch rebuild` | **0** | 已写 arch/REGISTRY.json：2 个 revision，0 个孤儿快照（不删） |
| `py -3 -m codist.milestones check` | **0** | （无输出） |
| `py -3 -m codist.plan --check` | **0** | docs\PROGRESS.md 与派生结果一致 |
| `py -3 -m codist.impact status` | **0** | 生效点 seq=171 / 当前对 PRD-0001.rev19__ARCH-0001.rev4：等级 minor（自举，不参与阻塞） / affected.components: — |
| `py -3 -m codist.prd_revision scan` | **0** | pass |
| `py -3 -m codist.claims check --strict` | **0** | （无输出） |
| `py -3 -m codist.sources check` | **0** | codist：全部章节都有判定 |
| `py -3 -m codist.ledger verify --full` | **0** | （无输出） |
| `py -3 -m codist.drawing check --stage list drawings/DRW-0014.md` | **0** | pass |
| `py -3 -m codist.review_placeholder show reviews/ARCH-0001.rev4.placeholder.json` | **0** | 此处待开发：ARCH ARCH-0001 rev4 尚未评审。当前为占位，需要一次人工评审，由督导组织；评审结论落 reviews/ARCH-0001.rev4.review.json，或在后续里程碑由机器化评审替代。 |
| `py -3 -m codist.review_debt check` | **0** | 评审债务清单可用：15 条，未清 15 条 |
| `py -3 -m codist.prd check prd/PRD-0001.md` | **0** | 11 条 `E_AC_UNREACHABLE`（`severity=warn`），exit 0 |
| 13 张已注册图纸 `drawing check --stage list` | **13/13 = 0** | 逐图 `pass`，见 `logs/gates.log` |
| `drawing check --stage full drawings/DRW-0014.md` | **0** | `pass`，见 `logs/gates.log` |
| `sources check --prd prd/PRD-0001.md` | **0** | `codist：全部章节都有判定`（派工单 §2.5 额外要求，不在 42 条 evidence 内） |

- 13 张图是 `drawings/DRW-0001/0002/0003/0004/0005/0007/0008/0009/0010/0011/0012/0013/0014.md`；逐图原始输出在 `dispatch/M4/A5/logs/gates.log`。
- 全量 `Ran 2104 tests … OK`（166.53 s），基线 2104 一致；原始输出在 `logs/T08.log` 的 C-14 段。

---

本收据的表格由 `dispatch/M4/A5/build_receipts.py` 按 `logs/summary.json` 与 `docs/closure/M4.json` 生成（数字不手抄）；散文与判定是 A5b 施工会话写的。
