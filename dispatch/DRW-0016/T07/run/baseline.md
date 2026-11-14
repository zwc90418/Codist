# 派工基线（督导写，worker 只读）

- 派工时刻：2026-11-14 14:3x +08:00；任务：`DRW-0016/T07`（图 rev4）
- 认领：AC-152（REQ-127）
- prompt：`dispatch/DRW-0016/T07/prompt.md`（旧 prompt 是 11-08「收尾轮」，作废但留在目录里）

## 派工时**不存在**的文件

- `src/codist/review.py`、`src/codist/review_schema.py`
- `tests/test_m6_review.py`、`tests/review/`
- `dispatch/DRW-0016/T07/report.md`、`blocked.md`、`propose.md`、`codex-r*.md`、`run/gates.log`

## 派工时的事实（督导实测）

- `py -m codist.review` → `No module named codist.review`
- `tests/fixtures/review/` 已存在（DRW-0019/T01 建的 `p2-debt/`，本轮只增不改）
- AC-152 的四个 case 是 `tests.test_m6_review.ReviewEntry.test_c1`…`test_c4`
- 全量套件：`Ran 2745 tests OK`；账本 240 条；`drawing check` 两图 pass；`doctor --skills` 五片 + 路由、31 条命令全支持

基线能证明“派工时这些文件不存在”，**不能**证明“之后没有短暂写过”。
