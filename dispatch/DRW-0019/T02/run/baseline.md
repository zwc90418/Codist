# 派工基线（督导写，worker 只读）

- 派工时刻：2026-11-14 16:0x +08:00；任务：`DRW-0019/T02`（图 rev4，依赖已完成的 T01/T03 与 DRW-0016/T07）
- 认领：AC-27 / AC-28（REQ-19）
- 前置：`src/codist/review.py`（T07，惰性导入 `review_channel`）+ T07 receipt §4 的接口合同

## 派工时不存在

- `src/codist/review_channel.py`、`tests/test_review_channel.py`、`tests/review_channel/`、`tests/fixtures/review-channel/`
- `dispatch/DRW-0019/T02/report.md`、`blocked.md`、`propose.md`、`codex-r*.md`、`run/gates.log`

## 事实

- `py -m codist.review --help` 有 7 个子命令；`run/tick` 缺 `review_channel` 时 exit 2 并点名接口
- 全量套件 2749 tests OK；账本 240 条；两图 drawing check pass；prd check 0 block
- 并行轮：`DRW-0016/T07-fix` 同时在改 `tests/review/main/probe.py`（与本任务无文件交集）
