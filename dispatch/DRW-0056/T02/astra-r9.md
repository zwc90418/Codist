verdict: fail

DRW-0056 rev1 / T02 仍有 **3 条 P1**。重复引文能让错误覆盖被继承，合法生成的多跳 `current` 收据会被历史重放拒绝，纯删除分支还会把空里程碑计划标为可证明。以下反例均按源码控制流核对，未运行测试套件。

## P0

未发现。

## P1

1. **跨项引文只要与本项有相同文字，就能错误继承。** 让 rev1 的 `REQ-01`、`REQ-02` 都含短句“必须校验签名”，`REQ-01` 的答卷明确引用 `REQ-02` 所在行。rev2 只有注册机器块，改掉 `REQ-02` 的短句，rev3 再恢复。`_norm_evidence` 在序列化的 `REQ-01` 中也能找到短句，于是置 `in_slice=True`。逐跳检查随即跳过 rev2，rev3 可把 `REQ-01` 记为 `inherited`。现有反例使用只出现在 `REQ-02` 的文字。最小修法是按原始引文位置绑定到摘要实际覆盖的字段或对象，位置归属无法证明时保留 `unverifiable`。[归属判定](F:/codist/src/codist/review_checks.py:1611) · [跳过无正文节点](F:/codist/src/codist/review_checks.py:1620) · [现有反例](F:/codist/tests/test_doc_review_run.py:2792)

2. **生成端允许从较早前报证明正文变化，历史端却要求直接前驱也有评审包。** 以四版图纸为例，rev1 的 `T01` 为 `covered/clear`，引文在正文。rev2 有注册归档正文，引文及上下文未变，但没有评审包。rev3 只改这处正文，使用 rev1 前报时，生成端能逐跳核对并把 `T01` 派为 `current`。rev4 重放这份 rev3 收据，即使提供同一 rev1 包，rev2 也只有注册节点，`prev_an is None` 会把 `T01` 加入 `hist_dis_cur`，合法 rev3 因而被判 stale。最小修法是保留生成时实际采用的前报引用，让历史端用同一来源和中间节点复算正文变化例外，同时保留对非 `clear` 前项的拒绝。[归档正文读取](F:/codist/src/codist/review_checks.py:1535) · [生成端](F:/codist/src/codist/review_checks.py:1744) · [历史端](F:/codist/src/codist/review_checks.py:1693)

3. **删除全部里程碑会得到 `to_state.provable=True`。** 在已有确认计划、PRD 和图纸均可读时，提交 pins 合法但 `milestones=[]` 的候选。空数组通过形状检查，`removed` 非空、`target_mids` 为空，随后直接生成 `provable=True`、`gaps=[]`，候选的 REQ scope 也是空的。正式计划契约要求至少一个里程碑。最小修法是在进入纯删除分支前拒绝空计划，并核实被移除的需求已退出候选 PRD 或已有新归属。合法删除独立 M3 的现有断言可以保留。[候选检查](F:/codist/src/codist/review_checks.py:1752) · [直接判可证](F:/codist/src/codist/review_checks.py:1765) · [正式计划约束](F:/codist/src/codist/milestones.py:255)

## P2

1. **较早一跳的 pin 不可核会丢失原因。** 若来源版到中间版的消费切片缺订阅项，而直接前驱到候选的 pin 可核且等价，逐跳函数返回通用 `unverifiable`，外层记成 `prior_evidence_unverifiable`。该项仍在 `missing`，但操作员得到的原因指向引文。应把 pin 不可核单独传回并映射为 `prior_pins_unverifiable`。[逐跳返回](F:/codist/src/codist/review_checks.py:1654) · [缺口归类](F:/codist/src/codist/review_checks.py:1747)

2. **里程碑形状检查晚于首次消费。** 将候选中一行的 `req_refs` 设为 `1`，`_doc_scope_pins` 会先调用 `_review_scope` 并迭代整数，抛出 `TypeError`。将 `after` 设为 `1`，则会在计算项摘要时抛错。两条路径都早于新增检查。应在解析候选后、计算 scope 和摘要前校验行形状，返回 `/milestones/0/req_refs` 或 `/milestones/0/after`。历史快照也应在形状失败后立即返回。[首次消费](F:/codist/src/codist/review_checks.py:1250) · [项摘要](F:/codist/src/codist/review_checks.py:1292) · [当前调用顺序](F:/codist/src/codist/review_checks.py:1793)

3. **Windows 大小写别名仍能取得草案身份。** 已用只读 `samefile` 核实，本工作区的 `DOCS/plan.milestones.json` 与正式计划是同一文件。`posixpath.normpath` 保留大小写，传入该路径和合法草案字节时，身份解析仍返回 `MILESTONES`。应按仓库所在文件系统的路径等价语义识别正式计划，并把这个已确认的别名加入双向身份测试。[路径比较](F:/codist/src/codist/review_model.py:79) · [身份分配](F:/codist/src/codist/review_model.py:104)

