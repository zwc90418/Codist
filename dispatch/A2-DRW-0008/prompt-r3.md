# DRW-0008 rev5（第三次）：重跑对账 → `@7` 迁移 + 重钉

前两轮都 `propose(repair)` 停在同一个结论上：图纸要验的分句当时**没有生产门禁**（见 `dispatch/A2-DRW-0008/blocked.md`）。
两件事已经做完，本轮的前提变了：

1. **C4**：`arch/ARCH-0001.md` 升到 `codist/arch@4` rev20（seq283，已提交 `1992591`）。`check_block` 现在接
   `arch_model.check_completeness`、`arch_ratchet.check_repository`、`arch_clock.check`、`arch_drivers.check`、
   `arch_drivers.budget_warnings`、`arch_contract`（`gaps` / `plan_only` / `mode` / `components[].rejects`）。
2. **C6**：AC-104.4 的源码越层增量门（`arch_layers.scan_imports` / `check_imports`，基线 `arch/layers-allowlist.json` 49 条）。

## 第一步：重跑对账，先出事实（不许跳过）

按 `dispatch/A2-DRW-0008/audit.md` 的十条分句逐条重跑，写 `run/03-audit-matrix.out`。每行至少：
分句 → 现在的门/测试（`文件:行`）→ 你实际跑的命令与退出码 → `closed` / `open`。
`open` 的必须给最小反例（文件内容 + 期望 vs 实得），不许写"应该已经覆盖"。

预期：`AC-101.5`（同输入双跑逐字节）由 `tests/test_arch_cli_json.py:103`、
`tests/test_arch_v4_gates.py:178` 覆盖；`AC-102.1/102.3`、`AC-103.2/103.3/103.4`、`AC-104.1/104.4/104.5` 均已接门。
**只有 `AC-104.3`（检查器拿 ctx，`G-3`，owner=supervisor，retire_at=M3）仍开口**，这是已记录的限期例外。

- 若重跑结果与上述预期一致 → 直接做第二步。
- 若还有**其它**分句 `open` 且需要改生产代码 → `blocked`（`propose(repair)`），只写证据与最小修复面，**不要自己改 `src/`**，也不要写 rev5。

## 第二步：写 rev5

- `schema`：`codist/drawing@7`；`revision`：5；形状以 `drawings/DRW-0009.md`（同为 M2 的 `@7` rev3）为参照。
- `prd`：`{"id": "PRD-0001", "rev": 33, "hash": "133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"}`
- `arch`：`{"arch_id": "ARCH-0001", "revision": 20, "hash": "77086050a68b881f74882ce34d0a94bc33c2c6adfd41a24aa1b0bbfb29287ddc"}`
- `scope.req_refs` / `ac_refs` 保持 REQ-82..85 / AC-101..104。
- `done_when`：每条给可复跑 `cmd`（真实入口 + 期望退出码；指向门禁或点名测试，不要只写"已实现"）。
- `must_not`：写明本轮不验什么。`AC-104.3` 必须在这里点名：仍是 `G-3` 限期例外（`supervisor` / `M3`），
  本轮不给"已注入 ctx"的证据，也不许用"时钟扫描通过"或"ctx builder 单测通过"顶替注入。
- `evidence`：指向本轮 `run/*.out` 的真实文件（带行号），不要把历史 `@5` 证据原样搬过来。
- 改动应是增量：schema/pin/证据/`done_when`/`must_not` 为主，正文叙述尽量不动。

## 硬规矩

只改 `drawings/DRW-0008.md` 与 `dispatch/A2-DRW-0008/**`。不改 `src/`、`arch/`、`prd/`、`reviews/`、`ledger/`、
`docs/PROGRESS.md`、别的图纸。不注册、不签字、不 `rebuild`、不跑全量套件、不调 codex。
可以跑 `python -m codist.drawing check drawings/DRW-0008.md --stage list` 与点名的测试模块；
**不要跑 `--stage full`**（督导来跑）。

## 收据

- `report-r3.md`：`STATUS`、十条分句的重跑结论表、rev5 的 diff 摘要（改了哪几个字段）、`--stage list` 退出码；
- `receipt.md` 追加本轮判据 → 证据的对应关系。
