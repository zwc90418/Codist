STATUS: done

## 修复与回归测试

| 编号 | 改动 | 证据与测试 |
|---|---|---|
| P1-1 | `arch_clock` 按路径、顶层函数名和 AST 调用文本识别四个核准的时间戳写入点。每个位置最多消费一条无 `due` 例外。 | `test_checklist_decision_read_cannot_omit_due` 验证删除 `checklist.py:1209` 的 `due` 即报 `E_ARCH_CLOCK_READ`。`test_four_approved_timestamp_calls_across_revisions_and_wrong_function` 验证四个写入点通过 rev20、21、100，改函数名或调用参数后拒绝。原有同一行调用次数测试改用核准位置，调用形态测试核对包含参数的诊断。 |
| P1-2 | 评审范围纳入新失去全部组件归属的 REQ。按组件 REQ 集合的对称差比较，仍有组件承载的条目保持原有归属。 | `test_repin_with_deleted_component_is_refused` 删除组件并重分配模块，只覆盖 `REQ-94` 时因缺 `REQ-02` 被拒，账本和快照维持原状。补齐后新增一条 `arch.registered`。`test_review_scope_ignores_reqs_still_carried_by_another_component` 核对去重。 |
| P2-1 | 规模基线读盘接受旧字段 `due`，沿用行数增长判据。 | `test_ratchet_legacy_due_does_not_block_until_source_grows` 在 rev21 读入 `due=20` 的旧基线，401 行无 finding，402 行报 `E_ARCH_RATCHET_GROWTH`。 |
| P2-2 | 层或模块变更时，通过现有 PRD 钉版和哈希核验查找 `REQ-94`。缺失时发出 `W_ARCH_SCOPE_UNRESOLVED`。 | `test_layer_change_without_req94_reports_unresolved_scope` 验证空范围、warning 和既有的空范围拒绝。`test_layer_change_requires_req94_coverage` 与 `test_review_scope_adds_req94_for_changed_layers_or_modules` 使用正文和注册快照实际声明 `REQ-94` 的 PRD。 |
| P2-3 | 从新图纸可用码闭集和现行码表移除 `E_ARCH_RATCHET_OVERDUE`。 | `test_wiring_negative_retired_ratchet_code_rejected` 验证 `@7` 图纸的 wiring 负例引用退役码时收到 `E_WIRING_NEGATIVE_CODE_UNKNOWN`。 |

P1-3 在旧门上同样成立，早于本轮变更。

## 验证记录

使用 Python 3.12.9 和 `PYTHONPATH=.;src`，在仓库根目录执行。

```powershell
& $py -m codist.arch check arch/ARCH-0001.md
& $py dispatch/C8-A/run/probe_rev21.py
& $py -m unittest tests.test_arch_v4_gates tests.test_arch_clock_shape tests.test_arch_register tests.test_arch_review tests.test_arch_progression tests.test_review_record_gate tests.test_m5c_rules tests.test_drawing_codes_have_fix tests.test_capability_claim_binding -v
```

- `arch check` 在 r2 改前、改后均退出 2，唯一 error 是已有的 `E_ARCH_PRD_NOT_LATEST`。ARCH rev20 钉住 PRD rev33，PRD 已注册到 rev34。两次都有 5 条 `W_ARCH_RATCHET_APPROVED` 和 1 条 `W_ARCH_BUDGET_UNCALIBRATED`。
- rev21 探针在 r2 改前、改后均退出 0。三种规模检查各输出 5 条 `W_ARCH_RATCHET_APPROVED`，时钟检查输出 8 条 `E_ARCH_CLOCK_READ`，均为限期条目 rev20 到期。四个核准位置均通过。规模清单共 46 条，时钟清单共 12 条，其中 8 条带 `due`。
- 定向测试输出 `Ran 143 tests in 13.624s`、`OK (skipped=1)`。Windows 缺少创建真实目录符号链接的权限（WinError 1314），对应一项跳过。
- `git --no-optional-locks diff --check` 通过。四个生产文件行数分别为 `arch_clock.py` 121、`arch_ratchet.py` 54、`arch_register.py` 478、`drawing_codes.py` 808。
