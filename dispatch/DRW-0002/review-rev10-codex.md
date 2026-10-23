**不能派：rev10 的自举豁免仍存在版本冲突和后续 revision 可复用的漏洞，尚未满足“只对本图本 rev 生效”。**

评审入口固定为 **DRW-0002 rev10，seq 56**：

`drawing_hash = 8b70745097aebc4535bd9364be82a48bc53788361b0aa660229532e8b97eab16`

| # | severity(p1/p2/p3) | 位置 file:line | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p1 | [DRW-0002.md:1205](F:/codist/drawings/DRW-0002.md:1205)、[2122](F:/codist/drawings/DRW-0002.md:2122)、[483](F:/codist/drawings/DRW-0002.md:483) | 自举有三套口径：D-03 的等式没有固定 revision；机器 DEC-03 仍限定 `revision=9`；正文又允许缺检查器记 `pending_checks`。内存构造 rev11 并更新签名后，D-03 等式仍成立。 | D-02 明定 rev10 是唯一一次自举；AC-77／79／80 要求默认注册门禁成立。 | 固定豁免对象为已确认的图号、revision 和注册 hash；统一 DEC-03／14、D-03 与正文。增加“同图下一 rev”“同 rev 改内容”“另一张图”的拒绝用例。 |
| 2 | p2 | [DRW-0002.md:1199](F:/codist/drawings/DRW-0002.md:1199)、[1249](F:/codist/drawings/DRW-0002.md:1249) | `@2` 复验只规定改 schema、写临时目录，未规定重签及隔离注册上下文。沿用真实登记信息，即使重签仍触发两条 `E_REVISION_REWRITTEN`；空 registry 又拒绝首次注册 rev10。 | 内存调用现有版本、账本与确认检查所得；[drawing.py:101](F:/codist/src/codist/drawing.py:101)、[drawing_schema.py:347](F:/codist/src/codist/drawing_schema.py:347)。 | 明确临时 root、PRD／registry／账本夹具、重签和合法版本关系；保留真实版本检查，证明 full 通过及真仓库字节不变。 |
| 3 | p2 | [DRW-0002.md:365](F:/codist/drawings/DRW-0002.md:365)、[1579](F:/codist/drawings/DRW-0002.md:1579) | 正文允许属主本人用 `writes` 认领包括 `src/**`、模块测试在内的路径；机器断言却要求这些路径通过 `writes` 一律报错。 | [PRD-0001.md:1645](F:/codist/prd/PRD-0001.md:1645) 的 AC-78 明确禁止 `writes` 认领 `src/` 或模块测试。 | 把本人例外限定到 OWNERS 中允许整份修改的文档等路径；模块及模块测试继续按模块声明派生，补本人、非本人两组反例。 |
| 4 | p2 | [DRW-0002.md:450](F:/codist/drawings/DRW-0002.md:450)、[463](F:/codist/drawings/DRW-0002.md:463)、[1609](F:/codist/drawings/DRW-0002.md:1609) | 移交表把旧图 W-12 写成 `EP-05 → scope_drift#check`，实际这是 W-11；真正 W-12 是 `EP-06 → dsh_bridge#main`。所谓链级自检的 X-06 只明确断言六模块写权，未覆盖整条入口链。 | [DRW-0001.md:600](F:/codist/drawings/DRW-0001.md:600)、[614](F:/codist/drawings/DRW-0001.md:614)，冻结 rev23 JSON 同样如此。 | 修正 W-11／12 对照；给模拟 rev24 明确列出入口、接线、`created_by` 和符号引用的预期，全部进入 C-08 断言。 |
| 5 | p3 | [DRW-0002.md:115](F:/codist/drawings/DRW-0002.md:115)、[136](F:/codist/drawings/DRW-0002.md:136)、[234](F:/codist/drawings/DRW-0002.md:234)、[265](F:/codist/drawings/DRW-0002.md:265) | 概述仍写 OWNERS 27 条、DEC 12 条；T08 概述没有新增的 baseline 生成步骤；T10 同时保留新旧两套编号。机器块对应内容已更新。 | 实体为 OWNERS 30 条、DEC 22 条、T08 六条 C、T10 十七条 C。 | 从机器块派生概述或删除重复步骤表，消除派工时的双口径。 |

