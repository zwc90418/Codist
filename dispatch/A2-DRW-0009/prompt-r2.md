# A2-1r2：DRW-0009 rev3 收口（放两个权限，其余不变）

上一轮 `STATUS: blocked`，我看过了：`@7` 形状、pin、两条接线负例（`E_BLOCK_MISSING` / `E_ENTRY_UNREACHABLE`，都真跑到了边）
以及 4 个定向单测都成立。挡住的两条**不是契约缺口，是我合同写窄了**，本轮放开：

## 放开的两个权限

1. **可以写 `dispatch/DRW-0009/dry-run.md`**（只追加，别改 rev1/rev2 段）。
   这正是 `E_DRY_RUN_OPEN` 读的文件（`src/codist/drawing_relations.py:339`）。追加一节 `## rev3（2026-11-18）`：
   - `drawing_hash` 前缀 `7066f358`（签字后如字节变了，用新值并注明「签字前草稿」）、
   - 两个 step（C-01/C-02）与两条接线负例（W-01/W-02）的真实结果（命令、退出码、证据路径），
   - 与 `@4` 相比本轮补了什么、**没有**改验收语义。
2. **可以在临时根里做真实注册**（AC-86 的「补齐后注册成功」）。
   - 只限 `tempfile.TemporaryDirectory()` 里的根；**绝不写仓库账本**（`ledger/`）、`prd/`、`arch/`、`reviews/`、其它 `drawings/`。
   - 做法：用 `codist.scaffold` 的 `propose` 产出骨架 → 补成一份完整的 `@7` 机器块 → 在临时根用**真实**注册入口
     （`codist.drawing` 的注册函数，需要评审门就配临时根的占位/评审记录）注册 → 断言成功且临时根账本出现 `drawing.validated`；
     再把那条依赖删掉 → 断言被拒并列出缺口（`E_ENTRY_UNREACHABLE` 或实际的缺口码）。
   - 这两半都写进 `tests/test_scaffold_gate.py`（只补不删既有断言），用 AC-86 的四个小句各自断言：
     ① 产出骨架、不写注册产物；② 少依赖被拒并列缺口；③ 补齐后注册成功；④ 同输入连跑两次逐字节相同。

## 其余要求不变

- `drawing check --stage list drawings/DRW-0009.md` 的目标：**只剩 `E_PLACEHOLDER_MISSING`**
  （`E_DRY_RUN_OPEN` 必须消失）。
- 重算并落盘证据：`run/dryrun/summary.json`、`run/negatives/summary.json`、`run/01-check-list.out`、
  `run/02-target-tests.out`；`receipt.md` 补这两条的处置；`report.md` 改 `STATUS: done` 或继续 `blocked`
  并写清卡在哪条规则。**不要签字、不要注册仓库、不要 Git、不要跑全量、不要起评审。**
- 硬规矩不变：不改验收语义、不删既有断言、不把未验写成已验。`blocked.md` 处理完就删掉。
