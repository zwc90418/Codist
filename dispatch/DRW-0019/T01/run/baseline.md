# 派工基线（督导写，worker 只读）

- 派工时刻：2026-11-14 09:3x +08:00；任务：`DRW-0019/T01`（图 rev4，账本 seq240）
- 认领：AC-22 / AC-26 / AC-73（REQ-15 / REQ-18 / REQ-57）
- prompt：`dispatch/DRW-0019/T01/prompt.md`

## 派工时**不存在**的文件（worker 产生前应保持不存在）

- `src/codist/findings.py`、`src/codist/prompts/review.md`
- `tests/test_findings.py`、`tests/test_review_policy.py`、`tests/test_review_closure.py`
- `tests/review_debt/`、`tests/fixtures/review/`
- `dispatch/DRW-0019/T01/report.md`、`blocked.md`、`propose.md`、`codex-r*.md`、`run/gates.log`

## 派工时的事实（督导实测）

- 图纸：DRW-0019 rev4（`6ad86773…`，seq240），7 入口 / 8 边 / 27 步 / 12 AC
- `review_debt check` = 22 条，未清 22 条
- `prd check` exit 0（117 `E_PRD_CONTRACT_DEBT` + 73 `E_AC_UNREACHABLE`，0 block）
- `drawing check` 两图 pass；`plan --check`、`claims`、`registry 109` 全 0
- 全量套件：`Ran 2604 tests OK`

基线能证明"派工时这些文件不存在"，**不能**证明"之后没有短暂写过"。
