# DRW-0011 干跑记录（rev1，候选）

- 图纸：`dispatch/M3/B1a/DRW-0011.candidate.md`，`revision: 1`。
- 干跑时间：2026-11-05（Asia/Shanghai），执行者：B1a 施工会话。
- 最终结论：**`check --stage list` pass / exit 0，`audit` 0 findings；图纸本身 0 findings。**
- 机器块 drawing_hash：`ebd3d7c8fa9f165fef189e86712da1548508f17483a6cd8344fe7f37325fd0be`（前 8 位 `ebd3d7c8`）。

## 干跑方法与结果（两段：先被严格门挡，B2a 落地后转绿）

| # | 做法 | 结果 |
|---|---|---|
| 1 | 解析候选机器块（`codist.drawing.read_document`） | 0 解析错误 |
| 2 | 06:2x 首次 `check --stage list`（B2a 之前） | exit 2；只剩 2 条 `E_AC_UNREACHABLE`（AC-10/AC-12，缺 `src/codist/flow.py`）；同命令 `--no-strict` 为 exit 0 / `[]` |
| 3 | 06:49 并行 B2a 会话落 `src/codist/flow.py` + `flow_model.py` + 三个测试（本图未写 `src/`） | 真实实现，非占位；`flow check --dead-ends` / `--ladder` 实跑 exit 0；`tests.test_flow_model` + `tests.test_flow_ladder` + `tests.test_flow_dependency_gate` 共 53 tests OK |
| 4 | 06:5x 复跑 `check --stage list dispatch/M3/B1a/DRW-0011.candidate.md --root . --json` | **exit 0，`[]`** |
| 5 | 同命令 `--no-strict --json` | exit 0，`[]` |
| 6 | `audit dispatch/M3/B1a/DRW-0011.candidate.md --json` | exit 0，`findings: []`（装配/声明/裁决/八问/关系层/严格门全过，只读） |
| 7 | 逐条核对 PRD rev17 的 AC 绑定 | AC-10 → `flow check --dead-ends`（T01 C-02）；AC-12 → `flow check --ladder`（T02 C-02）；AC-11/14/15 是 manual，T01/T03/T04 各给机器夹具 + 人工判据 |
| 8 | 核对 ARCH-0001 rev3 | 4 个模块 `flow_model`/`flow`/`dispatch`/`note` 都在 rev3 §2.2；层 domain/cli/service/io 都在六层闭集；pin `{ARCH-0001,3,42e3bd4f…}` |
| 9 | 核对入口可达链 | 5 个入口的 wiring 链上符号属主只落在 `created_by` 或 `resolution_by` 上；没有跨属主 |

## 缺口

1. `src/codist/flow.py` / `flow_model.py` / `dispatch.py` / `note.py` 在干跑开始时还没实现（B2/B3 才落），严格门（REQ-64）把 AC-10/AC-12 判为不可达。
2. `tests/test_flow_model.py`、`tests/test_flow_ladder.py`、`tests/test_dispatch_events.py`、`tests/test_note_inbox.py`、`tests/test_flow_integration.py`、`tests/test_flow_dependency_gate.py` 起步时也还没交付。
3. REQ-07 只写“8 个 blocked 码”，PRD rev17 没有逐码列表；具体码表由 B2 定义，图纸只锁“闭集 + 码外拒绝”。
4. AC-15 的“5 秒接手”不能在墙钟上证明，T04 用可注入时钟（REQ-17）证明，不取 `datetime.now()`。
5. EP-02 的 CLI 骨架归 T01（`flow check` 的 argparse），梯子语义归 T02，所以写 `created_by: T01` + `resolution_by: ["T02"]`。
6. 本图没有 `handover`：4 个模块都不在 M1/M2 已注册图的写权里，没有可移交/接收的对象。
7. 本图没有 `confirmation`：按派工要求留给督导注册时签。
8. 干跑开始时没有执行候选里的计划命令（模块还不存在），只验证了门的行为。

## 处置

| # | 缺口 | 处置 | 落点 |
|---|---|---|---|
| 1 | 计划态模块缺失 → 严格门 2 条 `E_AC_UNREACHABLE` | 已关闭：并行 B2a 会话在 06:49 落 `codist.flow`/`flow_model`（真实实现，非占位），B1a 未写 `src/`；复跑 `check --stage list` 与 `audit` 均 exit 0 / `[]`。此前 `--no-strict` 已是 `[]`，证明其余部分早就干净 | §干跑方法 3–6；`report.md` §1/§3 |
| 2 | 测试文件未交付 | B2a 已交付 `tests.test_flow_model` / `test_flow_ladder` / `test_flow_dependency_gate`（53 tests OK）；`test_dispatch_events` / `test_note_inbox` / `test_flow_integration` 仍归 B3/B2 后续轮，图纸不把未跑的测试写成已发生 | 各任务 `steps[].run` |
| 3 | blocked 8 码没有逐码列举 | 图纸只声明“闭集 + 码外拒绝”（REQ-07 原文）；B2a 的 `flow_model` 已给出 4 档 / 8 码，`flow check --ladder` 实跑 exit 0 | T02 D-01/D-02 |
| 4 | 5 秒接手不能用墙钟证明 | T04 用可注入时钟与夹具 inbox 证明；AC-15 仍是 manual，机器只做夹具 | T04 D-01/D-03 |
| 5 | EP-02 双属主 | 用 `@5+` 的有序 `resolution_by: ["T02"]` 显式记录：解析归 T01 的 CLI、行为归 T02 的梯子 | EP-02 |
| 6 | 没有 handover | 4 个模块都是本图新建；M1/M2 已注册图不声明它们，无移交关系可写 | 顶层 `handover` 缺省 |
| 7 | 没有 confirmation | 督导注册时签 `confirmation{by,at,drawing_hash}`；候选不代签；`drawing_hash` 不含 confirmation，签名不会改变它 | 顶层 |
| 8 | 干跑开始时未执行计划命令 | `expected` 全是“施工时要跑的命令”，不是已跑过的收据；AC-10/AC-12 的 CLI 现已实跑 exit 0，dispatch/note 的命令留给 B3 的真实收据 | 各任务 `expected` |
