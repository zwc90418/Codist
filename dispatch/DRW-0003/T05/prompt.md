# 任务书：DRW-0003 / T05 —— manual AC 判定按里程碑取，不再写死 M1

> 你是施工 worker。只做 T05。合同：`drawings/DRW-0003.md` 机器块 `tasks[4]`（T05），只读。

## 必须读

1. `drawings/DRW-0003.md` 的 T05。
2. `src/codist/checklist.py`（`MANUAL_PATH`、`MANUAL_AC_IDS`、`load_manual`、`check_manual`、`manual_status`、`pending_manual`）。
3. `docs/plan.milestones.json`（`requirement_milestone`）与 `prd/PRD-0001.md` 的 `acceptance[].verify.kind == "manual"`。
4. `dispatch/M1/manual.jsonl`（12 条既有记录，不许改）。

## 要交付的两件

**D-01 `src/codist/checklist.py`**
- 新增 `manual_path(milestone) -> str`：`dispatch/<M>/manual.jsonl`，`milestone` 必须匹配 `M\d{1,2}`。
- 新增 `manual_ac_ids(root, milestone) -> tuple[str, ...]`：从 plan 取该里程碑的 REQ 集，从 PRD 取这些 REQ 的
  acceptance，再取 `verify.kind == "manual"` 的 AC，按 AC 编号排序。
- `load_manual / check_manual / manual_status / pending_manual` 增加 `milestone: str = "M1"` 参数；默认值保持
  M1 的既有行为（`dispatch/M1/manual.jsonl`），这样 `checklist.check` 的注册路径不变。
- M1 的 `manual_ac_ids(".", "M1")` 必须等于现有 `MANUAL_AC_IDS`（12 条）；不许改 `dispatch/M1/manual.jsonl`。
- 没有记录 = `unverified`，不许默认通过。

**D-02 `tests/test_manual_milestone.py`**
三条：
1. M1 的 12 条推导结果与既有 `MANUAL_AC_IDS` 相等，旧路径仍可读；
2. M2 的 manual AC 能从 `dispatch/M2/manual.jsonl` 判 verified（用临时 root 造一条记录，不改真仓库）；
3. 没有记录时 `manual_status` 返回 `unverified`，`pending_manual` 列出它。

## 证据

```powershell
cd <仓库根>; $env:PYTHONPATH="<仓库根>/src"
py -3.12 -m unittest tests.test_manual_milestone tests.test_contract_checklist
py -3.12 -m unittest tests.test_contract_checklist tests.test_drawing_contract
```

## 禁止

- 不放宽 manual 判定；不改 M1 已受理的人工记录；不改 PRD/plan。
- **不要改 `src/codist/closure.py` 与 `closure_model.py`**：它们的行数被 `DRW-0003` rev7 的
  `ratchet_exceptions` 钉死（585/418）。`closure._l1_inputs` 现在调用 `manual_status(root, ac_id)`
  用的是默认 M1；本任务只改 `checklist.py`，M2 收口时的调用点接线写进收据的残留风险。
- 不提交 Git；UTF-8 无 BOM。

## 收据 `dispatch/DRW-0003/T05/receipt.md`

文件清单、两条证据的命令→退出码、M1/M2 的 manual AC 数、`propose(continue|fix-only)`。
