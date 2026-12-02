# DRW-0049 rev3 / T01 第三轮回执

**结论：P0-1、P0-2、P1-3、P1-4 均已实现；不能标记验收通过。指定四组中三组通过，`arch check` 无 `block`；第三组有 13 个既有夹具断言与 P0-2 新规则冲突。**

## 逐项对照

- **P0-1**：`arch_headroom.allowed_to` 是额度算术的唯一实现，`ceiling` 与回放复用。回放只从被引用授权读取可选布尔 `single_grant`，缺省为 false。`limit` 默认 400，可由调用方注入；T02 仍负责接入运行时配置。真实文件与账本夹具验证 `400→600` 放行、`400→601` 拒绝、单次 `400→800` 放行及 `400→801` 拒绝，超额阻断包含 `from`、`to`、`allowed_to`。
- **P0-2**：授权与分配的 `milestone` 必须同值或同时省略。`M10A→M10B`、只省略分配侧、只省略授权侧三种情况均不能追加，也不能通过历史回放取得额度。
- **P1-3**：`pick_allocation` 按 `seq` 倒序跳过坏引用、范围不符、未生效、过期、撤销和超额的分配。有效旧额度仍可用。追加持锁读取已核验前序，检查 `grant_seq` 引用更早的 `grant.recorded`、授权类型和里程碑；拒绝时事件数不变。**IO 层只保证引用完整性**：到期和撤销由服务按消费时点统一求值，不在写入层复制，否则写入时点与回放时点可能采用不同判据。用例验证过期、撤销不阻止追加，但均不能在回放时授予额度。
- **P1-4**：事件闭集精确计数更新为 45，注释注明增量 `ratchet.allocated`；历史差集补登记该事件，保留集合等值断言。

未改生产账本、`arch/`、图纸或其他禁写区；未执行 Git 写操作、`scripts/review.py` 或宿主 Goal。Python `splitlines()` 与 PowerShell 按同一换行集合独立复量一致：`ledger_core` 1002/1010、`ledger_shapes` 552/560、`ledger_store` 500/510、`agents_config` 400/410、`arch_ratchet` 328/400、`arch_headroom` 162/400。

## 验收阻塞与下一步

`tests/test_m10_grant.py:25` 的授权明确包含 `M10A`。该文件第 51、191、216 行的分配夹具却没有 `milestone`，相关正例仍期望 `allocation_valid(...)` 为真。P0-2 要求这些输入返回假，且该测试文件不在 rev3 写集，故未修改、未放宽实现。仅在内存中给这三处分配补 `"milestone": "M10A"`、不改断言，重跑第三组全部 54 项通过（`Ran 54 tests in 8.530s`、`OK`、退出码 0）；这只是定位证据，不替代原命令。**下一步：授权将 `tests/test_m10_grant.py` 纳入写集，补齐三处正例夹具后原样重跑四组。**

## 指定命令证据

系统 `py.exe` 未发现已安装解释器；在验证会话中将 `py` 转发给已安装的 Python 3.12.9，`PYTHONPATH` 指向工作区 `src`，不改配置文件。以下为原命令结果；回溯路径只去掉机器绝对前缀。

```text
py -X utf8 -m unittest tests.test_m10_ratchet_engine
.................
----------------------------------------------------------------------
Ran 17 tests in 0.679s

OK
exit=0
```

```text
py -X utf8 -m unittest tests.test_event_payload_shapes tests.test_arch_schema_versions tests.test_ledger_core_closure
...........................................
----------------------------------------------------------------------
Ran 43 tests in 0.391s

OK
exit=0
```

