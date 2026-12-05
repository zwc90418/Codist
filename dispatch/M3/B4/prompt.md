# B4 派工：DRW-0012 变更与依赖（amend / 冻结 / scope / 跨图 / skip-resume）

你在 `F:\codist`（Windows，Python 3.12，`$env:PYTHONPATH='F:\codist\src'`）。你是被派工的施工会话：
**不写 Git、不写真账本、不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`、`OWNERS.json`**。
只改 `src/codist/**`、`tests/**`、`docs/DRAWING-CODES.md`（新码）、`dispatch/M3/B4/**`、`dispatch/DRW-0012/**`（T06 收据）。

## 起点

- 图纸：`drawings/DRW-0012.md`（已注册，`@6`，scope REQ-34/35/36/38/40，AC-44/50/51/52/53/56）。
- 先读机器块 T01–T06 的 deliverables/steps/expected/done_when，以及 PRD 里这 5 条 REQ 与 6 条 AC 的逐字 criterion。
- 现有：`drawing.py`（check/close/reopen）、`drawing_schema.py`、`drawing_registry.py`、`drawing_codes.py`、
  `drawing_graph.py`、`plan_model.py`、`ledger_core.py`、`tests/test_drawing_reopen.py`。别重造；按图纸落 T01–T06。

## 本轮内容（以图纸为准）

- **T01 冻结已受理任务**：`accepted` 后改 traces/断言被拒；新码与 `docs/DRAWING-CODES.md` 同步（AC-44）。
- **T02 scope 增删 + `removed_refs[]`**：差集门（`E_AMEND_OUT_OF_SCOPE` / `E_SCOPE_FROZEN` /
  `E_REVISION_DROPS_ACCEPTED` 或图纸点名的等价码）（AC-52）。
- **T03 跨图依赖 `DRW-xxxx/Txx`**：未知图/未知任务/自引用拒绝；与 `depends_on` 闭包一致（AC-53）。
- **T04 `drawing amend --reason repair --of <rev>`**：写 rev n+1 + REGISTRY + `drawing.validated{reason:repair}`；
  旧 revision 保留；差集门先判；只允许 repair/fix-only，不许借 amend 加 build 任务（AC-50/51）。
- **T05 skip/resume**：`superseded` / `deferred` 终态、自动改指、已 skipped 的任务不得再被派工（AC-56）。
- **T06 收据**：`dispatch/DRW-0012/T06/receipt.md` 覆盖 6 条 AC 的命令/夹具证据与 exit code。

## 硬约束

- 新码必须先在 `drawing_codes.py` 登记 + 文档同步 + 测试；不新增无 REQ/AC 认领的能力（能力基线
  `docs/capability-baseline.json` 由督导统一补，你**不要**改它；若新增码/开关，报告里列出清单）。
- 写账本只经现有 `ledger_store`/`Ledger.append`；测试只在临时根或复制夹具上写。
- 不放宽既有检查；不改 `drawing@6` 语义；不改注册过的旧图。
- 测试正例 + 反例，全部离线、确定性、可重复。

## 验收

```
$env:PYTHONPATH='F:\codist\src'
py -m unittest tests.test_task_freeze tests.test_scope_change_log tests.test_multi_drawing tests.test_drawing_amend tests.test_skip_resume
py -m codist.drawing check --stage full drawings/DRW-0012.md --root F:\codist
py -m unittest discover -s tests
```

## codex

写 `dispatch/M3/B4/codex-task.md`，跑：

```
Get-Content dispatch/M3/B4/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/M3/B4/codex.md -
```

按 findings 改到 **P0=0 / P1=0**（P2 逐条说明），再跑验收。

## 交付

- `dispatch/M3/B4/report.md`：逐条 AC 证据、命令/exit code、全量测试数、最终 P0/P1/P2、新增码/开关清单。
- `dispatch/M3/B4/DONE.md`：一行 `P0=0 P1=0 P2=n`。
- 不注册、不写账本、不提交 Git。
