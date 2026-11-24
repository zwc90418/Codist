# R05-A 督导验收（2026-11-24T21:40+08:00）

- 派工：`dispatch/M8/REPAIR-03/R05A/`，agy `gemini-4-neon-high` / high，`exit 0`，耗时 2632 s。
- worker 自报 `STATUS: blocked`：**不是失败**，是它按硬规矩 #1 拒绝越权改 `docs/DRAWING-CODES.md` 与三处夹具，主动申请补授权。行为正确。

## 验收结论：通过（含督导补的 3 处写集外同步）

| 项 | 结果 |
|---|---|
| T02 schema 2/3 位 + 切片序号归一 + fix 两因 | 采用；`drawing_arch_pin.py` 零改动（713/713） |
| T03 `_protected` 只加 placeholder 与 dry-run（不整片禁 `reviews/**`） | 采用；400→400 净增 0 |
| T03 dry-run 首注册要完整 64 位 hash + 带时区 `at:` | 采用；341→356 |
| 行数预算 | 全部达标（见 `report.md` 表） |
| 自评审 | r1→r2 两轮，写集内 P0/P1/P2/P3 全 0 |
| 全量套件 | **3640 tests OK (skipped=3)**（`fullsuite-r05a.log`） |
| 12 道门禁 | 全 0（`claims` 用 M8 收口同口径非 strict） |

## 督导补的三处同步（原因：新规则要求 dry-run 头变更，属测试/文档派生面）

1. `docs/DRAWING-CODES.md`：`E_ARCH_STALE` 行改成与 `drawing_codes.py` 一致的两因文案（`test_drawing_codes_have_fix` 的投影断言要求逐字相等）。
2. `tests/test_artifact_closure.py:512`：内联 dry-run 补 `at: 2026-11-24T20:00:00+08:00`。
3. `tests/fixtures/{amend-cycle/dispatch/DRW-9002,scope-change/dispatch/DRW-9004}/dry-run.md`：8 位前缀换成完整 64 位 `drawing_hash:` 并补 `at:`（哈希用 `drawing_parse` + `drawing_hash` 实测，与夹具正文一致）。

## 未解决（记债，不在本轮）

- `codist.claims check --strict` 在 HEAD 与本轮均红（`E_CLAIM_SHAPE` / `E_CLAIM_STALE` 数百条，`claims.json` 与新切分器形状不一致）。M8 收口的 04 门用的是非 strict 口径，所以一直没暴露。记 `M9-CLAIMS-STRICT`。
