fail

本轮 **P0=0，P1=3，P2=0**。上轮 **P1-3、P1-5、P1-6、P1-7、P2-1、P2-2 关闭**。P1-4 的自动查找前报路径已修复，显式传入同一前报仍可取得读取凭据。另有两处生效点问题，分别造成历史收据误拒和错误摘要放行。

### P1 清单

1. **H1 / P1-4：显式前报跳过前版策略。** 纯内存重放已注册 PRD rev1 → rev2。对缺 `receipt_hash` 和 `custom-cli` + `declared` 两种前报，自动查找都在 `/input/doc_receipt/exits/0` 拒绝，原文读取次数为 0。给 `document_receipt_inputs` 同时传入同一 `prior_report`、匹配的宿主摘要、作者和同一 `prior_loader`，两种前报的 loader 调用次数都变成 0，原文各被读取 1 次，`receipt_verified=True`，rev2 继承了 `REQ-01`、`AC-01`、`AC-02`。最小修法是让显式前报也按前版对象及注册时点解析 `require_native`，再归并声明并签发凭据。 [review_checks.py:1750](F:/codist/src/codist/review_checks.py:1750) · [review_checks.py:1592](F:/codist/src/codist/review_checks.py:1592)

2. **H4：合法历史收据被提前套用原生策略。** PRD 收据可读、摘要一致，成功行缺旧格式允许省略的 `receipt_hash`。以 12:00 为对象时点、13:00 为生效点，同一份收据用显式匹配摘要重放为 `pass`。加入 11:00 的同值宿主绑定和 13:00 的生效事件后，`required=False`，注册仍在 `/input/doc_receipt/exits/0` 返回 stale。最小修法是用对象时点解析出的 `required` 决定 `require_native`，保留对已有宿主摘要的核对。 [review_checks.py:1003](F:/codist/src/codist/review_checks.py:1003) · [review_checks.py:1022](F:/codist/src/codist/review_checks.py:1022)

3. **H5：未来的生效事件会清掉调用方显式提供的执行摘要。** 对完整原生收据传入错误的 `trusted_exec_sha256`，`gates()["registration"]` 在 `/input/doc_receipt/exec` 返回 stale。保持报告、摘要和 12:00 的对象时点不变，仅加入 13:00 的生效事件，结果变成 `pass`、findings 为空。原因是只要读到生效点，第 1004 行就用空的宿主绑定覆盖显式参数，使 `need_exec=False`。最小修法是仅在策略对当前对象生效时切换绑定来源，生效前继续核对调用方提供的摘要和作者。 [review_checks.py:1004](F:/codist/src/codist/review_checks.py:1004) · [review_checks.py:1010](F:/codist/src/codist/review_checks.py:1010)

以上三项均用纯内存输入重放。整包结果沿用督导记录。变异核验读取了脚本、汇总和 11 份逐项日志，未重跑写日志的脚本。

| 判据 | 结果 | 核验结论 |
|---|---|---|
| H1 | ❌ | P1-3 原样返回 stale 的 code、path、message，重放与签发调用均为 0。P1-5 双侧均拒 `true`、`"1"`、0 和缺键。P1-6 重放 `7 → 0 → 候选不可读`，CLI 返回 2，保留首败及总体 stale，正式发布调用为 0。P1-4 见第 1 项。 |
| H2 | ✅ | 第 3、4、5、6 的 drawing 段及第 8 条均使用临时根内候选和带时区 `--at`，断言 `E_FIELD_MISSING /shards/1`、`readonly_policy_unverified` 及对应失败记录。11/11 份日志均为目标用例 `FAILED`、执行错误 0。抽查前版变异强制关闭生产函数的 `require_native`，两个子例失败；迁移 5 变异清除生产函数的 fake 拒因，四个子例均因多出正式报告而失败。 [共用断言](F:/codist/tests/test_review_channel.py:181) · [变异脚本](F:/codist/run/t03-r3/mutations.py:40) · [前版日志](F:/codist/run/t03-r3/p1-4-drop-prior-native-check.out:8) · [迁移 5 日志](F:/codist/run/t03-r3/p1-7-case-5-publish-fake.out:10) |
| H3 | ✅ | 分片 1 成功、分片 2 失败时，失败记录仅含分片 2 和 `attempt=null` 的总体记录。rev1 保持 baseline 的解释性注释已恢复。 [test_review_model.py:234](F:/codist/tests/test_review_model.py:234) |
| H4 | ❌ | 生效后完整原生收据、生效前无收据的历史报告均在内存重放通过。code 统一入口的成功、摘要复用及单次执行断言保留，已有回归日志通过。生效前带一致收据的反例见第 2 项。 [test_review_channel.py:726](F:/codist/tests/test_review_channel.py:726) |
| H5 | ❌ | 第 3 项确认 fail-open。`review_checks.py` 为 **1807/1817** 行，`review.py` 为 **2089/2105** 行。禁写集无改动；3b/3c、唯一构造点与读点、`attempt_count`、pins 顺序和字节冻结断言均保留。未见新增同行多语句或删注释凑行数。注册端 P0 **已知、归 toolfix-b9**。 |