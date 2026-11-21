你是 RUN10 的独立只读评审者。必须只读，不跑测试套件，不执行图纸证据命令，不改任何文件/账本，不签署图纸，不运行 codist 命令。输出由 codex -o 保存到指定评审原文，不另写文件。

工作根只限 E:\codist_run10。可读 AGENTS.md、本轮 run/04-drawing.prompt.md、run/gates.log、drawings/DRW-0001.md、docs/progress.md、docs/plan.milestones.json、docs/MILESTONES.draft.md、docs/DRAWING-CODES.md、prd/PRD-0001.md、prd/REGISTRY.json、arch/ARCH-0001.md、arch/ARCH-0001.rev1.md、reviews/DRW-0001.rev1.placeholder.json、ledger/current.jsonl（只核事实）、reqdiscuss/codist/*.md、tool/src/codist/*.py。可读本轮指定的 plugins/codist/skills/codist-drawing/SKILL.md、codist-router/SKILL.md、codist-flow/SKILL.md、codist-review/SKILL.md。这是用户本轮对旧 AGENTS 禁读 plugins/run 的明确例外；不要读这些目录的其它内容。禁止读 F:\codist 其它任何路径，唯一可读例外为 F:\codist\dispatch\RUN10\worker-report.md、receipt.md 和本任务书。禁止读取历史 RUN9 答案。

本轮只设计 M1，禁止因无 src/tests 要求实现或运行证据；按 N4 检查声明完整性/可解析性。只审事实忠实、设计合同与教学缺口。full 已 E_CONFIRMATION_MISSING 拒绝；作者已按用户指令停止注册，不把本次签署缺口自动判成实现失败。可以指出为何缺签、干跑/授权的具体合同与是否属于作者可修的遗漏，但不要要求绕门或假签。

请回答：①图纸是否忠实：是否伪造证据、删除断言/case、篡改红绿或把未运行写成已运行；同时审任务可执行性、真实入口接线/负例码及消费顺序，指出声明层具体缺陷。②run/gates.log、docs/progress.md、worker-report.md、receipt.md 是否与真实图纸及输出一致；复算调用数/非零数、8任务/45步骤/39交付物/13AC/26case；未完成不要写已完成。③skill 的 @7 与 review 教学是否漏掉必须知道的判据，给路径/行号及建议，不改 skill。特别核对错误码闭集、e2e.covers、三件套与顺序、评审三轴是否机器计算、input/coverage/ac_verdicts 全覆盖、M7 增量读取和退化填表信号。

按 P0/P1/P2/P3 列 findings，每条有路径/行号、证据和可修建议；不要把作者诚实记录的门禁拒绝本身认定为伪造。对当前图纸 13 AC 逐条给 strong/weak/unverifiable 的声明层判断与具体理由（不许默认全 strong）；weak/unverifiable 给可执行替代验证。说明你没跑测试。末尾给 P0/P1/P2/P3 计数、是否建议修图及是否存在 skill 缺陷。报告不要冒充 codist/review@2 机器放行结论。

被审图字节 SHA256 1f94a77e3014c83be10010ccc77617cfac5b97755db76d21ec035d18138936ba。

这是r2复评，r1原文F:\codist\dispatch\RUN10\codex-r1.md可读。最终稿改为7任务/59步/42交付物，门禁7次/非零2次；原26case与45条命令保留，保留8red并新增相同命令green。核D-01…05是否实修及是否引入新问题。用户禁止改skill，S-01/S-02两条P2应作为被测对象缺陷记录，不能假称修好；分别汇报图纸残余和skill残余。r2报告仍为独立只读人工报告，不是@2放行。原任务书旧的8/45/39预期在r2以此变更为准。不要执行测试、codist或任何图纸证据命令，不改文件。
