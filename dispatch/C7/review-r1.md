**P0：0；P1：1；P2：1。不可作为 C7 提交。**

**P1：删除组件、丢失 REQ 覆盖、保持原 pin，也能通过 pin-only 注册门。** 我用已注册的 ARCH rev1 账本与快照，在内存中构造 rev2：删除唯一承载 `REQ-02` 的 `review` 组件，把其模块归到 `core`，保留原 PRD pin，评审报告的四面 coverage 全空。真实 `arch check --placeholder --json` **退出 `0`**，`findings=[]`，仅报 `W_ARCH_REQ_UNCOVERED`；真实 `gates` 返回 **`registration.verdict=pass`**。只在内存中提供候选文件，未执行注册。夹具基于 [ARCH-0001.rev1.md](F:/codist/tests/fixtures/audit/grant-channel/arch/ARCH-0001.rev1.md:1) 和 [design_chain_support.py:41](F:/codist/tests/design_chain_support.py:41)。

| 复核项 | 实测与结论 |
|---|---|
| 1. 放行边界 | 注册门要求独立制品身份、路径、字节哈希和长度匹配，rubric 与材料有效，独立 scope 可解析且四面皆空。报告 pins 必须是非空数组，每条有合法 `kind/id/rev/hash`，通过最新注册事实与内容核验，并包含所有必需 pin。报告形状、可放行结论、独立性、时点和阻塞债检查仍生效。**缺少两项前提：上游 pin 确实变化、其余机器块内容保持不变。** 实测传 `required_pins=[]` 加一条有效报告 pin 也得 `pass`。[review_checks.py:1753](F:/codist/src/codist/review_checks.py:1753) · [review_checks.py:1801](F:/codist/src/codist/review_checks.py:1801) · [review_schema.py:944](F:/codist/src/codist/review_schema.py:944) |
| 2. 删除覆盖 | 两种改法结果不同。清空仍存在的组件 `req_refs`，完整检查退出 `2`，报 `E_ARCH_FIELD_MISSING`。删除整个组件并处理模块引用，完整检查退出 `0`，仅报未覆盖警告。两例的 scope 都为空。PRD 正文可读，所以没有 `E_ARCH_REQ_UNREADABLE`。根因是 scope 只算 `current - previous`，删除项不可见。[arch_register.py:386](F:/codist/src/codist/arch_register.py:386) · [arch_schema.py:365](F:/codist/src/codist/arch_schema.py:365) · [arch_schema.py:388](F:/codist/src/codist/arch_schema.py:388) · [arch.py:83](F:/codist/src/codist/arch.py:83) |
| 3. pin 事实来源 | PRD、ARCH、图纸均先取已验证账本里该对象的最新版本，再重算快照内容。保留真实 PRD 投影与快照、给空账本，实测 `E_REVIEW_RECORD_STALE`。里程碑用最新确认版本和计划正文摘要。实测 PLAN rev23 有摘要时通过；去掉 `plan_digest` 并重算夹具事件哈希后，账本验证通过，`plan_binding` 返回 `degraded=["milestones.plan_digest"]`，pin-only 将其转为 `E_REVIEW_RECORD_STALE`。[review_checks.py:277](F:/codist/src/codist/review_checks.py:277) · [review_store.py:558](F:/codist/src/codist/review_store.py:558) · [review_checks.py:350](F:/codist/src/codist/review_checks.py:350) |
| 4. 非空 scope 与回归 | 独立 scope 含 `REQ-02`、报告 coverage 全空，实测 `fail`，在 `/coverage/req_refs` 报 `E_FIELD_MISSING`。原测试本轮**未能确认全绿**：图纸 `DrawingReviewGateTest`、PRD `test_prd_register_review_gate`、里程碑 `test_milestones_confirm` 各退出 `1`，错误均为无法创建临时目录；`test_review_record_gate` 整模块也退出 `1`。`test_review_gate_roots` 的 5 项退出 `0`。收据记载的是另一次 43 项退出 `0`。[review_checks.py:534](F:/codist/src/codist/review_checks.py:534) · [dispatch/C7/report.md:24](F:/codist/dispatch/C7/report.md:24) |
| 5. 测试真判 | ARCH 四格经 `arch.main("register", …)` 走真实注册门。成功格检查新增事件，拒绝格检查退出 `2`、账本不变、无新快照。第五格是图纸与里程碑的既有回归。**P2：负例未充分区分失败原因。** 旧 pin 同时触发 stale 与缺必需 pin，空 pins 同时触发缺 pin 与空 scope；未知 kind、未注册 ID、错误 hash 三个子例更只断言共同的 `/artifact/scope`。里程碑摘要格直接测 `_check_pins`。[test_review_record_gate.py:667](F:/codist/tests/test_review_record_gate.py:667) · [test_review_record_gate.py:710](F:/codist/tests/test_review_record_gate.py:710) · [test_review_record_gate.py:738](F:/codist/tests/test_review_record_gate.py:738) · [test_review_record_gate.py:840](F:/codist/tests/test_review_record_gate.py:840) |
| 6. 代码卫生 | `_check_claimed_binding` 只有一个调用点，返回值用于过滤全空 coverage 并写 `scope_note`。对注册调用，`_check_pins` 的新增分支收紧 pin 形状与里程碑摘要检查，复用了既有核验。放宽发生在 `gates` 对 `/coverage` finding 的过滤。`bind_inputs` 仍显式拒绝全空 scope。[review_checks.py:1498](F:/codist/src/codist/review_checks.py:1498) · [review_checks.py:1536](F:/codist/src/codist/review_checks.py:1536) · [review_checks.py:1589](F:/codist/src/codist/review_checks.py:1589) · [review_checks.py:575](F:/codist/src/codist/review_checks.py:575) |

**六个破坏试验。** 以下均为真实 `gates()["registration"]` 的返回值。有效最新 PRD pin 的对照组返回 `pass`。匹配必需 pin 的判据见 [review_checks.py:438](F:/codist/src/codist/review_checks.py:438)。

| 单次改动 | 门结论 | 直接诊断 |
|---|---|---|
| 两条必需 pin 少报一条，留下的 pin 有效 | `fail` | `E_FIELD_MISSING /input/pins` |
| PRD pin 从 rev34 换为已注册的 rev33 | `fail` | `E_REVIEW_RECORD_STALE /input/pins/0` |
| 保留有效 pin，追加 hash 全零的 pin | `fail` | `E_REVIEW_RECORD_STALE /input/pins/1` |
| `pins=[]` | `fail` | `E_FIELD_MISSING /input/pins` 和 `/artifact/scope` |
| 保留有效 pin，追加未知 kind | `fail` | `E_TYPE_MISMATCH /input/pins/1` |
| 保留有效 pin，追加未注册的 `PRD-9999` | `fail` | `E_REVIEW_RECORD_STALE /input/pins/1` |

**最小修复面**

在 ARCH 注册入口复用已核验的上一版快照，独立证明两件事：本次声明的上游 pin 确实变化；排除 pin 和约定允许变化的修订、确认字段后，其余机器块相同。只有该证明成立，注册门才接受空 coverage。补两条真实入口回归：**重钉同时删除组件**、**pin 不变但修改设计**均须拒绝，并让坏 pin 子例断言各自的直接诊断。这样无需改变 `W_ARCH_REQ_UNCOVERED` 的既有告警语义。