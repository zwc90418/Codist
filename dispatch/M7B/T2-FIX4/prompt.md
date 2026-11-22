# M7B T2-FIX4：关闭 T2-FIX3 r2 的 3 P1 / 1 P2

仓库 `F:\codist`。只读评审原文：`dispatch/M7B/T2-FIX3/review/codex-r2.md`。先读完再改。

写集：`src/codist/slice_digest.py`、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/fixtures/slice-digest/**`、`dispatch/M7B/T2-FIX4/**`。禁区：T0/T1/T3 源码、`arch/**`、`drawings/**`、`prd/**`、`ledger/**`、`reviews/**`、Git。

## P1

1. `review_checks.py:271`：同版 ARCH pin 在找不到匹配正文时返回 `None`；仅把投影 `schema` 改成 `codist/drawing@7`、即使重算正文 hash 不等于登记 hash，同版 ARCH 切片仍 `slice_equal`。要求正文时不得按 schema 前缀接受快照；必须核对正文身份与登记 hash，否则返回不可核。
2. `slice_digest.py:207/212/245`：真实 PRD rev34 的 `REQ-01` 删除必填 `origin`，或把 `AC-01.verify` 改成字符串，两份相同残本仍 `slice_equal`；真实 ARCH rev25 所属组件把 `req_refs` 清空也等价。按对应 schema 校验订阅行必填字段/类型/非空；历史版本按该版本 schema 判，不追加新要求。
3. `slice_digest.py:129` / `review_checks.py:1757`：完整 `DRW-0002.rev23` 明钉 `DRW-0001.rev25`，报告给 rev30 时正确拒绝；但仅从消费图投影删除 `architecture.entrypoints` 并重算材料摘要，同一绑定却返回 `True` 零 finding。区分“合法空数组”和“依赖字段缺失/不可解析”；后者从匹配正文恢复，恢复不了就拒绝，不能派生成空依赖。

## P2

`slice_digest.py:222`：`portalocker rather than flock/fcntl` 只订阅 `fcntl`、`portalocker for portability and performance` 只订阅 `performance` 仍可；先确定已选项/否定项/说明边界再拆技术名，并加负例。

## 验收

`python -m unittest tests.test_slice_digest tests.test_slice_digest_backfill`；`tests.test_m6_review` 的 4 条写集外夹具失败如实记录，不得为绿测放宽生产门。不要跑全量。

回执 `dispatch/M7B/T2-FIX4/report.md`，`STATUS: fixed|partial`。
