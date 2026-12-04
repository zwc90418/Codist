STATUS: blocked

B7 的授权记录路径已修通。C-3 两次退出 1，达到派工书的重试上限。未修改的 `HEAD`（`3c4c6176`）在独立副本中也出现了本轮同样的 50 个失败，另外多出 1 个 spool 子用例失败。共同失败都位于 `test_m10_dispatch_wiring`，主要错误为 `E_REVIEW_RECORD_STALE`，原因是已有 bundle 缺少对应的 host admission 记录。C-3 全绿仍待单独处理。证据见 [第一次运行](../../../run/toolfix-b7/03-regression-attempt1.out)、[HEAD 对照](../../../run/toolfix-b7/03-regression-baseline.out) 和 [失败项比较](../../../run/toolfix-b7/03-regression-compare.out)。

## 改动

- `GRANT_SCOPE_FIELDS`（`src/codist/ledger_shapes.py:392`）登记 `repair_amend@1`，复用 `_tagged_violations` 约束必填键、未知键和精确类型。`_grant_scope_violations`（同文件第 437 行）检查图纸 ID 的 `DRW-[0-9]+` 形状以及正整数版本。
- `_requires` 和 `_optional`（同文件第 35 行）共用同一个字典构造器，合并原有重复实现并保留现有声明写法。`GrantCli.record`（`src/codist/grant.py:141`）继续通过账本完成校验和追加，现有 `_repair_grant_matches` 直接匹配产出的事件。
- `test_record_repair_amend_grant_matches_authority`（`tests/test_m10_grant.py:177`）验证 CLI 记录的账本事件能被授权判据匹配。`test_record_repair_amend_grant_rejects_invalid_scope`（同文件第 193 行）验证非法 ID、零版本、布尔版本和未知字段均被拒绝。

## 验收

修复前，同一 `grant record` 命令在副本根退出 1，报 `E_SEGMENT_TAMPERED`，并列出旧 scope 闭集。[复现输出](../../../run/toolfix-b7/00-repro.out)

| 项 | 命令或检查 | 结果和证据 |
|---|---|---|
| C-1 | `-m codist.grant --root run/toolfix-b7/sandbox record`，其余参数按派工书 | 退出 0，`grant.recorded` seq 1690。[输出](../../../run/toolfix-b7/01-grant.out) |
| C-2 | `-m unittest tests.test_m10_grant` | 退出 0，22 项通过。[输出](../../../run/toolfix-b7/02-test.out) |
| C-3 | `-m unittest tests.test_m10_repair tests.test_m10_dispatch_wiring` | 两次均退出 1，各运行 42 项，报告相同的 50 个失败（含子用例）。[复跑输出](../../../run/toolfix-b7/03-regression.out) |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | 退出 0，报告 `W_ARCH_BUDGET_UNCALIBRATED`。[输出](../../../run/toolfix-b7/04-arch.out) |
| C-5 | `git diff --check -- src/codist tests` | 退出 0，输出为空。[输出](../../../run/toolfix-b7/05-diff-check.out) |
| C-6 | 核对两个源文件的物理行数 | `ledger_shapes.py` 605 → 604，`grant.py` 255 → 255。[输出](../../../run/toolfix-b7/06-budgets.out) |

**真实账本零写入。** 授权事件仅写到 `run/toolfix-b7/sandbox/ledger/`。真实 `ledger/` 的文件清单、SHA-256 和修改时间均与运行前一致。没有提交，也没有执行 amend。[账本核对](../../../run/toolfix-b7/08-ledger-integrity.out)

**DRW-0056 rev6 当前仍不能执行 amend。** 沙箱全链校验后的事件 1690 已通过授权判据。只读核对显示活动与最新已校验版本均为 rev5，修补次数已用 4 次，有效预算为 3 次。若在真实账本补齐授权，现有预算检查仍会以 `E_SCOPE_FROZEN` 拒绝 rev6（`src/codist/drawing_rituals.py:113`）。[只读核对](../../../run/toolfix-b7/07-rev6-preconditions.out)
