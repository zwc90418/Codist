verdict: fail

R10 七项中，**1 项通过，6 项部分修复**。原报中的具体反例已有拦截，但仍有 **3 条 P1、3 条 P2**。三条 P1 都会改变评审结论，T02 暂不能收口。

## P0

未发现。

## P1

1. **跨越切片边界的第二次命中仍会取得继承资格。** 同一条 `REQ-01` 跨两行，末行是 `"statement":"rule},next"},`，引文取 `},`。只读探针得到切片 `[18,63)`，两次命中分别是 `[55,57)` 和 `[62,64)`。后一次横跨右边界，既不完整落在切片内，也不完整落在补集内。当前检查仍返回 `True`，允许逐跳核验跳过无正文的 rev2。最小修法是枚举引用行范围内 `quote` 的全部命中，只有每次命中都完整落在该项覆盖区间内，才置 `in_slice=True`。保留现有逐行相交检查。[区间判定](F:/codist/src/codist/review_checks.py:1613) · [跳过无正文节点](F:/codist/src/codist/review_checks.py:1639)

2. **受信 `prior_source` 没有约束每条 `inherited_from`。** rev3 实际用 rev1 的 A 继承某项，链上另有合法的 rev2 报告 B，同一项在各跳均未变且为 `clear`。若 rev3 分片将该行来源改指 B，并更新分片、收据及主报告的引用摘要，受信 exec 仍绑定 A。重放先核对 A，随后 `_verify_edge` 又按行内 revision 独立核对 B；两处都能成立。该行始终是 `inherited`，题面和原始答卷无需变化。现有 A/B 反例覆盖的是全 `current` 路径。最小修法是在有 `prior_source` 的包中，先要求每条继承行的 `artifact_rev`、`report_sha256`、`receipt_sha256` 与它逐字段相等，再核对项摘要、分片和逐跳证据。[来源核对](F:/codist/src/codist/review_checks.py:1707) · [继承边核对](F:/codist/src/codist/review_checks.py:1710) · [现有 A/B 断言](F:/codist/tests/test_doc_review_run.py:3031)

3. **重复里程碑 ID 可以遮住悬空的 `after`。** 基线有独立的 M1、M2。候选删除 M1，其需求也退出 PRD；候选保留两行 M2，第一行 `after=["M1"]`，末行 `after=[]`，其余字段与原 M2 一致。形状检查通过，`ms_sig` 按 ID 建字典时覆盖第一行。只读探针得到 `provable=True, gaps=[], blocking=[]`。最小修法是在构建 `cand_s` 前按原始行拒绝重复 ID，finding 指向第二次出现的 `/milestones/<i>/id`。正式里程碑校验已有 `E_MS_ID_DUPLICATE`。[形状检查](F:/codist/src/codist/review_checks.py:1517) · [按 ID 投影](F:/codist/src/codist/review_checks.py:1759) · [悬空边检查](F:/codist/src/codist/review_checks.py:1770) · [正式契约](F:/codist/src/codist/milestones.py:275)

## P2

1. **只含空白的 `req_refs` 能让整行退出应审范围。** `req_refs=[" "]` 通过非空数组和字符串类型检查，随后 `scope_pairs` 过滤空白键。单行候选的探针结果是形状检查 `True`、应审项 `[]`。最小修法是先要求每个引用满足 `isinstance(x, str) and x.strip()`，并在原字段路径拒绝空白元素；合法的 `after=[]` 继续通过。[字段检查](F:/codist/src/codist/review_checks.py:1520) · [应审项生成](F:/codist/src/codist/doc_review.py:47)

2. **`_slice_spans` 对嵌套数组只检查了容器类型。** PRD 的 `acceptance=1` 原例已修。ARCH 中若组件为 `{"id":"C","req_refs":["R"]}`，ADR 为 `{"components":[{}]}`，`ls_of` 会保留该列表，随后的 `set(...)` 抛出 `TypeError: unhashable type: 'dict'`。直接调用 `_text_info` 的只读探针已复现，正常入口的 `_item_digests` 也有同样的集合构造。最小修法是在首次计算摘要前校验关联 ID 和数组元素均为字符串，位置索引遇到非法元素时放弃归属。[位置索引](F:/codist/src/codist/review_checks.py:1595) · [项摘要](F:/codist/src/codist/review_checks.py:1278)

3. **按 revision 只算一次已经实现，但同一里程碑 revision 的两种表示会生成不同摘要。** 草案 `req_refs=["REQ-01","REQ-01"]` 在同一里程碑内能通过正式归属检查；确认投影用字典保存归属，会合并这两个引用。探针核得同版草案与确认投影的 `REQ-01` 摘要不同。下一版只写一次 `REQ-01` 时，提供前报会复用草案摘要、分到 `current`；不提供前报则按确认投影判定未变、分到 `missing_prior_report`。最小修法是在计算里程碑项摘要时统一使用确认投影的需求归属，再按 revision 缓存。补一条断言，验证有无前报时 `previous_item_digests` 一致。[草案摘要](F:/codist/src/codist/review_checks.py:1286) · [确认投影](F:/codist/src/codist/milestones.py:698) · [基线缓存复用](F:/codist/src/codist/review_checks.py:1733)

## P3

未发现。

## R10 七项契约核对

| R10 项 | 判定 | 核对结果 |
|---|---|---|
| P1-1 引文归属 | 部分修复 | `machine` → `block` 顺序与解析器一致，全深度重复键会清空索引。横跨区间边界的重复命中仍可误继承。 |
| P1-2 前报来源 | 部分修复 | receipt 与受信 exec 均绑定来源，原例中同版 B 替换 A 会被拒。继承行仍可另指其他 revision 的合法报告。 |
| P1-3 删除后悬空依赖 | 部分修复 | ID 唯一时，悬空边进入 `gaps` 和 `blocking`；重复 ID 可遮住该边。 |
| P2-1 里程碑必填数组 | 部分修复 | 缺键、`req_refs=[]`、整数均在消费前返回字段 finding。空白引用仍能清空应审范围。 |
| P2-2 非法嵌套字段 | 部分修复 | PRD 候选的非法 `acceptance` 返回指定路径的 `E_TYPE_MISMATCH`。ARCH 嵌套列表仍可触发未捕获异常。 |
| P2-3 每版一次摘要 | 部分修复 | 普通与多跳路径共享缓存，次数断言覆盖 `[1,2]` 和 `[1,2,3]`。里程碑草案与确认投影的摘要口径仍有差异。 |
| P2-4 `identify(root=...)` | **通过** | 有仓库上下文的里程碑调用和物理别名测试均传入 `root`，命中 `samefile` 时返回 `PLAN`。[身份入口](F:/codist/src/codist/review_model.py:118) · [别名断言](F:/codist/tests/test_doc_review_run.py:2288) |

本轮未写文件、未运行测试套件。上述探针在内存中调用从工作区源码提取的函数；前报继承边按生产与重放调用链静态核对。四个生产文件行数与题中一致，`milestones.py`、`review.py`、`review_transport.py` 与 HEAD 内容一致。