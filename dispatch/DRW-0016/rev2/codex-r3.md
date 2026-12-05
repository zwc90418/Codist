**结论：仍有 1 项 P1、1 项 P2 未关闭；无 P0。** HEAD 为 `b2f0d8e`，注册表 hash 与指定值一致。本轮仅静态复核，未修改文件、未运行测试套件；以下关闭结论限于图纸合同。

1. **P1｜T12 三个消费者接线仍缺失。**  
   [D-07](/F:/codist/drawings/DRW-0016.rev2.md:3533) 已把共享判定归入 service 层 `review_checks#gates`，`ReviewGatesConsumers` 也已声明。但 [W-31](/F:/codist/drawings/DRW-0016.rev2.md:895) 仍是 `EP-08 → review_checks#gates`，没有三个消费者各自的调用边；T12 交付物仍无消费者改动归属，`registration` 未落实为具体函数。[C-06 的 expect](/F:/codist/drawings/DRW-0016.rev2.md:3409) 还要求消费 CLI 层 `review#gates`。  
   `dispatch` 实际入口是 [once()](/F:/codist/src/codist/dispatch.py:436)，没有 CLI；图纸未伪造派工 CLI，但也未明确这个 API 入口如何接门。**最小修法：**声明 dispatch 模块，补 `dispatch#once`、具体注册函数及收口函数到共享门的 wiring 和 T12 修改归属；同步 C-06。消费者测试直接调用 `once`，断言 runner、注册副作用和收口事件是否发生，无需新增 CLI。

2. **P2｜AC-132/c5 上游验收冲突仍在。**  
   [PRD criterion](/F:/codist/prd/PRD-0001.md:3064) 要求拒绝缺三轴的 @1；[对应命令](/F:/codist/prd/PRD-0001.md:3090) 却是 `test_c5_pass_with_notes_registrable`。图纸已[如实披露](/F:/codist/drawings/DRW-0016.rev2.md:79)，没有将其宣称为已证明，但披露不能关闭冲突。**最小修法：**修订并注册 PRD，使 c5 的 criterion 与命令一致，同时保留 @1 拒绝及 @2 带债注册断言，再同步图纸 pin。

**P3：**[第 79 行](/F:/codist/drawings/DRW-0016.rev2.md:79) 仍把已有 AC-140/c8 方法写成待补，[第 1089 行](/F:/codist/drawings/DRW-0016.rev2.md:1089) 仍写 c1…c7，正文尚未同步。

| r2 finding | 关闭情况 |
|---|---|
| W-06/W-09 替代码、错误入口及夹具归属 | **图纸合同已关闭**：改用契约判定的真实码 `E_CMD_NOT_PORTABLE`，属于 `DRAWING_CODES`；W-09 改从 closure 入口触发，[T01 已声明夹具创建归属](/F:/codist/drawings/DRW-0016.rev2.md:1261)，正文码说明已修正。夹具及收口实际返回仍待施工证明。 |
| T12 共享门与三个消费者 | **部分关闭，P1 保留**：service 归属和测试声明已补；具体接线、消费者交付归属及 C-06 旧引用未修完。 |
| T02 模块责任冲突 | **已关闭**：[模块责任](/F:/codist/drawings/DRW-0016.rev2.md:186) 与 expected／must_not／D-01 一致：pass-with-notes 可注册，P2 findings 转收口债。 |
| AC-132/c5 | **披露已完成，上游 P2 保留**；未被图纸宣称为已证明。 |

快速核对：**22 条 AC、98 个 case 全部在对应任务的 `expect` 中点名**；唯一重复引用仍是 **T03/T06 的 AC-134**，T06 明确作为复跑前提，整条认领归 T03。