只读核验结果：指定 hash、confirmation、seq 56 和冻结 JSON 一致；`drawing check --stage list` 退出 **0**，`ledger verify --full` 退出 **0**；现有校验器内存 full 检查为 `findings=[]`。这些结果不证明尚未实现的新门禁已经有效。未运行会写盘的 full CLI、安装或测试，最终工作树仍干净。

覆盖成立：0002 的 **24 REQ／30 AC** 与任务 traces 并集一致，74 条 C 均有唯一命令、整数 `expect_exit` 和有效 evidence 引用；接线无悬空节点，18 个模块均被触达。M1 的 **32 条 REQ 全被两图 scope 覆盖**，0002 没混入 M2／M3。旧图仍有 M3 的 `REQ-06`，由 rev24 清理；M1 的 41 条 AC 当前仍缺 **AC-29**，DEC-11 的移交成立，但尚未完成覆盖。

上一轮修复中，七个目录尾斜杠、T10 的 write→check 顺序与 `generated` 说明、AC 级延后授权、T08 的 baseline 生成命令、独立干跑及签署顺序、DEC-22 的交接均已有合同落点。自举、移交验收和部分措辞仍有上表缺口。

六项设计风险的判断：

- **跨图符号重叠：必须改移交表与验收。** 新的“模块声明 + `path_prefix`”原则可接受，保留符号引用不应恢复写权；还须完成 finding 3／4。
- **自举例外：必须改。** 当前等式能匹配后续 revision，机器 DEC 又锁在 rev9，见 finding 1／2。
- **码表扩容：可接受。** PRD 已取消固定规模；施工后仍须逐码证明 fix 和收据齐全。
- **18 模块超过 15：可接受有期限例外。** DEC-07 已列 owner、2026-11-06 到期日、授权引用及理由，并按并集 23 登记。
- **`.tmp-secret.txt`：删除处置可接受。** 文件确已不存在；轮换收据仍缺，继续作为已登记的 M1 收口阻塞项。
- **AC-65：方案可接受，尚未验收。** T10 已要求仓库外 venv、清空 `PYTHONPATH`、核对安装副本导入；已知的 12 条干净副本失败仍须由 rev24 兑现 DEC-22。

**仅完成 0002、重钉 rev11 并修掉汇总的五条 p1，仍不足以宣布 001 close。** 还必须具体完成：

1. **移除六条先红 evidence。** 001 的 T01／02／04／05／06／07 均把同一测试命令同时要求退出 1 和 0；例如 [DRW-0001.md:1001](F:/codist/drawings/DRW-0001.md:1001)。它们不能同时通过 L1。
2. **补齐实际验收。** AC-29 进入 scope、任务 traces 并修通 `propose --prd`；实现拒绝留痕，完成 AC-05／07 的人工判定。
3. **关闭原评审其余未关闭 p1／p2。** 包括悬空 D／C、新收据未接入合同、能力表收据错指、真实持锁证据，以及拼接字符串绕过段文件访问检查等，不能只核销汇总表中的五项。
4. **兑现跨图移交和 DEC-22。** rev24 按新模型重写声明、入口及接线，处理 `docs/DSH-BRIDGE.md` 属主；修清干净副本失败，最终状态变化后重生成进度并复跑全部证据。

M1 层面，L0 还要真正补入 AC-29，并由督导在收口时写 AC-02→M5、AC-61→M3 的 `ac_deferred[]`；两条保持“未验证”，不得拿静态机器半冒充通过。M1 实际有 **12 条 manual AC**，扣除这两条合法延后，其余 **10 条**仍须人工判定。

**`milestone.closed`／DRW-0003 仍是 M1 正式完成的硬依赖。** DEC-10 只解除 0003 的启动循环。它不是单张 001 派生 close 的必要事件；001 仍按证据、scope AC 和未关闭 findings 判断。

**如果只能改三处：**

1. **自举合同**：统一固定对象、默认门禁和合法的隔离 `@2` 复验上下文。
2. **声明授权合同**：消除 `writes` 本人例外与 AC-78 的冲突。
3. **跨图移交合同**：修正 W-11／12，并让 C-08 真正验证模拟 rev24 的完整入口链。

所有修改均前滚到新 revision，保留 rev10 冻结对象。
