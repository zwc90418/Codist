STATUS: done
阶段：M1图纸复跑已结束，full拒绝、未注册；done指派工回执交付，不表示图纸通过。
命令：.\plugins\codist\bin\codist.cmd review check --type drawing，exit=0（仅records=ok）；下一步：督导处理残留finding，不开工。
规模：7任务/76步骤/33交付物/13 AC/26 case；REGISTRY仍空。full查的是修前候选；修订未重跑。
CLI门禁4次/非零2次：list E_PLACEHOLDER_MISSING×1、E_WIRING_UNWALKED×8；full E_WIRING_UNWALKED×8。
①负例：28条具体声明、5种产品码，未执行；r2仍抓到W-23未走from及W-19/W-26前置拒绝可冒充目标边，未称已解决。
②入口/e2e：真实CLI（4个新增子命令明示为计划）+covers；8 warning后仍UNWALKED×8，保持拒绝。
③步骤：首轮E_STEP_INTENT/E_DONE_WHEN_NO_FAIL/E_STEP_CONSUMES_BEFORE_PRODUCE均0；r1另抓到真实顺序缺陷并修订。
④评审：机器轴drawing/baseline/里程碑已确认；check不判语义。r2的@2有input哈希/四面coverage/全部13 AC；纯API形状及四问检查ok，但语义结论fail。
⑤教学：review skill已教全AC verdict与弱项替代；仍缺四问题号、wiring/tasks预算答案、完整离线报告路径，及covers/UNWALKED衔接；仅测图纸rubric。
⑥退化：未删原步骤/交付物/case，未改red/green、未伪称已跑；8 strong/5 weak均按评审，弱项有替代；probe命名适配与原批量豁免信号已记，非全强/同码凑绿。
自评审2轮；最终P0=0/P1=2/P2=5/P3=0（图纸自身0/1/3/0；外部0/1/2/0）。未清零，不声称具备开工条件。
