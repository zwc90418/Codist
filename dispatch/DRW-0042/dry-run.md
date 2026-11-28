drawing_hash: 79211b2abaf1316bad321e5ffecd48ce56e12993a8a60b1221e63b3eddcf4fa6
at: 2026-11-28T22:23:30+08:00
# 干跑记录：DRW-0042 rev1（单 fix-only 任务，3 个实现文件 + 1 个新建测试文件 + 4 条只读回归跑道）

## 为什么出这张图

M9 施工图全部收口后，`codist.closure check --milestone M9` 只剩 27 条 P2 未关闭；操作员裁定 27 条全修、不豁免。
本图是第一张，装 6 条：`D-dda81180` 的 F-01/F-02 与 `D-061b9533` 的 F-09–F-12。

六条同属一条链：停机决定 → 待投递包 → 裁决恢复。根因同一类——把某一次决定的具体身份（任务级 `BlockRecord`、
单一 `blocked_code`、未核验的 journal 包）当成所有决定的身份。三个实现文件都贴着 400 行上限
（`supervisor.py` 399、`supervisor_converge.py` 399、`supervisor_authority.py` 400），必须一次统筹腾挪。

## 干跑发现与处置

| # | 干跑问题 | 处置 |
|---|---|---|
| 1 | `E_STEP_INTENT`：`intent=red` 的 expect 必须点名真实调用边 | red 步的 expect 点名 `EP-01`（经 `W-01`、`W-02` 两条边） |
| 2 | `E_WIRING_UNREACHABLE`：多出的 loop 入口没有任何出边 | 删掉独立 loop 入口，converge 套件收为 `EP-02`，由 `W-03` 出边；loop 套件只作为 `C-04` 回归跑道 |
| 3 | `W_WIRING_NEGATIVE_REUSED`：`W-01`/`W-02` 复用同一条 negative.cmd | `negative_case` 写明 shared-by-design：六个用例同属一条回归边，负例按各自 to 的可观察行为断言 |
| 4 | `E_FIELD_OUT_OF_RANGE /tasks/0/must_not`：`must_not` 最多 5 条 | 合并「禁改模块」与「禁改账本/图纸/队列」两条，压到 5 条 |
| 5 | `E_CONFIRMATION_STALE`：机器块改过，占位确认的 drawing_hash 失效 | 删掉手写的 confirmation，由注册脚本按插入前机器块重算并插入 |
| 6 | `E_PLACEHOLDER_MISSING`：rev1 缺占位 | 由注册脚本落 `reviews/DRW-0042.rev1.placeholder.json` |
| 7 | 行数预算：三个实现文件分别 399/399/400 行 | 写进 `must_not` 第 4 条与 `done_when.fail`：先腾再增，不许为腾行删判据 |

## 我确认没问题的点

- 只有一个 `fix-only` 任务；没有新增 build 任务，没有改 scope 或 milestone，没有动 ADR/层/边/technology。
- `supervisor_wake.py`（保护路径）、judge、adhoc、lease 都在禁改清单里；四个既有测试文件只当回归跑道，一行不改。
- 判据只收紧、不放宽：有效 `operator@…` 仍抬高预算，图级停机仍投递 `BLOCK_AMEND_BUDGET`，四禁区与冻结字段一条不动。
- 六个 P2 的原始发现文本在 `reviews/D-dda81180d03144b2843f5ccc3f564d2d.json` 与 `reviews/D-061b953385144ce0b5ff42e71e4c193d-r3.json`，写进 guidance 的只读引用。
