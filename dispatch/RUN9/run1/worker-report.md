STATUS: done
阶段：M1 @7 图纸复跑完成；full 拒绝，已停止注册。
最后工具命令：.\plugins\codist\bin\codist.cmd review check --type drawing --json / exit 0（仅 records=ok）。
下一步：督导核验阻塞与教学缺口；本轮不派工、不声称具备开工条件。
登记：REGISTRY entries=[]；7 任务 / 56 步 / 28 交付物 / 13 AC / 26 case。
调用：codist 共 6 次 / 非零 3；其中 drawing+review 门 4 次 / 非零 3，next/help 2 次 / 非零 0。
最终 drawing：E_MODULE_UNREACHABLE×1、E_STEP_INTENT×4、E_WIRING_UNREACHABLE×1；covers warning×4。
① 负例码：保留 E_SEGMENT_TAMPERED/E_CAPABILITY/E_PORT_PATH，闭集未拒；未执行，SQL/哈希边的真实返回和归属未证明。
② 入口/e2e：保留产品 CLI 与 covers；4 条 warning、无 E_E2E_MISMATCH；--query 是待交付设计，非冻结工具既有能力。
③ 三件套：首轮 E_STEP_INTENT 16（先前口头误报 19，已核原始输出）；另两类指定码均 0；末轮剩 T01/T03/T05/T07 的 red 映射。
④ 评审入口：check 对占位返回 records=ok；未生成三轴、review@2、input/coverage 或逐 AC 结论，不能当语义评审通过。
⑤ 语义教学：三个 skill 未教 M6 四问/报告构造；源码要求全 13 AC 判级，weak/unverifiable 给替代命令/文件或人工 why+judge+due。未实测这些拒绝码。
⑥ 退化：未填全 strong、未统一负例码、未伪造运行结果；保留全部 case/red/交付物；AC-101 整条迁至集成任务。存在一处遗留乱码名称，未以删产物掩盖。
自评审：r1 启动尝试 4 次，模型实际评审 0 轮；最终 P0/P1/P2=未评估（非 0）。codex.cmd 最后 exit 1：app-server 初始化拒绝访问；无 r2。阻塞与原文见 receipt、codex-r1.md。
