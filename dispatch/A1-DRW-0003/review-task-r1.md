# DRW-0003 rev17 独立评审任务（A①-6）

你是独立评审者。**只读**，不跑测试套件，不改任何文件。仓库根是 `F:\codist`；所有路径用仓库相对 POSIX。

## 对象

- `drawings/DRW-0003.md`：本轮候选，`codist/drawing@7`、`revision=17`，pin PRD-0001 rev33 / ARCH-0001 rev19。
- `reviews/DRW-0003.rev16.review.json`：上一轮 fail 记录，P1×4 / P2×4（F-01…F-08）。
- `dispatch/DRW-0003/dry-run.md`：rev17 干跑记录。
- `dispatch/A1-DRW-0003/run/dryrun/summary.json`：24 步逐条命令、退出码与耗时。
- `dispatch/A1-DRW-0003/tools/`：F-02 / F-04 的收据测试（`test_closure_reject.py`、`test_ledger_unchanged.py`）。
- `arch/ARCH-0001.md` 的 `modules` / `layers` 表；`prd/PRD-0001.md` 的 REQ-56 / AC-72；`docs/MILESTONES.draft.md` 的 M2 段。

## 要判什么

1. **F-01…F-08 是否逐条真修**，不是改文案绕过；特别看：
   - F-01 W-07 是否指向真实存在、且真的断言 worker 被拒并留痕的测试；
   - F-02 T03 C-01 是否真跑出一个拒绝并断言 stderr 首行码 + fix，而不是码表自证；
   - F-03 T07 C-04 是否真跑整仓 discover；
   - F-04 T07 C-05 是否真做本仓账本前后比较（事件条数/链尾哈希）；
   - F-05 页首与机器 `scope` 一致；
   - F-06 `must_not` 收窄后是否与自身事件契约相容；
   - F-07 W-05 负例是否是真实业务缺口；
   - F-08 四个模块 `layer` 与 ARCH rev19 一致，且没有因此造出 service→cli 的假边。
2. **`@7` 迁移是否真实**：24 步都有 `do`/`intent`/`expect`；22 个交付物都有 `produces` 或 `infrastructure{owner,reason}`；14 条 wiring 的 `negative.error_code` 都在全仓错误码闭集里；步骤引用的 `tests/*.py` 有本图交付物/`created` 覆盖；EP-03 有真实出边；没有删除/改弱既有断言、交付物、scope。
3. **上游 pin 与契约**：PRD rev33（`133accf1…`）、ARCH rev19（`9377c816…`）是否与机器块、账本注册事实一致；`layer`/`module` 是否都在 ARCH rev19 的集合内。
4. **干跑记录是否诚实**：24 步是否都有 cmd/exit/输出摘要；C-06/C-07 是历史命令（C-07 会写事件），是否明确标注在 `%TEMP%` 副本上跑而不是真仓；有没有把失败写成“已知失败”蒙混。
5. **新引入的 P0/P1/P2**：断言变弱、依赖顺序错、scope 漂移、交付物归属错、`@7` 规则假绿、页首与正文/机器块互相矛盾。
6. **外部漂移的处置**：`DRW-0001` 主 md 的工作树当前是 rev29 草稿（未注册，账本仍 rev28），`drawings/archive/` 缺 rev28 快照。本图 EP-03 因此重钉 rev25（已注册且快照可核），并在正文写明。T05 C-01 的第二条测试 `tests.test_contract_checklist` 在真仓当前会因 rev29 的 `@7 do` 字段而红（外部漂移，不在本图写边界）。请判断这种处置与记录是否足够，还是应当阻断。

## 输出

写到 stdout（会被保存为 `dispatch/A1-DRW-0003/codex-r1.md`）：

- 第一行必须是 `CONCLUSION: pass` 或 `CONCLUSION: pass-with-notes` 或 `CONCLUSION: fail`；
- 然后 `FINDINGS: N`；
- 每条 finding 用表格：`severity | id | path:line | 证据 | 为什么 | 怎么修`；severity 只用 P0/P1/P2/P3；
- 没有 finding 就写 `FINDINGS: 0`，不要为了凑数编 P3；
- 允许在 findings 后写 `NOTES:`（非阻断，但要具体、可核）。

不要运行 `unittest` / `pytest` / 任何会写盘的命令；不要用 Git；只读文件、`--help` 与文本检索。
