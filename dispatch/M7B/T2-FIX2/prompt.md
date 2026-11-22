# M7B T2-FIX2：修 T2-FIX r1 的 4 P1 / 2 P2

只读输入：`dispatch/M7B/T2-FIX/review/codex-r1.md`。只改 T2 写集；不碰 T1/T0/PRD/ARCH/drawings/ledger/reviews/OWNERS/ratchet/Git，不调用 codex。

## 修复

1. `drawing_arch_pin.py:201`：同版/`pinned_revision >= newest` 也必须核订阅与快照；缺最新 hash 不得 clean；旧图生效点豁免保留。
2. `review_checks.py:273`：找不到与登记 hash 匹配的正文时不得用缺顶层 `tech` 的投影；需要正文才能确定的订阅显式不可核。
3. `slice_digest.py:206/239`：散列前按 schema 检查 PRD 订阅 REQ 的 `statement`、关联 AC 的 `criterion`；ARCH 显式 ADR 必须存在；历史可选字段不强制；补“删 statement/criterion/ADR → 不等价”。
4. `review_checks.py:1760` 显式必需 pin 按完整 `(kind,id,rev,hash)` 核，不只 `(kind,id)`；`review_checks.py:407` 消费图不可读不得当“无跨图依赖”；补 rev25/rev30 冲突与不可读反例。
5. `slice_digest.py:177` 里程碑事件同时核 `object.kind == "milestone"`；身份错按不可核，不回退旧版。
6. P2：`tech` 只匹配已选技术名，不把否定/说明文字拆成候选；补 `portalocker rather than flock` 负例。`draft-report` 按新证据分开两轮：01 6/6；02 189 项 5 失败（3 条 M6 pin/快照 + 1 条债务 + ?）、03 57/19；逐条列 T2 语义失败，不归 T0/T1。

## 验收

```text
py -3.12 -m unittest tests.test_slice_digest tests.test_slice_digest_backfill -v
py -3.12 -m unittest tests.test_m6_review tests.test_review_debt_retro tests.test_arch_schema tests.test_arch_register tests.test_prd_revision tests.test_layers -v
py -3.12 -m unittest discover -s tests -t .
py -3.12 -m codist.arch check arch/ARCH-0001.md
```

行数：slice_digest ≤350、prd_revision/review_checks 净增 ≤0、drawing_arch_pin ≤+12。失败按 T0/T1/T2 归因；T2 自己的失败必须修。
写 `dispatch/M7B/T2-FIX2/fix-report.md`，更新 `T2/draft-report.md`；回复 `T2FIX2_DONE` 或 `BLOCKED`。
