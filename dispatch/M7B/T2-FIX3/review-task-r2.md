# T2-FIX3 独立只读复审（r2）

仓库 `F:\codist`。只读，不改文件，不跑全量套件，不改 Git。

## 输入

- 上一轮评审原文：`dispatch/M7B/T2-FIX/review/codex-r1.md`（4 P1 / 2 P2）
- 本轮回执：`dispatch/M7B/T2-FIX3/report.md`
- 改动文件：`src/codist/slice_digest.py`、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/fixtures/slice-digest/history-golden.json`

## 必须核对

1. 四条 P1 是否真的关闭，而不是只改测试或放宽判据：同版 pin、删 statement/criterion、显式 ADR、完整 `(kind,id,rev,hash)` pin、消费图不可读、milestone `object.kind`。
2. 两条 P2 是否关闭：技术名否定项、报告旧收据不再冒充本轮。
3. 新改动是否引入回归：`tests.test_slice_digest` / `test_slice_digest_backfill` 实跑；`test_m6_review` 的 4 条失败是否确为写集外夹具，不得把失败说成通过。
4. 行数与写集：`slice_digest` ≤350；不得越界到 T0/T3 文件。

## 输出

按 P0/P1/P2/P3 分组，逐条给 `file:line`、证据、最小修法。最后一行 `P0=n P1=n P2=n P3=n`，并给 `CONCLUSION: pass|pass-with-notes|fail`。
