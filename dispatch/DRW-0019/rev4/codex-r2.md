VERDICT: fail  
P0: 0  P1: 2  P2: 2  P3: 0

首轮问题未全部修复：W-06 已修正；W-08 仍有语义错配。参数与路径合同已补出，但新增交付物的归属声明仍与 DRW-0016 重叠。`propose(repair)` 能记录缺口，不能证明当前负例合同成立。

## P0

- 0

## P1

1. **W-08 仍在复用语义不匹配的码。**  
   位置：[DRW-0019.md](/F:/codist/drawings/DRW-0019.md:640) §4.2、§7；`architecture.wiring[id=W-08].negative.error_code`。  
   `E_STEP_CMD_UNRESOLVED` 的权威定义是“图纸步骤命令既非已声明入口、也不在已声明模块下、也非白名单运行器”，见 [drawing_codes.py](/F:/codist/src/codist/drawing_codes.py:211) 与 [drawing_selfproof.py](/F:/codist/src/codist/drawing_selfproof.py:1942)。它不等于“工具不支持 skill 引用的命令”：真实存在但未在图纸声明的命令也可能触发前者。更换码名后，首轮 P1 的根因仍在。  
   **修正要求：**补领域码或有权威依据的复用合同；[propose.md](/F:/codist/dispatch/DRW-0019/rev4/propose.md:35) 的“不阻塞注册、三个负例均字面成立”不能作为该缺口已解决的结论。

2. **W-02 把业务拒绝绑定到了结构错误码。**  
   位置：[DRW-0019.md](/F:/codist/drawings/DRW-0019.md:550) §4.2；`architecture.wiring[id=W-02]`。  
   负例是“P2 未关闭”，但 `E_REVIEW_DEBT_SHAPE` 登记为 `codist/review-debt@1` 的字段、类型及结构错误，见 [drawing_codes.py](/F:/codist/src/codist/drawing_codes.py:450)、[review_debt.py](/F:/codist/src/codist/review_debt.py:135)。合法记录中仍有未清债务，并不推出记录形状错误。若夹具故意破坏结构，也只能证明输入校验，不能证明 `closure_gate` 拒绝合法的未清债务。  
   **修正要求：**明确业务拒绝码及其登记依据，或追加 repair。当前 propose 未承接此项；这是首轮漏检、本轮补出的发现。

## P2

1. **W-04 尚不能确定 `E_TYPE_MISMATCH` 字面成立。**  
   位置：[DRW-0019.md](/F:/codist/drawings/DRW-0019.md:580) §4.2、§6.2；`architecture.wiring[id=W-04].negative_case`。  
   当前仅描述“另一份形状不同的配置、摘要不可比”。码表定义却是字段的字符串／整数／数组／对象类型不符，见 [drawing_codes.py](/F:/codist/src/codist/drawing_codes.py:26)。两份配置内容或摘要不同，不必然存在类型错误。  
   **修正要求：**点名夹具中哪个字段、预期什么类型、实际什么类型，并限定该负例只证明类型拒绝；若要证明合法配置之间的复用漂移，应另给对应合同。

2. **D-06 的分工依据与既有 T07 声明不一致。**  
   位置：[DRW-0019.md](/F:/codist/drawings/DRW-0019.md:99) §4.1、§7；`tasks[task_id=T02].deliverables[id=D-06]`。  
   本稿称 T02 增加 `run/tick` 区段，与 T07 的 `check/argue/waive` 区段共存且不修改其已登记区段。但 [DRW-0016.md](/F:/codist/drawings/DRW-0016.md:2554) 的 T07/D-01 已明确交付**全部七个子命令，包括 run/tick**，并持有 `review#main` 权威。不能以“不同子命令区段”证明两者不重叠。  
   **修正要求：**明确 T07 保有命令解析、type 与能力表权威，T02 在其既有 `run/tick` 上接入通道行为，写清消费前置条件及修改边界；若实际要移交子命令归属，需相应 repair。参数、默认值、artifact 不随 root 改变的文字合同本身已补齐，原先的出处缺失已改善。

## P3

- 0

## 已核对项

1. **入口：部分通过。**7 条入口及 e2e 均为产品 CLI，无 unittest。命令来源可追溯；`review run/tick` 的新增参数合同已明确，归属问题见 P2。
2. **负例：部分通过。**8 条 CLI、8 条不同命令、退出码均为 2，共 6 个已登记码。W-06 缺 `version/digest` → `E_FIELD_MISSING` **字面成立**；W-01/W-03、W-05、W-07 未发现同类错配。W-07 的 BOM 拒绝仍是待实现合同。W-02/W-04/W-08 见上述发现。
3. **covers：通过。**EP-01→W-01、EP-02→W-02、EP-03→W-03/W-04、EP-04→W-05、EP-05→W-06、EP-06→W-07、EP-07→W-08；8/8，`from` 与命令逐条一致。这证明映射完整，不替代负例语义证明。
4. **AC 类型隔离：通过。**AC-22 与 AC-40/43/46/47 未被硬挂 CLI；文件证据、机器辅助检查与人工判定保持区分。
5. **不可变项：通过。**与 rev3 机器块比较，scope、milestone、任务 id、各任务完整 traces、forbidden、handover、PRD/ARCH pin 均相同。DRW-0016 相对 HEAD 无文件差异。
6. **步骤与残留：通过。**27 步＝8 red＋19 green；red 全部保留 unittest、退出码 1、`AssertionError` 和具体测试方法名。步骤无失效 EP 引用；AC-27/c1…c4、AC-28/c1…c4 均由 T02 的 `expect` 点名。AC-73 为 command 型，未虚构 case。

本轮仅读取文件、检查源码并在内存中比较 JSON；未改文件、未运行测试套件或 `drawing check/amend`。