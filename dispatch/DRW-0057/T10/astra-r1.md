**verdict: fail**

**P0：未发现。P1：仍有可写入错误豁免、错误关图或错误销债的路径。P2：摘要回放和变异断言仍有缺口。P3：无单列项。** 本次只读检查了指定的 9 个文件、r1 评审及图纸、PRD 契约；未运行测试、未执行写命令。以下反例均为静态代码路径，不是运行结果。

**P1：逐条复核**

| r1 项 | 结论 | 可复核依据 |
|---|---|---|
| P1-1 写边界 | **部分闭环** | `src/codist/ledger_store.py:62` 已在追加前校验两笔授权、评审原件及封套对象，消除了“无前件直接写”。但 `src/codist/ledger_store.py:68` 对直接 `append` 显式关闭复跑。两笔授权齐备后，若绿门从绿变红而评审原件不变，直接追加仍可写入 `evidence.waived`。此外，落账者缺 `id` 时，`src/codist/evidence_waiver.py:214` 会跳过同主体检查，而不是因无法证明独立性而拒绝。 |
| P1-2 最终授权绑定 | **所列绑定缺陷已闭环** | `src/codist/evidence_waiver.py:204` 核对第二笔授权的 `review_id` 和两个摘要；`:209` 精确比对决定人；`:216` 起要求显式零 P0/P1、匹配原件字节摘要和 `discipline_only` 结论。普通 `pass` 回执不能代替原件。落账者身份缺失问题计入 P1-1。 |
| P1-3 图纸锁内验真 | **未闭环** | `src/codist/evidence_waiver.py:256` 只把 `verify.kind == "command"` 的 PRD AC 放进复跑清单，而 **AC-211 自身就是 `cases`**（`prd/PRD-0001.md:6408`）。因此任务命令绿、作用域内某个 case 红时，图纸收据仍可能全绿。另，`:240` 起的快照不含测试源码，`:300` 的命令行收据也不含源码摘要；删掉断言但保留相同退出码，不一定使旧摘要失效。`src/codist/drawing.py:1151` 在正本缺失时还会退回调用方的 `block`，并非一律强读正本。 |
| P1-4 当前版本与 R1 禁区 | **原跨版本、R1 硬码反例已堵；当前证据仍不完整** | `src/codist/evidence_waiver.py:353` 起要求可豁免码，并对运行债比对当前注册的版本、哈希和当前 finding；R1 到期码不在允许集中。但它使用的宿主收据仍有 P1-3 的缺陷。另一个 c2 反例在 `src/codist/evidence_waiver.py:278`：`superseded_by` 被截为末段任务号，跨图继任 `B/T02` 可以误用本图已受理的 `A/T02`，义务也按本图任务比较。不能据此认定真实继任已受理。 |
| P1-5 提交竞态与有效期 | **未闭环** | 账本头变化会重判，撤销竞态已修。但 `src/codist/closure.py:1060` 的输入快照不含门禁脚本、测试源码或夹具中的 `marker.txt`；绿门在 `:1085` 执行，快照到 `:1124` 才取。收集后、加锁前只改 marker 使门禁变红，`:1404` 的两项比较都可不变，继而写出 `milestone.closed`。另外，`src/codist/closure_debt.py:365` 给生产调用传的是**本地当天零点**：前一天已生效、中午到期的授权，下午核验仍可能按零点放行。 |
| P1-6 原债码与制品 | **原债码已修；销债路径未闭环** | `src/codist/evidence_waiver.py:324` 已从原债行和表名派生代码，拒绝禁区、冲突和残缺身份。但 `src/codist/closure_debt.py:262` 先取 `proof["rerun"]`，**只有图纸在盘**才用宿主结果覆盖。因此合法签发后删除图纸正本，保留注册事件、评审原件和旧 proof，仍可凭旧绿收据销债。应将无法核验当前制品视为拒绝，而不是退回凭证自述。 |

**P2：逐条复核**

| r1 项 | 结论 | 可复核依据 |
|---|---|---|
| P2-1 三栏与摘要 | **展示和新摘要已修；回放未闭环** | `src/codist/closure.py:1114` 已把 R1 栏纳入新摘要，文本也展示决定明细。但 `src/codist/closure.py:1166` 不区分摘要版本，同时接受 `prior_digest`。若首次收口时 R1 栏为空，则新摘要等于旧口径摘要；随后仅新增一条有效 R1 例外，新摘要虽变，原事件仍可匹配 `prior_digest`，`src/codist/closure.py:1398` 会误报幂等成功。历史回放与当前提交需要可区分的摘要版本。 |
| P2-2 `verified` 判据 | **已闭环** | `src/codist/closure_model.py:791`、`src/codist/closure_model.py:828` 保留任务与 AC 命令的隔离违规标志，`src/codist/closure_model.py:896` 拒绝该标志并复用 `command_passed`。`tests/test_m10_waiver.py:1068` 的反例命中了原问题。 |
| P2-3 五类反例与审计 | **五类场景及审计区分已补；变异杀手未闭环** | `tests/test_m10_waiver.py:1127` 正确区分零业务事件与四条拒绝审计。但 `tests/test_m10_waiver.py:599` 修改了收据和 payload 的 `rerun_digest`，没有更新第二笔授权绑定。它会先在 `src/codist/evidence_waiver.py:204` 因授权摘要不符而拒绝；即使删除 `integrity_ok` 检查，用例仍可通过。该反例不能证明第八项硬清单有效。 |
| P2-4 行数预算 | **已闭环** | 两种只读行数统计一致，9 个文件均与申报值相符。`ledger_core.py` 为 1102 行，相对 1104 为 **−2**；`ledger_store.py` 为 414 行，相对 407 为 **+7**，满足 D-52 的 ≤ +8。此结论是行数核验，不是重新运行 `arch check`。 |

**验收建议：不关闭 T10。** 优先补三个能区分新旧实现的反例：任务命令绿但 PRD case 红时拒关；收集后只改门禁输入时零 `milestone.closed`；删除图纸正本后持旧 proof 不得销债。C-36…C-39、EP-10、W-10 的入口可静态定位，本次不宣称其退出码。