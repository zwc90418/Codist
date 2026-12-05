# C8-A r6：r5 漏了一条回归（新错误码未登记）

r5 报告写「99 项通过」，但督导复跑失败：

```
FAIL: tests.test_arch_progression.ArchProgressionTest.test_arch_source_codes_are_registered
AssertionError: Items in the first set but not the second: 'E_ARCH_CLOCK_STRUCTURE'
```

原因：`src/codist/arch_clock.py` 新增了 `E_ARCH_CLOCK_STRUCTURE`，但没进拒绝码登记表（`KNOWN_REJECT_CODES` 的聚合来源）。处理：

1. 把 `E_ARCH_CLOCK_STRUCTURE` 登记到**码表的正确归属**（`arch` 侧的码表；若是 `drawing_codes.OTHER_CODES` 还是 `codes`/`arch` 专表，你自己按现有惯例判断并说明理由）。
2. `docs/DRAWING-CODES.md` 若列了 `E_ARCH_*` 码表，同步一行。
3. 复跑：
   `& $py -m unittest tests.test_arch_progression tests.test_arch_clock_shape tests.test_arch_v4_gates tests.test_arch_review tests.test_arch_register tests.test_review_record_gate tests.test_drawing_codes_have_fix tests.test_m5c_rules tests.test_capability_claim_binding -q`
   必须 `OK`；把输出贴进报告。**这次不许只跑自己新写的模块。**

硬规矩同 r5（不改 ARCH/ratchet/prd 正文/ledger/reviews/milestones/drawings；不写 Git；不跑全量 discover；不 nest codex）。报告 `dispatch/C8-A/report-r6.md`，首行 `STATUS: done|blocked`。
