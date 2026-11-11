# DRW-0018 / T02 施工任务（worker 会话）

你是 codist 的施工 worker，在 `F:\codist` 工作。本轮只做 **DRW-0018 / T02「本图创建的测试文件免方法级 AST」**。
T01 已由上一轮 worker 完成并提交（`src/codist/drawing_checks.py` 里 REQ-124 的部分已改完），你只做 T02。

## 0 硬规矩（先看）

- 只改这些文件：`src/codist/drawing_checks.py`、`tests/test_m5c_rules.py`、
  `tests/test_m5b_checks.py`（只迁 `CreatedCoverage` 类），以及
  `dispatch/DRW-0018/T02/` 下的收据与评审记录。
- 不许改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`；不许 commit / push。
- 需要改上面以外的文件 → **停**，写 `propose(repair)` + 理由 + 文件清单，写进 `report.md` 后收工。
- 不写 `skipTest`、不写空断言、不用 `try/except` 吞失败；每条结论都要有命令与退出码。
- 解释器一律 `py`；命令前先 `$env:PYTHONPATH='F:\codist\src'`。

## 1 读什么

1. `drawings/DRW-0018.md` 的 T02 段（rev3：步骤 C-06…C-09、交付物 D-03/D-04/D-10）
2. `prd/PRD-0001.md` 的 **REQ-125** 与 **AC-150**（判据唯一权威；REQ-125 明确修正 REQ-120，冲突以 REQ-125 为准）
3. `reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md` 的 `## 本图创建的测试文件不做方法级 AST`
4. 现有实现：`src/codist/drawing_checks.py` 的 `check_created_coverage`
5. 现有测试：`tests/test_m5b_checks.py` 的 `CreatedCoverage` 类（旧口径）
6. 上一轮收据：`dispatch/DRW-0018/T01/receipt.md`（了解既有口径与已知全量失败）

## 2 要交什么

| 文件 | 改什么 |
|---|---|
| `src/codist/drawing_checks.py` | `check_created_coverage`：方法级 AST 只对**已存在的测试文件**生效；由本图 `created` 覆盖、尚未创建的文件只判路径归属与创建者不晚于引用者（文件级判据保持两向） |
| `tests/test_m5c_rules.py` | 新增 `class CreatedCoverage`，方法 `test_c1`…`test_c4` 逐条对应 AC-150 |
| `tests/test_m5b_checks.py` | 只迁 `CreatedCoverage` 类到新口径；其余类不许动 |

判据要点（AC-150）：

- c1：引用的测试方法在其文件里已存在 → 放行；
- c2：引用方法、该文件由本图 `created` 覆盖但尚未创建 → 放行（只判路径与创建顺序）；
- c3：引用方法、文件既不存在也无 `created` 覆盖 → 拒；
- c4：引用方法、由更晚的任务创建 → 拒。

保留：`authority_of` 不算创建；同一任务内不判步骤先后；文件级判据两向都查。

## 3 顺带清掉 T01 的 P3（同一测试文件，顺手做）

`tests/test_m5c_rules.py` 的 `TechSubset.test_c3` 现在声明了
`decision="argparse + json + pathlib + unittest（全部标准库）"` 但只断言 `json`。
请把它改为逐项断言 `argparse`/`json`/`pathlib`/`unittest` 四个名字都不产生 finding，
避免“解析在第二项后提前停止”也能通过的盲点。这一条只动测试，不动判据。

## 4 证据（逐条跑，写进收据）

```
$env:PYTHONPATH='F:\codist\src'
py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c1
py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c2
py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c3
py -m unittest tests.test_m5c_rules.CreatedCoverage.test_c4
py -m codist.drawing check drawings/DRW-0018.md --stage list
py -m unittest tests.test_m5b_checks
py -m unittest tests.test_m5c_rules
```

再跑全量（后台跑，别放进 codex 通道）：`py -m unittest discover -s tests -t .`。
已知既有失败 1 条：`tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings`
（DRW-0018 的 scope 对测试钉住的 PRD rev17 不存在，与 T01/T02 无关）。**除这条外不允许新增失败**；
若出现别的失败，必须修或写清归因。

## 5 自评审（强制，由你发起）

每轮改完，自己写评审任务（`dispatch/DRW-0018/T02/review-task-rN.md`），用 codex CLI 评审：

```
Get-Content dispatch/DRW-0018/T02/review-task-rN.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0018/T02/codex-rN.md -
```

评审任务里必须给足事实：图纸 T02 段、REQ-125/AC-150 原文、改动文件与 diff 摘要、上面每条命令与退出码、
收据路径；要求评审者按 **P0/P1/P2/P3** 分级逐条给 `file:line`，最后给 `可收 / 不可收`。
评审者只读，不许跑测试套件（会挂死）。

拿到结论后：**P0/P1/P2 全部修完**，重跑证据，再评审；直到没有 P0/P1/P2（P3 可留，但要列进收据）。

## 6 收据与汇报

`dispatch/DRW-0018/T02/receipt.md`：结论先行、逐条命令+退出码+输出摘要、改动清单、评审轮次表、偏差/propose。

再写 `dispatch/DRW-0018/T02/report.md`（不超过一屏）：一句结论 + 表格（任务 / 关键证据 / 评审轮次 / 遗留 P3）+ 需要督导裁决的点。
督导不看对话，只看这两个文件；写完 `report.md` 就可以停。
