# 待办（等图纸或后续里程碑处理）

> 这里只记**已确认要做、但现在不做**的项；每条写清触发时机与验收方式。
> 当前阶段：回到需求讨论（2026-10-21 删除了上一版 PRD 与图纸），`reqdiscuss/codist/` 的 125 个锚点里 53 条已判、72 条候选待进 PRD。

## 需求与可追溯性

- [ ] **确认 28 组需求分组**：72 条候选见 `docs/TRIAGE.md`；分组定了才能写 PRD。
- [ ] **加 `to_prd` 判定**：现在「确认进 PRD、REQ 还没编号」表达不出来，72 条候选只能 `pending`，与「没人看过」同义。
- [ ] **`undecided[]` 进 PRD schema**：已确认要做；与账本里 `undecided` 锚点集合严格相等（`E_SRC_UNDECIDED_DROPPED`），等争议流程定稿后一起落。
- [ ] **里程碑划分的载体**：待定（注册产件 / PRD 字段 / 生成物）；定了才能写 `plan.milestones.json` 的生成器。
- [ ] **争议流程补一步「回发证据要求自查」**：确认第二步执行者（裁判 or 直接问人）之后加进 `FLOW`。
- [ ] **FLOW 的心跳自相矛盾**：§4.1 说心跳 5 s，§5 的 tick 第 6 步是"写心跳"，而 tick 间隔 2 s —— 等于每 2 s 写一次。要么改成节流（距上次 ≥5 s 才写），要么把 §4.1 改成 2 s。
- [ ] **进度报告是"已实现但没被图纸认领"的债**：代码在（`codist.plan`），但按新规则它要被第一个里程碑图纸的 `scope` 覆盖、被任务引用，否则账本上等于没人认领。
- [ ] **L1 条款级锚点（约 500 条）**：章节级判完再定；L1 才能抓"节内某句话被丢"。
- [ ] **L2 双盲抽取**：已定要进第一个里程碑（⑧）。L0/L1 拿同一批文档比同一批产物，有共同盲区；只有独立抽一遍才能碰到。
- [ ] **G-03：`worker 只申请不自裁` 要进源**：⑦ 已改判（2026-10-21），规则注入（第 30 组）承接它；现在这条规则仍没有 REQ/AC。
- [ ] **规则块与 skill 版本的比对**：写进用户项目的规则块要带版本与 digest，skill 升版时能发现过期，否则会出现"规则是三年前的、工具是今天的"。
- [ ] **督导交接要落账**：现有 29 类事件里没有"督导交接"，`loop.stopped/started` 不能替代（交接时循环不该停）；接班者要能读前任的判断。

## 等下一版图纸 / M2

- [ ] **任务断言不要写死产物版本**：上一版图纸的断言写的是 `rev1.json`，rev2 签完就对不上。规则保留：断言用 `rev<n>.json` 或当前 revision 的产物名。

- [ ] **DRAWING 样例补齐**：`reqdiscuss/codist/DRAWING.draft.md` §10 的样例还缺 `milestone` / `scope` 与每个任务的 `deliverables` / `expected` / `must_not`，且 `traces.prd.hash` 是 `prd@1` 时的旧值；图纸格式下次变动时一起重算（样例的 `drawing_hash` 目前由测试锁定）。
- [ ] **图纸 registry 与账本缺事件**：若 registry 有条目但账本没有 `drawing.validated` 事件，当前会在 commit 时补事件（把账本当派生物）；这与"账本是主判据"相反。M2 前要么拒绝并给重建命令，要么明确 registry 可作为冷启动缓存。
- [ ] **跨进程锁测试**：用独立进程持锁，验证第二个写者收到 `LedgerBusy`、CLI 返回 4。当前测试只覆盖单进程与 mock。
- [ ] **启动器与解释器解析**：`REQUIREMENTS` 约定的 `bin/codist` / `bin/codist.cmd` 与 `CODIST_PYTHON` 尚未实现；新机器目前靠 `PYTHONPATH=src` 或 `pip install -e .`。实现后 `{python}` 由启动器一处解析。
- [ ] **剩余 28 类事件的 payload 形状校验**：`ledger.validate_payload` 目前只约束 `prd.registered` 与 `drawing.validated`；事件生产者落地时逐类补。
- [ ] **账本 `verify` 命令**：`ledger verify --full / --schema / --payload-limit / --refs-committed`；当前只有 `verified_events()` 供 check 使用。
- [ ] **分段轮转与归档**：8 MiB / 20000 条、HEAD 段边界、归档不可变；M1 只有单段。

## 等数据量上来后

- [ ] **PRD 产物体积**：`confirmation.projection` 让 PRD 从 ~540 行涨到 ~1090 行，注册产物 ~29 KB。若后续 PRD 普遍超过 100 条 AC，再评估把投影放独立 sidecar（需改契约）。
- [ ] **snapshot 生成**：目前 `snapshot_seq` 恒为 0；归档轮转时再实现。

## 工具性小项

- [ ] **`prd confirm` 辅助命令**：自动把当前 req/ac 写入 `projection`、重算 digest，减少手改出错。
- [ ] **`register` 的 `--json` 输出**：目前成功/失败都是 JSON，但人类可读版（差异、下一步）还没做。
- [ ] **写图 skill 完整化（等开发进度到位、需要实测时）**：`skills/codist-drawing/SKILL.md` 目前是草稿，frontmatter、触发条件、输入输出、完整示例和失败案例都要补；验收方式是让一个没有上下文的 agent 只凭 skill + PRD 写出一张能通过 `codist.drawing check` 的图，并记录卡点。未完成前不得当作正式 skill 发布。
- [ ] **写图 skill 接入 DSH**：`skills/codist-drawing/SKILL.md` 已是仓库内 agent 说明，但还没注册进 DSH 技能目录；封装时把 frontmatter 与触发条件接到技能清单。
