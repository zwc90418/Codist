**P0=0 / P1=5 / P2=1。存在未处置 P1，当前不建议合并 proposed。**

评审期间文件有外部更新；以下基于最终版本：`claims_check.py` SHA256 前缀 `4c8020eeaec8`，proposed 前缀 `00b5e57573c3`。本评审未修改文件、账本或 Git。

1. **[P1] [anchor_claims.py:23](<仓库根>/src/codist/anchor_claims.py:23) 条款按物理行截断，续行正文没有进入摘要。**  
   内存中替换 `2026-11-02-architecture.md:51` 的“受影响图纸失效并复验”，或 `prd-validation.md:93` 的需求归宿列表，切分结果完全不变；前者替换后 strict 仍通过。列表项、规范句并未完整覆盖。五个“标题例外”实际均有正文，也不能据此证明完成条款级认领。→ 按完整列表项、段落句子切分并绑定全文；优先修切分器，不应改已判定标题或删除原锚点。

2. **[P1] [claims_check.py:249](<仓库根>/src/codist/claims_check.py:249) `body_digest` 校验由可伪造的 `entry.kind` 控制，且漂移后仍认领 REQ。**  
   对 REQ-50 的唯一标题条款设置错误 `body_digest`：保留 `kind="heading"` 只报 `E_CLAIM_STALE`，没有 `E_REQ_NO_CLAIM`；改成 `"sentence"` 或删除 `kind`，结果直接为 `[]`。→ 根据正文切分结果决定是否检查正文摘要，并把失败合入 `stale`，禁止继续认领。

3. **[P1] [claims.proposed.json:87](<仓库根>/dispatch/M3/A2/claims.proposed.json:87) 部分 `prd` 映射没有对应需求语义。**  
   `decisions#04#c02` 要求“AGENTS 不算需求源、规则必须写成需求”，REQ-29 却规定规则注入及版本检测，不能证明该条已进入 PRD。另外，`closure#20#c04` 仍整条认领“`authority_of` 符号授予写权”，同文第150行已明确取代这一表述。→ 逐条核对现行 REQ/AC，拆开有效内容与已取代内容；不能仅凭 target 存在判绿。

4. **[P1] [claims.proposed.json:8679](<仓库根>/dispatch/M3/A2/claims.proposed.json:8679) `REQUIREMENTS.draft#11#c10` 被整体错误排除。**  
   REQ-49 的部署裁决支持取代 `#c15` 的零安装启动器，但不足以取代 `#c10` 的全部解释器解析、覆盖配置及哈希约束；现行 REQ-05 甚至仍明确保留“解释器只在启动器一处解析”。→ 分清被取代部分与仍有效部分，对现行需求冲突显式处置，不能整条标历史。

5. **[P1] [claims.proposed.json:4575](<仓库根>/dispatch/M3/A2/claims.proposed.json:4575) 章节判定仍掩盖规范条款，未决也被包装为 out。**  
   `prd-validation#03#c08` 明确要求“REQ-72 在 M4 接管时必须保留字段”，却按“计数与影响说明”整条排除；同文 `#01#c09` 的 reason 明写“是否进 PRD 留督导复核”，却已经计入 `out_of_scope`、宣称 `undecided=0`。→ 为规范内容给出真实落点或明确排除裁决；待裁决内容不能用非空 reason 代替判定。

6. **[P2] [claims_check.py:118](<仓库根>/src/codist/claims_check.py:118) 非 strict 行为并非完全不变。**  
   新增 `to_prd` 分支后，只要其他条款满足 REQ 覆盖，它可以通过非 strict；旧版会按未决拒绝。→ 明确登记兼容性变化，或保持 v1 原判据，并补对应差异断言。

其余复核结果：

- id 不依赖行号；空行、前一节增删条款不影响后节 id。节内插入造成后续序号顺移，已有说明。
- 最新 strict 已拒绝缺失、`undecided`、无效 target、列表、`targets`、多 REQ 分隔串、普通 digest 漂移、空白 reason、`merged`、`waived` 和锚点豁免。`to_prd` 不认领 REQ；标题正文摘要存在第2项漏洞。
- 回填统计复算成立：**235** 条 verdict 变化、**121** 条 prd→out、**51** 条提升为 prd、**11** 条改 target。当前是 **721 prd / 408 out**，已不同于任务初始数字。`basis=clause 733 / section 396`；不能据此声称全部逐条完成语义复核。
- 74 条表头全部为 out；抽查统计、历史表数据行分类正确。`repair#02`、`scope-drift#02` 确属问题分析。七条 decisions 的 target 值确为指定序列，但第3项说明其语义并非全部成立。
- 当前90条 REQ 均有机器认可的认领、strict 无漂移报告；上述反例表明这不等于90条均有可靠语义覆盖。

验证使用 Python **3.12.9**、`-B` 和 `PYTHONDONTWRITEBYTECODE=1`：

- proposed strict、proposed 非 strict、正式 `claims check`、`sources check --prd`：**全部 exit 0**。
- 目标测试：**Ran 33 tests，FAILED (errors=2)**；两项 CLI 测试均因只读环境无法创建临时目录报错。
- 不需临时文件的三个测试类：**Ran 31 tests / OK**。断言真实，覆盖正反例、id、digest 和 strict 差异，但未覆盖上述漏洞。全量测试未运行。
- 未发现旧测试期望被修改；受保护的 `reqdiscuss/**`、`prd/**`、`drawings/**`、`ledger/**` 相对 HEAD 无差异。正式 claims 仍为 **v1、1129条旧回填**，Git HEAD 未变化。