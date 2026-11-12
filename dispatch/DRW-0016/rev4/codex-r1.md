结论：**发现 3 项 P2，建议修后复审。**仅做静态复核，未运行测试、未修改文件。

P0：无。  
P1：无。

**P2-1：T07 新旧权限合同仍然冲突，第 12 项只完成了一半。**  
[drawings/DRW-0016.md:2621](/F:/codist/drawings/DRW-0016.md:2621) 仍禁止“评审命令”修改账本，而同文件 :2549、:2624 又要求督导经 `codist.review request/tick/argue/waive` 落账。前者限制命令，后者限制主体，两者不能同时满足；[PRD-0001.md:1601](/F:/codist/prd/PRD-0001.md:1601) 已明确区分主体。  
最小修法：把旧禁令限定为“评审者不得改制品或账本，只写报告；worker 不直接写账本”，保留督导授权写入路径。

**P2-2：W-08 扩大了负例声明，但证据没有覆盖新增语义。**  
[drawings/DRW-0016.md:603](/F:/codist/drawings/DRW-0016.md:603) 新增“一条 command 承载两判据”的断边判据，然而 e2e 仍是 `CasesExecution`，negative 仍是裸 M6 收口命令及 `E_AC_NOT_EXECUTED`。现有 [CasesExecution](/F:/codist/tests/test_audit_fixes.py:1280) 检查 case 执行、退出码、setup 和收据，没有 command/manual 形状断言；缺执行证据也不能证明两判据被拒。  
最小修法：保留 W-08 更新后的目标符号，恢复其原有 case 收据负例语义；command/manual 五种形态由 C-05 承担。若确需扩展 W-08，应另写对应夹具与可观察拒绝判据。

**P2-3：干跑记录声称已披露静态校验边界，实际落点缺失。**  
[dispatch/DRW-0016/dry-run.md:56](/F:/codist/dispatch/DRW-0016/dry-run.md:56) 写“已在 §5 与收据残留写明”，但 [§5](/F:/codist/drawings/DRW-0016.md:81) 没有类级目标不检查类/方法存在性的说明，rev4 收据目前也不存在。校验器确实在 [drawing_checks.py:1162](/F:/codist/src/codist/drawing_checks.py:1162) 跳过类级目标的方法检查；`ReviewRecord` 当前也只有 c1…c4。  
最小修法：§5 明写“list pass 不证明 ManualPolicy 存在或 ReviewRecord 六项已执行；施工验收必须核对实际方法和逐 case 收据”。将干跑记录中的完成式陈述改为实际状态，注册收据随后据实记录。无需本轮修改 tests。

P3：无。

14 项定位如下；行号均指当前工作树：

| 合同项 | 结果与位置 |
|---|---|
| 1 pin | 无；图纸 :118、:124，各任务 traces :1362、1615、1832、2068、2252、2440、2627、2813、2988、3192、3403、3734 |
| 2 prerequisite | 无；:1158、1418、1675、1898、2123、2301、2492、2690、2880、3067、3261、3476 |
| 3 revision／计数 | 无；:3、:11、:16、:19、:115 |
| 4 scope／T01 AC-141 | 无；:1057、:1374 |
| 5 T01 边界 | 无；:39、:190、:197、:1153、:1384；W-08 见 P2-2 |
| 6 D-08 | 无；:1348；既有文件使用 `artifact` + `infrastructure.owner=T01` 正确 |
| 7 删除 C-01 | 无；步骤 :1161、evidence :1212、expected :1226 均无残留；禁令 :88、:1250 |
| 8 C-05 | 无；:1200，五形态、五个 case、green/0 与 evidence :1216 齐全 |
| 9 X-03／反例 | 无；:1240、:1223、:1251 |
| 10 T02 六项同步 | 无；:1424、:1430、:1432、:1504、:1496、:1563；明确测试留施工轮 |
| 11 T02/C-05 rev31 | 无；:1472 |
| 12 T07／T08 | T07 见 P2-1；T08 无，:107、:2720、:2760、:2787、:2803 |
| 13 §5 | 四处调整及横切去向齐全，:83、:97；EP-03 偏差已解释，:99 |
| 14 干跑追加 | 已追加，dry-run.md :38；当前绑定候选 hash，注册后核对尚待完成；另见 P2-3 |

其余重点结论：

- **pin/scope：无。**图级与 12 个任务的 PRD 对象逐字段一致；ARCH pin 正确；12 个 prerequisite 均到 31。scope 为 23 条，任务 AC 并集等于 scope。
- **AC-141：**类级命令加五个显式 case 引用足以表达施工合同及满足静态覆盖，不能替代五项实际执行证明。
- **EP-03：无新增 finding。**替换可接受：`CasesExecution` 使用隔离根调用真实 closure CLI；保留了接线验证。引用形式仍受 `E_WIRING_UNWALKED` 约束，直接删除 EP-03/W-07 则减少接线声明。§5 明确不把裸 M6 收口命令作为收口证据。实际对应 **C-04**，不是 C-03。
- **must_not 合并：无。**:1247 保留多数通过不得放行、未执行不得默认通过、整条认领三个语义，合计五条。
- **横切 AC：无。**:97 恰好列出指定 12 条，DRW-0019、supervisor、M6 收口前、本图不认领均明确。
- **scope 越界：**除 P2-2 外，未见无关任务 expected 或 AC 认领变动；milestone、任务 id 未变。
- **amend：**未发现额外明确的 strict 拒绝项；但裸 amend 仍有已知时钟阻塞：[arch_impact.py:945](/F:/codist/src/codist/arch_impact.py:945) 会报 `E_IMPACT_GRANT_SHAPE`。须按合同注入真实当前时钟；本次未执行 amend，也未独立重算 confirmation hash，不能据此宣称 full 已通过。