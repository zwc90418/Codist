VERDICT: fail  
P0: 0 条  
P1: 6 条  
P2: 3 条

以下为静态审查结果。未修改文件、未跑测试、未调用 Git；14 份已有输出文件的 SHA256 均与 `gates.log` 一致。

## P0

无。

## P1

- [src/codist/review_rubric.py:1305](F:/codist/src/codist/review_rubric.py:1305) — **把产物格式版本误当成图纸契约版本。** `drawing_schema_version` 只取 `@` 后数字；真实注册快照的 `codist/drawing-json@1` 因而被识别为存量图，随后全部阻断项降为 P2。即使原图是 `@7`，缺 AC 等问题也可能得到 `ok=True` — 属于整组门禁误放行 — 必须区分产物 schema 与原图契约，依据可信原图确定版本；版本不可确定时拒绝，不能自动享受存量豁免。

- [src/codist/review_schema.py:440](F:/codist/src/codist/review_schema.py:440) — **递归排序破坏出口优先级与任务顺序。** `_stable_value` 重排全部数组，使合法的 `["conflict_first","arch_amend",…]` 落盘后以 `arch_amend` 开头，再读会违反 `prd_delta` 的首位要求；第四问的任务顺序也被重排 — 合法报告经过序列化后改变判定 — 只排序具有集合语义的字段，保留出口、任务等有序列表，并补序列化往返判定检查。

- [src/codist/review_checks.py:458](F:/codist/src/codist/review_checks.py:458) — **机器事实读取失败被吞成空集合。** `_latest_drawings` 遇坏注册表返回 `[]`、遇坏快照直接跳过；`prd_delta_impact` 对读不到的计划和 ARCH 也采用空值。结果会漏掉真实影响面或 ARCH 入口遗漏候选，与收据声称的“读不到即拒”不符 — 可缩小必须处置的下游范围 — 将读取错误显式传回 service，返回 `E_RUBRIC_FACTS_UNREADABLE`，区分“确实不存在”与“读取失败”。

- [src/codist/review_rubric.py:1345](F:/codist/src/codist/review_rubric.py:1345) — **图纸分层只核层名存在，不核模块所属层。** 现有夹具把 `review_rubric` 归于 `domain`，同时声明了 `service` 层；将图纸该模块改到 `service` 仍会通过。组件归属也未比较 — AC-161/c4 的真实违背 ARCH 场景漏判 — 按模块 id 对照 ARCH 中的 layer/component，补“层名合法但归属错误”的反例。

- [src/codist/review_rubric.py:753](F:/codist/src/codist/review_rubric.py:753) — **畸形 diff 被解释为没有变更。** `diff={"unexpected":1}` 能通过非空对象检查；`removed=[{"id":"REQ-140"}]` 会被静默过滤，绕开三处删除处置 — 输入错误可消除影响面与必需处置 — 严格校验 diff 分段、列表类型及每条 REQ 的形状，错误即拒，不得过滤后继续。

- [src/codist/review_rubric.py:1434](F:/codist/src/codist/review_rubric.py:1434) — **图纸答案判为 `finding` 却不要求对应 finding。** 四问齐全、证据齐全时，把任一问改为 `verdict="finding"`，保持 `findings=[]`、`conclusion="pass"`，仍可通过；PRD baseline 已有的同码绑定检查未应用到图纸 — 已声明的问题可从严重级与债务处理入口消失 — 对四问逐条绑定固定码 finding，并检查答案与 findings 的一致性。

## P2

- [src/codist/review_rubric.py:1021](F:/codist/src/codist/review_rubric.py:1021) — **未真正要求 finding 的 `fundamental:true`。** 固定 fundamental 码本身即可进入 `flagged`；随后只检查 severity。因此删除该布尔字段甚至设为 `false`，仍可通过合法性检查 — 四项强制合同缺一项；但 `fail` 和 P0 约束仍在，因此列 P2 — 显式要求相关 finding 的 `fundamental is True`，补缺失/false 反例。

- [src/codist/review_schema.py:309](F:/codist/src/codist/review_schema.py:309) — **`rubric` 只加入白名单，没有容器形状校验。** 其余字段合法时，`rubric=null`、字符串或数组均可通过 `validate_report` — 不满足本批声明的容器级契约 — 字段出现时必须校验为对象，并对已约定的子容器做类型检查。

- [src/codist/review_rubric.py:56](F:/codist/src/codist/review_rubric.py:56) — **fundamental 码游离于唯一码表。** `E_RUBRIC_ARCH_FUNDAMENTAL` 定义为常量，被正式判定与测试使用，却不在 38 项 `RULES` 中，也没有对应 `fix`；经统一 `finding()` 构造会抛异常 — 码表闭集不完整 — 将它纳入唯一登记表，或统一改用已有登记码，并检查所有题面码均有登记与 fix。

## 逐项核对

1. **题面固定码与证据：部分通过。** 六问、四反模式、四问均有固定 id、码和证据要求；四反模式逐条遍历，macro/micro 独立，`arch_macro` 不顺带判 micro。图纸也检查四问，但存在上述 finding 未绑定和 ARCH 归属漏判。

2. **档位与出口：主路径通过，边界不通过。** `prd_delta_level → review_model.stage` 从账本推导；报告档位仅作核对。影响面读取图纸注册表、计划及 ARCH；`required_exits` 确实拒绝“已开工只改架构”。但读取失败和畸形 diff 会缩小影响面，序列化还会破坏出口顺序。

3. **fundamental：禁止降债成立，完整合同未成立。** 已识别的 fundamental 在 `pass-with-notes` 下会拒绝，P2/P3 即使配合 `fail` 也会拒绝，且要求非空 operator 决策。缺口是没有强制 finding 的 `fundamental:true`。

4. **图纸 N4／AC／存量：部分通过。** `sandbox=False` 不执行 AST 或运行验证；正常图纸输入下 AC 集合来自 `scope.ac_refs`，逐条检查，weak/unverifiable 要求非空替代验证。明确的 `@6` 会记债，但产物 `drawing-json@1` 被错误纳入存量豁免，不能据此认定边界通过。

5. **永久红探针：通过。** 两条均先真实调用，再无条件 `self.fail(RECEIPT)`；失败文案与指定 `expect` 逐字一致。已有输出也显示失败位于该 `self.fail`，没有改成会转绿的回归。

6. **既有测试与语义：历史原样性未能证实。** 四个既有类仍存在，核心断言仍在；静态看 `@1` 可读但不可放行、顶层未登记字段拒绝、coverage 四面必填，以及绑定/stale 判据均保留。**未找到修改前副本，且按要求未用 Git，因此不能断言方法体与断言“原样未改”。**

额外边界：`milestone_to_state` 只调用 L0 覆盖计算，无 subprocess 或收口命令执行；新增判定路径无墙钟调用。未发现把评审码塞入 `codes.py` 或 CLI 另建码表，但有上述 fundamental 漏登记。新增五组的方法名与 AC case 对齐：`PrdBaseline` 为 c1…c4，其余为 c1…c5。