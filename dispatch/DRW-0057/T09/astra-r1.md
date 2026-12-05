**verdict: fail**。最直接的反证在 `tests/test_m10_waiver.py:494`：夹具的真实绿门命令退出 1，但 `tests/test_m10_waiver.py:499` 仍用预制的全绿字典成功登记豁免。后续 `closure.confirm` 拒绝收口是正确的，却不能证明**写入豁免时**已核验当前树。本次仅做静态审查，未运行测试、未写文件。

**P1 · 必须修复**

| 契约 | 位置 | 发现与修复建议 |
|---|---|---|
| c1、c6：账本写入口可绕过两步授权 | `src/codist/ledger_core.py:475`、`src/codist/ledger_store.py:239`、`tests/test_m10_waiver.py:733` | 通用 `Ledger.append` 只校验角色和 payload，不核验授权与评审前件。c6 甚至把没有对应授权链的追加当成合法正例。应在唯一写边界锁内验证前件及封套对象；形状测试可单测 `validate_payload`，真实写入正例必须建立真实前件。 |
| c1、c2、c4：授权没有绑定最终决定 | `src/codist/ledger_shapes.py:401`、`src/codist/ledger_core.py:631`、`src/codist/ledger_core.py:646` | 第二笔 grant 只绑定制品、finding 和阶段，不绑定 `review_id`、评审摘要或复跑摘要；`decision_by` 只验字符串前缀。省略 `review_doc` 时，普通 `pass` 回执即可满足评审条件，程序不再检查原报告是否为 `affects_project`。应让第二笔授权钉住具体评审和复跑决定，从授权取决定人，并强制读取、校验评审原件；P0/P1 计数缺失不能按零处理。 |
| c2–c4、R18：图纸锁没有锁住用于判定的事实 | `src/codist/drawing.py:1153`、`src/codist/drawing.py:1166`、`src/codist/drawing.py:1245`、`src/codist/drawing.py:409` | 写豁免、注册和关图校验的是调用方传来的 `rerun`；finding 与评审原件还可省略。树或报告变化后，重传旧字典仍能匹配旧摘要。应由宿主生成绑定当前树的复跑收据，提交前复核当前制品、finding、评审原件和输入快照；不能让调用方声明八项全绿。 |
| c2、c4、c5：里程碑可跨制品或跨版本复用豁免 | `src/codist/closure.py:1049`、`src/codist/closure.py:1055`、`src/codist/closure.py:1059` | 注册索引包含历史 revision，查不到注册项也放行；最终匹配只用 finding 哈希及代码，并显式关闭复跑校验。即使当前制品已升版或报告不可读，同一 finding 仍可能解除。且 `src/codist/closure.py:912` 产生的到期 `E_ARCH_RATCHET` 不在禁区，可被永久豁免代替 R1 限期处置。应按**当前制品完整身份＋当前 finding＋已核验证据**匹配，只允许明确列出的纪律缺口。 |
| c4、R18：`confirm` 存在检查与写入竞态 | `src/codist/closure.py:1393`、`src/codist/closure.py:1407` | 锁外计算 gaps 和 digest，锁内只查是否已有 `milestone.closed`。若授权在两者之间撤销，仍会按旧 digest 追加收口。应在锁内按账本头和输入快照做版本复核，变化则重新判定；增加“收集后、追加前撤销”的隔离反例。另，`src/codist/drawing.py:1167` 和 `src/codist/closure_debt.py:248` 均以旧事件时间验授权，不能证明提交时授权仍有效；复核授权有效期不等于给 `evidence.waived` 新增 `expires_at`。 |
| D-44：债务消费者没有核对原债的硬码 | `src/codist/closure_debt.py:246` | 制品只比较原债恰好带有的字段，且不比 `row.code` 与 `payload.finding_code`。于是原债即使属于禁区，也可用同一债行哈希配一个可豁免代码；禁区检查只会看到后者。应从原债确定代码与完整制品绑定，交给同一验真器；无法确定就拒绝。 |

**P2 · 回归与架构**

- **c5 / D-42：报告与摘要不一致。** `src/codist/closure.py:1112` 把 R1 例外放进报告，`src/codist/closure.py:1116` 却不把该栏传给 digest；仅变更有效例外的 owner 或未到期的 due，报告会变，摘要可不变。`src/codist/closure.py:1203` 的文本报告也只打印数量，看不到原 finding 和授权。应让文本、JSON 和新版摘要消费同一份三栏决定数据，并保留旧摘要的回放口径。
- **c5 / R3：`verified` 重写了一套较弱的通过判据。** `src/codist/closure_model.py:903` 只比命令退出码和可选拒绝码，而 `src/codist/closure_model.py:712` 将隔离违规无条件判红。隔离拒绝的退出码恰好等于预期时，同一命令可能既是 gap 又计入 verified。应保留 `isolation_violation`，复用 `src/codist/closure_model.py:341` 的通过判据。
- **Pass 2：有隔离夹具，但反例不能证明全链路零副作用。** `tests/test_m10_waiver.py:93` 使用临时根；`tests/test_m10_waiver.py:530` 通过传入不同参数模拟漂移，没有让真实文件变化后再重用旧参数。`tests/test_m10_waiver.py:730` 仅断言未出现目标事件，而越权路径会尝试追加 `capability.denied`（`src/codist/ledger_store.py:316`）。应补注册入口、旧绿收据、评审原件消失及提交竞态反例；区分“零业务写入”和“保留拒绝审计”，不要用前者宣称账本字节不变。
- **R1：总上限合规，D-40 净增不合规。** 两种只读行数统计均为 `ledger_core.py` **1163 行**；按本轮基线 1104 行，净增 **59**。虽未超过 1170，但 `drawings/DRW-0057.md:1895` 明定净增 **≤4**，超出 **55 行**。不能以仓库棘轮余量代替交付物约束；应收敛实现，或由督导先处理图纸与额度的冲突。

**可确认的通过项：** 专用验真器确实区分两种 `stage`、检查评审位于两笔授权之间，并拒绝已知同 ID 自审；新事件只给 supervisor，畸形 payload、`expires_at` 与多余键走 `E_LEDGER_SCHEMA`，旧 `review.waived` 仍要求到期字段。四个契约测试中的 T09 相关断言未见放宽，历史事件集未见改写；未发现本轮新增 R2 依赖环。R22 也不能表述为“无墙钟读”：`src/codist/drawing.py:1154` 在未传 `at` 时仍读取墙钟。未发现 P0；没有另列 P3。