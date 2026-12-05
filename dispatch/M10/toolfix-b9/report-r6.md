# b9-r6 五项回归修复

STATUS: blocked

五项修复均已落地，目标用例均实测变异红、恢复绿。五组整组回归、ARCH 检查、图纸检查和 `git diff --check` 均通过。四模块判据中的 `test_baseline_gate` 还卡在 `docs/DRAWING-CODES.md` 的三条缺失记录，该文档超出本轮写集。

## 修复与变异

每次变异都使用 `python -X utf8 -B -m unittest -v <用例>`，随后恢复原文件字节并重跑同一命令。下表为实际退出码和失败内容。

| 回归 | 实现与临时变异 | 目标用例与红 → 绿 |
|---|---|---|
| 1 空账本 | `ratchet_inputs.py:51` 只排除锁文件后判断目录是否为空。`ledger_store.py` 继承同一锁路径。变异恢复旧的持锁谓词。另跑了直接删除空账本分支的变异。 | `tests.test_arch_confirmation.ConfirmationTest.test_registration_requires_a_valid_signature`。旧谓词使事件读取报 `current.jsonl seq=1: 当前段缺失`，退出 1 → 0。直接删除分支更早触发 `E_ARCH_RATCHET`，同样退出 1 → 0。 |
| 2 非法时区 | `milestones.py:788` 在取锁前调用 `validate_append_at`，沿业务拒绝出口返回 2。判门与入账继续使用 `tx.moment`。变异把调用改为 `pass`。 | `tests.test_audit_impact_channel.InjectedClockTest.test_naive_clock_is_refused_instead_of_crashing`。变异后 CLI 退 0，输出写计划及 `milestones.confirmed seq=3`，测试报 `0 != 2`，退出 1 → 0。 |
| 3 RUN-DEBT 日期 | `drawing.py:352,404` 将显式 `today` 传为 RUN-DEBT 日期，`drawing_checks.py:126` 只在没有覆盖日期时执行归一化。变异重新把日期与 `now` 交给 `verdict_day`。 | `tests.test_drawing_contract.ContractValidationTest.test_full_check_writes_event_artifact_registry` 和 `tests.test_registration_transaction.RegistrationTransactionTest.test_e6_check_file_keeps_run_debt_date_and_transaction_time`。两例均报 `ValueError: today 与 now 的本地日历日不一致`，退出 1 → 0。 |
| 4 历史夹具 | `tests/registration_support.py:16` 先用 `allowed_roles` 核角色，再准备和校验 payload。变异删除角色检查。 | `tests.test_ledger.AppendTest.test_capability_rejected`。非法角色先撞上 `PayloadSchemaError`，退出 1 → 0。历史夹具接真实 append 的哈希链用例也通过。 |
| 5 码表 | `codes.py` 的 PRD 表恢复至 35 项。`drawing_codes.py:572,703` 登记三枚码，`review_record_gate.py:318` 从新位置生成诊断。`code_registry.py` 并集与 `arch_register.py` 码字面量沿用原实现。 | 变异把两枚码加回 PRD 表，`tests.test_codes_have_fix` 报 `37 != 35`、告警前缀与文档断言失败，退出 1 → 0。另删除 `E_ARCH_BLOCK_JSON` 的登记，`tests.test_arch_progression.ArchProgressionTest.test_arch_source_codes_are_registered` 报该码缺失，退出 1 → 0。 |

E6 对 `check_file` 精确断言传到 RUN-DEBT 的日期、注册事件种类与时间，以及只读调用前后的注册事件相等。底层校验器直接接收冲突时钟的拒绝断言，以及 `amend` 的拒绝断言均保留。指定回归组中，注册副作用夹具改走 `drawing register`，历史投影使用现有历史夹具，`amend` 集成夹具冻结锁内时钟。图纸事件精确比较包含既有的 `pre-effective` 标记。账本投影的 `task.blocked` 使用闭集内的 `BLOCK_AUTH_REQUIRED`，仍精确比对投影。

## 验证命令

以下用例组均使用 `python -X utf8 -m unittest`，参数完整列于表中。

| 模块参数 | 结果 |
|---|---|
| `tests.test_arch_confirmation tests.test_arch_selection tests.test_arch_v4_gates` | 32 例，退出 0 |
| `tests.test_audit_impact_channel tests.test_arch_impact_channel tests.test_milestones_confirm` | 36 例，退出 0 |
| `tests.test_drawing_contract tests.test_check_registry tests.test_change_dependency_e2e tests.test_baseline_gate` | 60 例，1 个失败报告，退出 1。失败是基线门禁中的码表文档测试。 |
| `tests.test_ledger tests.test_registration_transaction` | 29 例，退出 0 |
| `tests.test_codes_have_fix tests.test_arch_progression` | 10 例，退出 0 |
| `tests.test_registration_transaction tests.test_registration_r4 tests.test_document_registration_cutover tests.test_arch_register tests.test_prd_registration` | 77 例，退出 0 |
| `tests.test_ledger tests.test_ledger_view tests.test_registration_r4` | 69 例，退出 0 |
| `tests.test_drawing_amend tests.test_drawing_lifecycle tests.test_drawing_archive tests.test_drawing_reopen tests.test_drawing_arch_pin` | 96 例，退出 0 |
| `tests.test_milestones tests.test_milestones_confirm tests.test_milestone_arch_gate tests.test_m10_grant` | 69 例，退出 0 |
| `tests.test_codes_have_fix tests.test_arch_progression tests.test_arch_v4_gates tests.test_arch_confirmation tests.test_arch_selection` | 42 例，退出 0 |

- `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .` 退出 0，输出 planned 模块与预算未校准两条告警。
- `python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .` 输出 `pass`，退出 0。
- `git diff --check` 退出 0。
- 本轮 Git 操作均为只读。交回报告以外的改动都在 `src/codist/*.py` 或 `tests/*.py`，本轮新增源码模块为零。
- `supervisor_queue.py` 392 → 392 行，`drawing.py` 1651 → 1650 行。其余本轮改动且受棘轮约束的模块为 `drawing_checks.py` 2358/2358、`drawing_codes.py` 744/746、`ledger_store.py` 422/423、`milestones.py` 881/948。未改动的 `submit.py` 在 HEAD 与当前均为 719 行，静态基线为 712。
- 三枚目标码已在既有 `tests/fixtures/emitted-codes.json`，源码扫描均可找到。补充扫描发现该夹具原有一处排序颠倒，另外 17 个未分类码在 HEAD 的源码中已出现。这些条目超出五项修复范围。

## 待授权的文档同步

仓内文档缺下面三行。将三行加入仓外临时副本，只替换测试读取的文档路径，`tests.test_drawing_codes_have_fix` 与 `tests.test_baseline_gate` 共 18 例通过。245 条基线由后者实际运行。保留了仓内原文与精确比对断言。

```markdown
| `E_ARCH_BLOCK_JSON` | 8.5 架构 | 将 ARCH 文件保存为 UTF-8，修正机器块为合法 JSON 对象 | C4 |
| `W_ARCH_PRE_EFFECTIVE_FIXTURE` | 8.23 M7B 搭便车解耦（REQ-156/157） | 仅在生效前的离线夹具使用 --no-placeholder | DRW-0022/T01 |
| `E_REVIEW_RECORD_MISSING` | 评审报告 | 生效后不支持关闭收据门；移除 --no-placeholder，补齐本版文档评审收据后重试 | T04 |
```

待获准更新 `docs/DRAWING-CODES.md` 后，复跑四模块判据和码表文档一致性测试。

STATUS: blocked
