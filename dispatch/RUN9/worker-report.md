STATUS: done
阶段：M1 图纸 rev1 已注册；自评审修订后的 rev2 候选未注册。
最后门禁：.\plugins\codist\bin\codist.cmd drawing check drawings/DRW-0001.md；exit 2，E_DRY_RUN_OPEN。
下一步：本轮已停；交督导处理匹配 rev2 的真实干跑，未具备开工结论。
候选：8 任务 / 64 步 / 17 交付物 / 13 AC / 26 原 case；REGISTRY 仅 rev1。
门禁 8 次 / 非零 3 次；首轮 95 条：E_CHECKLIST_MISSING×64、E_STEP_INTENT×17、E_STEP_CMD_UNRESOLVED×8、E_FORBIDDEN_INVALID×5、E_TRACE_EMPTY×1；rev2 list/full 各 E_DRY_RUN_OPEN×1。
1 负例：按边声明实际拟返回码，未遇 unknown-code 拒绝；尚无运行证明，未统一缺字段码。
2 入口：真实 CLI + e2e.covers；3 covers/2 终端消费 warning；rev2 补 JSON/SQL argv 和 plan 多段/缺段/空洞合同。
3 步骤：首轮 intent×17（位置见回执），no-fail/消费顺序码均 0；26 原 case、8 组 red→green 保留。
4 评审：review check exit 0/records=ok 只扫记录；axes 由机器推导，但 raw rev1 被定位下一版。input 哈希/coverage/全部 AC verdict 为源码要求，完整 @2/P0–P3 门未实测。
5 语义：r1 为 11 strong/2 weak，有替代验证；r2 确认补强。教学缺四问/N4骨架、q/ref/运行器范围，另有 records=ok 边界和 RUN9 错误归因；4项P2保留。
6 退化：未全填 strong、未统一负例码、未改原 case/红绿断言；未伪称测试已跑或 @2 pass，未写实现/测试。
自评审两轮：r1 P0/P1/P2=0/0/7（作者3、工具skill4）；r2 作者0/0/0、工具skill0/0/4；最终开放 P0/P1/P2=0/0/4，另列干跑阻断。r2 exit 0，无需再复审。
