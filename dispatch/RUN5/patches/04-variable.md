
---

## 本轮变量：图纸必须用 `codist/drawing@7`（run5，2026-11-11）

这一轮的工具与 run4 相同，唯一区别是**图纸契约是 `@7`**。`@7` 在 `@6` 之外多三处硬要求，
违反时 `codist drawing check` 会拒绝并给出错误码；六个错误码的判据写在
`docs/DRAWING-CODES.md` 的 §8.21 表里，先读表再写图。

1. **每一步四件套**：`do`（这一步具体做什么）、`intent`（`"red"` 或 `"green"`）、
   `expect`（能观察到什么）、`run{id, cmd, expect_exit}`。
   - red 步骤：`run.expect_exit` 必须非 0；`expect` 必须点名一条真实调用边（本图的
     `EP-xx` 入口或 `W-xx` 接线节点），说明"这条命令会在哪条边上失败"。
   - green 步骤：`run.expect_exit` 必须是 0；`expect` 必须写到可观察的 token（路径、
     退出码、断言名），不能只写 `ok` / `maybe` 这类词。
2. **每个交付物二选一**：要么 `produces{kind, ref}`（指向本图模块、`authority_of`、
   入口或 `kind=test` 的测试目标），要么 `infrastructure{owner, reason}`。
   `kind=test` 的 `ref` 必须落在 `tests/`：已存在的测试文件、本任务 `created` 会创建的
   `tests/` 路径、或 dotted 目标（如 `tests.test_x.Case`）。指向 `src/` 会被拒。
3. **闭集与覆盖**：`wiring` 的每个节点都要从入口可达；`triggers` 只能引用本图/本 PRD
   真实存在的对象；技术选型必须是 ARCH 允许集合的子集；任务 `created` 里的每个路径都要
   被某个交付物的 `produces` 覆盖。

写完后按顺序跑：

```bat
codist drawing check drawings/DRW-0001.md --stage list
codist drawing check drawings/DRW-0001.md
```

报错按 §8.21 的错误码逐条修；**不要为了过门禁删步骤、删交付物或把 red 改成 green**，
如果确实是契约与沙箱现实冲突，按上面的边界写 `docs\blocked.md`。
