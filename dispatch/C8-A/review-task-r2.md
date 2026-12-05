# 评审任务：C8-A r2（修 r1 的 P1-1/P1-2/P2-1/P2-2/P2-3）

你上一轮（`dispatch/C8-A/codex-r1.md`）判 blocked。本轮是修复后的复审。只读，不写文件，**不跑全量套件**（可跑单个 `python -m unittest tests.<模块>` 或读代码推理）。看 `git diff` 与 `dispatch/C8-A/report-r2.md`。

## 上轮各项现在是否真的关掉（不接受「测试通过」当唯一证据）

1. **P1-1 永久时钟例外**：`arch_clock.PERMANENT_TIMESTAMPS` 是 4 个 `(path, 顶层函数名, ast.unparse(调用))`。请攻击：
   - `_calls` 只认**顶层**函数（嵌套函数/方法/lambda 一律 `""`）：写时间戳被挪进嵌套函数或类方法后还能不能放行？这是收紧还是漏判？
   - 同一条行号上既有永久调用又有判定调用时，`entries` 排序（永久在前）与 `calls` 排序（按 `(path, 函数, 调用)` 是否在 `PERMANENT_TIMESTAMPS`）是否保证「永久条目只被永久调用消耗」？给一个能骗过它的最小样例，或证明骗不过。
   - `ast.unparse` 文本匹配对格式化是否脆弱（例如 `datetime.now(timezone.utc)` 与 `datetime.now(tz=timezone.utc)`）。
2. **P1-2 丢失归属**：`refs ^= _component_reqs(previous)`（对称差）。请确认：被删组件的唯一 REQ 进范围、仍被其它组件承载的 REQ 不进范围、**新增**组件 REQ 仍然进范围；有没有哪类「归属从 A 挪到 B」被误判成丢失或误判成新增？
3. **P2-1 旧格式**：旧 `{owner,lines,due}` 在 rev21 下不阻塞、涨行仍拒；`due` 若出现在新清单里会不会被当成有效期限（不应）。
4. **P2-2 REQ-94 回指**：`_review_scope` 现在读 PRD（`_prd_block`）。请确认它核的是**钉住版本**（registry → 当前正文 `prd_hash` → 快照）而不是工作稿；PRD 读失败、无 REQ-94、REQ-94 存在三种情况下的行为是否都合理。另：`_review_scope` 从纯函数变成会读盘的函数，注册门里被调用几次、是否在 `scope()` 里重复读盘、失败会不会被吞成 warning 从而放过。
5. **P2-3**：`E_ARCH_RATCHET_OVERDUE` 在「新图纸可用码集合 / 现行码表文档 / 源码」里是否真的清干净，历史解码是否仍可用。

## 还要查的新风险

- `_placeholder_findings` 末尾 `return findings + warnings`：warning 混进 findings 后，`arch check` 的阻塞判据、`check_report` 的 `findings`/`warnings` 分离、以及调用方是否仍按 severity 过滤？有没有地方把 warn 当 error 或反之。
- `arch_register.load` / `load_text` / `_previous_registered_block` 的 docstring 被大幅删短（为压行数）。其中「注册入口只读一次盘：同一份 text 既交给校验也交给 @2 门，避免两次读盘之间换文件」这类**不变量**现在还在哪里有记录？删掉是否会造成后继改动把读两次盘加回来？
- `arch_register` 现 478 行，登记基线 470、增长审批上限 493：本轮是否还有为了压行数而丢信息的地方（只报事实，不要求为了行数删注释）。
- **P1-3（基线自改）**：确认它在改动前同样成立（不是本轮回归），并说明为什么本轮不该顺手修。

## 输出

```
## P0|P1|P2|P3-N：一句话
- 证据：文件:行 / 复现步骤
- 为什么是问题
- 最小改法
```
最后一行 `REVIEW: pass` 或 `REVIEW: blocked`（P0/P1 非空即 blocked）。只给问题，不要复述改动。
