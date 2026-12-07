# DRW-0065 rev1 dry run

drawing_id: DRW-0065
revision: 1
drawing_hash: 9856ec965b2af3f2e59f5edc2242179fcbeec07e7990995fe5efcfeb3be6ff3f
at: 2026-12-06T08:27:22-05:00
review: not_applicable

## task_boundaries

- {"depends_on": [], "must_not": ["保持 DRW-0064/T01 冻结，不续派 r22、不自动恢复、不更改其在制文件、历史激活或验收事实。", "不碰禁止写集。声明改动为 src/codist/claims_check.py、src/codist/claims.py 与新建 tests/test_remediation_claims.py；声明外变更仍须符合 scope、权限与架构门，并如实记录。", "不改变 strict、merged、原子节、摘要漂移或覆盖闭包语义，不改全局 CLAIM_FIX 或只读回归测试，不夹带 portability、repair 准入或架构投影改动。", "worker 不代签、不注册、不激活、不排空、不关图、不写 Git。"], "task_id": "T01", "title": "普通 claims target 归一化与非法形态拒绝"}

## criteria_map

- {"ac_refs": ["AC-238"], "expected": ["C-01..C-03/C-09 先红，均在生产改动前退出 1，失败定位到真实调用及缺陷。C-04..C-08/C-10 后绿，均退出 0。", "c1 对应 C-01 → C-04。普通 prd 裁剪字符串并展平单元素字符串列表，两种输入均认领同一真实 REQ。", "c2 对应 C-02 → C-05。普通 to_prd 的字符串与列表分别完成目标校验，两者均不参与认领，缺少实际认领时保留 E_REQ_NO_CLAIM。", "c3 对应 C-03 → C-06，W-01/W-02 的永久负例由 C-08 整模块复跑。非法形态统一 E_CLAIM_SHAPE，真实 CLI 退出 2，stderr 首行含拒绝码及可执行的 target 形状修法。", "c4 对应 C-07。机器块命令与 AC-238/c4 逐字一致，执行 test_strict_and_merged_regression 与 tests.test_claims_strict，核对 strict fix 原文、测试文件基线和 merged 行为。", "c5 对应 C-09 → C-10。普通 prd/to_prd 的字符串与列表四个子例归一化后均返回 E_CLAIM_TARGET_UNKNOWN，CLI 的 stderr 首行含该码与对应 fix。修前红证据须命中列表分支。", "C-08 复跑新测试模块及普通 claims、注册门、CLI、存量回填和锚点切分消费者。"], "task_id": "T01"}

## gaps

