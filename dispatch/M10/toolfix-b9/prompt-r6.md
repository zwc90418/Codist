# b9-r6：修 5 个「只有跑全仓套件才看得见」的回归

背景：b9-r5 交回后我跑了全仓 306 个测试模块，并与 `git archive HEAD` 抽出的全树基线逐条比对失败名。
发现 5 个根因（HEAD 绿、现在红）。只修这五处，不做别的重构。

## 硬约束

- 只许改 `src/codist/*.py`、`tests/*.py`。禁碰 `ledger/`、`arch/`、`drawings/*.md`、`.codist/`、`docs/plan.milestones.json`。
- 不许 git 写操作；不许新建 `src/codist/*.py` 模块。
- 不许削弱断言（禁 `skipTest`/`expectedFailure`/删断言/精确比对改 `assertTrue`）。
- `supervisor_queue.py`(392)、`drawing.py`(1651) 净增 ≤0；`arch/ratchet.json` 里有上限的模块不得超限。
- 每条给变异证据：把守卫临时改坏 → 目标用例变红 → 改回 → 转绿。

## 回归 1（根因 A）：空账本被当成「段缺失」，连带 3 个模块 33 个用例

**现象**：`tests.test_arch_confirmation`（1 error）、`tests.test_arch_selection`（1 error）、`tests.test_arch_v4_gates`（**31 failures**）在 HEAD 全绿，现在红。

**根因（我已定位到行，不要另找方向）**：b9 让 `arch register` 在**锁内**判定，于是 `registration_transaction.begin` → `ledger.locked()` → `ledger_store._lock()` 会 `mkdir ledger/` 并建 `.lock`。命令随后校验失败、不留任何事件，但**空 `ledger/` 目录已经存在**。
而 `ratchet_inputs.VerifiedLedgerReader._segments()`（`src/codist/ratchet_inputs.py:50-58`）只在**自己持锁**（`self._initializing`）时容忍「目录在、`current.jsonl` 不在」：

```python
if not self.path.is_file():
    if self._initializing and not self.head_path.exists() and not (self.dir / "archive").exists():
        return []
    raise _refusal(_segment_name(), 1, "当前段缺失")
```

锁一释放，`_initializing=False`，同一个目录就报 `current.jsonl seq=1: 当前段缺失`。于是：
- `test_arch_confirmation`/`test_arch_selection`：失败后再读 `events(root)` 直接抛 `LedgerError`；
- `test_arch_v4_gates`：`register` 入口因此多出 `E_ARCH_REQ_UNREADABLE` 并提前短路，`check` 与 `register` 两侧的 findings 不再相同（32 个 fixture 里 31 个）。

**修法**：把「空账本」的判定从「我自己持锁」改成「目录里确实什么都没有」。保留数据丢失的检测（`HEAD.json` 或 `archive/` 存在时**仍然**拒绝），只是把「只有锁文件的空目录」认定为空账本：

```python
if not self.path.is_file():
    leftovers = {p.name for p in self.dir.iterdir()} - {self.lock_path.name}
    if not leftovers:
        return []
    raise _refusal(_segment_name(), 1, "当前段缺失")
```

（`leftovers` 非空即意味着有 `HEAD.json`/`archive/`/别的段 → 仍拒绝。`self._initializing` 的既有用途不要动。）

**判据**：下面三条从红转绿，且**不许放宽**任何断言：

```powershell
python -X utf8 -m unittest tests.test_arch_confirmation tests.test_arch_selection tests.test_arch_v4_gates
```

变异证据：把 `if not leftovers: return []` 改成 `return []` 之前先临时删掉该分支 → `test_arch_confirmation.test_registration_requires_a_valid_signature` 必须重新报 `当前段缺失`。

## 回归 2：`milestones confirm --now` 收下非法时区就放行

**现象**：`tests.test_audit_impact_channel.InjectedClockTest.test_naive_clock_is_refused_instead_of_crashing`（由 `tests/test_arch_impact_channel.py` 以 `_canonical` 转出）在 HEAD 绿，现在红：naive 的 `--now`（无时区偏移）本该拒绝并退 2，实际退 **0** 且写了 `docs/plan.milestones.json` 与 `milestones.confirmed seq=3`。

**根因**：b9 为修 B19（判门与入账同一时点）把 `--now` 降级成「兼容参数，confirm 使用锁内时钟」，于是**参数格式校验被一起丢了**。B19 的修法是对的，不该回退；缺的是「给了 `--now` 就必须是带偏移的 ISO-8601，否则退 2」。

**修法**：在 `milestones.py` 的 confirm 入口，若 `args.now` 非空，先 `ledger_core.validate_append_at(args.now)`；抛错则按既有业务拒绝出口打印错误并 **exit 2**（不许 traceback、不许顺手写盘）。判门时点仍用 `tx.moment`。

**判据**：该用例转绿；同时确认 B19 的修没被破坏：

```powershell
python -X utf8 -m unittest tests.test_audit_impact_channel tests.test_arch_impact_channel tests.test_milestones_confirm
```

变异证据：把新增的 `validate_append_at` 调用注掉 → `test_naive_clock_is_refused_instead_of_crashing` 必须重新退 0。

## 回归 3：注入的 `today` 被锁内时钟覆盖

**现象**（4 个模块一起报同一个 `ValueError`，共 8 个用例 + `test_baseline_gate` 的 1 条子报告）：
`tests.test_drawing_contract`（4 例）、`tests.test_check_registry`（6 errors）、`tests.test_change_dependency_e2e`（1 error）、`tests.test_baseline_gate`（1 failure）。

```
ValueError: today 与 now 的本地日历日不一致
  File "src/codist/drawing.py", line 366, in check_file
    today = verdict_day(now, today)
```

