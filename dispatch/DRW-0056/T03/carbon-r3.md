fail

**P0=0，P1=1，P2=0。** R2 的三条 P1 均已关闭。本轮发现一条新的 J3 放行路径：已有生效事件且缺少宿主绑定时，省略对象时点可使同一份收据从 `stale` 变为 `pass`。

**P1-1 · 对象时点不可判定时，解析器仍采用调用方绑定。** [review_inputs.py:118](F:/codist/src/codist/review_inputs.py:118) · [review_checks.py:998](F:/codist/src/codist/review_checks.py:998)

- **重放路径**　向 `gates()["registration"]` 提供完整原生收据、与收据匹配的显式摘要及作者。内存事件只有 10:00 的生效事件，缺少 `doc_review_host@1` 绑定。`now=12:00+08:00` 时返回 `E_REVIEW_RECORD_STALE /input/doc_receipt/exec`。仅将 `now` 改为 `None`、`"bad"` 或无时区的 `12:00`，三次均返回 `pass`，findings 为空。
- **影响**　时点无效时，解析结果为 `required=True`、`require_native=True`、`applies=False`。注册门因此用调用方摘要及作者完成重放。`now` 的默认值就是 `None`，调用者省略参数即可触发。
- **最小修法**　在统一解析器内处理“已有有效生效事件、对象时点不可判定”的情况：保持强制重放，清空可用绑定，使注册门返回 stale。用上述三种时点锁定拒绝结果，并保留 12:00 对象、13:00 生效的历史收据正例。

整包结果沿用已核对的督导日志，分别为 78、69、93 项通过。E1–E4 四份变异日志均命中预期断言，执行错误为 0。本次独立重放使用纯内存输入，未写文件或 Git。

| 判据 | 结果 | 核验结论 |
|---|---|---|
| J1 | ✅ | 缺 `receipt_hash`、`custom-cli` + `declared` 两种前报，显式与自动路径均为 `E_REVIEW_RECORD_STALE /input/doc_receipt/exits/0`，loader 各 1 次、原文读取各 0 次，`receipt_verified=False`，继承为空。12:00 的旧格式收据在 13:00 生效事件下 `pass`。完整收据配错误显式摘要，加入未来事件前后均 stale 于 `/input/doc_receipt/exec`。 |
| J2 | ✅ | 当前注册、前版发现与显式前版核验共用 `resolve_document_policy`。五项输入、`applies`、三个策略字段及两项绑定均可追到同一实现，docstring 已写明两条不变量。`doc_review.py` 的 16 行差异是移出类型与时点比较、保留兼容导出。P1-1 位于这份单一实现内。[解析器](F:/codist/src/codist/review_inputs.py:107) · [前版核验](F:/codist/src/codist/review_checks.py:1586) · [兼容导出](F:/codist/src/codist/doc_review.py:14) |
| J3 | ❌ | P1-1 已复现。其余内存反例均按预期拒绝：生效前缺收据却给显式摘要、宿主绑定晚于对象时点、`attempt_count=True`。未见新增异常处理吞掉已产生的 stale，3b/3c、唯一 `SealedBytes` 构造点、唯一 `.raw` 读点、pins 顺序及字节冻结断言均保留。 |
| J4 | ✅ | 生效后合法原生收据、生效前合法历史收据均在内存重放中通过。code 复用摘要及单次执行断言保留，回归日志通过。实测行数为 `review_checks` 1804/1817、`review.py` 2089/2105、`review_inputs` 371/400、`doc_review` 386/400。禁写集差异为空，三份账本前后 SHA 记录一致。未见新增同行多语句或删注释凑额度。已知注册端 P0 归 `toolfix-b9`。 |