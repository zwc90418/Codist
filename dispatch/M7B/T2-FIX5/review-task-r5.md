# T2-FIX5 独立只读复审（r5）

仓库 `F:\codist`。只读，不改文件，不跑全量套件，不改 Git。

## 输入

- r3 评审：`dispatch/M7B/T2-FIX4/review/codex-r4.md`（3 P1 / 2 P2）
- 本轮回执：`dispatch/M7B/T2-FIX5/report.md`
- 当前树：`src/codist/slice_digest.py`、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`

## 必须核对

1. 真实 `DRW-0002.rev23` 的 `EP-09/EP-10` 明钉 rev25；报告给 rev30 时 False。仅删 `ref` 或仅删 `ref.revision` 必须不可核，非法 `depends_on=["DRW-0001:T01"]` 必须拒绝，不得恢复成空依赖再说 True。
2. 被订阅入口缺 `kind` 必须按 `drawing_schema` 必填字段拒绝，不能 `slice_equal`。
3. 未知 `codist/prd@999` / `codist/arch@999` 必须不可核，不能当已知版本判等。
4. P2：枚举字段错型统一 `missing_subscribed_item`；后置否定 `portalocker; flock/fcntl rejected` 不得拆出 `flock`。
5. 实跑 `tests.test_slice_digest tests.test_slice_digest_backfill`；4 条 M6 写集外夹具失败如实记录。

## 输出

P0/P1/P2/P3 分组，逐条 `file:line`、证据、最小修法；最后 `P0=n P1=n P2=n P3=n` + `CONCLUSION`。
