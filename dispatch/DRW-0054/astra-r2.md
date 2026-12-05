**P0：无。**

**P1：三项阻塞。**

1. **T01 的合法重派到不了 `_launch`。** `dispatch/DRW-0054/draft/DRAW-0054.md:7` 限定“仅在原发射点”透传目标，但同图 `:67` 要求 `next=done` 和已进入下一里程碑时都能重派。`src/codist/supervisor_wake.py:143` 在 `close` 直接发收口包，在其他非 `dispatch` 阶段直接返回；即使进入 `dispatch`，`:146` 比对的也是普通路由图，不一定是仍有效的旧图活动 pin。**修法：**在阶段分流前，用已验证的活动 pin、`active_contract` 和 `current_task` 识别显式重派候选，再经过原有在飞、终态、熔断、lease、`judge_redispatch` 和收敛守卫。把判定放入已有且有额度的模块，`supervisor_wake` 只替换分流与传参；两种场景均须断言精确目标只启动一次，无匹配不得派出下一里程碑的普通任务。
2. **T02 承诺的“扫描失败零探针、零派工事件”没有对应调用点。** `dispatch/DRW-0054/draft/DRAW-0054.md:445` 作此承诺，但 `src/codist/worker.py:293` 已在 `_prepare` 探通道，首次 `_snapshot` 到 `src/codist/worker.py:369` 才执行；常驻路径此时已在 `src/codist/supervisor_wake.py:387` 写入 `requested/started`。**修法：**在 `_prepare` 的 `doctor.preflight` 通过后、选组探针前增加受保护树可枚举性检查，保留执行前后的指纹扫描。用同一个不可读 `dispatch/**/channel-*` 分别验证 CLI 和常驻入口：内层返回 `BLOCK_WORKER_DENYLIST` 并带路径，探针、启动和新增派工事件均为零。不要用普通预检的 `E_FIELD_OUT_OF_RANGE` 代替扫描拒绝码。
3. **机器接线没有证明两个新增行为。** `dispatch/DRW-0054/draft/DRAW-0054.md:830` 的 W-02 止于 `validated_prepare`；W-03 从另一入口 EP-01 起步，实际 CLI 走 `src/codist/worker.py:415` 的 `_prepare`，不经过常驻的 `worker.prepare`。`:875` 的 W-05 正例用 `fake`，在 `src/codist/channel_adapter.py:281` 就返回，未到 `:286` 创建 spool；负例断言的 `E_FIELD_OUT_OF_RANGE` 确是真码，但发生在创建前，也未经过 worker 扫描。**修法：**保留 W-01 的无绑定包拒绝、W-02 的提示词偏离拒绝、W-03 的参数互斥、W-04 的预检拒绝作为各自回归；把 T01/C-01 正反例绑定到“包装器 → 注入的 `worker.prepare` → 既有判据”这条边，把 T02/C-01 的非 `fake` 适配器配假 runner 正例绑定到 W-05，扫描负例单列并断言原码。不能只在 `negative_case` 文字里补接线。

**P2：一项。** `dispatch/DRW-0054/draft/DRAW-0054.md:15` 要迁走瞬态目录、保留持久日志，但现有消费者 `tests/test_m10_preflight.py:510` 固定读取 `channel-*/stdout.log`，该测试文件又被声明为只读。**修法：**明确持久日志的相对路径：若保留兼容布局，须证明仓内子目录只存可枚举日志，不承载临时 spool；若改成平铺文件，把该测试纳入 T02 精确写集，与 `_execute` 的实时 drain 同步更新。

**P3：无。**

**已核通过：**候选 `drawing_hash` 重算与送审值一致；PRD rev51、ARCH rev56 的哈希与注册事件一致。AC-216 五条、AC-218 三条的完整用例命令逐字一致，`scope.req_refs` 与两任务 `traces.ac_refs` 均齐。按当前声明图，五个 authority 均有 `to` 消费，三个 EP 的 `resolution_by: []` 与各自同任务可达链一致；这不弥补 P1 的漏边。实测基线为 `398/400`、`399/400`、`457/657`、`450/650`，声明写集未超硬顶，未新增 ARCH 模块。未见放宽 `dispatch/**` 白名单、把 `propose_pending` 当成功或更改事件与队列 schema。本次只读，未跑测试、未写账本；清单生产者和暂停恢复不计缺陷。

**暂不受理（阻塞项：T01 重派在阶段分流处不可达；T02 扫描晚于探针和派工事件；机器接线未证明常驻透传与真实 spool 创建）。**