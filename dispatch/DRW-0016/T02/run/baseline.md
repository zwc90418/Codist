# 派工基线（督导写，worker 只读）

- 派工时刻：2026-11-14 14:0x +08:00；任务：`DRW-0016/T02`（图 rev4）
- 认领：AC-132 / AC-133（REQ-108 / REQ-109）
- prompt：`dispatch/DRW-0016/T02/prompt.md`（11-08 的旧 prompt/result/receipt 是历史，只读）

## 派工时的事实（督导实测）

- C-01 `tests.test_audit_fixes.ReviewRecord` = 绿，但只有 c1…c4 四个方法（AC-132 要 c1…c6）
- C-02 `tests.test_audit_fixes.SignIdentity` = 绿（c1…c5）
- C-03 `tests.prd.check_file.negative.probe` = **红**（tests/prd/ 不存在）
- C-05 `prd check prd/PRD-0001.md --stage list` = exit 0
- 全量套件基线：`Ran 2743 tests OK`；账本 240 条；`drawing check` 两图 pass
- `dispatch/DRW-0016/T02/report.md`、`blocked.md`、`propose.md`、`codex-r*.md`、`run/`：派工时都不存在

## 特别说明

C-04（`prd confirm --resign`）会写真实账本并改写夹具，**派工要求只在仓库副本里跑**。
基线能证明“派工时这些文件不存在”，**不能**证明“之后没有短暂写过”。
