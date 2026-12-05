drawing_hash: bfc7db209fc36478d7e8e136bdd4e8b0029a6bc5687476da0d23b45e02897c3e
at: 2026-11-25T06:51:41+08:00
# 干跑结论：有缺口
## 缺口清单

1. [P1] **上游 pin 落后**：草稿钉 `PRD-0001 rev39`（`35fdee14…`）与 `ARCH-0001 rev33`（`a9ee91d3…`），而两者已分别升到 rev40（`54fae0af…`）与 rev34（`4e52872e…`）；按草稿注册会与已注册上游不一致。
2. [P1] **AC 认领与 case 集合脱节**：rev40 把 AC-198/199/200/202 的 case 扩到 19 条（AC-198:6、AC-199:5、AC-200:4、AC-202:4），而草稿的 `traces.ac_refs` 由 T02 与 T03 双认 AC-198、T01 与 T06 双认 AC-202；上游任务在其依赖顺序里无法证全下游 case，干跑报 `E_AC_CASE_UNPROVEN` 11 条。
3. [P1] **验收命令与 PRD 不一致**：草稿的 `steps[].run.cmd` 是照 rev39 的 case 写的，rev40 改了 case 集合与命令，导致 17 条已认领 case 的 `expected.run` 没有任何步骤执行（`E_AC_NOT_EXECUTED` 17 条）。
4. [P2] **四条交付物的"无人消费"警告**：`W_ARTIFACT_UNUSED_EXEMPT` 覆盖 T03–T06 的 `D-01`，消费方是 M9b 才接线的下游（简报/预检/租约/临时任务）。

## 处置

| 编号 | 处置 |
|---|---|
| 1 | 已闭环：移入 `drawings/DRW-0025.md` 时把 7 处 `"rev": 39` 与 1 处 `"revision": 33`、两组 pin hash（共 10 处）以及正文表格两行一并钉到 PRD rev40 / ARCH rev34；`prd`/`architecture.arch` 与已注册版本逐字相等。 |
| 2 | 已闭环：按 AC 文本重排主责——AC-198 归 **T03**（`supervisor_reconcile`，c2/c3/c4/c6 是有信封对账、死进程 `dispatch.reconciled`、存活孤儿不结算、混合账本回放），T02 只保留 c1/c5 的边界点名并在 `expect` 写明由 T03 收口；AC-202 归 **T06**（软预算/安全垫/熔断），T01 只做配置段。11 条 `E_AC_CASE_UNPROVEN` 归零，且未用假步骤换取。 |
| 3 | 已闭环：19 个 case 的验收命令逐字对齐 PRD rev40 的 `expected.run`，并让点名 `AC-xxx/cN` 的 `expect` 与执行该命令的 `run` 落在同一步或明确的先后步；`E_AC_NOT_EXECUTED` 17 → 0。 |
| 4 | 接受为 warn：豁免本身已登记 `owner=supervisor` + 理由（M9b 的 `DRW-0026` 才接线消费），本图注册不因它阻断；M9b 出图时若仍未接线，才升级处理。 |

## 我确认没问题的点

- 6 个任务的 `depends_on` 无环，`entry=T01`，`kind` 与 `touches` 的写集互不重叠。
- `scope.req_refs=[REQ-172, REQ-173, REQ-174, REQ-176]` 与 4 条 AC 的归属一致；AC-201/203–207 属 M9b，本图未认领。
- 禁写集仍含 `prd/ arch/ drawings/ ledger/ reviews/ reqdiscuss/` 与三份治理文件；`forbidden` 未放宽。
- 干跑时的 `--stage list` 真实输出留在 `dispatch/DRW-0025/dry-run-before.txt`（改动前）与 `dispatch/DRW-0025/list-after.txt`（改动后）。
