# DRW-0015 rev3 receipt

## 1. 三条 finding

### F1（P1）T01 遗漏「路由不一致就拒收」

- T01 `expected` 新增 `X-03`（`kind: manual`，不绑定 run）：
  「阶段与 skill 的触发描述不一致时报 `ROUTE_MISMATCH` 并非零退出；阶段→skill 表只有
  `next._SKILLS` 一份权威，`next_model.SKILLS` 必须与它逐项相同；C-03 的
  `tests.test_next_stage` 只证明四类事实的一致分支，不一致分支的实现归 T01/D-01、
  验证归 T01/D-02 的 `tests/test_next.py`，由评审检查点核」。
- `D-01` 的 shape 追加：`next` 默认阶段判定产出阶段→skill 路由，并与
  `skills/<skill>/SKILL.md` 的触发描述核对，不一致报 `ROUTE_MISMATCH` 并非零退出。
- `D-02`（`tests/test_next.py`）的 shape 追加：含阶段↔skill 路由不一致的
  `ROUTE_MISMATCH` 拒收断言。
- `must_not` 追加：不得把核对推给未来的 doctor。
- `done_when.fail` 追加：不一致仍退 0 或只警告，而不是 `ROUTE_MISMATCH` 拒收。
- T01/C-03 的 `do`/`expect` 明确「不一致分支归 T01/D-02」，不再暗示 C-03 已证明它。

### F2（P1 → r2 P2 note）影响记录必须声明无映射

- 候选侧（机器收据，C-03 执行 `tests.test_impact_prd_no_mapping`）：
  - `X-02`：候选集必须带 `no_drawing_mapping=true` + 显式「无图纸可映射」，
    不是空数组或静默成功；
  - `D-05` 的 shape 改成「用图纸创建的两版 PRD 夹具（rev1 注册产物 + rev2 head）
    断言 `no_drawing_mapping=true`、「无图纸可映射」与 exact diff（REQ-01/AC-01、
    字段级 changed）」。
- 记录侧（真消费者拒收需要改 `impact_prd`/`impact`，本轮写权外）：
  - `X-05` 改为 `kind: manual`，不绑定 `C-05`；断言写清「记录 affected 为空且没有
    无映射声明即退 2（`E_IMPACT_PRD_FLOOR`），有声明且 equal/superset 才退 0」；
    并注明候选侧由 X-02/C-03 证明，记录侧是 T07 下一施工轮的评审检查点；
  - `D-02` 的 shape 把 `no_drawing_mapping`/文案写成消费者输入；
  - `D-07` 的 shape 不再要求本轮改 `tests/test_impact_affected_lower_bound.py`，
    改为「记录侧缺声明拒收属 T07 下一施工轮（需改 impact_prd/impact，本轮写权外，
    见 X-05），不在本文件里伪造」；
  - `must_not` 与 `done_when.fail` 保留「缺声明不得放行」的失败条件。
- 评审记录里这条按 P2 note 登记：`owner=T07`、`due=2026-12-31`，不阻塞注册。

### F3（P2）T07/C-03 测试没用两版 PRD 夹具

`tests/test_impact_prd_no_mapping.py`（本轮唯一例外写权，只加强）改了什么：

1. `setUp` 现在写**两版 PRD 夹具**：
   - `prd/PRD-0001.rev1.json`：rev1 注册产物，`prd_hash`/`digest` 用
     `codist.canonical.prd_hash` / `prd_digest` 真算，不再 `"0"*64`；
   - `prd/REGISTRY.json`：登记 rev1（`schema=codist/prd-registry@1`）；
   - `prd/PRD-0001.md`：rev2 head。
2. CLI 的 head 改成**绝对路径** `self.head_path`，并带 `--root self.root`；
   不再用 `cwd=ROOT` + 相对 `prd/PRD-0001.md` 读真实仓库 PRD。
