# M7B T2-FIX6 + T3-FIX4 独立只读复审 r1

只审本轮 diff 对以下两条历史发现的关项情况，不审 `HEAD` 以来带入的旧改动：

- `dispatch/M7B/T2-FIX5/review/codex-r5.md` 的 P1：真实 `DRW-0002.rev23` 删除 `EP-09`/`EP-10` 整行后重算材料摘要，不能让错误 rev30 评审绑定通过。本轮生产改动仅为 `src/codist/review_checks.py` 的依赖读取和核对账本，新增回归在 `tests/test_slice_digest.py` 的 `test_r2_fix4_regressions`。核对投影原始字节、事件以及正文 hash 回退；无可信来源应在 `/input/pins` 报 `E_FIELD_MISSING`。
- `dispatch/M7B/T3-FIX3/review/codex-r7.md` 的 P2：`tests/test_impact_cone.py` 的正常写基线走公开 `impact_cone.write_record`；缺省 `ledger_seq` 与真实 `r2@306 → r3@304` 直接断言异常码和原子写未调用。旧校验器断言仍在，生产影响锥代码本轮未改。

仅只读；不要改文件、写 Git、启动子代理或运行测试套件。仅采纳能在真实仓库对象上复现且与本轮关项有直接因果的缺陷，给出对象、证据和最小修法；不要提出新增抽象、索引、缓存、后台扫描、统一重构等无实证的加固。未采纳的意见由 worker 记入回执。

请在原文末尾分别输出 `P0=n P1=n P2=n P3=n` 和 `CONCLUSION: pass|fail` 两行。
