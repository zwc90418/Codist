# T05 复核与收口（DRW-0002 / 第 5 轮）

> 督导复核，2026-10-24 22:00 +08。合同：`drawings/DRW-0002.md` rev14（`953991a6…`，seq 60）。交付提交：`6de013a`（D-01/02/03）、`132ea84`（D-04）、`d745336`（收据）、`287bfe9`+`6a0959b`（R1）、`4183732`+`507d16e`（R2）。
> 审查：`review-round4-codex.md`（不能收，4 条 p1）→ `T05/ruling-r1.md`、`ruling-r2.md`（F1–F8）→ `review-round5-codex.md`（**能收**）。

## 1. 结论

**T05 收。** C-01…C-08 全 0；全量 **653 tests OK / 0 skip**；第 4 轮的 4 条 p1 全部修好并由我在 R2 后独立复现；第 5 轮审查判能收、无新 p1。T05 的两处收窄与三条新债已入册（G-32/G-34/G-35、R15-13/R15-14），不阻断 T06。

## 2. 我复跑了什么（不采信收据）

| 项 | 结果 |
|---|---|
| `unittest discover -s tests -t .` | 653 OK / 0 FAIL / 0 skip |
| `prd_revision scan --root .` | 0（`pass`） |
| 两图 `drawing check` / `--stage list` | 0 / 0 / 0 |
| `milestones check`、`plan --check`、`ledger verify --full` | 0 / 0 / 0（事件仍 60 条） |
| `drawing check --require-checks` | 2，缺项只剩 `drawing_relations`（T07 的预期） |
| `scope_drift` 字面自审（worktree=c893e2e） | 6 条：3 条来自我的文档提交、3 条是授权跨任务改动；**T05 交付物 0 条** |

## 3. 第 4 轮 4 条 p1：我自己写的反例（不复用 worker 测试）

| # | 反例 | R2 前 | R2 后（我跑） |
|---|---|---|---|
| p1-1 | 真账本确认 rev14、索引只到 rev13、最新 PRD rev12 | 误报 `E_PRD_HASH_MISMATCH` | `[]`；同时 rev15 仍钉 rev11 → 仍报（规则没被放空） |
| p1-2 | `early` + 一行裸 `milestone.closed` | pass/0 | 2，`NOT_READY` +「账本未通过验证…封套字段不完整」 |
| p1-3 | M2 的 `after` 缺失 / `"M1"` / `[1,null]` | 三例 pass/0 | 三例 2，`E_MILESTONE_UNKNOWN` 并点名 `milestones[1]/after…` |
| p1-4 | 目录 `created` 吃 T01 的 `src/codist/alpha.py`；无声明的新文件落别人模块 | 都放行 | 目录+baseline → `E_SCOPE_DECL_INVALID`；新文件落别人模块 → `E_SCOPE_DRIFT`；无属主新路径 → 仍放行 |

**F4 的误伤面我另测了 7 个合法位置**（自己的模块文件、自己的夹具、`docs/`、`dispatch/`、自己的模块测试、无属主新路径、`writes` 认领的新文件）——全部放行，只有「别人的模块」被拒。这条是本轮改动最容易被改坏的地方，结论是没改坏。

## 4. 第 5 轮（codex）剩下的非阻断项与我的处置

| 项 | 级别 | 处置 |
|---|---|---|
| `scan` 的输入完整性：`scope.req_refs=[]`、缺 `prd.hash`、缺块内 `drawing_id` 都仍 pass | p2（历史遗留，非 R2 引入） | **挂账 G-34**，到期 T10/rev15。理由：结构权威是 `drawing.py`（这三种图 `drawing check` 都拒），scan 只校验它实际依赖的字段；若把结构检查抄进 scan 会违反 R3（一个规则一个权威）。M1 收口的 C 表同时跑 `drawing check`，覆盖不丢 |
| 模块 455 行 > `ceilings.file_lines: 400`；测试 1130 行 | p2 | **ratchet 例外 R15-14**（owner=supervisor，到期 rev15）。拆 `_load_plan`/`_closed_milestones` 需同时改 `architecture.modules` 与 wiring，那是合同动作，只能 rev15 做。现有 ceilings 只校验形状、不实测行数（`drawing check` 仍 pass），本次不假装达标 |
| plan 的 `id` 只查非空、允许前后空格；`after` 允许重复元素 | p3 | **挂账 G-35**：rev15 复用 `milestones.MILESTONE_ID` 的 `M\d{1,2}` 规则；重复元素只重复显示前置，不造成放行，不单独阻断 |

## 5. 本轮明确保留的两处收窄（不假装是"已满足"）

1. **首版不判「钉最新」**（G-32）：只在「账本里该图已有更小 rev」时判升版。AC-54 第 4 步测的是"旧图升 revision"，该步成立；"首次注册的新图是否也必须钉最新"留给 rev15 定稿。
2. **账本不可读时 pin 规则不判**（F1 边界）：账本健康由注册门禁负责，`scan` 的 pass 不能当账本健康证明。第 5 轮审查认可这是可接受的职责分界。

## 6. 对 T06 的约束（派工时必带）

1. 检查器签名 `(block, findings, root)`；不新增 `CHECK_MODULES` 条目。
2. `doctor` 只报凭据 `set/unset`，**绝不打印值**；不联网、不建会话、不重启 DSH。
3. `portability` 的豁免表必须带 reason 与到期日；输出分开报"清理"与"冻结"。
4. 收据带 `scope_drift` 自审（基线=派工时 HEAD）；跨任务改动走 `proposal`，别自裁。
5. 不许改 `docs/HANDOFF*` 里已冻结的历史段；`docs/HANDOFF-SUPERVISOR.md` 的全局属主是 `DRW-0002/T06`，T06 有权改它，但只改"当前位置"与"下一步"两节。

## 7. 记录

| 项 | 值 |
|---|---|
| 会话 | `session-1562efc5-fcbc-4197-8cf3-edf332ae7136` |
| T05 提交 | `6de013a` / `132ea84` / `d745336` / `287bfe9` / `6a0959b` / `4183732` / `507d16e` |
| 督导提交 | `c893e2e`、`009c6db`、`25d5cad`、`f4755b2`、`5a1f0c0`（本轮） |
| 审查轮次 | 第 4 轮 4 条 p1 → R2 → 第 5 轮能收 |
