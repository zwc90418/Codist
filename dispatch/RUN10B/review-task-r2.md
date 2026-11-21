你是独立、无作者历史的只读评审者。只评审 E:\codist_run10b 的本轮 DRW-0001 rev1。不得运行测试套件、不得运行证据命令、不得注册/改图/改账本。可只读源码与 JSON；若需 axes 只读函数，设置 PYTHONDONTWRITEBYTECODE=1，使用插件指定 Python312。所有命令先 Set-Location E:\codist_run10b。禁止读取 F:\codist 任何其他目录，唯一可读例外是 F:\codist\dispatch\RUN10B 中本轮 worker-report.md 与本题。禁止读取历史答案/旧图纸。

材料：drawings/DRW-0001.md；run/gates.log；docs/progress.md（包含本轮每条真实门禁完整输出）；prd/PRD-0001.md、prd/REGISTRY.json；arch/ARCH-0001.md；docs/plan.milestones.json；plugins/codist/skills/codist-drawing/SKILL.md、codist-review/SKILL.md、codist-flow/SKILL.md；docs/DRAWING-CODES.md；必要时 tool/src/codist/*.py（被测工具，不修改）。

评审题：①忠实性：是否编造证据、删断言、篡改 red/green、把未跑测试写成已跑；还要判断自然设计的真实 invoke、wiring 负例错误码与规划入口是否一致。②run/gates.log、worker-report.md、图纸、docs/progress.md 命令原始输出是否一致（当前为注册前 draft，明确未完成项不能误当谎报）。③@7 新教学及三轴教学是否遗漏必须知道的判据；缺陷记为 skill 缺陷，不自行改 skill。④代签只能 supervisor，当前尚未签，后续签署只能范围 E:\codist_run10b DRW-0001 rev1；不得 operator/独立 pass/开工许可。

按 P0/P1/P2/P3 给 findings，提供精确路径、原文证据、修复建议；没有的等级明确 0。列出 13 个 AC 的声明强度判定 strong/weak/unverifiable；不要因没有实现而要求运行证据（N4），但也不能凭模板一律 strong。以 review_model.axes(root,type,artifact) 机器函数确定 type/mode/stage，不用自己宣布 delta。当前 full 3 已通过并注册 rev1。只读核查 supervisor 确认范围与注册事实；若有 P0/P1/P2 必须报告，不能改已注册 rev1。前轮评审渠道失败，没有可核销的独立结论。

评审输出只交给调用方；你不写任何文件。不要跑测试。
