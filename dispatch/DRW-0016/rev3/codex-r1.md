**结论：r3 的 P1 在图纸合同层面已关闭；未发现本轮新增 P0/P1/P2。上轮已有的 AC-132/c5 上游 P2 仍未关闭。**

- **P0：无。**
- **P1：原问题已关闭。** [W-31…W-35](/F:/codist/drawings/DRW-0016.md:930) 分别连接三个消费者与 `review_checks#gates`；共享门归属 [T12 authority_of](/F:/codist/drawings/DRW-0016.md:3723)。W-26/W-35 明确了 CLI → service 链。[C-06](/F:/codist/drawings/DRW-0016.md:3502) 与 [D-07…D-10](/F:/codist/drawings/DRW-0016.md:3626) 已统一符号及修改归属。EP-09 如实声明 API，由测试直接调用 `once`，可接受；五条新改 wiring 均有 e2e 和带码 negative，测试内部断言拒绝、测试自身退 0 也可接受。
- **P2｜既有上游验收冲突仍在。** [PRD-0001.md:3064](/F:/codist/prd/PRD-0001.md:3064) 的 c5 要求拒绝缺三轴的 @1，[3090 行](/F:/codist/prd/PRD-0001.md:3090) 却绑定 `test_c5_pass_with_notes_registrable`。披露为债不能使两者一致。**最小修法：**修订并注册 PRD，使 criterion 与命令一致，保留 @1 拒绝和 @2 带债注册两类断言，再同步图纸 pin。本问题不是 rev3 引入。
- **P3：原 c8／c1…c7 文案问题已关闭。**

repair 未改 scope、M6、12 个任务及其 traces／AC 认领；`done_when` 未变，既有 `must_not` 未删除，98 个唯一 AC case 点名保留。`prd/`、`src/`、`tests/` 无差异。

允许清单之外还有同目的的合同补强：[T12 D-04.shape](/F:/codist/drawings/DRW-0016.md:3585)、[expected X-01.assert](/F:/codist/drawings/DRW-0016.md:3683)、[must_not 新增项](/F:/codist/drawings/DRW-0016.md:3691)、`authority_of` 同步调整；未发现额外业务范围变化或断言削弱。

关闭结论仅限合同：当前源码是 [closure._run_cases](/F:/codist/src/codist/closure.py:493)，`closure.run_cases` 是 [T01 已声明的交付符号](/F:/codist/drawings/DRW-0016.md:1234)，不能称为当前已存在的实现。消费者实际调用及拒绝码仍待施工证明。本次未运行测试、未修改文件。