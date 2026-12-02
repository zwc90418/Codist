## 结论
**rejected**。固定行限下，首轮的 `400→801` 和显式 `M10A→M10B` 都已被挡住；但单次授权仍可重复使用，省略里程碑也没有把消费限制在继承的里程碑内。

## 上一轮四条
- P0-1: **未关**。`src/codist/arch_headroom.py:46`、`src/codist/arch_ratchet.py:248` 确保写小 `from` 不会放大上限：`from ≤ 锚点`，且实测必须 `≤ to`。但核准依据仍是自报 `from`，不是分配前实测。例：历史锚 700、分配前已缩至 450、行限 400；自报 `700→900` 可放行，而按分配前实测算上限是 650。`src/codist/arch_ratchet.py:282` 只读取检查时的源码。应在分配时绑定可复核的实测值和生效行限。
- P0-2: **未关**。`src/codist/ledger_core.py:235` 已拒绝显式错配；但省略时虽返回授权范围，`src/codist/arch_headroom.py:148` 随后只使用其中的 `single_grant`，没有把继承的 `milestone` 与本次消费上下文核对。只要授权尚未到期或撤销，同一文件到了 M10B 仍可吃到 M10A 的额度。应在回放时对照可信的里程碑上下文。
- P1-3: **未关**。不存在、错类型的引用已在锁内拒绝，历史坏引用也不再截断旧额度（`src/codist/ledger_store.py:326`、`src/codist/arch_headroom.py:145`）。但追加只保证授权 **seq 在前**，不保证授权在分配时已经发生；`tests/test_m10_ratchet_engine.py:187` 明确写入这种倒签分配，只有回放才拒绝。应在锁内用同一个分配时间戳校验 `grant.at ≤ allocation.at`，不必把到期、撤销判断搬进 IO 层。
- P1-4: **已关**。`tests/test_arch_schema_versions.py:150` 仍精确断言 45 类；`tests/test_ledger_core_closure.py:159` 显式扣除 `ratchet.allocated` 后仍与历史集合判等，两条断言均未弱化。

## 新发现
- [P0] `src/codist/arch_headroom.py:132` — `single_grant` **确实只来自授权**，分配形状也不允许自报该字段（`src/codist/ledger_shapes.py:285`）。漏洞是一次授权能用多次：A、B 两个文件各写 `400→800`，引用同一个 `single_grant=true` 的 `grant_seq`，两个文件分别回放都会通过。双方均省略里程碑时，无范围的**常设**授权逐文件分配默认额度，本身不违反 REQ-184；把一次特批重复用于多个超半额分配才是越权。应把特批绑定到唯一分配，追加和回放都核对。
- [P1] `src/codist/arch_headroom.py:152` — 已经超限的分配可随配置变化自行转绿。`tests/test_m10_ratchet_engine.py:254` 明确断言：同一条 `400→601` 在 `L=400` 时无效，只把回放行限改为 401 就通过，没有新分配。应区分“分配时是否获批”和“现在是否仍可用”，不能用今天的配置追认昨天未获批的额度。
- [P1] `src/codist/arch_headroom.py:153` — 倒序查找在检查锚点前就返回。锚点 400、实测 550，旧额度 `400→600` 有效；追加 `500→650` 后，新项单看算术合格，却不覆盖锚点。`src/codist/arch_ratchet.py:249` 将文件判红，也不再尝试旧项。应在选取候选时跳过 `from > 锚点` 的分配；不要一并跳过 `to < 实测` 的合法新额度，否则会绕过有意收紧的额度。
- [P2] `src/codist/arch_headroom.py:113` — `kind` 和显式里程碑匹配确实共用 `ratchet_grant_scope`，不是两份相似实现；但图纸指定的 `allocation_valid` 已不是生产门的入口。对有效常设授权下的 `400→801`，该函数可返回真，实际门却拒绝（`src/codist/arch_headroom.py:152`）。应区分“授权仍有效”和“分配有效”，让公开判据与生产回放复用后者。

## 本轮没验的
仅静态复核 DRW-0049 rev3 / T01 与 PRD rev51 的 REQ-184、AC-210。未运行测试套件，未改文件；未验 T02 配置接线、T03 集成验收或真实账本状态。