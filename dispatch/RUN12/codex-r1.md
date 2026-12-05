**RUN12 的停机决定正确，但图纸草稿不能通过本轮评审。** 我独立复算了基线、逐项比对了 26 个 case，并只读复跑了作者列出的静态检查。正式门禁确实被输入账本阻断；下列图纸问题则独立于账本，即使换回干净输入也仍需修正。

**P0｜正式门禁阻断（沙箱输入，不归责于图纸作者）**
- `ledger/current.jsonl:1`：文件为 3,621 字节、4 条记录。首行以 `EF BB BF` 开头；仅在内存中去掉 BOM 后，首条可解析且事件哈希正确。第 2、3 行仍分别在第 631、628 列解析失败。第 4 行可解析且自身哈希正确，但 `ledger/HEAD.json:1` 指向 `last_seq: 5`，不是现存链尾。`tool/src/codist/drawing.py:329` 先读取 PRD、再验账本、之后才调用 `validate_machine`，与两份原始输出一致。**不能只去 BOM，也不能据此认定第 5 条应被丢弃**；应由督导从可信输入恢复配套的段与 HEAD，而非手改现件。

**P1｜必须修正**
- **两条走通步骤会对默认项目账本执行写操作。** `drawings/DRW-0001.md:1972`、`drawings/DRW-0001.md:1983` 直接运行 `rotate --force` 和 `recover`，没有指定隔离根；CLI 的 `--root` 默认是 `.`（`tool/src/codist/ledger.py:83`）。前者可归档当前段，后者可重写 HEAD 或追加恢复事件。入口的 unittest `e2e` 并不能隔离这两条另行执行的步骤。应把**声明和走通步骤**一起改为同签名的隔离夹具调用，并验证项目账本不变。**本轮没有执行这两步**，这是图纸风险，不是已发生的越权写入。
- **五条接线把开发期红灯当成完工后的产品负例。** W-10、W-15、W-19、W-21、W-23 的 `negative.cmd` 都要求 unittest 退出 `1`，但在同一张图里，相同命令实现后又必须退出 `0`。例如 W-15 见 `drawings/DRW-0001.md:537`，对应转绿命令见 `drawings/DRW-0001.md:984`。测试进程失败不等于产品返回 `E_SEGMENT_TAMPERED`。应让独立负例调用坏输入，并断言**产品**错误码、退出码及副作用；断言成立的测试自身应通过。
- **“24 条边都绑定真实失败语义”的报告不成立。** W-11 声称链外 HEAD 或坏链返回 `E_HEAD_MISMATCH`（`drawings/DRW-0001.md:475`），而冻结实现先验链，链外序号分支抛出的默认码是 `E_SEGMENT_TAMPERED`（`tool/src/codist/_ledger_recover.py:71`、`tool/src/codist/ledger_core.py:166`）。W-14 声称验证拒绝 `UPDATE`，命令却只传 `query --root`，根本没有提交写请求（`drawings/DRW-0001.md:520`）。另有 18 条负例引用 `tests/fixtures/`，图纸没有声明负责构造所需状态的步骤。24 个不同命令、11 个闭集码的**计数正确**，但不能支持 `F:\codist\dispatch\RUN12\worker-report.md:32` 的行为结论。
- **REQ-08 有测试归属，没有完整的实现归属。** T07 声明通用 `query` 入口；唯一认领 REQ-08 的 T08 只交付 `tests/test_contract_readonly_queries.py`（`drawings/DRW-0001.md:1863`、`drawings/DRW-0001.md:2084`）。T08 在同一反例从红转绿之间只有“执行测试”，没有实现表格/JSON、单语句内存 SQL 或拒绝写入的步骤（`drawings/DRW-0001.md:2118`）。此外，声称六个入口均执行的 X-03 只绑定 EP-06 的命令（`drawings/DRW-0001.md:2206`、`drawings/DRW-0001.md:2247`）。应明确查询实现由谁交付，并让六个入口各自的执行结果支撑汇总结论。