4. **较早缺原文仍会遮住较晚的里程碑确认冲突。** 设 rev5 引 rev1，磁盘计划已到 rev4。无包 rev2 有唯一确认但正文已被覆盖，无包 rev3 有两条确认。循环在 rev2 返回 `unverifiable`，根本不会检查 rev3，因而漏掉账本足以证实的 `E_REVIEW_RECORD_STALE`。应先核完整区间的确认唯一性，或继续检查后续节点，让已证实的 stale 优先于缺原文。[单节点确认检查](F:/codist/src/codist/review_checks.py:1635) · [区间提前返回](F:/codist/src/codist/review_checks.py:1647)

5. **更早的无版本题面仍会误拒含非空候选集的 ARCH 包。** ARCH 生产端按 `kind, subject, detail` 构造候选对象。canonical `facts_file` 回读后变成 `detail, kind, subject`。旧格式重建只恢复 pin、`impact` 和 `to_state` 的键序，因此在省略 `expected_facts` 时，两个候选题面摘要都对不上原未排序题面。应按历史生产顺序恢复 `candidates`、`omissions` 的嵌套对象，并用含非空候选的旧包验证。[候选生产顺序](F:/codist/src/codist/review_checks.py:837) · [题面消费](F:/codist/src/codist/doc_review.py:114) · [历史重建](F:/codist/src/codist/review_checks.py:1488)

6. **项摘要仍未做到每节点只计算一次。** 普通 delta 输入先在 `_check_prior_inputs` 对候选和基线各调用一次 `_item_digests`，构造返回值时对同两块再各调用一次。只读 AST 核对确认了这四个调用点。此外，每条机器引文仍用 `quote not in blk_str` 搜索整块，缓存拼接结果只省去了重拼。应复用首次生成的摘要，并让引文检查定位到对应切片。正文拆行和围栏扫描的缓存已生效。[首次计算](F:/codist/src/codist/review_checks.py:1734) · [重复计算](F:/codist/src/codist/review_checks.py:1815) · [整块搜索](F:/codist/src/codist/review_checks.py:1625)

## P3

**旧包兼容测试缺固定历史题面。** 当前测试用现行 `build_doc_prompt` 生成“旧”摘要，再交给调用同一 builder 的重放器验证。今后若共同修改题面固定文案，两端可以一起变化，测试仍绿，真实旧包却会被拒。最小修法是固定至少一份 R7 排序题面和一份更早插入序题面的原始字节或已知宿主摘要。[旧图纸题面构造](F:/codist/tests/test_doc_review_run.py:2850) · [旧 PRD 题面构造](F:/codist/tests/test_doc_review_run.py:2902)

## R8 全部 11 项契约核对

| R8 项 | 判定 | 核对结果 |
|---|---|---|
| P1-1 历史分流 | 部分修复 | 直接前驱非 `clear`、pin 不可核时已禁 `current`。较早来源的合法正文变化仍被误拒。 |
| P1-2 围栏与引文归属 | 部分修复 | 准确围栏已修。两项含相同引文时仍可跨过无正文中间版。 |
| P1-3 pin 三态 | 部分修复 | 直接前驱缺 `T99` 已归 `prior_pins_unverifiable`。较早一跳会丢失 pin 原因。 |
| P1-4 旧里程碑事实绑定 | 通过 | 旧 delta 缺宿主事实时拒绝。有宿主事实时会核对完整事实对象，覆盖 `downstream_drawings`。[执行判据](F:/codist/src/codist/review_checks.py:1352) · [事实核对](F:/codist/src/codist/review_checks.py:1453) |
| P2-1 stale 前报零执行 | 通过 | `prior_failed` 在适配器调用前分支，保留原 finding。测试断言调用数为零。[执行分支](F:/codist/src/codist/doc_review.py:353) · [断言](F:/codist/tests/test_doc_review_run.py:2643) |
| P2-2 纯删除影响面 | 原例通过，有回归 | 合法删除 M3 只影响 `DRW-0003`。删除全部里程碑也被判可证。 |
| P2-3 缺字段 finding | 部分修复 | delta 缺顶层 `milestones` 已有路径 finding。行字段类型错误仍可提前抛异常。 |
| P2-4 正式计划同义路径 | 部分修复 | `.` 和 `..` 两例已拦。Windows 大小写别名仍放行。 |
| P2-5 无包确认冲突 | 部分修复 | 首个无包节点重复确认已报 stale。较早不可核节点仍能遮住后续冲突。 |
| P2-6 旧题面重放 | 部分修复 | R7 排序、旧 drawing pin、旧 PRD 多键 `impact` 三例已覆盖。非空嵌套候选仍会误拒。 |
| P2-7 节点缓存 | 部分修复 | 正文行、围栏、拼接文本已缓存。候选与基线摘要仍重复计算。 |

两种只读计数均得到 `doc_review.py` 396 行、`review_model.py` 614 行、`milestones.py` 934 行、`review_checks.py` 1815 行，均在限额内。测试退出码沿用题中记录。本次未执行写入命令。

直接对照 Git HEAD，`milestones.py`、`review.py`、`review_transport.py`、`prd/`、`arch/`、`drawings/` 内容一致。共享工作区另有 `ledger/current.jsonl` 差异和 HEAD 外的 `reviews/ARCH-0001.rev70.placeholder.json`，仅凭工作区快照无法归因于 T02，未计入上述判级。