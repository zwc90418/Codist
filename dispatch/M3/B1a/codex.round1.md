P0=3 / P1=0 / P2=0

[P0] dispatch/M3/B1a/DRW-0011.candidate.md:1085 — T05 收据交付物没有 `produces`，其 `traces.req_refs` 无本任务带 `produces` 的产物 → 补收据生成 run 与 `produces`，否则触发 `E_ARTIFACT_UNPRODUCED`/`E_TRACE_WITHOUT_ARTIFACT`。

[P0] dispatch/M3/B1a/DRW-0011.candidate.md:1263 — 未有 `confirmation` 字段；@6 严判注册会触发 `E_CONFIRMATION_MISSING` → 候选保持未确认可以，但注册前须由 operator 写入完整确认三元组。

[P0] dispatch/M3/B1a/DRW-0011.candidate.md:1083 — 候选未提供 `dispatch/DRW-0011/dry-run.md` 或其收据证据 → 注册前补齐并关闭干跑缺口，否则有 `E_DRY_RUN_MISSING`。

范围覆盖 REQ-06/07/09/10 与 AC-10/11/12/14/15；未塞入 AC-13、M4/M5 需求。T01→T02→T03→T04→T05 顺序正确，T05 为最后集成；EP-02 的 `created_by:T01`、`resolution_by:["T02"]` 与接线链一致。

交付物均回指 REQ；已有 machine/manual 区分，步骤 run 与 `done_when.evidence` 对应，无伪造命令。五个入口的 `invoke/e2e` 签名一致，正负 wiring 完整，链上符号属主均在 `created_by`/`resolution_by` 内。

`schema=codist/drawing@6`；ARCH-0001 rev3 的 pin 三元组一致；四模块及六层均属 ARCH 闭集。边界交付物未包含 `drawings/**`、`prd/**`、`arch/**` 或账本路径。

未发现未处置 P0/P1 以外问题。

## 环境阻塞项

AC-10、AC-12 在当前环境因 `codist.flow` 等模块尚未实现而产生 `E_AC_UNREACHABLE`；按题定口径不计入图纸 P0/P1。