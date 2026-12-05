**r1 不通过：P0=1 P1=5 P2=3 P3=0。** 阻塞原因不是 T0 未注册，而是有修改或删除的需求新对仍能绕过 `@2` 强门。以下结论来自只读核查；未改文件、未写 Git、未重跑全量套件。

**P0｜强门可绕过**
- `src/codist/arch_impact.py:935`：四点位只在记录**已经是** `@2` 时验锥，不判断当前新对是否**必须是** `@2`。生产入口 `src/codist/impact.py:607` 仍能经 `src/codist/arch_impact.py:201` 写新 `@1`；缺记录时也只是按 `major` 处理，仍可能被授权放行。最小修法：在四点位进入通道和授权判定**之前**，对有修改/删除的适用新对强制验 `@2`，缺合规记录返回 `E_IMPACT_HOLD`；封住实际写入口的新 `@1`，保留历史读取，不把门移到 `prd/arch register`。回归须走旧 CLI，并带有效授权测四点位。

**P1｜计算与验收**
1. **只核清单成员，不核清单完整性。** `src/codist/impact_cone.py:144` 只要求当前 PRD/ARCH 在列；`src/codist/impact_cone.py:42` 允许单一版本同时充当基线和当前版。因此只列当前对、重算空锥，也能得到自洽的 `complete`。最小修法：绑定权威上一对和记录时账本位置，按该位置核对两对输入及当时全部最新图纸；后续事件不参与。补删基线、删一张图后重新计算哈希仍被拒的用例。
2. **旧图认领和仅在 `scope` 的认领会丢。** `src/codist/impact_cone_inputs.py:119` 只装每图最新版，`src/codist/impact_cone.py:74` 又按图号压成一份；`src/codist/impact_cone_inputs.py:76` 优先返回的注册 JSON 本身不含 `scope`（`src/codist/drawing_registry.py:500`）。最小修法：按钉住的版本和哈希取含 `scope` 的正文，对旧、新认领取并集。`tests/test_impact_cone.py:443` 的删除用例没有让旧图升版摘掉认领，须补这个反例及仅 `scope` 认领的反例。
3. **二阶闭包提前结束。** `src/codist/impact_cone.py:105` 先跑反向闭包，`:111` 才加入同组件模块，不再追踪其消费者。当前记录已有实例：`plan` 在二阶模块中，已钉图纸的 `DRW-0001/T06` 消费 `plan#main`，却不在一阶或二阶任务中。最小修法：把同组件扩展放进同一闭包迭代；用只靠这条边可达的任务断言结果，再更新 T0 记录及答复。
4. **四点位重算仍受工作区图纸影响。** `src/codist/arch_impact.py:933` 的证据复核最终在 `src/codist/arch_impact.py:612` 读取当前 `drawings_index(root)`。模块删除或换层时，后来新增或升版的图能改变 `diff.drawings.affected`，造成 `impact_cone check` 通过而四点位拒绝。最小修法：`@2` 的该项复核也使用钉住的图纸索引；扩展 `tests/test_impact_cone.py:414`，同时断言四点位结果不变。
5. **`record --write` 成功不代表记录可被四点位消费。** `src/codist/impact_cone.py:243` 固定写空的受影响图，`:303` 固定写空里程碑，`:310` 只验锥。只要 ARCH diff 有段落变化，就会被 `src/codist/arch_impact.py:570` 拒绝。最小修法：按钉住的图计算受影响项，允许填写必需里程碑，写前执行与消费者一致的记录及证据校验；正例以写出后能被 `level_state` 无错误读取为准。

**P2｜写入与证据**
1. `src/codist/impact_cone.py:305` 固定 `revision=1`，再次执行 `record --write` 会覆盖同对首条记录。最小修法：同内容幂等，不同内容拒绝覆盖或写下一修订；保留 T0 一次性原地升级例外。
2. `tests/test_impact_cone.py:298` 从被测记录自己的 `inputs` 生成临时图纸账本，漏一张图时，夹具也会跟着漏。最小修法：从独立的真实账本截面构造期望图纸集合，再与记录比较。临时根的 0 是夹具结果，不是伪造真实仓通过。
3. `dispatch/M7B/T3/draft-report.md:8` 漏列一项可明确归属 T3 的全量失败：`dispatch/M7B/T3/run/03-unittest-discover.out:631` 是 `423 != 402`，差额正是 T3 新增的 21 个 CLI 能力。最小修法：单列归因并申请同步 `tests/test_capability_claim_binding.py:57` 的计数与认领验收；不要记到 T0/T1/T2。

**已核实**
- T0 的 `@1` 与现有 `@2` 是同一路径。实有 24 项输入：PRD 34/35、ARCH 25/26、与当前真实账本一致的 20 张图。三条目标 REQ 均在一阶；独立复算哈希相符。**记录列出的** 41 个二阶目标均有逐项答复且证据文件存在，但这不证明二阶集合完整。
- 三个新模块分别为 278/196/322 行，均未超限；`arch_impact.py` 为 1768→1638，净减 130 行。三项点位纯判定的原有分支保留，指定四份既有测试未改。
- 草稿与原始输出一致：新增 5 项、定向 151 项均通过；全量 3410 项，52 失败、19 错误、3 跳过。五项新测试使用临时根，确实覆盖改源码、注册新图、无人认领和篡改，未见 `--no-strict` 或 mock 判定。真实仓 `check --pair` 明确以 `E_IMPACT_CONE_MISMATCH` 退 2；未把 T0 未注册计为 T3 缺陷。