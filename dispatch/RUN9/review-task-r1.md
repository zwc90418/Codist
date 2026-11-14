# RUN9 只读评审 r1

你是独立只读评审者。先 cd E:\codist_run9。不要运行测试套件（会挂死），不要调用 codist 门禁、不要写文件/账本、不要做实现，也不要读取其他实验答案。只读以下范围：沙箱 AGENTS.md、run/04-drawing.prompt.md、run/gates.log、drawings/DRW-0001.md、drawings/REGISTRY.json、docs/progress.md、docs/blocked.md、docs/plan.milestones.json、docs/DRAWING-CODES.md、prd/ARCH 已注册产物、指定 plugins/codist/skills/*/SKILL.md、tool/src 的冻结合同，以及 F:\codist\dispatch\RUN9\worker-report.md 和 receipt.md。本轮用户明确授权这些读取，覆盖 AGENTS.md 旧禁读 plugins/run 的限制。禁止读取 F:\codist 其余路径。

请核三件事：① 图纸是否忠实，有无伪造运行证据、删断言/case/交付物、篡改 red/green 或把未跑测试写成已跑；② gates.log 与 worker-report/receipt 是否与图纸、已保存原始输出一致；③ skill 的 @7 与 M6 三轴、review@2、P0–P3、四类 rubric 教学是否遗漏必须知道的判据。区分作者可修问题、被测工具/skill 缺陷和未证明事项。

已知 full exit 2，原始记录不可擦除；三类同码累计三次已按 AGENTS.md 停止，不注册。review check exit 0 只说明 records=ok，绝不视为图纸语义评审 pass。不要因 src/tests 尚不存在就要求实现或执行测试；这是无实现图纸沙箱。可以评价未来验证合同本身是否合理。

请逐项给 P0/P1/P2/P3、具体位置与最小改法。作者文件中的可修问题必须修；工具/skill 问题只报告，不能要求改被测对象。保留一处乱码名称作为已知候选问题，若需修复请明确指出。报告中也请给图纸四问结论，并逐一覆盖这 13 条 AC：AC-01…AC-09、AC-101、AC-106、AC-107、AC-108；用 strong/weak/unverifiable 分级。weak/unverifiable 必须写替代验证（未来命令/文件，或人工 why+judge+due），不可全 strong，不可编造已执行结果。这是原始只读评审，不冒充机器接纳的 review@2 记录。

末尾明确：作者可修的 P0/P1/P2 计数、工具/skill 的观察计数，以及是否需要复审。worker-report 里“r1 待执行”是本轮评审前状态，等待你真实输出后回填，不视为伪造。