**P2｜教学、范围与证据**
- **REQ 编号齐全，不代表每项约束已落实。** 对照 `prd/PRD-0001.rev1.json:1`，T02 的能力合同没有落实 REQ-03 的 operator 扩权须有 `capability_ref`；T05 的锁合同没有落实 REQ-101 的“不支持网络盘”；T08 未交代 REQ-08 的只读索引启用阈值及“先分片再快照”。对应位置为 `drawings/DRW-0001.md:949`、`drawings/DRW-0001.md:1452`、`drawings/DRW-0001.md:2089`。这些是原需求内的遗漏，不需要新造 REQ。
- **M9 没漏写 `E_WIRING_UNWALKED`，但两道门的关系和安全写法讲得不够清楚。** `plugins/codist/skills/codist-drawing/SKILL.md:41` 和 `docs/DRAWING-CODES.md:277` 已要求运行 `invoke`；`plugins/codist/skills/codist-flow/SKILL.md:144` 另讲 `e2e.covers`。实际判定是：`covers` 只解决 e2e 签名不同；从本图入口出发的接线仍要求创建者或其 **`depends_on` 下游**走到 `invoke`，不是沿 wiring 图找下游（`tool/src/codist/drawing_selfproof.py:960`、`tool/src/codist/drawing_selfproof.py:1990`）。教学宜把两条并列，并给写操作入口一个隔离根样例，而不是让作者补跑裸命令。
- **干跑记录的首次注册判据散落，且作者自核不能替代独立干跑。** `docs/WORKER.md:126` 说明由只读 code worker 回报，`docs/WORKER.md:128` 提到 hash 与时间；但绘图 skill 和 `docs/DRAWING-CODES.md:195` 没给可直接使用的绑定格式。实际要求是行首 `drawing_hash:` 与本稿完整 64 位哈希匹配、`at:` 可解析且带时区；有比较时刻时，源码拒绝的是**晚于**，不是相等（`tool/src/codist/drawing_relations.py:353`）。本轮文件绑定正确，也明确自称作者自核；问题是它占用了正式干跑路径，`check_relations = []` **不证明执行者独立**。恢复流程后应在首次注册前取得真正的独立记录，不能用评审 placeholder 抵扣干跑。
- **现态支持“未见违规”，不能证明完整写入历史。** `F:\codist\dispatch\RUN12\receipt.md:48` 的“未改动”和第 53 行指定恢复为 `seq=1..4`，都强于现有证据。指定材料没有受保护目录的开跑前后哈希清单；`run/gates.log:1` 是调用记录，不是文件写审计。可以确认当前没有根 `src/`、`tests/` 或图纸注册表，未发现工具、skill、账本、PRD、ARCH 被作者改写的证据；不能独立证明“绝无手改”，也不能仅凭乱码反推出唯一转码过程。

**P3｜回执表述**
- `F:\codist\dispatch\RUN12\receipt.md:37` 把 r1 报告列为“即将执行”，第 47 行又列作已新增；应区分计划与已留存。`F:\codist\dispatch\RUN12\worker-report.md:27` 的“逐字一致”也应改为“首轮错误码及计数一致”：原始输出是错误文本，`first-round.json` 是聚合结果。

**已核实且无异议**
- M1 的 **10 REQ、13 AC、26 case** 与里程碑及 PRD rev1 一致；每项 REQ/AC 唯一认领，26 个 case 的标识、原命令和 `expect_exit` 均能在对应任务找到。未发现编造 REQ、删除 case，或把 26 个 case 写成已实跑。8 任务、53 步、10 交付物、9 模块、3 层、6 入口、24 接线均复算一致；9 个模块的 ID、路径、所属层及三层依赖投影也与 ARCH 一致。
- 复算的 PRD、ARCH、图纸内容哈希分别为 `3c7c986f…758c1`、`179719de…9c828`、`db8e1622…bb2e5`，与图纸钉住及相关记录的完整值一致。独立复跑作者所列静态检查得到 **0 block、3 个 `W_E2E_COVERS_DECLARED`**（EP-04/05/06）；不可达 AC、关系检查和 placeholder 检查均为空。这些是静态结果，不是正式 `list` 或 `full` 通过。
- `run/gates.log:1` 的两次调用均退出 `2`，两份原始输出逐字节相同，均为 `E_SEGMENT_TAMPERED`；`run/first-round.json:2` 正确地只计**首次图纸调用**的 1 条。图纸 `full` 尝试 **0** 次，`ledger verify --full` 不计作图纸 `full`。机器块没有 `confirmation`，**未提前代签**。`dispatch/DRW-0001/dry-run.md:3`、`reviews/DRW-0001.rev1.placeholder.json:9` 和回执均明确不代表独立终审或开工许可；更新旧自核记录的行为也已披露。

**总结论：`fail`。** 保留 `blocked` 和未签状态。由督导恢复可信账本输入；图纸作者另行修正隔离根、负例和 REQ-08 实现归属，再做独立干跑及正式门禁复验。仅修账本不足以放行。