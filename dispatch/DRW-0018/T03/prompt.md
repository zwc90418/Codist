# DRW-0018 / T03 施工任务（worker 会话）

你是 codist 的施工 worker，在 `F:\codist` 工作。本轮只做 **DRW-0018 / T03「@7 升为首次注册强制版本」**。
T01、T02 已完成并提交（`check_tech_subset`、`check_created_coverage` 已改完），你只做 T03。

## 0 硬规矩（先看）

- 只改这些文件：`src/codist/declarations.py`、`tests/test_m5c_rules.py`、
  `skills/codist-flow/SKILL.md`、`tests/` 下因 `@6` 翻 `@7` 而必须迁移的测试/夹具文件，
  以及 `dispatch/DRW-0018/T03/` 下的收据与评审记录。
- **夹具迁移是本任务的一部分**：`tests/` 里 16 个文件约 27 处 `@6` 字面量要迁到 `@7`
  （REQ-126「配套迁移测试夹具」）。每改一个文件，把路径、处数、原因写进收据；
  不要顺手改无关断言。
- 不许改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/`；不许 commit / push。
- 需要改上面以外的文件 → **停**，写 `propose(repair)` + 理由 + 文件清单，写进 `report.md` 后收工。
- 不写 `skipTest`、不写空断言、不用 `try/except` 吞失败；每条结论都要有命令与退出码。
- 解释器一律 `py`；命令前先 `$env:PYTHONPATH='F:\codist\src'`。

## 1 读什么

1. `drawings/DRW-0018.md` 的 T03 段（rev3：步骤 C-11…C-15、交付物 D-05/D-06/D-07）
2. `prd/PRD-0001.md` 的 **REQ-126** 与 **AC-151**
3. `reqdiscuss/codist/2026-11-11-m5c-drawing-contract.md` 的 ``## `@7` 的生效点提升为强制注册``
4. `src/codist/declarations.py`（`SCHEMA_VERSIONS` / `LATEST_SCHEMA` / `MIN_REGISTERABLE_SCHEMA` / `register_check`）
5. `tests/test_m5c_rules.py`（T01/T02 已建的 `TechSubset`、`CreatedCoverage`，你在这里加 `SchemaPromotion`）

## 2 要交什么

| 文件 | 改什么 |
|---|---|
| `src/codist/declarations.py` | `MIN_REGISTERABLE_SCHEMA = 7`；`@6` 及以下首次注册一律拒（沿用 `E_CHECK_MISSING /schema` 口径）；**已注册**的 `@6` 版本只读/可审计/可收口，不回溯判红 |
| `tests/test_m5c_rules.py` | 新增 `class SchemaPromotion`，方法 `test_c1`…`test_c5` 逐条对应 AC-151 |
| `skills/codist-flow/SKILL.md` | 教学：每步 `do`/`intent`(red|green)/`expect`；交付物 `produces` 与 `infrastructure` 二选一；新图首次注册必须 `codist/drawing@7` |
| `tests/` 相关文件 | `@6` 字面量迁 `@7`；夹具若登记旧版本，按“已注册 @6 图仍可读”口径保留最小必要样本，其余迁移 |

判据要点（AC-151）：

- c1：新图 `@6` 首次注册 → 拒；
- c2：新图 `@7` 首次注册 → 放行；
- c3：已注册的 `@6` 图 `check` 不因本条变红；
- c4：`@7` 图缺少 `do`/`intent`/`expect` → 拒；
- c5：已注册的 `(drawing_id, revision)` 以 `@6` 重新注册 → 拒。

若 `docs/capability-baseline.json` 或 `docs/DRAWING-CODES.md` 里写着注册下限，做最小同步并在收据列明；`docs/` 不在禁令内。

## 3 证据（逐条跑，写进收据）

```
$env:PYTHONPATH='F:\codist\src'
py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c1
py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c2
py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c3
py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c4
py -m unittest tests.test_m5c_rules.SchemaPromotion.test_c5
py -m unittest tests.test_m5c_rules
py -m codist.drawing check drawings/DRW-0018.md --stage list
py -m codist.drawing check drawings/DRW-0017.md --stage list   # 已注册 @6 图不回溯
```

再跑全量（后台跑，别放进 codex 通道）：`py -m unittest discover -s tests -t .`。
已知既有失败 1 条：`tests.test_review_record.ReviewRecordShapeTest.test_real_root_with_real_record_has_zero_findings`。
**除这条外不允许新增失败**；若翻闸让大量夹具转红，说明迁移没做全，按 REQ-126 补齐，不要放宽判据。

## 4 自评审（强制，由你发起）

每轮改完，自己写评审任务（`dispatch/DRW-0018/T03/review-task-rN.md`），用 codex CLI 评审：

```
Get-Content dispatch/DRW-0018/T03/review-task-rN.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0018/T03/codex-rN.md -
```

评审任务必须给足事实：图纸 T03 段、REQ-126/AC-151 原文、改动文件与 diff 摘要、
夹具迁移清单（文件/处数）、每条命令与退出码、收据路径；要求 P0/P1/P2/P3 分级 + `file:line` + `可收/不可收`。
评审者只读，不许跑测试套件（会挂死）。

P0/P1/P2 全部修完后重跑证据再评审，直到没有 P0/P1/P2（P3 可留，但要列进收据）。

## 5 收据与汇报

`dispatch/DRW-0018/T03/receipt.md`：结论先行、逐条命令+退出码+摘要、改动清单与夹具迁移表、评审轮次表、偏差/propose。

再写 `dispatch/DRW-0018/T03/report.md`（不超过一屏）：一句结论 + 表格（任务 / 关键证据 / 评审轮次 / 遗留 P3）+ 需要督导裁决的点。
督导不看对话，只看这两个文件；写完 `report.md` 就可以停。
