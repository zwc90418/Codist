# b9-r9：收掉增量复审的最后三条（P1×1、P2×2）

`dispatch/M10/toolfix-b9/carbon-r5r8.md` 判 fail：P0=0，P1 两条、P2 两条。其中 P1-N6（三行码表文档与常量不一致）
**我已按 `terminal_rows()` 的真实值改好并通过 `tests.test_drawing_codes_have_fix`（13 例 OK）**，不要动 `docs/DRAWING-CODES.md`。
本轮只修剩下三条。

## P1 · `today` 仍能改注册的 RUN-DEBT 阻断结果

**证据**（复审实测）：`register=True` 时，`check_file` 把调用方的历史 `today` 一路带到决定「能不能继续注册」的
RUN-DEBT 到期检查（`drawing.py:365` → `drawing_task.py:128`）。用仓库 `DRW-0005` rev5 与现有债表只读调用：
`today=2026-12-31` → **0 条到期阻断**；`today=2027-01-01` → **2 条 `E_RUN_DEBT_EXPIRED/block`**。
换句话说，调用方给个旧日期，就能在债已到期时把图画注册进去；事件 `at` 用锁内时点也补不回这次漏判。

**修法**：`today` 只许再影响「文档/体检的判定日」，**不许影响写路径的到期阻断**。
- 走 `register=True` 时，RUN-DEBT 到期检查用**锁内日**（`tx.moment.date()`），不用调用方的 `today`；
- 只读 `check`（`register=False`）保持现状（调用方可注入日期做体检）；
- 一旦锁内日判出 `E_RUN_DEBT_EXPIRED` → 阻断、零新增事件、零产物写入。

**判据（必须新增）**：`tests/test_drawing_contract.py`（或 `test_drawing_task.py`，你选近的一处）加一例：
`today` 取到期前、把事务时钟推到到期后 → `register` 退 2 且含 `E_RUN_DEBT_EXPIRED`，并且账本事件数、`drawings/*.json`、
`REGISTRY.json` 的字节前后相等。**反例必须能变红**：把「锁内日」改回调用方 `today` → 该例必须变绿（即不复现阻断），把它抓出来。

## P2 · `.lock/` 目录被当成空账本

`ratchet_inputs.py:55` 现在用「目录项名字减去 `.lock`」判空。若 `.lock` 是个**目录**（或符号链接），该目录里的残留就不可见，
空账本判定被绕过。**修法**：只忽略「名为 `.lock` 的普通、非符号链接文件」；`.lock` 是目录/符号链接时照常拒绝。
补一例反例（`.lock/` 目录 + 一个残留文件 → 必须 `E_SEGMENT_TAMPERED`）。

## P2 · 显式空串与缺参被合并

`milestones.py:728` 的 `--now` 默认 `""`，随后 `args.now or None` 把显式 `--now ""` 也变成缺参，于是门对「没给」和「给了空串」
给出同一条诊断。**修法**：argparse 默认值改成 `None`，直接用 `args.now`（不要 `or`），空串原样交给门。

## 交回

- 报告写 `dispatch/M10/toolfix-b9/report-r9.md`（不要写 `-o` 那个路径）。结尾 `STATUS: done | blocked`。
- 必跑：
  ```powershell
  python -X utf8 -m unittest tests.test_drawing_contract tests.test_check_registry tests.test_change_dependency_e2e tests.test_baseline_gate
  python -X utf8 -m unittest tests.test_audit_impact_grant_gate tests.test_audit_impact_channel tests.test_milestones_confirm tests.test_milestones
  python -X utf8 -m unittest tests.test_registration_transaction tests.test_registration_r4 tests.test_drawing_codes_have_fix tests.test_arch_v4_gates
  python -X utf8 -m codist.arch check arch/ARCH-0001.md --root .    # 0
  python -X utf8 -m codist.drawing check drawings/DRW-0056.md --stage full --root .   # pass
  git diff --check    # 0
  ```
- `tests/test_registration_r4.py`、`tests/test_audit_impact_*.py`、`tests/test_arch_v4_gates.py`、`docs/DRAWING-CODES.md` **一个字都不许改**。
