{
  "verdict": "fail",
  "previous_findings": [
    {"item":"P0-a","status":"fixed","evidence":"REQ-172 与 AC-198 c3/c6 明定：无信封且子进程已死时写 dispatch.reconciled，不写 dispatch.ended、不改 DISPATCH_OUTCOMES，只关闭在途状态，attempts 与退避档位保持中断前的值；REQ-08 与 rev39 相同。"},
    {"item":"P0-b","status":"fixed","evidence":"AC-200 c1 将零次限定为 Agent 督导调用和新增评审通道调用，保留首次进入 reviewing 所需的 review.requested，并以哈希相同核验复用轮内同一份 @2 报告。"},
    {"item":"P1-a","status":"fixed","evidence":"AC-206 c3 要求新旧接口读取同一条 supervisor.handover，旧视图的 from/to/reason 逐项等于写入的 from_session/to_session/reason，并保留循环不中断和旧 epoch 被拒断言。"},
    {"item":"P1-b","status":"fixed","evidence":"AC-204 c2 分开两套夹具：普通阶段删缓存重建 L1–L3 且不加载 L4；stage=close 时用同一事件流和受管债务快照重建 L1–L4，逐层比对并核对 L4 债务条目与 seq。"},
    {"item":"P1-c","status":"fixed","evidence":"AC-200 c2 要求在途任务收到 affects_current=true 的风险 note 后暂停该分支、生成 wake_packet.json 并让 supervisor wait 立即返回，同时断言无关 note 不触发。"},
    {"item":"P1-d","status":"partially-fixed","evidence":"REQ-179 已规定同轮双证据只计一次、介入后从零重算，AC-205 c3/c5 也覆盖了重置及下一独立失败轮才达 K=2 的序列，但未定义两种证据凭哪个稳定键判为同一轮。"},
    {"item":"rev40 遗留 P2：coverage #13","status":"partially-fixed","evidence":"coverage.json 的 #13 已为 claims 迁移和抽模块列出承接处，但「治理税」只指向事件与错误码，未交代源锚点决策 7 明列的 docs/capability-baseline.json 重冻。"}
  ],
  "findings": [
    {"severity":"P1","path":"/requirements/178/statement","message":"review.received 带 review_id、dispatch_id，终态信封按 run_id 标识；REQ-179 和 AC-205 c5 直接称二者为「同一修轮」，没有给出可据以关联或区分两轮的去重键。","fix":"明确两种证据如何映射到同一个稳定修轮键，并让 AC-205 c5 用同键双证据和异键的下一失败轮断言计数依次为 1、2。"},
    {"severity":"P2","path":"/anchors/codist~12026-11-24-m9-supervisor#13/reason","message":"coverage.json 的 #13 理由仍未指出决策 7 中能力基线重冻由何处承接。","fix":"保留 out_of_scope 判定，在理由中补上 docs/capability-baseline.json 重冻对应的施工任务或处置记录。"}
  ],
  "notes": [
    "零改动核对通过：以 rev39 快照的 machine 为基线，前 171 条 REQ、前 197 条 AC 逐项相同；除 revision、REQ-172…181、AC-198…207 外，其余机器字段均相同，包括 confirmation。",
    "AC-198…207 共 10 条、46 个 cN；逐条与 verify.cases 的 id 核对，集合和顺序均相同，无重复。",
    "对照所列 16 条既有 REQ，未发现新引入的直接冲突。ledger_shapes.py 的 DISPATCH_OUTCOMES 为 returned/timeout/error；ledger_view.py 的 _dispatches 仅在找到 ended 时加入 finished，并以 len(finished) 返回尝试数；flow_model.py 仍以 review.requested 驱动 completed → reviewing。",
    "rev40 的四个未清项中，REQ-172、REQ-174、REQ-180 分别由 P0-a、P0-b、P1-a 关闭；coverage #13 单列，不计入六项修复分母。本次仅静态复审，未跑测试、未写文件或 Git。"
  ]
}
VERDICT: fail P0=0 P1=1 P2=1 FIXED=5/6