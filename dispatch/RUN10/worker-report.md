STATUS: done
阶段：阶段4图纸已修订，list通过；既有 full 因 E_CONFIRMATION_MISSING 拒绝后已停止注册，未声称产品完工。
最后命令：.\plugins\codist\bin\codist.cmd review check --type drawing；exit=0；下一步：由督导处理独立干跑与合法确认；本轮注册保持停止。
注册表 entries=[]；@7；7任务 / 59步骤 / 42交付物 / 10 REQ / 13 AC / 26 case；8 red全部保留并新增同命令green；未写实现、测试或伪造执行证据。
门禁7次/非零2次；首轮 list：E_CHECKLIST_MISSING64、E_TRACE_EMPTY1、E_STEP_INTENT7、E_PLACEHOLDER_MISSING1、E_ARTIFACT_UNUSED4；full：E_CONFIRMATION_MISSING1。最新 list exit=0、5条 W_E2E_COVERS_DECLARED；最终稿未重跑 full，不把旧输出套成当前稿full通过。
RUN9观察①负例：保留 E_SEGMENT_TAMPERED/E_CAPABILITY/E_LEDGER_BUSY/E_LEDGER_SCHEMA/E_PORT_PATH/E_USAGE 等边界码，未统一改成 E_FIELD_MISSING；未执行负例，码的运行真实性仍待施工证明。
RUN9观察②入口：五个 invoke 是真实 codist.ledger CLI；e2e 用 covers=codist.ledger，5条 warning如实保留；执行环境显式要求本项目src来源。
RUN9观察③首轮 E_STEP_INTENT7（T01/steps[3,4]、T04/steps[3,4]、T06/steps[3,4]、T07/steps[0]），E_DONE_WHEN_NO_FAIL0，E_STEP_CONSUMES_BEFORE_PRODUCE0；编码和query探针边错误已修，未删原45条命令。
M7观察①review check exit=0仅占位形状；review_model.axes实际只读计算 drawing/baseline/里程碑已确认。@2须input哈希、pin、rubric、materials及coverage四面；图纸rubric.ac_verdicts须覆盖全部13 AC。没有编造@2放行报告。
M7观察②本段未读到M7增量；指定skill/码表标记M6，未读worker/*.md或docs/WORKER.md。
M7观察③存在退化信号：r1指出通用探针文案、同一checklist回指、T08复制suite断言；未以造假掩饰。已补同命令green、具体输入/码/差集及逐CLI断言；原26 case不变，未把未跑写成已跑。
未读RUN9产物，不能证明相对RUN9的数量变化；本轮统计可供外部对比。
自评审：指定CLI因脚本策略及运行目录拒绝访问失败2次；独立无历史agent gpt-6.1-sol/high代审。r1图纸P0/P1/P2=0/2/3，已按D-01…05修图，r2已完成，当前图纸残余P0/P1/P2=0/0/0；skill P2=2（S-01/S-02），依指令只记录、不改被测skill。

自评审共2轮：r1图纸0/2/3，r2图纸0/0/0；最终合计P0/P1/P2=0/0/2，余下两条均为禁止修改的被测skill教学缺陷（S-01 @7指引分散；S-02三轴机器来源未教）。评审是独立无历史agent的人工原文，非指定CLI成功，非codist/review@2放行。
