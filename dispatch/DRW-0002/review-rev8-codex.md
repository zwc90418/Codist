**不能派：rev8 仍存在属主语义冲突、自举豁免无合法落点，以及收据执行顺序和收口依赖未闭合的问题。**

评审入口固定为 **DRW-0002 rev8、账本 seq 52**：

`drawing_hash = b74add2e5bdcebec6f6bfe3caad0e4e0b76965a6b64a17d1a4f8639f96e98898`

该 hash 重算一致，冻结 JSON 与当前机器块生成的产物逐字一致。但实际对象绑定 **PRD rev10**，正文 **3843 行**，任务书的 rev9／3073 行已过期。全程只读，工作树无改动。

| # | severity(p1/p2/p3) | 位置 file:line | 现象 | 依据 | 建议修法 |
|---|---|---|---|---|---|
| 1 | p1 | [DRW-0002.md:2189](/F:/codist/drawings/DRW-0002.md:2189)、[1540](/F:/codist/drawings/DRW-0002.md:1540) | DEC-13 把 `authority_of` 改成“仅引用”；T02 D-01 仍按 authority 符号派生模块属主。删除 0001 的 modules 声明，无法同时满足两套规则。 | PRD AC-78 仍规定“path_prefix **或** authority_of 符号 → 模块”，见 [PRD:1641](/F:/codist/prd/PRD-0001.md:1641)。 | 分清只读引用与写权，统一 PRD、闭集和移交合同；不能只靠删 modules 消解 authority。 |
| 2 | p1 | [DRW-0002.md:1198](/F:/codist/drawings/DRW-0002.md:1198)、[2197](/F:/codist/drawings/DRW-0002.md:2197) | 自举例外要求 `declarations.capability_ref`，但该键不在 21 键闭集，实体只在 confirmation 中。T01 又要求后置检查器未交付时完成本图 `@2` full 复验。 | 声明中该字段实际不存在；直接改变已登记 rev8 的 schema 会改变 hash，版本检查分别报 `E_REVISION_REWRITTEN`。 | 明确合法、绑定图号/rev/hash 的迁移合同；规定隔离复验的重签与注册上下文，保留普通首次注册的完整门禁。 |
| 3 | p1 | [DRW-0002.md:3712](/F:/codist/drawings/DRW-0002.md:3712)、[3823](/F:/codist/drawings/DRW-0002.md:3823) | T10 C-14 先要求真仓库 `plan --check` 绿，C-15 才重生成；同时 T10 重写的文件属主是 T01。 | C-15 自述 accepted 事件会使进度过期；[1855](/F:/codist/drawings/DRW-0002.md:1855) 明确属主为 T01，未定义跨属主 `generated` 授权。 | 把重生成移到所有相关验收之前；明确生成物的统一写入权限，并覆盖后续状态变化后的复跑。 |
| 4 | p1 | [DRW-0002.md:2659](/F:/codist/drawings/DRW-0002.md:2659)、[2896](/F:/codist/drawings/DRW-0002.md:2896)、[3481](/F:/codist/drawings/DRW-0002.md:3481) | 七个目录夹具的 `created.path` 全部没有尾斜杠，包括 stale、early、unknown、close-bootstrap、leaky、oversize、bad-envelope。 | 本图 [360](/F:/codist/drawings/DRW-0002.md:360) 规定只有以 `/` 结尾的目录声明覆盖子文件。 | 给七个目录声明补 `/`；证明目录内文件获准、相似前缀目录仍被拒。 |
| 5 | p1 | [DRW-0002.md:2221](/F:/codist/drawings/DRW-0002.md:2221)、[2253](/F:/codist/drawings/DRW-0002.md:2253) | AC-02／AC-61 保持 open，原行为证据分别等 M5／M3；DEC-10 却要求 M1 L1 全绿后才能启动 0003。收口循环仍在。 | AC-72 要求 manual 判定记录；排期为 M3→M2→M1、M5→M4→M3。deferred 没有自动通过 L1 的合同。 | 重新安排最小证据能力，或由 operator 确认 deferred 如何参与 L0/L1。仅豁免 0003 的 after 门不够。此项是已登记缺口的处置复核。 |
| 6 | p1 | [dry-run.md:5](/F:/codist/dispatch/DRW-0002/dry-run.md:5) | 独立 worker 实际读取 rev5，督导将处置汇总重写成 rev8 干跑记录；缺少独立读取 rev8 的签前证据。 | REQ-44 要求独立 worker 干跑签署对象；[DRW-0002:393](/F:/codist/drawings/DRW-0002.md:393) 也明确对象必须是本稿。 | 下一 revision 签署前，对固定 hash 做独立干跑，保留原始回报与处置对应关系。 |
| 7 | p2 | [DRW-0002.md:1546](/F:/codist/drawings/DRW-0002.md:1546)、[2117](/F:/codist/drawings/DRW-0002.md:2117) | 实体 OWNERS 已有 **30 条**，D-02 与机器 DEC-04 仍要求 **27 条**。 | 直接统计 `declarations.owners` 得 30。 | 删除过期数字或统一派生口径，避免交付物与验收合同互相打架。 |

