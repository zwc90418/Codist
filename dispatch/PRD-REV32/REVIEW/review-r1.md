{
  "conclusion": "fail",
  "brief": "10 个来源锚点均由 REQ-140…149 承接，AC-165…174 的编号与 cases 一一对应，未发现单个新增 case 混塞正反两面；但存在干跑与激活循环、讨论提交例外冲突、代码评审无合法类型、签名使评审失效及预算权威冲突，当前不能直接实施；另有提交终点、P2 移交、验收覆盖与原子性缺口。",
  "findings": [
    {
      "severity": "P1",
      "code": "E_RUBRIC_PRD_CONTRADICTION",
      "path": "/requirements/143/statement",
      "message": "REQ-144 要求注册前派代码 worker 干跑，却又禁止未激活图纸派代码 worker，而激活只能发生在注册后，形成循环前置条件。",
      "fix": "明确代码 worker 的只读干跑阶段豁免注册、激活与 current 前置条件，并分别验收未激活图纸可干跑、不可施工。"
    },
    {
      "severity": "P1",
      "code": "E_RUBRIC_PRD_CONTRADICTION",
      "path": "/requirements/142/statement",
      "message": "REQ-143 和 AC-168/c1 一律拒绝无报告提交，与 AC-167/c1 允许讨论阶段无报告提交冲突，REQ-148 的必填 review 字段也没有相应空态。",
      "fix": "在提交门及收据契约中明确讨论阶段例外，定义该阶段的必交材料和 review 空态，并限定 AC-168/c1 的适用阶段。"
    },
    {
      "severity": "P1",
      "code": "E_RUBRIC_PRD_OMITTED",
      "path": "/requirements/142/statement",
      "message": "来源 #05 要求代码 worker 提交 type=code 评审，但 REQ-127 的评审类型闭集只有 prd、arch、milestones、drawing，REQ-143 并未如版本记录所称补出该边界。",
      "fix": "明确代码评审使用的合法入口、报告契约及生效安排，并为各类提交规定匹配的评审 type，补代码提交通过用例。"
    },
    {
      "severity": "P1",
      "code": "E_RUBRIC_PRD_CONTRADICTION",
      "path": "/requirements/148/statement",
      "message": "REQ-149 对全部 worker 禁止改图纸且要求只认 current，与 REQ-140 允许工程管理 worker 写图纸草稿及其他类型从事施工前工作冲突。",
      "fix": "按 worker_type 和阶段限定写权，明确图纸草稿与已注册图纸的区别，并将 current 任务限制限定于代码施工。"
    },
    {
      "severity": "P1",
      "code": "E_RUBRIC_PRD_CONTRADICTION",
      "path": "/requirements/145/statement",
      "message": "REQ-146 用 started→ended 计算单轮耗时，而 REQ-09、AC-14 和 glossary.dispatch 仍规定 requested→ended 且一次派工只有两条事件，排队或探针期间会得到不同预算结果。",
      "fix": "统一派发生命周期和耗时来源，修订旧两事件口径并明确旧事件的兼容边界，以包含排队和探针的固定时间线验收。"
    },
    {
      "severity": "P1",
      "code": "E_RUBRIC_PRD_OMITTED",
      "path": "/requirements/144/statement",
      "message": "REQ-145 要求探针全失败后退避，但没有 started 就不能按 REQ-146 写 ended，而 REQ-08 只能从 ended 推导退避，因此该路径没有可回放的重试依据。",
      "fix": "承接来源 #08 的 deferred 或等价事件，定义其退避折叠规则及不增加执行 attempts 的边界，并验收重启后仍遵守退避。"
    },
    {
      "severity": "P1",
      "code": "E_RUBRIC_PRD_CONTRADICTION",
      "path": "/requirements/141/statement",
      "message": "REQ-142 的“注册、签名、激活、确认永远归督导”没有区分执行与授权，与 REQ-72 的 PRD 每版由 operator 确认及 REQ-95/109 的实际签署者规则冲突。",
      "fix": "区分督导发起工具操作、operator 授权或确认、实际签署者及 validator 落账职责，保留各制品既有代签条件。"
    },
    {
      "severity": "P1",
      "code": "E_RUBRIC_PRD_CONTRADICTION",
      "path": "/requirements/141/statement",
      "message": "REQ-142 要 worker 提交已经评审的草稿后再由督导签名，但写入 confirmation 会改变制品字节，按同条及 REQ-129 又必须使报告 stale，正常签署注册路径无法直接完成。",
      "fix": "明确签署、评审、提交与注册的合法顺序，或统一规定签名字段不参与评审内容绑定，并增加完整成功路径验收。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_UNCLARIFIED",
      "path": "/requirements/141/statement",
      "message": "REQ-142 只定义提交的四件套，未说明代码提交与 completed、reviewing、accepted 的关系，因而无法确定 worker 自评审是否就是 REQ-06 的 review 派工。",
      "fix": "写明提交成功对应的事件及任务状态、评审由谁在何时触发，以及自评审报告是否被后续状态链复用。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_UNCLARIFIED",
      "path": "/acceptance/167/criterion",
      "message": "AC-168/c3 以“全部列进移交清单”放行，却没有说明这是 worker 的移交申请还是督导已接收且补齐 owner、到期的债务事实，P2 移交完成点不唯一。",
      "fix": "定义申请、接收和债务落账的完成条件及唯一权威，并分别验收完整移交与漏项、未接收等失败情况。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_UNVERIFIABLE",
      "path": "/acceptance/166/criterion",
      "message": "AC-167/c3 只写“越级”，REQ-142 又未给合法阶段转移条件，来源用架构 worker 提交 PRD 举例实际属于类型不匹配，不能据此实现独立的阶段跳跃判据。",
      "fix": "定义合法阶段及前置事实，明确 milestones/drawing 是分支还是顺序，并给出类型匹配但阶段越级的具体输入与拒绝结果。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_UNCLARIFIED",
      "path": "/requirements/145/statement",
      "message": "REQ-146 未解释 REQ-19 的 worker“≤3 次或 90 分钟”在三层预算中的归属，90 分钟可能被实现成每次执行上限或全部重试累计上限。",
      "fix": "明确次数是否包含首次执行、90 分钟归属、按类型配置与旧上限的优先关系，并用连续重试时间线验收。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_UNCLARIFIED",
      "path": "/requirements/147/statement",
      "message": "REQ-148 同时要求 at、budget 起止与消耗和“不含墙钟”，没有说明时间字段来自哪个事件快照，也未区分禁止读取当前时间与禁止保存时间值。",
      "fix": "明确所有时间及消耗字段的输入来源，将确定性限定为固定事件快照和固定内容下的序列化，并说明收据中的消耗只是派生值。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_CONTRADICTION",
      "path": "/requirements/147/statement",
      "message": "REQ-148 把收据定义为必须机器校验的提交门对象，而 glossary.receipt 仍定义为“不是门禁对象，不做机器校验”，同名术语存在两种合同。",
      "fix": "在 glossary 中明确区分 worker 收据与既有注册或交付凭证，并统一正文、schema 和消费者引用。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_CONTRADICTION",
      "path": "/requirements/136/statement",
      "message": "REQ-137 新增句把 argue 裁决归 M8，但 REQ-139 和 REQ-19 仍规定争议裁决在 M7 实现，与版本记录声称排期另由 MILESTONES 调整不一致。",
      "fix": "统一争议裁决的生效安排，或移除 PRD 中相互冲突的里程碑限定并统一指向已确认计划。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_UNVERIFIABLE",
      "path": "/acceptance/167/criterion",
      "message": "AC-168 没有覆盖 REQ-143 明确要求的提交时 stale 报告拒绝、P0 未清拒绝及 worker 自挂债拒绝，AC-167/c4 仅验证注册时 stale，不能替代提交门验收。",
      "fix": "为这些提交门条件分别增加具名 case 和对应 verify 命令，明确拒绝结果及不得产生成功提交事实。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_UNVERIFIABLE",
      "path": "/acceptance/168/criterion",
      "message": "AC-169/c4 省略了来源 #07 的“同图同版本只一条有效”，REQ-144 也未明确激活绑定的 revision，旧版激活能否放行新版图纸存在歧义。",
      "fix": "定义激活绑定的图纸版本及幂等键，分别验收同版本重复激活、新版本未激活和旧版本激活不可替代。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_MERGE",
      "path": "/requirements/143/statement",
      "message": "REQ-144 把签署前干跑与注册后激活两个可独立验收、不同生命周期的门合在一个 REQ 中，不满足 REQ-78 的原子性要求。",
      "fix": "拆为干跑合同和激活合同，各自分配 AC，并显式声明两者的顺序与适用阶段。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_MERGE",
      "path": "/requirements/148/statement",
      "message": "REQ-149 混合权限边界、自评审触发合同和 RUN10 教学效果证据三个独立目标，且 AC-174 只覆盖权限，没有自评审配置约束或 RUN10 的可执行验收。",
      "fix": "拆分三个目标并分别绑定 AC，明确自评审配置不可被 worker 覆盖，以及 RUN10 撞墙计数口径和证据提交条件。"
    },
    {
      "severity": "P2",
      "code": "E_RUBRIC_PRD_CONTRADICTION",
      "path": "/requirements/5/statement",
      "message": "REQ-06 新增“本文其余条目里的 worker 指代码 worker”把限定扩展到了整份 PRD，与 REQ-140…149 使用 worker 统称四类的语义冲突。",
      "fix": "将限定范围改为本条施工状态链，并在其他条目分别使用明确的类型名称或“四类 worker”统称。"
    }
  ]
}