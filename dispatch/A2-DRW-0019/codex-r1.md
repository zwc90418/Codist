VERDICT: changes-requested
P0=0 P1=1 P2=2 P3=0

## Findings

1. **P1：复用接缝测试可能比较同一份报告，造成假绿。**  
   位置：[tests/test_review_channel.py:519](/<repo>/tests/test_review_channel.py:519)。  
   证据：两轮共用目录，均以 `_reports(root)[-1]` 取报告；该函数按文件名排序，而报告后缀是内容哈希，不代表生成顺序。若 drawing 报告排序在 code 报告之前，第二轮仍取到 code 报告，三份摘要就变成自比较，无法证明 F2。  
   修法：每轮明确指定不同的 `--report`，或按调用前后的文件集合差定位新增报告；断言两份报告路径不同、机器块 type 分别为 code/drawing，再比较摘要。

2. **P2：修 finding 时删除了冻结的既有约束。**  
   位置：[drawings/DRW-0019.md:1400](/<repo>/drawings/DRW-0019.md:1400)。  
   证据：相对补审绑定的 rev4，T02 `must_not` 删除了“不得跳过探针直接发起”“不得让报告省略实际使用的组或提示词哈希”“不得用真实网络调用或墙钟让测试不稳定；探针与时钟必须可注入”。五条 finding 均未要求删除这些约束，违反冻结面要求。  
   修法：恢复原约束，新增 F2/F3/F5 条款采用追加方式。

3. **P2：干跑汇总夸大了 green 成功数量。**  
   位置：[dispatch/DRW-0019/dry-run.md:155](/<repo>/dispatch/DRW-0019/dry-run.md:155)。  
   证据：汇总写“red 4 条、green 28 条”；机器块及逐行记录实际为 **9 条 red 退出 1、23 条 green 退出 0、1 条 green 退出 2**。32 条退出码符合预期是正确的，分类计数错误。  
   修法：按逐行记录修正汇总，明确“符合预期的 red”不代表能力已实现。

## 核对表

1. **版本/pin：通过。** rev5、`@7`；顶层及三条 traces 均为 PRD rev33 `133accf1…`；ARCH rev19 `9377c816…`。重算与注册表、`arch.registered` seq245 一致。
2. **confirmation：通过。** supervisor、指定 operator 授权、带时区时间、四键闭集均正确；重算哈希为 `202157f3f3eb5ee1593c1c7a073afe0999124ca5f81b1a0d091114d5affd6b3a`。
3. **F1：通过核心核对。** C-13 已进入证据；真实 skill 教了六组合同，四件提交及签署先于注册；反例能触发缺项判定。
4. **F2：未闭合。** 已走 `review.main run --type code`，缺声明断言 exit 2，DRW-0016 repair 前置明确；报告选取漏洞见 finding 1。
5. **F3：通过边界核对。** Budget 覆盖配置上限、耗尽后不调用传输及次数≤5；wall 明确保留红合同；worker 预算顺延 M7 两图并列出交接条件。
6. **F4：通过。** C-10 纳入 evidence；Negatives 对 W-03/W-04/W-05 均检查 exit 2 和首行码。
7. **F5：通过。** TickEvidence 复制并初始化夹具，断言首次新增请求、再次不新增；C-08 不再单凭 exit 0 证明重试。临时仓库副本存在，真仓库通道夹具无 Git 差异。
8. **冻结面：不通过。** scope、milestone、任务 ID、AC/REQ 集合保持；既有步骤仅 C-08 修改，未改 red 为 green、未删 case、未新增码，受评 diff 未涉及上游及生产代码；但删除了既有约束，见 finding 2。
9. **干跑：部分通过。** 33 行命令、退出码、摘要及七项唯一缺口齐全，版本/hash 绑定正确；C-07 如实记录 `E_PROGRESS_STALE` 并交督导生成报告后复验。汇总错误见 finding 3。
10. **可验证性：部分通过。** 33 条命令目标均可静态定位，AC 证据映射存在；C-12 当前循环会尝试五组，与“≤1”断言失败原因一致，未声称通过。F2 摘要比较仍可能自比较。

本次仅只读检查文件、Git 差异及重算哈希，未运行测试或 `codist.*` 命令，未修改文件或账本。