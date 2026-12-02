verdict: fail  
counts: P0=0, P1=1, P2=4, P3=0

**T01 不应验收。** 最重要的反例是：rev1 已验证、rev2 已激活但未验证时，默认调用 `accept_code` 仍返回 `accepted`，且不带 `basis`。现有测试只验证了显式传入 `basis` 会被拒绝，没有覆盖这个默认入口。

**R1 逐项核验**

| R1 项 | 状态 | 源码与测试核验 |
|---|---|---|
| P1-1 验证事件与激活版 | **未闭环 · P1** | `src/codist/closure_policy.py:182` 把“从无验证记录”和“激活版缺验证、但旧版有记录”都当成 `None`。后者不传三个可选字段就走兼容返回，`src/codist/submit.py:719` 随即受理。任务归属校验已加；`tests/test_m10_gate_consistency.py:372` 只覆盖显式钉基的拒绝。 |
| P1-2 新旧策略分离 | **部分闭环 · P2，与下项合计一条** | 回放允许两版，新受理也不能再钉入旧策略；但传入合法当前 `basis` **同时**传顶层 `policy_id="legacy@1"` 时，`src/codist/closure_policy.py:198` 提前返回，没有按契约报 `E_LEDGER_SCHEMA`。`tests/test_m10_gate_consistency.py:331` 只分开测了两个入口。 |
| P1-3 红探针来源与断言 | **部分闭环 · 同上** | `src/codist/closure_policy.py:164` 已核对图纸身份、版本、哈希并从本任务提取引用；自动提取、漏项、他任务引用、哈希漂移均有测试。但合法 `basis` 与顶层 `red_refs=["C-99"]` 同传时，同一提前返回会忽略显式断言。**写入的引用仍正确，错误在于矛盾输入被受理。** |
| P2-1 未受理与历史无基 | **已闭环** | 按键是否存在分支；未受理任务不参与历史 L1 判定，显示 `unaccepted`、`ok=None`，且不计历史通过。`tests/test_m10_gate_consistency.py:518` 覆盖了这些字段及文本输出。 |
| P2-2 历史套件覆盖证明 | **未闭环 · P2** | `src/codist/closure_policy.py:252` 用首字母大写猜类名。例如红目标 `tests.test_alpha.case.test_bug` 使用合法的小写类名，`discover -s tests -t . -p test_bug.py` 会被判覆盖，实际模块却是 `test_alpha.py`。另在 `src/codist/closure_policy.py:230`，非 discover 分支忽略 `--help`：`unittest --help tests.test_alpha` 只打印帮助，也可被认作绿套件。`tests/test_m10_gate_consistency.py:530` 未覆盖这两种假绿。 |
| P2-3 顶层错误分类 | **行为已闭环** | `{"basis": None}` 同时缺 `task_id` 时保留 `E_SEGMENT_TAMPERED`；仅 `basis` 类型错才改报 `E_LEDGER_SCHEMA`。`tests/test_m10_gate_consistency.py:407` 覆盖写入与回放。分类实现另有 R6 问题，见下。 |
| P2-4 显式空值 | **已闭环** | `src/codist/closure_policy.py:123` 用 `_UNSET` 区分省略与显式 `None`；后者进入校验并拒绝。`tests/test_m10_gate_consistency.py:389` 覆盖两种调用。 |
| P2-5 唯一 L1 权威 | **已闭环** | 回退判定已删除；`src/codist/closure.py:1220` 显式注入 `closure_model.l1_closure`。`tests/test_m10_gate_consistency.py:563` 覆盖 AC 失败及缺少注入两条路径。 |

**新增发现**
- **P2｜策略两栏漏报严格 L1 缺口。** `src/codist/closure.py:1199` 将 `E_AC_UNREACHABLE` 纳入主 L1 结果，但 `src/codist/closure.py:1220` 计算两栏时不传这批缺口。如果执行结果满足声明退出码，而严格可达性检查失败，主报告会阻断，同一份报告的当前栏却可显示“通过、缺口 0”。应将这类与策略无关的 L1 缺口纳入两栏，并补严格模式用例。
- **P2｜账本错误码依赖诊断文案，违反 R6。** `src/codist/ledger_core.py:433` 用 `shape_problems[0].startswith("basis ")` 决定机器错误码。仅调整 `src/codist/ledger_shapes.py:533` 的提示措辞，就可能改变同一载荷的对外错误码。应按结构化字段或显式类型条件分类，保留现有写入与回放断言。

本次仅静态复审指定写集、图纸与 R1 报告；未修改文件，未运行测试套件。