1. 上游 pin 的文档交叉核对一致：图级与 T01 traces 均为 PRD-0001 rev54、a40bd13d…dccf，匹配 ARCH 机器块与计划；图级 ARCH-0001 rev76、d9b1f161…c1f1 匹配计划，计划将 REQ-212 归入 M10C。材料未附当前注册事件、对应快照、plan rev43 确认事件及影响面 hold 结果，真实注册与生效状态仍待核验。交接 r5 的 rev53/rev75/plan rev42 是历史快照。材料清单的文件 SHA-256、PRD confirmation.digest 与机器块内容 pin 各有用途，本次未重算。
2. 注册顺序有字节绑定缺口。候选稿把独立评审排在督导签署之前，同时要求首钉图报告绑定最终文件的原始 SHA-256 和 bytes_len。须明确干跑早于签署，再以最终待注册字节满足 AC-213/c6，或提供正式门禁对签名字段排除规则的等价绑定依据。当前未见该图覆盖 214 REQ/240 AC 的独立 review@2，PRD rev54 的注册评审无法代替。图纸自报的 drawing_hash 也须由正式干跑记录绑定。
3. 普通路径拒绝额外 targets 字段的规则需要兼容依据。图纸会拒绝同时带合法 target 和额外 targets 的记录，REQ-212/AC-238 直接规定的是 target 的形态。须说明该组合为何属于既有非法多目标形态，并在 c3 中明确覆盖普通 prd 与 to_prd 两个分支。
4. C-09 的红步只明确编写四个服务层子例，C-10 才明确经真实 claims CLI 核对未知目标的 stderr 首行。须在生产改动前固定该 CLI 断言及其夹具，同一断言修后复跑，并单独记录列表分支的修前失败。若 C-10 新增断言，排在它前面的 C-08 也须对最终测试字节复跑。
5. 永久负例与回归证据的执行计划有歧义。C-03 创建三个方法但只执行其中一个，另两个由 C-08 的整模块命令间接执行。须明确 W-01/W-02 各自的负例证据和 EP-01/W-01 的同签名整模块入口如何留证。C-07 与 c4 的机器命令逐字一致，实际执行一个实名方法加 tests.test_claims_strict，正文应修正为这一粒度，并把 merged 断言明确绑定到 c4。D-02 的先红后绿描述也应指明 c4 是保行为回归。材料未提供 strict 测试文件字节或基线来源，C-07 的硬编码 SHA-256 尚未核实。
6. 产物索引与属主仍待核实。D-02 的 produces.ref 指向测试模块，created 已声明同任务创建其文件，但该引用未出现在图纸 modules 或 authority_of 中，须确认文件级生产索引可按 REQ-119 解析。D-03 至 D-08 是既有只读回归输入，须明确其消费与既有属主，避免用 owner=T01 的 infrastructure 条目授予写权或充当生产证据。
7. 声明写集三项与图级 forbidden 无交集，DRW-0064/T01 声明的 53 条路径均列入禁写。仍须核实派工时合并了 REQ-161 的通用保护，并明确受管工具如何接收红绿收据、自审请求与提交产物。图级 dispatch/**、reviews/**、run/** 对 worker 生效，图纸尚未指明这些制品的合法写入主体和落盘接缝。冻结验收还须绑定派前快照并核对实际写集与受保护字节。
8. T01 的 depends_on 与 prerequisite 均为空，任务不消费 DRW-0064/T01 的交付物。调度前件仍需落到对应责任人和证据上。图纸只提到一次性 bootstrap 前的快照，未完整引用 06:30 的定版脚本、绑定的 override 事件、锁内复核及激活后的官方督导派发路径。须以该授权确定 DRW-0065 rev1/T01、repair_round=1 的唯一入口，证明原图可以入栈并原样弹回。脚本和事件收据未嵌入，无法从当前材料核验。
9. claims_check 与 claims 的两条移交均指向 DRW-0065/T01。须核对两模块当前注册属主、各 capability_ref 的移交授权，以及工具能否以本图最终 T01 的 accepted 作为自移交和关图依据。现有材料只有声明和修复写入授权，无法确认无属主冲突、无自依赖，并且移交只在关图条件满足后生效。
10. 关图停点把验收后的事实写进了 T01 的 done_when.fail，形成时序歧义。T01 的提交判据须能先完成，随后由督导走 completed → reviewing → accepted，再负责排空、停督导与关图。须明确 accepted 到排空之间的调度防线、持久化 drained/frozen 与零在途的观测点，以及逐任务精确提交、push、PR、merge 和 main 对齐如何在关图前完成并排除 DRW-0064 的未提交改动。
11. 关图后的弹回与冻结还缺可复核出口。须明确由哪个既有入口在暂停状态下完成或观测一次弹回，核对弹回的图 id/revision 与关图前快照一致，并把无越权 dispatch.requested 的检查窗口覆盖到关图后及冷启动。弹回只改变活动图投影，DRW-0064/T01 的任务、派发与验收事实继续冻结，恢复调度须新 operator 授权及持租约督导执行一次。图纸还须明确 05:05 授权中的停督导如何与持久化排空配合。
12. 本次仅静态核对嵌入文本。角色篇、AGENTS.md §5 所列待办与状态材料、DRW-0064 引用的地基设计和冻结调查正本未随包提供。未调用工具、运行测试、写文件、注册或派工，未将文档中的预期结果当作门禁实测结果。
