verdict: fail

R12 六项中，**2 项通过，4 项部分修复**。新 `exec` 已能拦住删除收据 `prompt_format` 的原反例。直接重放仍可接受与受信 `exec` 不符的继承来源，无正文中间版也仍可放过已经消失的引文。T02 尚不能收口。

## P0

未发现。

## P1

1. **直接重放没有逐行执行受信 `prior_source` 约束。** 保留 R13 夹具的 `receipt.prompt_format` 和原始 `exec`，沿用测试中的来源回调。直接入口在第 1434 行只核对 `expected_inherited` 或回调；第 1323 行只核对收据与 `exec` 的同名字段。两者都没有 `prior_source` 时，这两处均可通过，原 `missing` 项仍可被计入覆盖。历史入口才有第 1711 行的逐行拒绝。最小修法是让两个入口共用同一个已验宿主摘要的 `exec`，每条新格式继承行先匹配其来源三字段，再执行项级回调；回归用例应分别保留和删除收据格式字段。[直接入口](F:/codist/src/codist/review_checks.py:1434) · [执行绑定](F:/codist/src/codist/review_checks.py:1323) · [历史入口](F:/codist/src/codist/review_checks.py:1711) · [现有夹具](F:/codist/tests/test_doc_review_run.py:3228)

2. **历史重放仍可能把“格式不可核”判成旧包。** 对 R12 已落盘、`exec` 尚无 `prompt_format` 的无前报 delta 包，删除收据中的格式字段后，`strict_prior` 仍会变成 `False`，旧题面分支又接受排序题面的摘要。另有一条新包路径：调用者提供 `prior_artifact_raw`，收据和 `exec` 首读暂时失败、复读成功时，第 1678 行的失败不会终止重放，继承规则已按首读结果选为旧规则。最小修法是首读失败立即返回 `E_REVIEW_RECORD_STALE`，整次重放复用同一份已验证对象；对历史格式无法区分的无来源继承，要求宿主提供已绑定的历史收据摘要或来源。[首次读取](F:/codist/src/codist/review_checks.py:1678) · [格式选择](F:/codist/src/codist/review_checks.py:1699) · [旧题面摘要](F:/codist/src/codist/review_checks.py:1445)

3. **里程碑跨字段引文仍能跳过无正文中间版。** rev1 引用紧凑 JSON 中的 `"id":"M1","title":"scope"`；rev2 仅调换两个字段的书写顺序，回放时仅有确认投影；rev3 恢复原顺序。内存探针核得三版项摘要相同，rev1 的 `in_slice=True`，rev2 原文没有该引文，`_evidence_preserved` 仍返回 `ok`。挖掉 `req_refs` 已封住原数组反例，但剩余区间仍横跨相邻字段。最小修法是按单个投影字段记录可证明的引文归属；依赖字段顺序、分隔符或原文拼写的引文遇到缺正文节点时归 `prior_evidence_unverifiable`。保留现有 `to_state` 值引文的正例。[区间构造](F:/codist/src/codist/review_checks.py:1578) · [缺正文跳过条件](F:/codist/src/codist/review_checks.py:1636) · [正例](F:/codist/tests/test_doc_review_run.py:2484)

## P2

1. **ARCH 对显式 `null` 的验形仍与候选入口不一致。** 在现有 ADR 反例中把 `components=[{}]` 换成 `components=null`，保留命中的 `req_refs=["REQ-01"]`。入口按 `/adrs/0/components` 拒绝；位置索引的 `sl(None)` 返回空列表，内存探针得到的 `REQ-01` 区间仍包含该 ADR。非对象行也会在预检前被过滤。最小修法是区分字段缺失与显式 `null`，并在过滤行之前核对行类型，让入口和位置索引共用该判据。[字段读取](F:/codist/src/codist/review_checks.py:1550) · [关联预检](F:/codist/src/codist/review_checks.py:1587) · [候选入口](F:/codist/src/codist/review_checks.py:1790)

2. **旧摘要算法没有还原 R11 的排序规则。** R11 对归属列表先排序、保留重复项，并优先采用当时存在的顶层归属映射。当前 `legacy_ms=True` 对草案直接取原始 `req_refs`。以 `["REQ-02","REQ-01","REQ-01"]` 为例，按 R11 源码独立复算的摘要与当前规范摘要、当前兼容摘要均不同，合法旧继承行会被拒。现有夹具用待测函数生成旧期望值，两个相同元素也测不出排序差异。最小修法是准确还原 R11 投影，用固定历史摘要锁住乱序且重复的输入。[R11 当时的源码记录](F:/codist/dispatch/DRW-0056/T02/astra-r11.attempt1.log:691) · [当前实现](F:/codist/src/codist/review_checks.py:1281) · [夹具期望值](F:/codist/tests/test_doc_review_run.py:2535)

3. **旧摘要回退重新引入了按行重算整版摘要的回归。** 同一前版有多条继承行使用旧摘要时，每一行规范摘要失配都会调用一次 `_item_digests(..., legacy_ms=True)`，重算整份草案。最小修法是按历史节点惰性缓存一次旧摘要映射，并用同版两条旧继承行断言只计算一次。[逐行回退](F:/codist/src/codist/review_checks.py:1717)

## P3

未发现独立新增项。重复 ID 的直调测试已分别检查 `gaps` 和 `blocking`，两个集合都必须含重复 ID 诊断以及涉及 `M1`、`M2` 的悬空依赖诊断。[双诊断断言](F:/codist/tests/test_doc_review_run.py:2458)

## R12 六项契约核对表

| R12 项 | 判定 | 核对结果 |
|---|---|---|
| P1-1 受信 `exec` 绑定格式与来源 | 部分修复 | 新包删除格式字段会被拒；直接入口逐行来源校验、历史格式判定仍有缺口。 |
| P1-2 草案与确认投影按 schema 区分 | 通过 | 摘要和位置索引均按 `PLAN_SCHEMA` 分支。草案附带顶层归属映射时仍读取 `title`，与 `plan_document` 一致。[摘要](F:/codist/src/codist/review_checks.py:1276) · [位置索引](F:/codist/src/codist/review_checks.py:1575) |
| P1-3 无正文中间版的引文证明 | 部分修复 | 原始 `req_refs` 数组已移出覆盖区间；依赖相邻字段顺序的引文仍可误继承。 |
| P2-1 ARCH 全量验形 | 部分修复 | 关联提前命中时，`[{}]` 已被拦截；显式 `null` 仍产生区间。 |
| P2-2 R11 旧继承行兼容 | 部分修复 | 相同重复元素的夹具通过；乱序重复引用不能还原历史摘要，兼容分支还会逐行重算。 |
| P3 重复 ID 双诊断 | 通过 | `gaps`、`blocking` 两处断言齐全。 |

本轮只读核对了源码、R11 源码记录与测试夹具，并用内存探针核对摘要和引文反例。未运行测试套件，未写文件。四个生产文件行数与题述一致。