# DRW-0008 rev5（第三次）：重跑对账 → `@7` 迁移 + 重钉

前两轮都 `propose(repair)` 停在同一个结论：图纸要验的分句当时**没有生产门禁**（见 `dispatch/A2-DRW-0008/blocked.md`）。
两件事已经落地并提交，本轮前提变了：

1. **C4**（`1992591`）：`arch/ARCH-0001.md` 升 `codist/arch@4` rev20（账本 seq283）。`check_block` 现在接
   `arch_model.check_completeness`、`arch_ratchet.check_repository`、`arch_clock.check`、`arch_drivers.check`、
   `arch_drivers.budget_warnings`、`arch_contract`（`gaps` / `plan_only` / `mode` / `components[].rejects`）。
2. **C6**（`7fb6036`）：AC-104.4 的源码越层增量门（`arch_layers.scan_imports` / `check_imports`，
   基线 `arch/layers-allowlist.json` 49 条）。判据与边界见 `dispatch/C6/receipt.md`。

## 第一步：重跑对账，先出事实

按 `dispatch/A2-DRW-0008/audit.md` 的十条分句逐条重跑，写 `run/03-audit-matrix.out`。每行：
分句 → 现行门/测试（`文件:行`）→ 实际命令与退出码 → `closed` / `open`。`open` 必须给最小反例。

预期（请自行核实，不要照抄）：

| 分句 | 现在的门 / 覆盖 |
|---|---|
| AC-101.5 同输入双跑逐字节 | `tests/test_arch_cli_json.py`、`tests/test_arch_v4_gates.py:178` |
| AC-102.1 无差距 / 无退役日期 | `arch_contract` 的 `E_ARCH_GAP_MISSING` / `E_ARCH_GAP_INCOMPLETE` |
| AC-102.3 计划当现状 | `E_ARCH_PLAN_ONLY_CLAIM`（`arch_evidence` / `arch_contract`） |
| AC-103.2 无优先级 / 冲突规则 | `arch_drivers.check`（已进 `check_block`） |
| AC-103.3 未校准预算只告警 | `arch_drivers.budget_warnings` |
| AC-103.4 检查器读系统时钟 | `arch_clock.check` + `arch/clock-allowlist.json` |
| AC-104.1 模块映射完整性 | `arch_model.check_completeness` |
| AC-104.4 allowlist 外新增越层 | `arch_layers.check_imports` + `arch/layers-allowlist.json`（C6） |
| AC-104.5 组件缺边界反例 | `E_ARCH_BOUNDARY_MISSING` |
| AC-104.3 检查器拿 ctx | **仍开口**：`G-3`（owner=supervisor，retire_at=M3），本轮只挂账，不得标绿 |

- 结果与上表一致 → 做第二步。
- 还有别的分句 `open` 且需要改生产代码 → `blocked`（`propose(repair)`），只写证据与最小修复面，**不要自己改 `src/`**，不要写 rev5。

## 第二步：写 rev5

- `schema`：`codist/drawing@7`；`revision`：5；形状参照 `drawings/DRW-0009.md`（同为 M2 的 `@7` rev3）。
- `prd`：`{"id": "PRD-0001", "rev": 33, "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"}`
- `arch`：`{"arch_id": "ARCH-0001", "revision": 20, "hash": "77086050a68b881f74882ce34d0a94bc33c2c6adfd41a24aa1b0bbfb29287ddc"}`
- `scope` 保持 REQ-82..85 / AC-101..104。
- `done_when`：每条给可复跑 `cmd`（真实入口 + 期望退出码），指向门禁或点名测试，不写"已实现"。
- `must_not` 必须点名 `AC-104.3`：仍是 `G-3` 限期例外（supervisor/M3），本轮不给注入证据，也不许用
  "时钟扫描通过"或"ctx builder 单测通过"顶替注入。
- `evidence`：指向本轮 `run/*.out`（带行号），不要搬 `@5` 时代的历史证据。
- 增量改动为主：schema / pin / 证据 / `done_when` / `must_not`，正文叙述尽量不动。

## 硬规矩

只改 `drawings/DRW-0008.md` 与 `dispatch/A2-DRW-0008/**`。不改 `src/`、`arch/`、`prd/`、`reviews/`、`ledger/`、
`docs/PROGRESS.md`、别的图纸。不注册、不签字、不 `rebuild`、不跑全量套件、不调 codex。
可以跑 `python -m codist.drawing check drawings/DRW-0008.md --stage list` 与点名的测试；
**不要跑 `--stage full`**（督导来跑）。

## 收据

- `report-r3.md`：`STATUS`、十条分句重跑表、rev5 的 diff 摘要、`--stage list` 退出码；
- `receipt.md` 追加本轮「判据 → 代码位置 → 证据」对应。
