**复审不通过。** r1 的具体反例大多已修，但仍有 3 处 P1 会把不可核的输入判为等价或放行，另有 1 处 P2 会误判技术订阅。以下反例均在内存中复核，未改文件或 Git，未跑全量套件。

**P0**
- 无。

**P1**
- **同版 ARCH pin 仍可接受未经核实的消费图正文。** `src/codist/review_checks.py:271`：真实 `DRW-0001.rev28` 找不到匹配正文时原本返回 `None`；仅把投影的 `schema` 改成 `codist/drawing@7`，即使重算正文 hash **不等于**登记 hash，同版 ARCH 切片仍返回 `slice_equal`。最小修法：需要正文时，不凭 schema 前缀接受快照；必须核对正文身份和登记 hash，否则返回不可核。
- **订阅行未按对应 schema 核全。** `src/codist/slice_digest.py:207`、`src/codist/slice_digest.py:212`、`src/codist/slice_digest.py:245`：真实 PRD rev34 的 `REQ-01` 删除必填 `origin`，或把 `AC-01.verify` 改成字符串，两份相同残本仍为 `slice_equal`；真实 ARCH rev25 的所属组件把 `req_refs` 清为空数组也一样。契约见 `src/codist/prd_schema.py:35`、`src/codist/prd_schema.py:241`、`src/codist/arch_schema.py:365`。最小修法：按版本复用订阅行的必填、类型及非空判据；修正不合法的正例夹具，不给历史版本追加新要求。
- **残缺消费图仍会抹掉必需的跨图 pin。** `src/codist/slice_digest.py:129`、`src/codist/review_checks.py:1757`：完整 `DRW-0002.rev23` 明钉 `DRW-0001.rev25`，报告给 rev30 时正确拒绝；仅从消费图投影删除 `architecture.entrypoints`，并按该残本重算材料摘要，同一绑定却返回 **`True`、零 finding**。最小修法：区分“合法空数组”和“依赖字段缺失或不可解析”；后者从匹配正文恢复，恢复不了就拒绝，不能派生为空依赖。

**P2**
- **技术名解析仍会拆出否定项和说明词。** `src/codist/slice_digest.py:222`：原例 `portalocker rather than flock` 已修；但对 `portalocker rather than flock/fcntl` 只订阅 `fcntl`，或对 `portalocker for portability and performance` 只订阅 `performance`，仅改 `reason` 就得到 `slice_changed`。最小修法：先确定已选项及否定、说明的边界，再拆技术名；把这两个例子加为负例。

**P3**
- 无。

**已核实与未决**
- 同版图纸门不再无条件放行：合法订阅为 clean，空订阅为 stale（`src/codist/drawing_arch_pin.py:201`）。删除 `statement`、删除 `criterion`、显式订阅不存在的 ADR 均返回 `missing_subscribed_item`；把真实 PLAN rev24 事件的 `object.kind` 改为 `drawing` 后也不再等价（`src/codist/slice_digest.py:177`）。完整消费图的四元组冲突检查有效。
- **旧收据未冒充本轮。** `dispatch/M7B/T2-FIX3/report.md:55` 分列 worker 的 `6/6`、`1/1`、M6 `62/66`，没有把四败写成通过。本次独立实跑时，`test_slice_digest` 为 **6 ERROR**，`test_slice_digest_backfill` 为 **1 ERROR**，均因只读环境没有可写临时目录；后者已通过历史 golden 比对才停在 `tests/test_slice_digest_backfill.py:215`。M6 整模块未完成，单跑所列四例也是 **4 个环境 ERROR**，不是独立复现的四个断言失败。
- **M6 的夹具归因有证据。** `tests/test_m6_review.py:773` 的 PRD 缺 `schema`，`tests/test_m6_review.py:803` 的 ARCH 缺订阅所需结构，`tests/test_m6_review.py:828` 的图纸只有骨架投影；既有失败记录 `dispatch/M7B/T2-FIX2/run/02-targeted-suite.out:393` 与这些拒绝原因一致。夹具在写集外，四败仍是验收未决；应另开写集补夹具，不应放宽生产门禁。
- **行数合规，写集归属有限。** `src/codist/slice_digest.py:345` 是末行，实数 **345 ≤ 350**。共享工作树另有 `src/codist/arch_impact.py:1` 等禁区差异；没有逐轮基线可将其归责于 FIX3，也不能据此证明 FIX3 从未越界。

CONCLUSION: fail  
P0=0 P1=3 P2=1 P3=0