**三条 P2 均可关闭；新增 1 条 P3 注释问题。P0、P1 无发现。** 本轮仅按文件与源码合同复审，未运行测试套件、修改文件或执行 Git。

- **P3：c5 注释误述旧算法行为。** [tests/test_review_model.py:185](/F:/codist/tests/test_review_model.py:185) 写“旧算法唯一‘碰巧也得到 1’的分支”，但该夹具已注册 rev1，旧“最新注册＋1”算法应得到 **2**。碰巧得到 1 的是未注册的 c1。建议改为“该分支能区分旧算法，并防止对已注册工作稿一律拒绝”。测试本身的夹具和断言正确。

三条 P2 的关闭依据：

1. **P2-1 已关闭。** [四问骨架:68](/F:/codist/skills/codist-review/SKILL.md:68) 已使用合法锚点。按 [parse_evidence:475](/F:/codist/src/codist/review_rubric.py:475) 静态逐项核对，四问及 `ac_verdicts` 的证据均能归入 anchor/REQ/AC/task，所有 `invalid` 均为空。

2. **P2-2 已关闭，行数豁免成立。** [REQ-30:494](/F:/codist/prd/PRD-0001.md:494)、[doctor 清单:383](/F:/codist/src/codist/doctor.py:383) 将限制限定于五片及路由；旧 flow 不在其中。[FlowSkillContract:296](/F:/codist/tests/test_review_model.py:296) 已单独覆盖短语、真实 parser 和契约正文检查。flow 的七条 `codist.review` 命令与 parser 参数一致；`json.tool` 是真实 stdlib CLI，负例仍用于说明“不合格 red”。

3. **P2-3 已关闭。** [c5:182](/F:/codist/tests/test_review_model.py:182) 构造注册表、快照及账本，使用相同内容哈希，断言目标 1、前版空、baseline、declared，并检查报告 rev=1。现有十条测试未通过跳过、替换或 mock 弱化 [ReviewAxes:901](/F:/codist/tests/test_m6_review.py:901)；旧断言与新增分支互补。

回归面未发现问题：[哈希冲突处理:245](/F:/codist/src/codist/review_model.py:245) 保留指定错误码及“改动副本／升 revision”文案，[报告:923](/F:/codist/src/codist/review.py:923) 直接采用 axes 版本；[records 边界:21](/F:/codist/skills/codist-review/SKILL.md:21) 准确且无 RUN9 错误归因；[drawing:48](/F:/codist/skills/codist-drawing/SKILL.md:48) 与 [flow:150](/F:/codist/skills/codist-flow/SKILL.md:150) 保留固定八问、命令范围、compileall 拒绝说明及 scaffold 示例。

**P0=0、P1=0、P2=0、P3=1**