覆盖和结构方面，已确认：

- M1 的 **32 条 REQ 全部被两图 scope 覆盖**；0002 的 24 条 REQ、30 条 AC 与任务 traces 并集一致，未混入 M2。
- M1 共 41 条 AC，目前任务认领仍缺 **AC-29**；DEC-11 的移交方向成立，必须由 rev24 真正补入 scope、traces 和收据。
- 0002 的 **73 条 C** 均有唯一命令、`expect_exit` 和有效 evidence 引用；wiring 无悬空节点，18 个模块均被接线触达。
- 现有校验器的内存 full 校验 `findings=[]`，检查脚本退出 0；它尚不能证明待实现的新规则自洽。

六项设计风险的判定如下：

- **跨图符号重叠：必须改。** 显式移交方向正确，引用与写权的合同仍冲突，见 finding 1。
- **`@1` 自举：必须改。** 最后一次例外仍须具备合法、可验证的边界，见 finding 2。
- **码表扩容：按已注册 rev10 可接受。** rev10 已取消固定 48 的要求；新增码仍须逐个具备 fix 和收据，不能预认通过。
- **18 模块超过 15：例外形式可接受。** DEC-07 已有 owner、日期、capability_ref 和理由；应按声明并集 23 核验，不能声称符合 rev9 原上限。
- **`.tmp-secret.txt`：删除处置可接受。** 工作树中已不存在，未跟踪；轮换收据仍是已登记的 M1 阻塞项，扫描通过不能替代轮换。
- **AC-65：必须改。** 真实 venv 验收方向成立，但顺序与生成权限冲突。复跑还应清空 `PYTHONPATH`、从仓库外目录执行，并核对导入来自安装的副本。

**即使 0002 完工、001 rev24 修掉所列五条 p1，001 仍不能据此直接 close：**

1. **rev24 必须钉最新 PRD rev10。** 钉 rev9 会违反本图 T05 的“新 revision 钉最新版”合同。
2. **六条先红收据必须退出 L1 evidence。** 001 的 T01/T02/T04/T05/T06/T07 都保留了 `expect_exit=1` 的 C-01，同时要求相同测试命令退出 0；例如 [DRW-0001:1001](/F:/codist/drawings/DRW-0001.md:1001)。完工后的同一输入不能同时满足两种退出码。
3. **AC-29、AC-05、AC-07 必须真正闭环。** 包括 `propose --prd` 修复、拒绝留痕实现，以及完整人工记录；移交记录不等于验收完成。
4. **跨图移交必须落到 rev24 的任务、入口、接线及文档写权。** 特别是 0001 T07 原有 `docs/DSH-BRIDGE.md` 写声明，与新 OWNERS 的 T06 属主也要对齐。
5. **原评审剩余 p1/p2 和干净副本失败须有关闭收据。** 包括能力表收据指向、真实持锁证据等；不能只关闭 inventory 汇总的五项便宣称全部结清。

**`milestone.closed`／DRW-0003 仍是 M1 正式完成的硬依赖，但不是单张 001 派生 close 的必要事件。** 单图 close 的定义见 [closure:56](/F:/codist/reqdiscuss/codist/2026-10-23-closure.md:56)。M1 另外还缺 AC-02／AC-61 的合法处置、其余 manual 判定、轮换收据，以及 0003 的收口实现和 evidence_digest；目前只能说覆盖接近闭合。

**如果只能改三处：**

1. **属主合同：**统一 DEC-01／13、T02 与 AC-78，明确引用、写权及跨图移交。
2. **自举合同：**修 T01 D-03、DEC-03／14，给出合法豁免和可执行的隔离 `@2` 复验。
3. **收口合同：**修 T10 的生成权限与执行顺序，并消除 DEC-10／17／21 的循环依赖。

所有修法均应前滚到新 revision，保留 rev8 冻结对象。