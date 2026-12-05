## P1-1：判定读钟删掉 `due` 就能永久通过时钟门

- 证据：`arch/clock-allowlist.json:6` 是 `checklist.py:1209` 的限期例外。只删这一项的 `due`，`src/codist/arch_clock.py:98` 就把期限记为 `None`，到 rev21 会跳过到期判据。`tests/test_arch_clock_shape.py:158` 还把普通 `date.today()` 调用删掉 `due` 后放行写成了正例。
- 为什么是问题：门能核对位置和调用次数，却没有判定这次读钟是否用于写时间戳。8 条真债都能用同一个动作绕过 R22。
- 建议改法（最小）：只允许已核准的 4 个时间戳调用点省略 `due`，按文件、所在函数和调用形态匹配。加一个负例：从 `checklist.py:1209` 的条目删掉 `due` 必须报 `E_ARCH_CLOCK_READ`，同时保留 4 个写入点跨修订放行的正例。

## P1-2：删除组件并重分配模块后，只覆盖 `REQ-94` 就能通过注册门

- 证据：按 `tests/test_review_record_gate.py:724` 的夹具删除 `review`，把模块改归 `core`，保留有效的新 PRD pin，把报告范围和覆盖改成仅 `REQ-94`。按代码推演，`src/codist/arch_register.py:329` 算出 `{REQ-01} − {REQ-01, REQ-02} = ∅`，再因模块变化加入 `REQ-94`。注册门只核对这份范围，能放行。见 `src/codist/review_checks.py:1780`。
- 为什么是问题：`REQ-02` 失去唯一承载组件，却没有进入评审。`W_ARCH_REQ_UNCOVERED` 本身符合 `REQ-118` 的 warning 合同，缺陷是**本版新丢失的归属没有被评审**。C7 的空报告仍不能通过，但现有 `PinOnlyRegistrationTest` 只试空报告，漏掉了只报 `REQ-94` 的反例。`test_t5_empty_artifact_scope_is_refused` 则仍断言拒绝、诊断和账本不变，没有放松。见 `prd/PRD-0001.md:1508`、`tests/test_review_record_gate.py:526`、`tests/test_review_record_gate.py:737`。
- 建议改法（最小）：把上一版有组件承载、本版失去承载的 REQ 也并入范围。在现有删组件夹具中提交仅覆盖 `REQ-94` 的报告，断言因缺 `REQ-02` 拒绝且不追加事件。这样无需把历史未覆盖项全面升为阻塞。

## P1-3：同一改动抬高 `lines` 或新增基线条目，能让规模增长无告警通过

- 证据：`src/codist/arch_ratchet.py:31` 直接读工作区 `ratchet.json`，`src/codist/arch_review.py:285` 仅比较 `actual > lines`。原冻结值 401，源码和 `lines` 同改成 402，既不会报增长，也不会报审批 warning。新建 401 行文件并同时登记 401 也能通过。已删文件的条目在 `src/codist/arch_ratchet.py:47` 被跳过，同路径重建后仍可使用旧额度。
- 为什么是问题：基线固定时，46 条存量不会因修订号阻塞，未登记的新超限文件会报 `E_ARCH_RATCHET_NEW`，超审批上限会报 `E_ARCH_RATCHET_GROWTH`，上限内增长会留下 `W_ARCH_RATCHET_APPROVED`。但候选改动能自行改变这些比较的基准。读盘实测本轮有 5 个文件高于登记值，均在所列审批上限内；本轮的风险在基线更新路径。
- 建议改法（最小）：用上一份已接受的基线核对候选基线，普通变更不得自行新增豁免或抬高 `lines`。文件删除、降至 400 行以内时退役条目。用“源码与基线同时上涨”和“删除后同名重建”两个用例锁住边界。

## P2-1：旧格式规模基线即使完全没有增长，也不能通过新版门

- 证据：`src/codist/arch_ratchet.py:43` 的精确字段集合排除了 `due`。保留一条旧格式 `{owner, lines: 401, due: 20}`，实际仍为 401 行，会先报 `E_ARCH_RATCHET`。`tests/test_arch_review.py:31` 虽然传了 `due`，但直接调用内层比较器，绕过了这个读盘入口。
- 为什么是问题：本仓 46 条已随补丁迁移，当前清单不受影响。仍使用合法旧清单的工作区升级后，存量债会因字段格式重新阻塞，与是否到期、是否增长都无关。
- 建议改法（最小）：读取时兼容旧 `due`，不把它用于规模阻塞。用 `check_repository` 验证旧格式 401 行跨修订放行、涨至 402 行仍拒。

## P2-2：层变更正例允许拿钉住的 PRD 中不存在的 `REQ-94` 证明覆盖

- 证据：`tests/design_chain_support.py:285` 的默认 PRD 只有 `REQ-01/02`，`tests/test_review_record_gate.py:159` 使用这份 PRD。新增层变更用例却以 `REQ-94` 作为唯一覆盖并断言注册成功。生产端在 `src/codist/arch_register.py:334` 无条件加入这个编号。
- 为什么是问题：codist 服务多个主项目，`REQ-94` 在另一份 PRD 中可能缺失，也可能指向完全不同的需求。报告填入相同字符串就能通过，覆盖没有回指到该项目真实的层契约。
- 建议改法（最小）：从项目已确认的层契约映射取 REQ，并核对钉住的 PRD。正例夹具应实际声明对应需求，另加映射指向不存在 REQ 时拒绝的反例。

## P2-3：已退役的规模到期码仍能通过图纸负例错误码门

- 证据：`src/codist/drawing_codes.py:703` 和 `docs/DRAWING-CODES.md:103` 仍登记 `E_ARCH_RATCHET_OVERDUE`。它经 `src/codist/code_registry.py:48` 进入允许集，`src/codist/drawing_checks.py:1628` 因而接受该码。`tests/test_arch_progression.py:159` 只检查“发出码减已登记码”为空，删掉预期项后查不出反向残留。
- 为什么是问题：残留不会重新阻塞 ARCH 注册，但新图纸仍能把一个规模门已无法发出的错误码写成负例依据。
- 建议改法（最小）：从新图纸可用码集合和当前码表文档移除该码，补一条断言，验证新图纸引用它会被拒绝。若历史记录需要展示旧码，只保留历史解码。

REVIEW: blocked