**结论：fail。** rev39 的“既有条款零改动”成立：以 rev38 注册快照逐项比较，原 171 条 REQ、197 条 AC 及声明不变的顶层字段均相同。但**文本未改不等于契约无冲突**：按新条款验收，会在中断计数、单 tick 推进、验收状态链及督导权限上违反既有条款。另有明确写入 `criterion`、却没有对应 case 的判据。以下均为只读静态评审，未运行测试。

```json
{
  "verdict": "fail",
  "findings": [
    {"severity":"P0","path":"/requirements/171/statement","message":"REQ-172 要求无信封的中断派发不扣尝试预算，但 REQ-08 规定 attempts 数 dispatch.ended、非 ok 的 ended 计入连续失败，按现有 fold 回放不能得到新条款要求的结果。","fix":"明确中断如何用已注册事件结清，以及 fold 如何分别计算 attempts 和退避；若必须改变 ended 语义，就显式修订对应契约并验收历史回放。"},
    {"severity":"P0","path":"/acceptance/199/criterion","message":"AC-200 c1 要求一个 tick 内完成验收并派下一任务，而 REQ-08 和 AC-13 明定一个 tick 最多推进一个动作。","fix":"改为一个 tick 内识别信封并推进首个合法动作，后续 tick 依序验收、派工，全程断言 Agent 督导调用为零。"},
    {"severity":"P0","path":"/requirements/173/statement","message":"REQ-174 将绿灯路径写成 task.completed 直达 task.accepted，跳过 REQ-142 明定的 reviewing 状态；不另派评审并不等于可以跳过状态。","fix":"复用轮内已有的有效报告，沿既有 reviewing → accepted 状态链推进，并用事件序列证明没有新增评审调用。"},
    {"severity":"P0","path":"/requirements/177/statement","message":"REQ-178 一律禁止督导写制品正文，但 REQ-38 明定 repair 的图纸 md 由督导改，而 REQ-179 仍提供原图 amend 路径。","fix":"明确已授权 repair 图纸修订是否为例外，并验收其冻结字段和预算限制；若改由其他角色执笔，则同步修订 REQ-38。"},
    {"severity":"P0","path":"/requirements/177/statement","message":"REQ-178 要求校验器硬拦无当次授权的 PRD 注册或重签，而 REQ-72 的既有授权条款明确写着“不设机器强制校验”。","fix":"明确操作员逐版确认、代理签署和机器校验分别约束什么，并统一新旧条款对同一次无授权代签的预期结果。"},
    {"severity":"P1","path":"/requirements/171/statement","message":"REQ-172 将“无终态”直接作为补中断条件，漏掉来源 #02 的“子进程已消亡”；仅督导崩溃而 worker 仍在运行时也会被判为中断。","fix":"区分有完整信封、无信封且进程已死、无信封但进程仍活三种情况，给最后一种加不结算也不重复派工的用例。"},
    {"severity":"P1","path":"/acceptance/197/verify/cases","message":"AC-198 的三个 case 分别验证排他锁、有信封恢复、无信封恢复，没有对应 criterion c3 的空转零账本写入、日志轮转及过滤。","fix":"用注入时钟和小日志上限验证空转前后账本不变、心跳节流、轮转边界及 tail/since/level 结果。"},
    {"severity":"P1","path":"/acceptance/198/verify/cases","message":"AC-199 明列 c4“有委派推进、无委派停机”，但 cases 只有队列顺序、依赖倒置、repair 弹栈三项。","fix":"补有范围匹配的阶段委派与缺少该阶段委派两条路径，分别断言抵达施工和在确认门前停于 BLOCK_CONFIRM_REQUIRED。"},
    {"severity":"P1","path":"/requirements/172/statement","message":"来源 #03 区分“队列跑空”和“队列跑空且覆盖里程碑全部 REQ”，只有后者自动进入 stage=close；REQ-173 没有规定如何触发这个向 REQ-169 的交接。","fix":"补覆盖完整与不完整两条队列耗尽路径，断言仅前者进入 stage=close、生成 L4 并唤醒收口。"},
    {"severity":"P1","path":"/acceptance/199/verify/cases","message":"AC-200 只验收绿灯直通、三种异常的 Pull 唤醒和静默换道，即使完全不实现 REQ-174 要求的 DSH Push 及失败回退也可满足这些判据。","fix":"用假 DSH 分别验收推送成功、推送失败转 Pull 并记 ops.jsonl，以及非 DSH 宿主不尝试 Push。"},
    {"severity":"P1","path":"/acceptance/200/criterion","message":"AC-201 的图纸哈希不变和定制提示词已记录，都不能证明 REQ-175 要求机器拒绝非法三轴或被削弱的禁写集。","fix":"为非常规派工分别注入非法三轴和被削弱的禁写集，断言拒派；正例则从 dispatch.requested 核对实际提示词路径和内容哈希。"},
    {"severity":"P1","path":"/requirements/175/statement","message":"REQ-176 写“四类 stage”却未列值，而来源 #06 列的是 requirements/arch/management/code；REQ-141 已把 worker_type 和 stage 定义为独立轴。","fix":"明确 task_budget_s 覆盖项的键属于哪根轴，列出合法键，并测试同一 worker_type 在两个 stage 下的配置解析。"},
    {"severity":"P1","path":"/acceptance/201/verify/cases","message":"AC-202 只覆盖有督导响应的 kill/extend，未验证 REQ-176 的失联安全垫，因而无法排除仅过宽限期就提前杀进程。","fix":"用假时钟分别覆盖只过宽限、只到 timeout_s、两者均满足且无人响应三种情况，断言仅最后一种按失联兜底回收。"},
    {"severity":"P1","path":"/acceptance/202/criterion","message":"AC-203 只列三类触发，漏了 REQ-177 的 stage=close，且“不覆盖前次”不足以证明生成 -NN 新文件、在途轮已收尾或 worker 不能改简报。","fix":"增加 stage=close 用例，断言收尾前无文件、收尾后生成指定文件名和必需正文，并验证 worker 写该目录被拒。"},
    {"severity":"P1","path":"/requirements/177/statement","message":"REQ-178 和 AC-204 都只称“ARCH 四类根基变更”，没有把来源 #08 中决定拒签与放行的四类差集写进权威判据。","fix":"在机器块列出删除 ADR、推翻 ADR、删除层或既有层间边、增删 technology，并以新增 ADR 等邻近放行例验证边界。"},
    {"severity":"P1","path":"/acceptance/203/verify/cases","message":"AC-204 的 c2 命令只指向授权 PRD 代签正例，不对应 criterion c2 的裁决三层落账与 L1–L4 派生一致；c3 也没有对应越权改业务文件的用例。","fix":"保留代签正例，另设裁决后从账本重建四层视图的 case，并把冒充评审与越权写业务文件分开验收。"},
    {"severity":"P1","path":"/requirements/178/statement","message":"REQ-179 按“累计”未收敛达 K 熔断，AC-205 c1 却按“连续”K 次验收，且修复介入后的计数起点没有定义。","fix":"指定计数事件、重置条件和介入后的阈值，用含一次收敛的间隔序列区分累计与连续，并单测 BLOCK_AMEND_BUDGET 停机。"},
    {"severity":"P1","path":"/requirements/179/statement","message":"REQ-180 把 handover 负载列为 from_session/to_session，而 REQ-11、AC-45 要求 from/to/reason；也未说明 AC-17 的“只改 session_id”与仓外租约 epoch+1 分属哪层。","fix":"指定唯一事件字段或兼容映射，区分循环状态与租约状态，用同一次交接证明旧消费者能读前任记录、循环不停且旧 epoch 失效。"},
    {"severity":"P1","path":"/acceptance/205/verify/cases","message":"AC-206 覆盖角色、旧 epoch 和温冷交接，但没有验证 REQ-180 的同一会话不得混绑两个项目，也没有区分用户授权接管与仅传 --takeover。","fix":"增加同一 session 绑定第二项目及未经授权冷接管的拒绝例，并核对原租约不变、拒绝留痕。"},
    {"severity":"P1","path":"/requirements/180/statement","message":"REQ-181 将排空并取得独占作为临时写任务的派发前提，却未说明计划外代码写任务如何满足 REQ-140、REQ-149 的已激活图纸 current 写权；独占只能防并发，不能授予写权。","fix":"规定临时代码写任务如何取得合法任务身份或明确排除这类写入，并验收“已排空但无任务写权”仍拒派。"},
    {"severity":"P1","path":"/acceptance/206/criterion","message":"AC-207 c3 到临时写任务安全执行即结束，不能证明 REQ-181 的主图纸队列恢复，也未体现来源 #11 的恢复确认。","fix":"延长用例至临时任务结束，断言确认前主队列不动，确认后只恢复原图及下一合法任务一次。"},
    {"severity":"P2","path":"/requirements","message":"coverage.json 的 #13 可归为决策记录，但理由声称八项“逐条落在”新 REQ 正文中；其中 claims 机械迁移、零行为抽模块和基线重冻并未写在这十条中。","fix":"保留非独立需求判定，改为逐项指明由产品 REQ、架构、施工任务或流程记录中的哪一项承接。"}
  ],
  "notes": [
    "rev38 → rev39：requirements 171→181、acceptance 197→207，两段旧数组前缀逐项相等；schema、prd_id、title、goal、out_of_scope、undecided、constraints、glossary 均未变。除追加外，文件还增加版本记录并更新 revision、confirmation；不属于改动旧条款。",
    "REQ-172…181 的 source_refs 与真实 #02…#11 标题及 coverage.target 逐一双向匹配，无错指。#01 的明确排除、#12 的映射说明可不另立 REQ；#12 描述的原地细化不是实际 diff，实际采用追加。#13 的问题是理由失实，不是锚点不存在。",
    "未见 tests.test_supervisor_* 模块名明显拼错或偏离主题；未将未来测试模块不可达的 E_AC_UNREACHABLE 计为缺陷。上述 case 缺口指已写出的验收命令与判据不对应，不是对未来测试实现的猜测。"
  ],
  "reviewed_scope": {
    "requirements": ["REQ-172","REQ-173","REQ-174","REQ-175","REQ-176","REQ-177","REQ-178","REQ-179","REQ-180","REQ-181"],
    "acceptance": ["AC-198","AC-199","AC-200","AC-201","AC-202","AC-203","AC-204","AC-205","AC-206","AC-207"]
  }
}
```

VERDICT: fail P0=5 P1=16 P2=1