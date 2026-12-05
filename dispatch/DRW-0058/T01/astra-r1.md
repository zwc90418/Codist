verdict: fail  
counts: P0=0, P1=3, P2=5, P3=0

**T01 不应验收。** 阻塞点在受理入口：六键形状合法，不代表 `basis` 确实来自本次受理。当前代码允许钉入未经验证的图纸、调用方选择的旧策略，以及不属于本任务的红探针。

**Pass 1｜契约与需求**
- **P1** · `src/codist/closure_policy.py:177` · **AC-221/c1、R4**：显式传入 `basis` 时，找不到 `drawing.validated` 反而会跳过图纸比对；只要派发 ID 和收据摘要匹配，自报的图纸版本与哈希就能被受理。此外，`src/codist/closure_policy.py:163` 在已激活版本缺少验证事件时会改选另一版本。应要求显式钉基时存在匹配的验证事件、版本和任务；只在**无验证事件且未显式要求钉基**时保留旧返回形状。
- **P1** · `src/codist/closure_policy.py:191` · **AC-221/c1、R4**：新受理可通过顶层 `policy_id="legacy@1"` 选择旧规则；显式 `basis` 分支也接受旧策略。这样新任务以后能按较宽松的历史规则得到“通过”。应区分**回放允许的策略**与**新受理必须使用的策略**：前者保留两版，后者只允许 `CURRENT_POLICY_ID`。
- **P1** · `src/codist/closure_policy.py:190` · **AC-221/c1、R15**：`red_refs` 缺省即为空，传入时只验形状，不与已验证图纸的本任务步骤比对。真实红探针会漏钉，无关步骤也能写入。`tests/test_m10_gate_consistency.py:260` 用独立手造步骤测试提取，再手工传列表，未覆盖这个接缝。应从匹配图纸哈希的任务块提取引用，把显式列表作为一致性断言；补“有红步但不传列表”和“传入其他任务引用”两例。

**Pass 2｜边界与假绿**
- **P2** · `src/codist/closure_policy.py:353` · **AC-221/c2、R11**：`bases.get(label)` 把“从未受理”和“已受理但历史事件无 `basis`”都变成 `None`。因此尚无 `task.accepted` 的任务也可能显示“历史 `legacy@1` 通过”。应按键是否存在区分：前者标为未受理或不适用，不计历史通过；后者才走旧策略。
- **P2** · `src/codist/closure_policy.py:232` · **AC-221/c2、R15**：历史栏把任意 `unittest discover` 当作覆盖红探针的绿灯。例如红步属于 `tests.alpha`，绿步只发现 `tests/beta`，两步当前都退出 0 时，历史栏仍会报告配对成功。应只认可可证明包含该目标的历史套件；目录、过滤条件不能证明覆盖时保留缺口。这是历史栏假绿，不是要求 T01 提前实现 T02 的新配对规则。
- **P2** · `src/codist/ledger_core.py:427` · **R6、AC-221/c1**：`{"basis": null}` 同时缺顶层 `task_id`，却因 `basis` 非字典被整体归为 `E_LEDGER_SCHEMA`，破坏顶层缺键应保留的 `E_SEGMENT_TAMPERED`。应先判既有顶层字段，再单独分类 `basis` 错误；写入和回放都应覆盖这个组合。
- **P2** · `src/codist/closure_policy.py:129` · **R6、AC-221/c1**：`submit.accepted_task_payload("T01", basis=None)` 会静默删掉显式空值，生成合法的历史无 `basis` 载荷；同一空值交给 `accept_code` 或账本却会被拒。应使用哨兵区分“未传”和“显式传空”，后者统一报 `E_LEDGER_SCHEMA`。

**Pass 3｜架构与回归**
- **P2** · `src/codist/closure_policy.py:357` · **R3、R4、AC-221/c2**：`evaluate_two_columns` 默认调用第二份、不完整的 L1 判定。它不检查 AC 结果或重复步骤 ID；同一份“任务步骤全绿、AC 失败”的输入，默认入口可报两栏通过，生产收口委托 `closure_model.l1_closure` 却报缺口。应删掉回退判定，要求显式注入唯一 L1 实现，保留 domain 层的纯函数边界。

**核查边界：** 六个生产文件实数依次为 `391 / 605 / 1106 / 720 / 918 / 1506` 行，均未超顶。JSON 与文本均已接入两栏；永久 `expect_code` 负例在两种策略中都先于配对被拒，未知策略也不依赖红步才被检查。未发现旧三栏、`exits[]` 或两种摘要算法的直接语义变更。按 `drawings/DRW-0058.md:42`，督导自动落账接线属于后续任务，不计为本轮缺陷。此次仅作静态评审，未改文件、未运行测试，也未把并行工作树差异归因于 T01。