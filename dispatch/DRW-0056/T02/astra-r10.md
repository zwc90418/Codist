verdict: fail

R9 的十项中，**5 项通过，5 项仍有缺口**。复审发现 **3 条 P1、4 条 P2**。阻断 T02 收口的是三处可产生错误结论的路径：包装 JSON 的外层文字可以取得继承资格，同一 revision 的另一份前报可以替代实际来源，删除里程碑后仍有悬空依赖的计划可以得到 `provable=True`。

## P0

未发现。

## P1

1. **引文定位与摘要计算可能使用不同的 JSON 对象。** `.json` 候选优先取 `machine`、其次取 `block` 作为机器块，`_slice_spans` 却从最外层查找 `requirements`。在同一文件里放入真实的 `machine.requirements[REQ-01]`，再放一份带独有短句的外层 `requirements[REQ-01]`，只读探针得到的结果是：解析选中内层，外层短句的 `_in_spans` 返回 `True`，真实内层短句反而返回 `False`。rev1 引外层短句，rev2 仅有注册机器块，rev3 再出现该短句，就能在没有 rev2 引文证据的情况下继承。另一个已核实的入口是同一对象的重复字段：前一个 `statement` 已被 JSON 解码覆盖，其文字仍算在整行对象的区间内。最小修法是让位置索引跟随解析器选中的对象并保留原始偏移，对重复键或跨越区间边界的歧义引用保留 `unverifiable`。现有两条重复短句测试均使用无包装、无重复键的机器块。[候选解析](F:/codist/src/codist/review_checks.py:1245) · [区间建立](F:/codist/src/codist/review_checks.py:1572) · [无正文跳过条件](F:/codist/src/codist/review_checks.py:1637) · [现有断言](F:/codist/tests/test_doc_review_run.py:2901)

2. **`prior_rev` 无法唯一标识生成时采用的前报。** 取同一 rev1、同一制品快照的两份合法报告 A、B，两份都判 `clear`、都引用后来变化的正文，但执行收据不同。让 rev3 的应审项全部走 `current`，便没有 `inherited_from` 行能额外钉住 A。rev3 实际使用 A，rev4 却可以传 `prior_chain={1: B}`。历史端只按版本取 B，再检查 B 的 `clear` 和正文变化，无法识别来源已替换。新增测试用 B 为 `finding` 证明了判级检查生效，尚未覆盖两份都为 `clear` 的情况。最小修法是把实际来源的报告或收据 SHA-256 连同 `prior_rev` 写入**受信执行摘要覆盖的内容**，重放正文变化例外前核对该摘要。老包保留既有回退。[收据与受信执行文件](F:/codist/src/codist/doc_review.py:305) · [按版本选来源](F:/codist/src/codist/review_checks.py:1707) · [仅继承行核来源摘要](F:/codist/src/codist/review_checks.py:1715) · [非 clear 反例](F:/codist/tests/test_doc_review_run.py:2962)

3. **纯删除仍会把含悬空 `after` 的计划判为可证明。** 基线中 `M2.after=["M1"]`。候选删除 M1，其需求也合法退出候选 PRD，但 M2 保留原 `after`。此时 `removed={"M1"}`、`changed=[]`，孤儿需求检查通过，`ts_rows=[]`，`all(...)` 得到 `True`。只读探针核得 `provable=True, gaps=[], blocking=[]`。正式里程碑契约会将同一引用判为 `E_MS_AFTER_UNKNOWN`。最小修法是在纯删除成功前核实所有保留行的 `after` 均指向候选里程碑，将悬空边写入阻断 gap。合法删除独立末端 M3 的分支可保留。[删除分流](F:/codist/src/codist/review_checks.py:1760) · [可证明性计算](F:/codist/src/codist/review_checks.py:1768) · [正式契约](F:/codist/src/codist/milestones.py:297)

## P2

1. **里程碑必填行字段缺失仍会静默通过。** `_check_milestones_shape` 只在字段存在时检查 `req_refs` 和 `after`。分别删除这两个键，探针均得到 `True, findings=[]`。漏写 `req_refs` 会使该行需求从评审 scope 消失，漏写 `after` 会被计划投影默认为 `[]`。最小修法是对缺键分别返回 `/milestones/0/req_refs`、`/milestones/0/after` 的 `E_FIELD_MISSING`，并按正式契约拒绝空 `req_refs`。现有测试只覆盖字段值为整数的情况。[形状检查](F:/codist/src/codist/review_checks.py:1523) · [正式必填字段](F:/codist/src/codist/milestones.py:55) · [计划投影](F:/codist/src/codist/milestones.py:698) · [现有断言](F:/codist/tests/test_doc_review_run.py:2299)

