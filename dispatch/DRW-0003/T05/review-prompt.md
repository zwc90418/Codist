# 独立只读评审：DRW-0003 / T05

你是独立评审者，只读。仓库根：`F:\codist`。不要改文件、不要跑写命令。

对象：manual AC 判定按里程碑取（`drawings/DRW-0003.md` T05）。
交付：`src/codist/checklist.py`、`tests/test_manual_milestone.py`、`dispatch/DRW-0003/T05/receipt.md`。

## 判据

1. `manual_path(milestone)` / `manual_ac_ids(root, milestone)`：里程碑 id 校验、M1 与既有
   `MANUAL_PATH`/`MANUAL_AC_IDS` 完全兼容（12 条），M2 从 plan → PRD 的 `verify.kind == "manual"`
   推导（应为 6 条），排序去重；推不出时是否硬失败而不是返回空集。
2. `load_manual/check_manual/manual_status/pending_manual` 的 `milestone` 默认参数是否不改变
   M1 的既有行为；没有记录是否仍 `unverified`，不许默认通过。
3. `tests/test_manual_milestone.py` 是否真的覆盖：M1 推导==golden、M2 临时 root verified、
   缺记录/open 记录、非法 milestone/缺 plan/缺 PRD。
4. 有没有改 `closure.py`/`closure_model.py`/`drawing.py`/drawings/prd/plan/manual.jsonl/账本；
   有没有新增错误码。
5. `checklist.py` 行数（本次会超 400，例外由督导在 rev8 登记；评审只需报告实际行数）。

## 输出

P0/P1/P2 + `文件:行` + 最后一句 **能收** 或 **不能收**。
