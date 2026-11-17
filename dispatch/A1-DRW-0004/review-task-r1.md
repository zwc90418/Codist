# DRW-0004 rev6 独立评审任务（A①-7）

你是独立评审者。**只读**，不跑测试套件，不改任何文件，不用 Git。仓库根是 `F:\codist`；所有路径用仓库相对 POSIX。

## 对象

- `drawings/DRW-0004.md`：本轮候选，`codist/drawing@7`、`revision=6`、`drawing_hash=819d053271939e9bd67255ea64a546f26c0f71403c10aade5c821146be04d95a`，pin PRD-0001 rev33 / ARCH-0001 rev19。
- `reviews/DRW-0004.rev5.review.json`：上一轮 fail 记录，P1×4 / P2×1（F-01…F-05）。
- `dispatch/DRW-0004/dry-run.md`：rev6 干跑记录（含命令映射）。
- `dispatch/A1-DRW-0004/run/dryrun/`：逐步骤原始输出。
- `dispatch/A1-DRW-0004/tools/ac92_probe.py`、`ac94_probe.py`：F-02 / F-03 的补充收据。
- `dispatch/A1-DRW-0004/tools/build_rev6.py`：rev5→rev6 的逐项改动脚本（可复核改了什么）。
- `arch/ARCH-0001.md` 的 `modules` / `layers` 表；`prd/PRD-0001.md` 的 REQ-39/73/74/75 与 AC-55/92/93/94；`docs/MILESTONES.draft.md` 的 M2 段。

## 要判什么

1. **F-01…F-05 是否逐条真修**，不是改文案绕过：
   - F-01 每条 wiring 的 `negative.cmd` / `expect_exit` / `error_code` 是否三者一致，是否证明它声明的 `to` 那条边；有没有参数解析拒绝冒充业务拒绝；复用同一条 `negative.cmd` 时是否有 `negative_case` 说明。
   - F-02 AC-92 的「移交、属主变化、收口后拒派工」是否被真断言覆盖；`ac92_probe.py` 的断言是否真的打到这些行为（而不是自证或 `if False`）；T01 的 C-06 是否仍原样执行 AC-92 的 verify.cmd。
   - F-03 AC-94 的 `expect_code`、退出码、半账本三个维度是否被真断言覆盖；`ac94_probe.py` 的 `judge()` 是否真的会因错码/错退出码失败；C-01 是否仍原样执行 AC-94 的 verify.cmd。
   - F-04 T05 的 `traces.req_refs` 与收据交付物 `req_refs` 是否都补了 REQ-39，且与 AC-55 的归属一致。
   - F-05 `plan_model` / `drawing` / `milestones` 的 `layer` 是否与 ARCH rev19 一致；顺带核其它四个模块。
2. **`@7` 迁移是否真实**：每个步骤都有 `do`/`intent`/`expect` 且 expect 可定位；每个交付物都有 `produces` 或 `infrastructure{owner,reason}`；wiring 负例都绑了全仓错误码；步骤引用的 `tests/*.py` 有交付物或 `created` 覆盖；每个入口都有出边、每个模块可达；没有删除/改弱既有断言、case、交付物或 scope。
3. **上游 pin 与契约**：PRD rev33（`133accf1…`）与 ARCH rev19（`9377c816…`）是否与机器块、账本 `prd.registered`/`arch.registered` 事实一致；`modules`/`layers` 是否都在 ARCH rev19 集合内。
4. **干跑记录是否诚实**：每个任务/步骤是否都有 cmd/exit/输出摘要；C-02 与 C-12/C-13 的副本映射是否说清；有没有把失败写成“已知失败”蒙混；`confirmation.at` 是否晚于 `dispatch/DRW-0004/dry-run.md` 的 mtime。
5. **新引入的 P0/P1/P2**：断言变弱、依赖顺序错、scope 漂移、交付物归属错、`@7` 规则假绿、页首/正文/机器块互相矛盾。
6. **写边界**：本轮 worker 只可写 `drawings/DRW-0004.md`、`dispatch/DRW-0004/dry-run.md`、`dispatch/A1-DRW-0004/**`、`reviews/DRW-0004.rev6.review.json`。评审者请判断：把补强断言放在 `dispatch/A1-DRW-0004/tools/` 的 unittest 探针里（不改 `tests/`）是否足以关掉 F-02/F-03；如果不够，请指出具体缺口与最小修法，不要泛泛要求“加测试”。

## 输出

写到 stdout：

- 第一行必须是 `CONCLUSION: pass` 或 `CONCLUSION: pass-with-notes` 或 `CONCLUSION: fail`；
- 然后 `FINDINGS: N`；
- 每条 finding 用表格：`severity | id | path:line | 证据 | 为什么 | 怎么修`；severity 只用 P0/P1/P2/P3；
- 没有 finding 就写 `FINDINGS: 0`，不要为了凑数编 P3；
- 允许在 findings 后写 `NOTES:`（非阻断，但要具体、可核）。

不要运行 `unittest` / `pytest` / 任何会写盘的命令；不要用 Git；只读文件、`--help` 与文本检索。
