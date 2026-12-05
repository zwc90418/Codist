结论：**fail，暂不注册 rev40。** 上轮 22 条发现中，18 条已修复、2 条部分修复、2 条未修复。零改动检查通过，10 条 AC 的 44 个 `cN` 与 case ID 也逐一相同。仍有两处阻断：同一条中断事件按 REQ-08 和 REQ-172 会算出不同预算；AC-200 又禁止了进入 `reviewing` 所需的事件。以下是只读静态复审，未改文件、未跑测试、未写 Git。

```json
{
  "verdict": "fail",
  "previous_findings": [
    {"path":"/requirements/171/statement","status":"not-fixed","evidence":"REQ-172 仍要求补 dispatch.ended 后「不计attempts与连续失败退避」，而未改动的 REQ-08 明定「attempts 数本轮 dispatch.ended」且「ended 非 ok 与 deferred 合并计数」。"},
    {"path":"/acceptance/199/criterion","status":"fixed","evidence":"AC-200 c1 已改为「一个 tick 内识别 .done.json 并推进首个合法动作，验收与派工分 tick 依序」。"},
    {"path":"/requirements/173/statement","status":"partially-fixed","evidence":"REQ-174 已写「沿completed→reviewing→accepted推进」，但 AC-200 c1 同时要求「事件序列含 reviewing 且无新的 review.requested」，正常首次流转无法同时满足。"},
    {"path":"/requirements/177/statement","status":"fixed","evidence":"REQ-178 明定「按REQ-38执笔已授权repair改图为唯一例外，受冻结字段、改图预算与capability_ref约束」，AC-204 c5 也验收正常放行和触限拒绝。"},
    {"path":"/requirements/177/statement","status":"fixed","evidence":"REQ-178 将机器检查限于「只核授权串」及「与账本一致」，明确「范围/有效期归纪律与审计，不增机器强检」。"},
    {"path":"/requirements/171/statement","status":"fixed","evidence":"REQ-172 已区分「信封完整」「无信封进程死」和「进程仍活不结算不重派」，AC-198 c4 单列存活分支。"},
    {"path":"/acceptance/197/verify/cases","status":"fixed","evidence":"AC-198 c5 明列「空转 tick 零账本写入、心跳 ≥5 秒节流、ops.jsonl 超限轮转且 logs --tail/--since/--level 过滤准确」，并有同号遥测 case。"},
    {"path":"/acceptance/198/verify/cases","status":"fixed","evidence":"AC-199 c4 及同号 case 同时覆盖「有范围匹配的阶段代签委派时从已注册 PRD 自动推进至施工」和缺委派时停于 BLOCK_CONFIRM_REQUIRED。"},
    {"path":"/requirements/172/statement","status":"fixed","evidence":"REQ-173 已写「队列耗尽且覆全里程碑REQ才进stage=close交REQ-169产L4唤收口，未覆全仅停机待命」，AC-199 c5 对应两条路径。"},
    {"path":"/acceptance/199/verify/cases","status":"fixed","evidence":"AC-200 c3 及同号 case 已覆盖「Push 投递成功、Push 失败不阻塞循环而退回 Pull 并记 ops.jsonl，以及非 DSH 宿主不尝试 Push」。"},
    {"path":"/acceptance/200/criterion","status":"fixed","evidence":"AC-201 c3 从 dispatch.requested 核对路径与 sha256，c4、c5 分别要求「注入非法三轴时机器拒派」和「注入被削弱的禁写集时机器拒派」。"},
    {"path":"/requirements/175/statement","status":"fixed","evidence":"REQ-176 明定「worker_type轴（键requirements/arch/management/code，独立于REQ-141的stage轴）」，AC-202 c1 用同一 management 跨 milestones/drawing 验证。"},
    {"path":"/acceptance/201/verify/cases","status":"fixed","evidence":"AC-202 c3 及同号 case 覆盖「只过宽限未到 timeout_s、只到 timeout_s 未过宽限、两者均满足且无人响应」，仅最后一种回收。"},
    {"path":"/acceptance/202/criterion","status":"fixed","evidence":"AC-203 c1 纳入 stage=close 并要求「在途轮未收尾前无文件」，c2 要求生成递增新文件，c4 要求 worker 写简报目录被拒。"},
    {"path":"/requirements/177/statement","status":"fixed","evidence":"REQ-178 列明「删/推翻ADR、删层或既有层间边、增删technology」，AC-204 c5 以「如新增 ADR」作为邻近放行例。"},
    {"path":"/acceptance/203/verify/cases","status":"fixed","evidence":"AC-204 现在将「从账本重建 L1–L4 视图」「冒充评审验收」「督导越权修改业务文件或测试」分别配给 c2、c3、c4，不再用代签正例代替裁决用例。"},
    {"path":"/requirements/178/statement","status":"fixed","evidence":"REQ-179 明定「仅task.accepted或督导介入归零（中间收敛未accepted不重置）」，AC-205 c1 用间隔序列区分累计与连续，c3、c4 分验介入后重算与改图预算停机。"},
    {"path":"/requirements/179/statement","status":"partially-fixed","evidence":"REQ-180 已区分「交接循环换session_id」与「租约epoch+1」，但 AC-206 c3 的旧消费者断言仍只是「可读前任判断记录」，不证明能按旧字段读出本次交接双方。"},
    {"path":"/acceptance/205/verify/cases","status":"fixed","evidence":"AC-206 c2 要求「混绑第二个项目被拒且原项目租约不变并留痕」，c4 区分仅传 --takeover 的拒绝与带用户授权的成功接管。"},
    {"path":"/requirements/180/statement","status":"fixed","evidence":"REQ-181 明定「排除无已激活图纸 current 任务身份的计划外代码写；独占不授权，已排空无写权仍拒派」，AC-207 c4 单列拒派例。"},
    {"path":"/acceptance/206/criterion","status":"fixed","evidence":"AC-207 c3 已延伸到「临时任务结束后确认前主队列不动、确认后只恢复原图与下一合法任务一次」。"},
    {"path":"/requirements","status":"not-fixed","evidence":"本项证据在当前 coverage.json 而非 PRD 正文：#13 的理由仍是「逐条落在 #03/#04/#06/#08/#09 与 REQ-172…REQ-181 的正文里」，没有给 claims 迁移、抽模块与基线重冻指明承接处。"}
  ],
  "findings": [
    {"severity":"P0","path":"/requirements/171/statement","message":"REQ-172 与 AC-198 c3 要求一条非 ok 的 dispatch.ended 既结清在途又不计数，与 REQ-08 直接相反；而 ledger_shapes.py 的 outcome 闭集也不含 supervisor_interrupted，并非只加 fold 分支即可。","fix":"若保持 REQ-08 不变，须为系统中断定义不同于普通 ended 的合法结清事实及回放规则；若坚持使用 ended，则须显式修订 REQ-08、版本化事件契约并验收新旧回放。"},
    {"severity":"P0","path":"/acceptance/199/criterion","message":"AC-200 c1 禁止新的 review.requested，但 flow_model.py 将该事件定义为 completed → reviewing 的转换依据；已有轮内 @2 报告并不能代替这次状态转换。","fix":"把零次断言施加于新增评审通道调用和 Agent 督导调用，保留首次进入 reviewing 所需的账本事件，并断言复用的是同一份 @2 报告。"},
    {"severity":"P1","path":"/acceptance/205/criterion","message":"AC-206 c3 验新键齐全、又验旧消费者能读前任判断，却没让旧消费者读取同一条新 handover；即使它完全读不到交接双方，此 case 也可满足。","fix":"用同一条温交接事件分别走新旧读取接口，断言旧视图的 from、to、reason 等于所写的 from_session、to_session、reason，同时保留循环不停和旧 epoch 失效断言。"},
    {"severity":"P1","path":"/acceptance/203/criterion","message":"AC-204 c2 未限定 stage，也未纳入受管债务表，却要求裁决后「从账本重建 L1–L4」；这不能证明 REQ-164/169 的真实投影，尤其是仅在 close 加载且含受管债务的 L4。","fix":"分别用普通阶段和含受管债务的 close 夹具，断言前者不加载 L4，后者用同一事件与债务快照删缓存重建并逐层比对。"},
    {"severity":"P1","path":"/acceptance/199/verify/cases","message":"AC-200 c2 只给三种终态生成唤醒包，遗漏 REQ-174 明列的风险 note；即使完全忽略 affects_current=true 的风险 note，现有四个 case 仍可满足。","fix":"加入在途任务收到相关风险 note 的用例，断言该分支暂停、生成对应 wake_packet 且 wait 返回，并以无关 note 作对照。"},
    {"severity":"P1","path":"/requirements/178/statement","message":"REQ-179 列了两种计数依据，却没规定同一修轮既有含 P0/P1 的 review.received 又以 max_rounds_reached 收尾时算一次还是两次，默认 K=2 时会直接改变是否熔断。","fix":"明确未收敛的计数单位和去重键，并给 AC-205 加入同轮两种证据只计一次、下一独立失败轮才达 K 的序列。"},
    {"severity":"P2","path":"/requirements","message":"原发现对应的 coverage.json #13 理由仍将八项决策全部归入十条新 REQ 正文，和实际承接范围不符。","fix":"保留 #13 的 out_of_scope 判定，只改理由，分别指向产品条款、施工任务、基线或流程记录。"}
  ],
  "notes": [
    "零改动成立：rev39 的 Markdown 机器块与注册快照 machine 相同；rev40 仍为 181 REQ、207 AC，前 171 REQ、前 197 AC 及其余顶层字段逐项相同。机器块外仅新增一行 rev40 版本记录。",
    "AC-198…207 的 criterion 与 verify.cases 不仅 ID 集合相同，顺序也相同，无重复，共 44 项。所指的 10 个 tests.test_supervisor_* 模块尚未落地；沿用上轮口径，fixed 指 PRD 已补足相应判据，不表示测试已通过。",
    "注册前另有签署前置：按本轮零改动范围，confirmation 原样保留，authorization 仍指向 #PRD39。静态重算的 rev40 正文摘要为 8b09165e408dd6a6d6b6b702536089dccffc628edec3f9c894741388791b2636，与存留的 rev39 摘要 e4c9f1cd38718b8a1c97c61ccd9ba45e7edf6cf217e21fad76a7190ec45f972e 不同；不得用旧确认注册，须在修订定稿后取得当版确认。此项不计作越界改动。"
  ]
}
```

VERDICT: fail P0=2 P1=4 P2=1 FIXED=18/22