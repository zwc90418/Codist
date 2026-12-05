# DRW-0018 / T01 施工任务（worker 会话）

你是 codist 的施工 worker，在 `F:\codist` 工作。本轮只做 **DRW-0018 / T01「技术选型判据改为显式声明」**。
督导只看你的汇报与收据；除本任务声明的文件外，不要动任何东西。

## 0 硬规矩（先看）

- 只改这些文件：`src/codist/drawing_checks.py`、`src/codist/drawing_schema.py`、
  `tests/test_m5c_rules.py`（新建）、`tests/test_m5b_checks.py`（只迁 TechSubset 类）、
  `dispatch/DRW-0018/T01/` 下的收据与评审记录。
- 不许改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`；不许 commit / push。
- 需要改上面以外的文件 → **停**，写 `propose(repair)` + 理由 + 文件清单，汇报给督导。
- 不写 `skipTest`、不写空断言、不用 `try/except` 吞失败；每条结论都要有命令与退出码。
- 解释器一律 `py`（本机 `python` 是 Store 占位符）。

## 1 读什么

1. `drawings/DRW-0018.md` 的 T01 段（rev3，施工合同：步骤 C-01…C-05、交付物 D-01/D-02/D-08/D-09）
2. `prd/PRD-0001.md` 的 **REQ-124** 与 **AC-149**（判据唯一权威）
3. `reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md` 的 `## 图纸技术选型的判据只认显式声明`
4. 现有实现：`src/codist/drawing_checks.py` 的 `check_tech_subset` / `_tech_mentions`
5. 现有测试：`tests/test_m5b_checks.py` 的 `TechSubset` 类（旧口径：从 `do`/`cmd` 文本抽词）

## 2 要交什么

| 文件 | 改什么 |
|---|---|
| `src/codist/drawing_schema.py` | 允许图纸层 `tech` 与任务层 `tasks[].tech`（字符串数组）；类型不对要拒；未声明不判 |
| `src/codist/drawing_checks.py` | `check_tech_subset` 只比对显式 `tech` 集合与 ARCH `technology[].decision` / `build_buy[].chosen`；**不得**再从 `do`/`expect`/`criterion`/`run.cmd` 抽拉丁词。没有 `tech` 声明的图纸不判此条 |
| `tests/test_m5c_rules.py`（新建） | `class TechSubset`，方法 `test_c1`…`test_c4` 逐条对应 AC-149 的 c1…c4 |
| `tests/test_m5b_checks.py` | 只迁 `TechSubset` 类：旧口径（文本抽词）按 REQ-124 改为显式声明口径；其余类不许动 |

判据要点（AC-149）：

- c1：`do` 里出现 `current`/`index`/`seq` 等普通英文词、`tech` 为空 → 放行，0 finding；
- c2：`tech` 声明了未登记的第三方库 → `E_TECH_SUBSET`，path 指向声明处（不是 `do`）；
- c3：`tech` 声明了 ARCH `technology[].decision` 里的库 → 放行；
- c4：同一能力出现两种实现（声明命中 `build_buy[].options` 的未选项且该行已有 `chosen`）→ 拒；
  该能力已在 ARCH 登记为已选 → 放行。

`check_tech_subset` 仍只对 `@7` 生效（`_needs_v7`），已注册 `@6` 图不回溯。

## 3 证据（逐条跑，写进收据）

```
$env:PYTHONPATH='F:\codist\src'
py -m unittest tests.test_m5c_rules.TechSubset.test_c1
py -m unittest tests.test_m5c_rules.TechSubset.test_c2
py -m unittest tests.test_m5c_rules.TechSubset.test_c3
py -m unittest tests.test_m5c_rules.TechSubset.test_c4
py -m codist.drawing check drawings/DRW-0018.md --stage list
py -m unittest tests.test_m5b_checks
```

再跑一次全量（后台跑，别在 codex 通道里跑）：
`py -m unittest discover -s tests -t .`，要求既有测试除本任务迁移的类外不新增失败。

## 4 自评审（强制，由你发起）

每轮改完，自己写评审任务（`dispatch/DRW-0018/T01/review-task-rN.md`），用 codex CLI 评审：

```
Get-Content dispatch/DRW-0018/T01/review-task-rN.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0018/T01/codex-rN.md -
```

评审任务里必须给足事实：图纸 T01 段、REQ-124/AC-149 原文、改动文件与 diff 摘要、上面每条命令与退出码、
收据路径；并要求评审者按 **P0/P1/P2/P3** 分级逐条给 `file:line`，最后给 `可收 / 不可收`。
评审者只读，不许跑测试套件（会挂死）。

拿到结论后：**P0/P1/P2 全部修完**，重跑证据，再评审；直到没有 P0/P1/P2（P3 可留，但要列进收据）。
每轮把评审文件、意见与处置追加进 `dispatch/DRW-0018/T01/receipt.md`。

## 5 收据与汇报

`dispatch/DRW-0018/T01/receipt.md` 至少包含：

1. 结论先行：T01 是否可收、几轮评审、遗留 P3；
2. 逐条命令 + 退出码 + 关键输出摘要（失败的尝试也写）；
3. 改动文件清单与理由；
4. 评审轮次表（轮次 / 结论 / P0-P3 数 / 处置）；
5. 与图纸的偏差（若有）及 `propose(...)`。

完工后给督导发一条消息，格式：结论一句 + 表格（任务 / 证据 / 评审轮次 / 遗留）+ 需要督导裁决的点。
不要自称“已收口”——收口是督导的事。