3. 新增断言（全部落在行为上）：
   - `test_json_has_explicit_flag`：`problems == []`、`drawings/modules/components == []`、
     `changed == {requirements:["REQ-01"], acceptance:["AC-01"]}`、
     `diff.requirements.changed == [{"id":"REQ-01","fields":["statement"]}]`、
     `diff.acceptance.changed == [{"id":"AC-01","fields":["criterion"]}]`；
   - `test_cli_prints_explicit_message_and_exits_zero`：仍断言 exit 0 /「无图纸可映射」/
     `drawings: []`，并新增 stdout 出现 `REQ-01`、`AC-01`；
   - 新增 `test_base_comes_from_the_registered_index`：抽掉 rev1 注册条目后，同一 head
     的 diff 变为 `added=["REQ-01"]/["AC-01"]`、`changed=[]`，证明 base 来自夹具注册
     索引而不是真实仓库 PRD。
4. 既有 3 条断言没有删除/弱化/改期望值迁就实现；`test_no_changes_is_not_no_mapping`
   原文保留。

## 2. @7 各批 finding 清零

| 批次 | 文件 | 条数 | 处置 |
|---|---|---|---|
| 0 | `probe-rev3.json` | 176 | 基线：114 `E_STEP_INTENT` + 39 `E_DELIVERABLE_INDEX` + 15 `E_WIRING_NO_NEGATIVE_CODE` + 5 `W_WIRING_NEGATIVE_REUSED` + 4 单条 |
| 1 | `run/probe-1.json` | 13 | 38 步补 `do/intent/expect`；45 交付物补 `infrastructure`；15 wiring 补 `error_code`/行为负例；schema/revision/arch pin/PRD pin 迁移后，余 8×traces.prd、dry-run、placeholder、T06/T08 produces/consumes、order warning |
| 2 | `run/probe-3.json` | 2 | traces.prd 同步；T06 D-01 `produces` 改 `claims#main`、T08 consumes 同步；余 dry-run、placeholder |
| 3 | `run/probe-4.json` | 1 | dry-run 追加 `## rev3 干跑` 并带 hash 前 8 位；余评审记录 |
| 4 | `run/01-check-list.out` | 0 | 评审记录 `reviews/DRW-0015.rev3.review.json` 落盘后 pass |

计数对照：176 → 13 → 2 → 1 → 0。中间一次脚本重跑把 `X-03`/`X-05` 叠了两遍
（`E_ID_DUPLICATE` 2 条），改为从 rev2 原始字节重建后消失。

## 3. 重钉 pin

| 字段 | 值 |
|---|---|
| `prd` | `{"id":"PRD-0001","rev":33,"hash":"133accf162259510c299b9aa6e9f53af3bc6e1b913310a0cb1197e83be9c29a5"}` |
| `architecture.arch` | `{"arch_id":"ARCH-0001","revision":19,"hash":"9377c816663a4f264945071e4c75e271d3b6ceb62735f26d76ae5ea41d9cef2d"}` |
| `confirmation.by` | `supervisor` |
| `confirmation.capability_ref` | `operator@2026-11-18T07:55+08:00:A1-continue-DRW-0015#milestone-override` |
| `confirmation.at` | 本稿写盘时刻 +08:00（见机器块） |
| `confirmation.drawing_hash` | `58b5ecee0c45a4cc8109e52520fa7b304b3f1da815afdf90982ae20404cf2e34` |

`layers`/`modules` 按 ARCH rev19 机器块对齐（domain/service/io/cli/adapter/agent），
未改 `arch/**`。

## 4. 图纸字节与形状

- `drawing_hash`：`58b5ecee0c45a4cc8109e52520fa7b304b3f1da815afdf90982ae20404cf2e34`
- md sha256：`c96d8b730ea24f58b6493a091415e6811725fa70df387cac46b7189a21cf70ec`
- md 字节：**93700**
- 8 任务 / **38 步** / 45 交付物 / 15 wiring / 7 入口。
- 每步都有 `do` / `intent=green` / `expect`；15 条 `negative` 都有 `error_code`；
  45 个交付物都有 `produces` 或 `infrastructure{owner,reason}`。

## 5. 干跑

- 文件：`dispatch/DRW-0015/dry-run.md` 的 `## rev3 干跑`（含 `rev3` 与
  `drawing_hash` 前 8 位 `58b5ecee`）。
