# M7B T2-FIX 只读复审（r1）

只读 `F:\codist`；不改文件、不写 Git、不跑全量套件。复核 T2 的 5 P1/3 P2 是否修复；T0 未注册和 T1 既有失败不算 T2。

## 输入

- 原始：`dispatch/M7B/T2/review/codex-r1.md`
- T2-FIX 当前代码：`slice_digest.py`、`review_checks.py`、`drawing_arch_pin.py`、`arch_evidence.py`、`prd_revision.py`；测试/夹具
- 证据：`dispatch/M7B/T2-FIX/run/01..04-*.out`

## 必核

1. `review_checks._check_pins` 不再以 `prev == latest` 短路；缺最新 hash/订阅不可核不得 clean；旧图生效点豁免仍保留。
2. `slice_digest` 散列前验证两侧订阅对象及必需关联 AC/组件；缺一即不等价；按 schema 区分可选字段。
3. 跨图 `drawing_export_digest` 纳入完整可达解析链；第二跳/不可达边有真实对照。
4. `review_checks` 必需 pin 从被评图纸 `ref`/跨图 `depends_on` 补齐；缺 pin/目标版本不可核拒绝；历史生效点保留。
5. 里程碑先核 PLAN 身份，再严格 `(rev,plan_digest)`；`slice_digest` 不跳过残缺较新确认事件。
6. P2：ARCH `tech` 从登记 hash 匹配的图正文取，按技术名精确匹配；backfill scope 不从报告 coverage 自证；draft-report 失败归因按实际 `02`/`03` 更新（不得把所有失败归 T0）。
7. 行数/写集：slice_digest ≤350，prd_revision/review_checks 净增 ≤0，drawing_arch_pin ≤+12；未碰 T1/T0/PRD/ARCH/drawings/ledger/reviews。
8. 输出 P0=0/P1=0... 或逐条 `file:line` 最小修法；不要建议重构。
