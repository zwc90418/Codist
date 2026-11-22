# M7B T2 只读评审（r1）

只读评审 `F:\codist`；不改文件、不写 Git、不跑全量套件。只审 T2；T0/T1 的未注册/既有失败不算 T2 缺陷，但 T2 不得借它掩盖自己的失败。

## 输入

- 设计 §2.3、§3 T2、§4
- `dispatch/M7B/T2/prompt.md`、`dispatch/M7B/T2/draft-report.md`、`dispatch/M7B/T2-FINISH/prompt.md`
- 证据：`dispatch/M7B/T2-FINISH/run/*.out`
- 代码：`src/codist/slice_digest.py`（新）、`prd_revision.py`、`review_checks.py`、`arch_evidence.py`、`drawing_arch_pin.py`
- 测试/夹具：`tests/test_slice_digest.py`、`tests/test_slice_digest_backfill.py`、`tests/fixtures/slice-digest/**`
- 只读事实：`git diff --stat`；T2 写集外的改动要单独列出，不改 T1/T0 文件。

## 必审

1. `verify_upstream_pin` 是否唯一入口；`review_checks._check_pins`、`drawing_arch_pin._stale_applies`、`arch_evidence.check_prd_pin` 三处是否都调用，是否还有第二套比对。
2. 四类 pin 口径：PRD（schema/REQ/glossary/AC，`out_of_scope` 不污染）、ARCH（schema/模块/组件/layers/adr/target_state/technology/build_buy）、milestones（严格 `(rev,plan_digest)`，不读工作区）、drawing（整图 hash；跨图 export digest）。
3. 订阅集表是否写死；不得用报告 coverage 自证；空订阅集/未知 kind/残缺快照是否 fail-closed。
4. `arch_evidence` 已注册 vs 未注册候选分支；`W_ARCH_PRD_BEHIND_CLEAN` 与 `E_ARCH_PRD_NOT_LATEST` 是否只在该处。
5. 历史回填 `history-golden.json` 是否脚本实算、覆盖 rev1..34 / rev3..25 相邻对；不得手写区间；现有 reviews 只读回归是否真实。
6. 测试真实性：5 项 slice digest/backfill 是否真实；`02-targeted-suite.out` 的 2 条 `E_REVIEW_DEBT_COVERAGE` 是否确由 T0 草稿引起；是否有 `--no-strict`、mock 判定、未来码顶替。
7. 行数：`slice_digest` 350；`prd_revision`/`review_checks` 净增 ≤0；`drawing_arch_pin` ≤+12；没有改 T1/T0/PRD/ARCH/drawings/ledger/reviews。
8. 有新 P0/P1/P2 给 `file:line` 最小修法；没有写 `P0=0 P1=0 P2=n P3=n`。不要建议重构。