- **38/38 步全跑**，逐条 cmd/exit/输出摘要/证据路径；全部 exit 0。
- 执行位置映射：`codist init` → 空临时目录；`prd confirm` / `claims init --write` /
  T08 的写盘 e2e 与 6 个依赖注册事实的步骤（T07/C-01、C-04、C-06，T08/C-07、C-09、
  C-10）→ `%TEMP%` 注册副本（先 `--stage full` 注册 rev3，再 `plan --write` 再生
  PROGRESS）。图纸里的命令文本未改；唯一命令映射是 T08/C-08：全量 `discover`
  改为 23 个目标模块复跑（全量由督导注册后跑）。
- 缺口 **G-1..G-5**，逐条处置见 dry-run 文末；处置行不含「未决/待办/TODO/open」。

## 6. 评审轮数与最终计数

| 轮 | 文件 | 结论 | 计数 |
|---|---|---|---|
| r1 | `dispatch/A1-DRW-0015/codex-r1.md` | fail | P0=0 / P1=1（F2）/ P2=1（F1）/ P3=0 |
| r2 | `dispatch/A1-DRW-0015/codex-r2.md` | pass-with-notes | P0=0 / P1=0 / P2=1 note / P3=0 |

最终记录：`reviews/DRW-0015.rev3.review.json`（`codist/review@2`，`type=drawing`，
`mode=delta`，`stage=已完工`，`conclusion=pass-with-notes`，`artifact.sha256/bytes_len`
绑定 md，`pins`=PRD rev33 + ARCH rev19，`coverage`=8 锚点 + 7 REQ + 7 AC + 8 task，
`exits` 记 r1/r2 两次真实 codex 调用）。`py -m codist.review check --type drawing --root .`
→ `records=ok`。

## 7. 没登记的拒绝码（真实码写在 `negative_case`，不伪造登记）

| 真实码 | 出现在 | 本轮 `error_code` 用 |
|---|---|---|
| `E_INPUT` | init 非法项目名、impact 输入读取 | `E_FIELD_OUT_OF_RANGE` / `E_USAGE`（同族已登记码） |
| `E_CONFIRM_REQUIRED` | claims `--reset` 无操作员确认 | `E_CAPABILITY` |
| `E_CONFIRMATION_MISMATCH` | prd confirm 摘要不符 | `E_CONFIRMATION_STALE` |
| `E_IMPACT_PRD_DRAWING` | 图纸 scope/hash 漂移 | `E_IMPACT_EVIDENCE` |
| `E_IMPACT_PRD_FLOOR` | 影响记录低于候选下限 / 缺记录 | `E_IMPACT_AFFECTED_NARROW` / `E_IMPACT_MISSING` |

15 条 wiring 的 `error_code`：`E_USAGE`×7（W-01/03/04/06/07/10/12）、
`E_FIELD_OUT_OF_RANGE`（W-05）、`E_CONFIRMATION_STALE`×2（W-08/09）、
`E_CAPABILITY`（W-11）、`E_IMPACT_MISSING`×2（W-13/16）、`E_IMPACT_EVIDENCE`（W-14）、
`E_IMPACT_AFFECTED_NARROW`（W-15）。

## 8. 自检证据

| 命令 | 结果 | 文件 |
|---|---|---|
| `py -m codist.drawing check --stage list drawings/DRW-0015.md` | pass | `run/01-check-list.out` |
| `py -m codist.review check --type drawing --root .` | records=ok | `run/02-review-check.out` |
| `%TEMP%` 副本 `--stage full` | pass | `run/04-full-copy.out` |
| 23 个目标模块（注册副本） | Ran 117 tests / OK | `run/03-targeted-tests.out` |
| `tests.test_impact_prd_no_mapping` | Ran 4 tests / OK | `run/05-impact-test.out` |

## 9. 明确边界

- **没注册**：真实仓库没有 rev3 的 `drawing.validated`；`--stage full` 只在 `%TEMP%` 副本跑。
- **没 Git 写**：无 commit/reset/checkout/clean；只用 `git show`/`git status` 只读。
- **没碰账本**：`ledger/current.jsonl` 唯一的 delta 是督导派工前写的 seq275
  `operator.override`；worker 没有追加任何事件。
- 只写了：`drawings/DRW-0015.md`、`dispatch/DRW-0015/dry-run.md`、
  `dispatch/A1-DRW-0015/**`、`reviews/DRW-0015.rev3.review.json`、
  `tests/test_impact_prd_no_mapping.py`。
