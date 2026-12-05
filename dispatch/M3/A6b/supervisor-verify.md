# A6b 督导复核（三图注册 + M1/M2 重收口）

- 时间：2026-11-05T05:5x–06:1x（Asia/Shanghai）
- 轮次：A6b

## 注册

| 图 | 候选 hash | override | validated | audit |
|---|---|---|---|---|
| `DRW-0001` rev28 | `a7f24df2…` | 153 | 154 | 0 |
| `DRW-0002` rev25 | `db8a0d29…` | 155 | 157 | 0 |
| `DRW-0003` rev16 | `f8293f35…` | 156 | 158 | 0 |

三图均 `codist/drawing@6`，`architecture.arch={ARCH-0001,3,42e3bd4f…}`；0002/0003 的 ref 已升 `DRW-0001` rev28（0002 EP-11 → DRW-0004 rev5）。
`DRW-0001` 的 `ledger_recover` → `_ledger_recover` 已同步 W-10/W-25/T02；T03/D-05 覆盖 rev24/26/27/28，`T03-receipt-rev28.md` 已并入 `dispatch/DRW-0001/T03/receipt.md`。

## 重收口

- `closure check M1` → `ok:true`、`gaps:[]`；`confirm` 追加 **seq159**（`evidence_digest=6a6bd54b…`），复跑 `event_digest_matches:true`。
- `closure check M2` → `ok:true`、`gaps:[]`；`confirm` 追加 **seq160**（`7ffa18cd…`），复跑 `event_digest_matches:true`。
- 账本 152 → **160**：三图 6 条（153–158）+ M1/M2 重收口 2 条（159/160），正好用满 A6b 授权。

## 复核与测试修正

- codex（`dispatch/M3/A6b/codex.md`）：**P0=0 / P1=0 / P2=0**。
- 注册后全量测试先暴露 13 条失败，均为“测试仍按旧 revision/schema 或临时 root 缺 `arch/`”：
  - `test_cli_exit` / `test_review_fixes` 的隔离 root 补拷 `arch/`（现在 `@6` pin 需要）；
  - `test_contract_checklist` 的“无 checklist”用例降回 `@5` 并去掉 pin，避免把 pin 门混进八问；
  - `test_declaration_at2` 的 `@2` 降级副本去掉 `architecture.arch`；`test_source_file_is_untouched` 期望改 `@6`；
  - `test_drawing_arch_pin` 的 audit 用例改为 0001/0002/0003 期望 `@6`、其余 `@5`。
  这些是**事实更新**，没有删断言/放宽检查。
- 全量：**Ran 1423 tests / OK**，exit 0（108.240s；`dispatch/M3/A6b/fullsuite.supervisor.log`）。
- 9 图 `audit` 全 0（0001/0002/0003 按 `@6`，0005/0009 按 `@5`）；`plan --check` 一致；`ledger verify --full` 0。
- `tests/fixtures/close-cycle` 已重置到初始 `drawing.validated` 状态并提交（A6b 重收口复跑用）。

## 结论

A6b 通过督导复核。前置债务（claims / CLI 家族 / REQ-74/--help / ARCH / check_registration / ref rev25 / T03 / expected）全部关闭；可以进入 **B1（M3 三张 `@6` 图纸）**。

## A6b 记录收尾（2026-11-05T06:12+08:00）

施工会话在 `e92f21a` 之后补了 `codex.round3.md` 与 `report.md`/`codex.md` 的收尾更新。round3 的
2 条 P1 都是**报告未跟上督导动作**：§6 还写 M1/M2 收口待完成（实际 seq159/160 已完成）、§5 还写
close-cycle fixture 待恢复（实际督导有意重置并提交）。晚到的 `report.md` 已把两处改成最终状态；
**候选内容/注册块无 finding**。因此 A6b 的最终内容结论仍是 **P0=0 / P1=0**（这两条是记录型 P1，
已随本节关闭）。
