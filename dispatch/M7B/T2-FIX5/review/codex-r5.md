**复审不通过。** 上轮 3 个 P1、2 个 P2 的指定反例均已修复，但发现 1 个仍会让错误 rev30 报告通过的 P1。

**P0**
- 无。

**P1**
- **跨图引用入口整行缺失时，错误 pin 仍能通过。** `src/codist/review_checks.py:422` 接受形状校验成功的投影；`src/codist/slice_digest.py:156` 只汇总尚存的入口，无法区分“没有依赖”和“依赖行丢失”。证据：在内存中从真实 `DRW-0002.rev23` 移除 `EP-09`、`EP-10` 两行，重算报告材料摘要，`drawing_cross_refs` 返回 `([], True)`，同一 rev30 报告绑定返回 `True`，无 finding。**最小修法：**已登记版本在采用投影依赖前，先核对投影原始字节与 `drawing.validated.json_hash`；不匹配时仅从与登记 `drawing_hash` 一致的正文恢复，否则拒绝。将“整行缺失”加入 `tests/test_slice_digest.py:1261` 的回归矩阵。

**P2**
- 无。`tests/test_slice_digest.py:1372`、`tests/test_slice_digest.py:1405` 本轮实跑通过：`origin`、`role`、`status` 错型均返回 `missing_subscribed_item`；`portalocker; flock/fcntl rejected` 不会选中 `flock` 或 `fcntl`。

**P3**
- 无。

**核验与实跑**
- `drawings/DRW-0002.rev23.json:1`：`EP-09`、`EP-10` 均明钉 `DRW-0001.rev25`。真实原图给 rev30 返回 `False`；仅删 `ref`、仅删 `ref.revision`、改为非法 `depends_on=["DRW-0001:T01"]` 三个变体也均返回 `False`，并报告 `/input/pins` 的 `E_FIELD_MISSING`。
- `tests/test_slice_digest.py:1351`、`tests/test_slice_digest.py:1372`：订阅入口缺 `kind` 返回 `missing_subscribed_item`；PRD 和 ARCH 的 `@999` 在切片和 `pin_only` 路径均返回 `incomplete_snapshot`。
- 指定两模块实跑 **11 项：3 通过、8 ERROR、0 断言失败，退出 1**。8 项均因只读环境没有可用临时目录而中断，见 `tests/test_slice_digest.py:352`、`tests/test_slice_digest_backfill.py:215`。`dispatch/M7B/T2-FIX5/report.md:20` 的 11/11 是 worker 收据，不是本轮结果。
- M6 未重跑。按 `dispatch/M7B/T2-FIX5/report.md:21` 记录为 62 通过、4 失败：`tests/test_m6_review.py:3390`、`tests/test_m6_review.py:1472`、`tests/test_m6_review.py:1587`、`tests/test_m6_review.py:1622`。四项均为回执所列写集外夹具问题，不计入本轮新增发现。未改文件、未改 Git、未跑全量。

P0=0 P1=1 P2=0 P3=0  
CONCLUSION: fail