```text
py -X utf8 -m unittest tests.test_m10_grant tests.test_arch_review tests.test_arch_v4_gates tests.test_arch_ratchet_anchor
FFFFF.FF.F.F.FFF.....F..................................
======================================================================
FAIL: test_allocation_and_list_share_as_of_time (tests.test_m10_grant.Grant.test_allocation_and_list_share_as_of_time)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 272, in test_allocation_and_list_share_as_of_time
    self.assertTrue(self._allocation_valid(target))
AssertionError: False is not true

======================================================================
FAIL: test_allocation_invalid_after_legacy_revoke (tests.test_m10_grant.Grant.test_allocation_invalid_after_legacy_revoke) (field='grant_id')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 233, in test_allocation_invalid_after_legacy_revoke
    self.assertTrue(self._allocation_valid(target))
AssertionError: False is not true

======================================================================
FAIL: test_allocation_invalid_after_legacy_revoke (tests.test_m10_grant.Grant.test_allocation_invalid_after_legacy_revoke) (field='capability_ref')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 233, in test_allocation_invalid_after_legacy_revoke
    self.assertTrue(self._allocation_valid(target))
AssertionError: False is not true

======================================================================
FAIL: test_allocation_invalid_after_legacy_revoke (tests.test_m10_grant.Grant.test_allocation_invalid_after_legacy_revoke) (field='cause_seq')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 233, in test_allocation_invalid_after_legacy_revoke
    self.assertTrue(self._allocation_valid(target))
AssertionError: False is not true

======================================================================
FAIL: test_allocation_invalid_after_revoke (tests.test_m10_grant.Grant.test_allocation_invalid_after_revoke)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 218, in test_allocation_invalid_after_revoke
    self.assertTrue(arch_ratchet.allocation_valid(events, allocation, NOW))
AssertionError: False is not true

======================================================================
FAIL: test_allocation_requires_headroom_scope_for_valid_arch (tests.test_m10_grant.Grant.test_allocation_requires_headroom_scope_for_valid_arch)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 261, in test_allocation_requires_headroom_scope_for_valid_arch
    self.assertTrue(self._allocation_valid(self._headroom()))
AssertionError: False is not true

======================================================================
FAIL: test_allocation_requires_integer_envelope_revision (tests.test_m10_grant.Grant.test_allocation_requires_integer_envelope_revision) (revision_type='int')
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 256, in test_allocation_requires_integer_envelope_revision
    self.assertIs(self._allocation_valid(persisted), expected)
AssertionError: False is not True

======================================================================
FAIL: test_decimal_revoke_cannot_precede_its_grant (tests.test_m10_grant.Grant.test_decimal_revoke_cannot_precede_its_grant)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 451, in test_decimal_revoke_cannot_precede_its_grant
    self.assertTrue(self._allocation_valid(grant))
AssertionError: False is not true

======================================================================
FAIL: test_expiry_listed_and_allocation_invalid (tests.test_m10_grant.Grant.test_expiry_listed_and_allocation_invalid)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 193, in test_expiry_listed_and_allocation_invalid
    self.assertTrue(arch_ratchet.allocation_valid(events, allocation, NOW))
AssertionError: False is not true

======================================================================
FAIL: test_legacy_ambiguity_history_is_not_an_open_conflict (tests.test_m10_grant.Grant.test_legacy_ambiguity_history_is_not_an_open_conflict)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 468, in test_legacy_ambiguity_history_is_not_an_open_conflict
    self.assertTrue(self._allocation_valid(first))
AssertionError: False is not true

======================================================================
FAIL: test_legacy_capability_only_revocation_matches_allocation_and_list (tests.test_m10_grant.Grant.test_legacy_capability_only_revocation_matches_allocation_and_list)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 340, in test_legacy_capability_only_revocation_matches_allocation_and_list
    self.assertTrue(self._allocation_valid(target))
AssertionError: False is not true

======================================================================
FAIL: test_legacy_exact_reference_beats_conflicting_cause_seq (tests.test_m10_grant.Grant.test_legacy_exact_reference_beats_conflicting_cause_seq)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 292, in test_legacy_exact_reference_beats_conflicting_cause_seq
    self.assertTrue(self._allocation_valid(second))
AssertionError: False is not true

======================================================================
FAIL: test_revoke_targets_recorded_grant_id (tests.test_m10_grant.Grant.test_revoke_targets_recorded_grant_id) (legacy_field='capability_ref', now=datetime.datetime(2026, 11, 30, 0, 9, tzinfo=datetime.timezone(datetime.timedelta(seconds=28800))))
----------------------------------------------------------------------
Traceback (most recent call last):
  File "tests/test_m10_grant.py", line 112, in _assert_legacy_target_fixed_at_revoke
    self.assertIs(self._allocation_valid(future), future_visible)
AssertionError: False is not True

----------------------------------------------------------------------
Ran 54 tests in 8.880s

FAILED (failures=13)
exit=1
```

```text
py -X utf8 -m codist.arch check arch/ARCH-0001.md --json
{
  "findings": [],
  "warnings": [
    {
      "code": "W_ARCH_PLANNED_MATERIALIZED",
      "severity": "warn",
      "path": "/modules",
      "message": "src/codist/arch_headroom.py 已落盘但 ARCH 仍标 planned（施工期告警；转正前禁止 arch register 与收口）",
      "fix": "已登记 planned 且在 target_state 的源码文件已在施工期落盘；仅 arch check CLI 告警放行，转正为 existing 前禁止 arch register 与收口"
    },
    {
      "code": "W_ARCH_BUDGET_UNCALIBRATED",
      "severity": "warn",
      "path": "/drivers/7/calibrated",
      "message": "预算尚未校准"
    }
  ]
}
exit=0
```
