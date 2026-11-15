静态覆盖成立：6 条 REQ、6 条 AC、36 个 case 均已认领，未混入 DRW-0020 的 REQ/AC；各任务 traced REQ 均有交付物回指。T06 重跑 AC-170/175 不构成认领冲突。三块跨图契约已说明；`package_installed` 可作出图期占位，但只证明模块可发现，必须按 §7 在施工前补成真实依赖。未运行测试。

**P0：无**

P1 | `architecture.wiring[W-03/W-06].negative` | 同一个 PRD case 被绑定成不同拒绝码 | AC-167/c3 明定 `E_STAGE_SKIP`，AC-175/c1 明定 `E_DRAWING_NOT_ACTIVE`，图却要求 `E_FIELD_OUT_OF_RANGE`、`E_CAPABILITY`；“新码未登记”不能改变验收合同 | 登记所需码并保持 AC 原义，或另选真实返回既有码的独立负例。

P1 | `tasks[T03].steps[C-02]`、`tasks[T06].depends_on/deliverables[D-01]` | 激活测试依赖的事件登记被排到了后继任务 | T03 要证明真实写账本、重复激活幂等，但 `drawing.activated` 到依赖 T03 的 T06 才进入闭集和能力表，逐任务验收无法成立 | 将事件登记与激活实现合入 T03，T06 只做回归。

P1 | `architecture.modules`、`tasks[T06].deliverables[D-01]` | 新事件遗漏必经的 payload 形状表交付 | `ledger_core.validate_payload` 首先调用 `ledger_shapes.violations`；未登记形状必拒。图只交付 `ledger_core.py`，`ledger_shapes` 也未登记在 ARCH rev18 模块表中 | 补齐上游模块归属、写权和形状表交付，再证明合法激活事件可写入。

P1 | `tasks[T01].deliverables[D-02].shape` | 要求全失败的 `deferred` 携带“实际组 id” | 全失败没有实际选中组；ARCH §7.1 的 deferred payload 只有派发身份、`tried_groups`、`reason`，图却要求它与 started 都带实际组及摘要 | 分别列出两种 payload，严格消费 DRW-0020 的事件合同。

**P2**

P2 | `architecture.wiring[W-11].negative.error_code/negative_case` | CLI 负例绑错真实拒绝码和字段名 | `ledger_core.payload_report` 将 payload 缺字段统一转为 `E_LEDGER_SCHEMA`，不是 `E_FIELD_MISSING`；合同字段是 `drawing.rev`，不是 `drawing.revision` | 改绑 `E_LEDGER_SCHEMA`，明确构造仅缺 `drawing.rev` 的合法封套夹具。

P2 | `architecture.wiring[W-01/W-13/W-14].negative_case` | 负例不能充分证明所标调用边的拒绝行为 | W-01 把优先级错选缩成配置外组；W-13 的旧版不放行新版发生在 `require_active`，不是 `activate`；W-14 用触发器一致性的正例承载拒绝证明 | 分别增加配置内错选、准确指向派工门的旧版负例，以及明确坏输入和实际拒绝码的门测试。

P2 | `tasks[T05].deliverables[D-01].shape`、`expected[X-01]` | 教学门遗漏首次基线分支 | REQ-152 明定首次以本次复跑为基线，图却把 `previous_run/previous_hits` 列入缺一即拒的材料，会误拒首次 M7 收口 | 显式区分首次与后续里程碑，增加无上轮数据的首次通过用例。

P2 | `tasks[T02].steps[C-02/C-04]`、`deliverables[D-02]` | review type 匹配及收据消费缺少明确验收场景 | 正文要求类型匹配、无收据拒绝、配置摘要一致，但列出的 18 个 case 未明确覆盖这些接缝；仅跑现有 case 可以全部通过而漏掉上述检查 | 补错类型报告、缺收据、摘要不符的提交入口测试，并验证合法输入通过。

P2 | `tasks[T01].must_not[0]`、`deliverables[D-01/D-03]` | “与 REQ-19 同一实现”没有接线与验证安排 | 图只安排新 `channel_probe`，未说明如何消费或参数化现有 `review_channel`，四个 Channels case 也不能排除复制第二套机制 | 指定复用边界，增加评审与 worker 两条路径共用探针实现的证据。

P2 | `tasks[T06].expected[X-02].run`、`steps[C-09]` | 绑定的证据命令不能证明激活事件合同 | `tests/fixtures/audit/waived` 仅含 `review.waived`、`grant.recorded`；其 schema 校验通过不能证明 activated 的形状和 supervisor 权限 | 将断言绑定到 C-10 的明确测试，并补含真实激活事件的正例及越权反例。

**P3**

P3 | `architecture.modules`、正文 §6 | 正文所称“10 个模块”与机器块不符 | 实际只有 9 个，均属于 ARCH rev18 且层匹配；正文还将未声明的 `review_checks` 列为已有 handover 的模块 | 改正数量，明确 `review_checks` 仅为跨图消费，不声称已声明或移交。

结论：fail（P0=0 P1=4 P2=6 P3=1）