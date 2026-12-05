STATUS: done

| 文件 | 改了什么 | 证据 |
|---|---|---|
| `src/codist/arch_review.py`、`src/codist/arch_ratchet.py`、`arch/ratchet.json` | 移除规模到期判据及 46 个 `due`，保留增长、审批和新文件超线门禁。 | `run/03-tests.out`、`run/04-rev21-before.out`、`run/05-rev21-after.out` |
| `src/codist/arch_clock.py`、`arch/clock-allowlist.json` | 4 条记录时间戳的例外改为永久。8 条限期例外保留原到期值。 | `run/03-tests.out`、`run/04-rev21-before.out`、`run/05-rev21-after.out` |
| `src/codist/arch_register.py` | 组件新增 REQ 与 `layers` 或 `modules` 变更对应的 `REQ-94` 取并集。空范围拒绝时给出具体原因。 | `run/03-tests.out`、`run/06-focused-regressions.out` |
| `tests/test_arch_*.py`、`tests/test_review_record_gate.py` | 棘轮门禁测试使用新基线形状，直接调用以旧 `due` 验证逾期无 finding。删组件的夹具也重分配了模块，因此断言改为缺少 `REQ-94` 覆盖仍拒。另测只改层时覆盖齐全可注册，只改标题时范围为空。 | `run/03-tests.out`、`run/06-focused-regressions.out` |

## 行为差异表

| finding | 改前 | 改后 |
|---|---|---|
| `E_ARCH_RATCHET_OVERDUE` | rev21 有 46 条 | 0 条 |
| `W_ARCH_RATCHET_APPROVED` | rev21 有 5 条 | 仍为 5 条 |
| `E_ARCH_RATCHET_GROWTH` | 超出登记且无足额审批则拒绝 | 仍拒绝 |
| `E_ARCH_RATCHET_NEW` | 未入基线且超过 400 行则拒绝 | 仍拒绝 |
| `E_ARCH_CLOCK_READ` | rev21 有 12 条到期 | 8 条到期。未登记调用和未命中登记仍拒绝。 |
| `E_FIELD_MISSING`（评审范围） | 只有层或模块变更时按空范围拒绝 | 缺 `REQ-94` 覆盖时从 `/coverage/req_refs` 拒绝，覆盖齐全可注册。只改标题时仍从 `/artifact/scope` 拒绝，诊断点名 `layers/modules`。 |
| `E_ARCH_PRD_NOT_LATEST` | 当前 ARCH 钉 PRD rev33，已注册 PRD 为 rev34 | 同一条 error |

## 验证输出

`& $py -m codist.arch check arch/ARCH-0001.md` 前后均退出 2。`run/01-arch-check-before.out` 与 `run/02-arch-check-after.out` 的 SHA-256 相同。

~~~text
E_ARCH_PRD_NOT_LATEST /prd/rev: PRD-0001 已登记到 rev34；pin 必须钉最新（当前 pin rev33）
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/arch_register.py: src/codist/arch_register.py 从 470 增到 482，审批上限 493
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/arch_schema.py: src/codist/arch_schema.py 从 482 增到 489，审批上限 489
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/drawing_arch_pin.py: src/codist/drawing_arch_pin.py 从 723 增到 727，审批上限 727
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/drawing_codes.py: src/codist/drawing_codes.py 从 768 增到 808，审批上限 808
W_ARCH_RATCHET_APPROVED /ratchet/src/codist/milestones.py: src/codist/milestones.py 从 947 增到 948，审批上限 948
W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated: 预算尚未校准
~~~

`run/probe_rev21.py` 前后均退出 0。两份输出的 `non_due_sha256` 分别一致，两清单的非 `due` 字段相同。

~~~text
current_rev=21                       before -> after
arch_ratchet.check                       51 -> 5 findings
arch_ratchet.check_repository            51 -> 5 findings
arch_review.check_ratchet                51 -> 5 findings
arch_clock.check                         12 -> 8 findings
~~~

指定单测 `run/03-tests.out` 输出 `Ran 42 tests`、`OK (skipped=1)`。跳过项为 Windows 创建目录符号链接缺权限（WinError 1314）。补充回归 `run/06-focused-regressions.out` 输出 `Ran 37 tests`、`OK`。`run/07-scope-audit.out` 记录 `git diff --check` 退出 0，四个生产文件的行数变化分别为 299 → 295、482 → 482、56 → 54、121 → 121（依次为 `arch_review`、`arch_register`、`arch_ratchet`、`arch_clock`）。

## 没做的事与风险

- ARCH rev21 的 PRD pin 和 `service → io` 声明、17 条越层真债、8 处限期读钟均留给后续施工。
- 全仓搜索仍命中 `src/codist/drawing_codes.py` 的诊断码注册项、`docs/DRAWING-CODES.md` 和历史派工及收据。这些文件均在改动白名单之外。Propose 先核对旧图纸与历史评审对该码的读取依赖，再同步登记表与文档，保留历史收据。`arch/ARCH-0001.md` §9 的旧图纸到期措辞也留待获准升版时核对。
