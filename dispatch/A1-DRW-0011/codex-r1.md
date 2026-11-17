结论: pass-with-notes

P0: 没有发现。

P1: 没有发现。F-01～F-05 均已实质修复：

- `drawings/DRW-0011.md:219`：13 条 wiring 均有 `negative.error_code`；内部边使用死路、闭集外码、收口派工、重复 note、`max_bytes=0` 等行为负例；W-08/W-09 明确 `shared-by-design`。
- `drawings/DRW-0011.md:764`：T02 新增 C-03，断言 CLI 入口在坏阶梯表上退出 2 且返回 `E_BLOCK_CODE_INVALID`，并进入 `expected` X-03 与 `done_when.evidence`。
- `drawings/DRW-0011.md:1085`、`:1088`：AC-15 与两条 `must_not` 分开约束 post 不进本轮队列、督导 poll 五秒内独立接手。
- `drawings/DRW-0011.md:60`：service 仅依赖 domain，`must_not_depend_on` 含 io；wiring 无 service→io。
- `drawings/DRW-0011.md:1005`、`:1040`、`:1170`：原子发布统一描述为 `os.link`。

P2: 没有阻断性问题。迁移保留 13 条 wiring、既有断言与交付物，新增 T02-C-03、夹具覆盖和 `do/intent/expect`；PRD/ARCH pin 已更新为 rev33/rev19。干跑 17/17 步、负例 13/13 条均匹配，W-08/W-09 夹具账本只有一条 `drawing.closed`，成对事件数为 0。

P3/notes:

- 证据目录实际为 `dispatch/A1-DRW-0011/neg/closed-drawing/**`，不存在用户列出的 `run/neg/*` 路径；命令本身可按图纸与 `run/negatives/*.out` 复跑。若注册门要求固定路径，应补一份路径映射或调整收据。
- 当前工作区还显示 `ledger/current.jsonl` 与 `dispatch/A1-DRW-0004/report.md` 有其他改动；其中 ledger 的 seq267 是已知解冻授权，无法仅凭只读状态归因于本 worker。