**根因**：`check_file` 在事务内先 `now = tx.moment.isoformat()`（真实墙钟），再无条件 `today = verdict_day(now, today)`。调用方显式注入的 `today`（如 `date(2026,11,19)`）与真实日不同，`verdict_day` 直接抛 `ValueError`。`today` 是**公开参数**（RUN-DEBT 判定日），不是内部状态；b9 为统一时点把它覆盖掉，等于把「注入时钟」这条能力删了。

**修法**：调用方给了 `today` 就**保留**，只有 `today is None` 时才从锁内时点派生：

```python
now = tx.moment.isoformat()
if today is None:
    today = verdict_day(now, None)
```

（`stage == "list" or not register` 那条分支同理：`today` 非空时不要再拿 `now` 去校验它。B19 要的「判门与入账同一时点」由 `now` 保证，与 `today` 无关。）

**判据**：

```powershell
python -X utf8 -m unittest tests.test_drawing_contract tests.test_check_registry tests.test_change_dependency_e2e tests.test_baseline_gate
```

变异证据：把 `if today is None:` 去掉（恢复无条件 `verdict_day`）→ 上述用例重新抛 `ValueError`。

## 回归 4：历史夹具的校验顺序与真实 `append` 不一致

**现象**：`tests.test_ledger.AppendTest.test_capability_rejected` 在 HEAD 绿，现在红：期望 `CapabilityError`，实际抛 `PayloadSchemaError: prd.registered payload 形状不合（E_PAYLOAD_SCHEMA）：缺必填键 [...]`。

**根因**：真实 `Ledger.append` 的顺序是「事件类型 → 角色/能力 → payload 校验」，所以非法角色在坏 payload 之前就被拒。`tests/registration_support.py:19` 的伪造器把 `validate_payload` 放在最前，于是本来要测「角色不对必须拒」的用例先撞上 payload 形状。

**修法**：伪造器先做与 `Ledger.append` 同序的角色检查（用 `ledger_core.allowed_roles`，消息与 `ledger_store.append` 保持一致、抛 `CapabilityError`），再 `prepare_append_payload` + `validate_payload`。其余行为（拒写本仓账本、`registration_fixture` 标记、head 链）不动。

**判据**：`tests.test_ledger` 全绿；`tests.test_registration_transaction`（含「伪造历史后接真实 append，账本仍可 verify」那条）仍绿。

## 回归 5：两个非 PRD 的码被塞进了 PRD 码表

**现象**：`tests.test_codes_have_fix` 3 条全红，`tests.test_arch_progression.test_arch_source_codes_are_registered` 红。细节：
- `len(CODES) == 35`，现在 **37**；
- `test_every_code_has_fix`：`W_ARCH_PRE_EFFECTIVE_FIXTURE` 不以 `E_` 开头；
- `test_every_code_is_in_the_contract_doc`：`E_REVIEW_RECORD_MISSING`、`W_ARCH_PRE_EFFECTIVE_FIXTURE` 不在 `docs/PRD.draft.md`；
- `source_codes() - KNOWN_REJECT_CODES` 多出 `E_ARCH_BLOCK_JSON`。

**根因**：`src/codist/codes.py` 的 `CODES` 是**PRD 校验码表**，带三条不变量（恰好 35 条、全 `E_` 前缀、每条写进 PRD 契约文档）。b9 为图省事把文档收据门与 ARCH 夹具告警两个码加进了这张表；而 `arch_register.py` 新写的 `E_ARCH_BLOCK_JSON`（不是新码，`arch_schema.py:85/87` 早就在报）又根本没进任何码表。

**修法**：
1. 把 `E_REVIEW_RECORD_MISSING`、`W_ARCH_PRE_EFFECTIVE_FIXTURE` 从 `codes.py` **移出**，放到它们的同类所在的表（`src/codist/drawing_codes.py` 的 `OTHER_CODES` 与告警码段；同文件的 `W_ARCH_PLANNED_MATERIALIZED` 就是现成例子）。`code_registry.KNOWN_REJECT_CODES` 会自动包含它们，别改那个并集逻辑。
2. 把 `E_ARCH_BLOCK_JSON` 登记到 `drawing_codes.py` 的 ARCH 码段（与 `W_ARCH_*` 同文件），**不要**放进 `codes.py`。
3. `arch_register.py` 里的码字面量不要改。

**判据**：`len(CODES)` 回到 35；`tests.test_codes_have_fix`、`tests.test_arch_progression` 全绿；`tests/fixtures/emitted-codes.json` 若与码表联动，按仓库既有方式同步且**只增不删**。

## 交回

- 报告写 `dispatch/M10/toolfix-b9/report-r6.md`（不要写 `-o` 指定那个文件）。
- 必跑（五条回归各自的判据命令已在上面给出，此外整组回归不许退）：
  - `python -X utf8 -m unittest tests.test_registration_transaction tests.test_registration_r4 tests.test_document_registration_cutover tests.test_arch_register tests.test_prd_registration`
  - `python -X utf8 -m unittest tests.test_ledger tests.test_ledger_view tests.test_registration_r4`
  - `python -X utf8 -m unittest tests.test_drawing_amend tests.test_drawing_lifecycle tests.test_drawing_archive tests.test_drawing_reopen tests.test_drawing_arch_pin`
  - `python -X utf8 -m unittest tests.test_milestones tests.test_milestones_confirm tests.test_milestone_arch_gate tests.test_m10_grant`
  - `python -X utf8 -m unittest tests.test_codes_have_fix tests.test_arch_progression tests.test_arch_v4_gates tests.test_arch_confirmation tests.test_arch_selection`
  - `python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .`（0）
  - `python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .`（pass）
  - `git diff --check`（0）
- 结尾 `STATUS: done | blocked`。
