# T2-FIX4 独立只读复审（r3）

仓库 `F:\codist`。只读，不改文件，不跑全量套件，不改 Git。

## 输入

- r2 评审：`dispatch/M7B/T2-FIX3/review/codex-r2.md`（3 P1 / 1 P2）
- 本轮回执：`dispatch/M7B/T2-FIX4/report.md`
- 当前树：`src/codist/slice_digest.py`、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`、`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`

## 必须核对

1. 同版 ARCH pin 是否强制正文身份 + 重算 hash == 登记 hash；仅改投影 schema 必须不可核。
2. 订阅行是否按版本 schema 核必填字段/类型/非空；PRD `origin`/`verify`、ARCH `req_refs` 三个反例是否拒绝。
3. 消费图依赖字段缺失/不可解析是否恢复正文或拒绝；不得先派生成空依赖再返回 True。
4. 技术名否定项/说明项是否不再被拆成候选名；两个负例是否在测试里。
5. 不得为绿测放宽生产门；`test_slice_digest`/`backfill` 实跑结果以本轮树为准。

## 输出

按 P0/P1/P2/P3 分组，逐条 `file:line`、证据、最小修法；最后 `P0=n P1=n P2=n P3=n` + `CONCLUSION: pass|pass-with-notes|fail`。