2. **新增位置索引会让非法 PRD 候选抛出未捕获的 `TypeError`。** 对含 `req_id` 且 `acceptance=1` 的需求行，`_slice_spans` 直接迭代整数。只读探针确认 `_text_info` 抛出 `TypeError`。普通 baseline 也在分流前建立这份索引，调用者收不到字段 finding。最小修法是在首次消费前验证 `requirements[i].acceptance` 的数组形状，并让位置索引对不可索引字段返回空区间。[直接迭代](F:/codist/src/codist/review_checks.py:1577) · [普通入口](F:/codist/src/codist/review_checks.py:1743)

3. **多跳 delta 仍会重复计算同一节点的项摘要。** rev3 候选使用 rev1 前报、rev2 只有注册快照时，`_check_prior_inputs` 先对 rev2 的 `baseline_block` 计算 `base_d`。只要有一个未变的 `clear` 项进入逐跳检查，`_load_mid_node` 又对 rev2 计算一次。计数测试固定使用“前报即直接前驱”，恰好避开此分支。最小修法是让基线比较与逐跳检查共用同一份按 revision 缓存的摘要，再按 revision 断言调用次数。[首次计算](F:/codist/src/codist/review_checks.py:1732) · [中间节点重算](F:/codist/src/codist/review_checks.py:1659) · [计数测试](F:/codist/tests/test_doc_review_run.py:3114)

4. **新增别名测试在大小写不敏感的 POSIX 文件系统上会失败。** Windows 上的 R9 原例已修。新增测试还在 `samefile` 成立的非 Windows 环境断言 `identify(...) == ("milestones", "PLAN", None)`。该入口未传 `root`，POSIX 的 `normcase` 保留大小写，因此大小写不敏感的 macOS 卷会进入测试分支并返回 `MILESTONES`，同一文件经 `_milestone_target(root, ...)` 则返回 `PLAN`。最小修法是给 `identify` 增加可选 `root`，在有仓库上下文的调用和物理别名测试中传入。这条是平台语义的静态核对。[路径等价判断](F:/codist/src/codist/review_model.py:78) · [身份入口](F:/codist/src/codist/review_model.py:118) · [测试条件](F:/codist/tests/test_doc_review_run.py:2286)

## P3

未发现新增 P3。两份固定历史题面摘要都直接进入重放断言，已关闭 R9 的 P3。

## R9 十项契约核对

| R9 项 | 判定 | 核对结果 |
|---|---|---|
| P1-1 引文位置与摘要归属 | 部分修复 | 普通跨行、紧凑 JSON 同行重复短句已覆盖。包装对象与重复字段仍可误继承。 |
| P1-2 多跳正文变化同源重放 | 部分修复 | 四版正例与非 `clear` 反例成立。同版不同报告仍可替代实际来源。 |
| P1-3 空计划及删除需求归属 | 部分修复 | `milestones=[]` 已拒；已删里程碑的需求仍在 PRD 且未重分配时已阻断。纯删除仍可遗留悬空依赖。 |
| P2-1 较早 pin 不可核的原因 | 通过 | 逐跳返回 `pins_unverifiable`，外层保留 `prior_pins_unverifiable`。[映射](F:/codist/src/codist/review_checks.py:1752) |
| P2-2 里程碑首次消费前验形 | 部分修复 | 候选与前报快照的整数反例已拦，缺失必填数组仍通过。 |
| P2-3 Windows 大小写别名 | 通过 | Windows 双向身份判断成立；新增测试的非 Windows 分支另见 P2-4。 |
| P2-4 确认冲突优先 | 通过 | 较早节点缺原文后继续扫描，后续重复确认上送 stale；五版反例同时断言错误码和逐项原因。[区间扫描](F:/codist/src/codist/review_checks.py:1662) · [断言](F:/codist/tests/test_doc_review_run.py:2532) |
| P2-5 旧题面嵌套键序 | 通过 | `candidates`、`omissions` 均按生产端键序重建，非空 ARCH 候选从 canonical facts 回读。[键序重建](F:/codist/src/codist/review_checks.py:1455) · [重放断言](F:/codist/tests/test_doc_review_run.py:3111) |
| P2-6 每节点一次摘要与切片查引文 | 部分修复 | 直接前驱路径复用生效，后续查引文已限于切片；多跳基线仍重算，切片归属仍受 P1-1 影响。 |
| P3 固定历史题面摘要 | 通过 | R7 排序与更早插入序的两个摘要均为硬编码，逐个重放。[固定值与断言](F:/codist/tests/test_doc_review_run.py:3095) |

本轮仅做源码、测试断言和内存探针核对，无写入，未运行测试套件。四个生产文件的行数与题中一致。`milestones.py`、`review.py`、`review_transport.py` 与 HEAD 内容一致。共享工作区可见 `ledger/current.jsonl` 有差异，另有 HEAD 外的 `reviews/ARCH-0001.rev70.placeholder.json`；现有快照无法将其归因于 T02，未计入判级。