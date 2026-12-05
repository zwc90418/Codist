# DRW-0017 干跑记录

只读干跑，不是注册收据。候选：`dispatch/M5B/R2/DRW-0017.candidate.md`（由
`build_drw0017.py` 生成）。

| 轮 | 命令 | 结果 | 处置 |
|---|---|---|---|
| 1 | `drawing check --stage list dispatch/M5B/R2/DRW-0017.candidate.md --root .` | 20 findings：touches 缺 new_types/contracts 声明、wiring 目标不在 authority、四个 authority 无 to、produces 无消费者、缺占位、入口未被步骤走 | 补 `new_types`/`contracts`；wiring 只连 authority 符号并补 W-06；去掉 `produces`；写占位；补 C-10/C-11 跑入口 |
| 2 | 同上 | 2 findings：`check_wiring_reachable` 无 to、缺占位 | 加 W-06；写 `reviews/DRW-0017.rev1.placeholder.json` |
| 3 | 同上 | **pass**（0 findings） | 进入 full |

## 仍然存在的风险（不隐藏）

- 本图是 `@6`：七条新规则按设计只对 `@7` 新图生效，所以本图自身不受它们判。
  这是**生效点**，不是漏判；`Legacy` 用例（C-08）把「不回扫」变成断言。
- `dispatch/DRW-0017/dry-run.md` 只有这张表，不预填成功 seq；full 的 seq 由督导在
  注册后记进 `dispatch/M5B/R2/report.md`。
