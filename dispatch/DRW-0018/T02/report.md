# DRW-0018 / T02 报告

**结论：T02 可收**（r4 自评审，P0/P1/P2/P3=0）。REQ-125 已落地：方法级 AST 只对已存在
文件生效；由本图 `created` 覆盖、尚未创建的文件只判路径归属与创建顺序；文件级判据
两向都查。全量 2489 条测试，除 1 条已知既有失败外无新增失败。

| 项 | 内容 |
|---|---|
| 任务 | DRW-0018 / T02「本图创建的测试文件免方法级 AST」（REQ-125 / AC-150；交付物 D-03/D-04/D-10） |
| 关键证据 | C-06…C-09 四条 case 各 `exit 0`；`drawing check ... --stage list` = `pass`；m5b 53 条、m5c 12 条全过；全量 `Ran 2489 tests`，唯一失败是已知既有失败（`DRW-0018.scope.req_refs` 对测试钉住的 PRD rev17，与 T01/T02 无关） |
| 评审轮次 | r1 不可收（P2：既有目录被当“未创建”）→ r2 不可收（P2：断链链接被 `exists()` 当“未创建”）→ r3 不可收（P2：`lexists()` 吞掉权限/ELOOP；P3：收据口径过期）→ **r4 可收（0/0/0/0）** |
| 遗留 P3 | 无。r1 的收据缺席、r3 的收据口径过期均已关闭 |
| 改动范围 | `src/codist/drawing_checks.py`（`check_created_coverage`）；`tests/test_m5c_rules.py`（新增 `CreatedCoverage` 4 case + 3 条边界回归，并清 T01 P3 的四名字逐项断言）；`tests/test_m5b_checks.py`（只迁 `CreatedCoverage` 类）。未改 `prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`、`reqdiscuss/` |

需要督导裁决 / 知悉：

1. **C-05 证据强度**：`DRW-0018` 自身是 `@6`，REQ-125 只在 `@7` 生效，所以
   `py -m codist.drawing check drawings/DRW-0018.md --stage list` 只证明入口不因本次改动
   变红；判据执行证据是 `tests/test_m5c_rules.py::CreatedCoverage` 与
   `TechSubset.test_entry_wiring`。
2. **工作区非本轮改动**：`AGENTS.md` 的 DSH 派工段由外部在会话期间写入、`scripts/`
   是既有 untracked 派工脚本；本 worker 未触碰，未纳入本任务结论。
3. 未 commit / 未 push（按合同）。

证据与评审原文：`dispatch/DRW-0018/T02/receipt.md`、`evidence-r1…r4.txt`、
`full-suite1…4.log`、`codex-r1…r4.md`。
