# DRW-0008 干跑记录

## 编号缺口

1. 注册门与证据校验的先后顺序
2. CheckContext 覆盖哪些输入

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 注册门与证据校验的先后 | 先证据后写事件，失败不落 registry |
| 2 | CheckContext 输入 | 只给事件/registry/上一版/人工记录，不给 root |

rev1

## DRW-0008 rev2（owners）

rev2 只补 docs/DRAWING-CODES.md 的 owners 条目，把 0002 rev20 释放的路径认领回本图 T03；无新增缺口。

## DRW-0008 rev3 缺口（升 `codist/drawing@5`，第 9 轮）

3. 五个任务的交付物都没有 `req_refs`，traces 里的 REQ-82/83/84/85 没有交付物回指（`@2` 的字段代差）
4. T01 认领 AC-101/AC-104，但步骤没有执行 `tests.test_arch_register` / `tests.test_arch_layers`
5. EP-01 的调用链依次穿过 T04 / T05 / T01 / T02 四个外部属主，`@4` 只能表达一个 `resolution_by`
6. W-01 从 EP-01 出发，但创建者 T03 及其下游没有任何步骤执行 EP-01 的 invoke

## DRW-0008 rev3 处置

| # | 缺口 | 处置 |
|---|---|---|
| 3 | 交付物不回指 REQ | 五个任务的交付物各补本任务 traces 的 `req_refs`（T01: REQ-82/85；T02: REQ-83；T03: REQ-82；T04: REQ-84；T05: REQ-85） |
| 4 | AC 没被执行 | T01 追加 C-02 `tests.test_arch_register`、C-03 `tests.test_arch_layers`，原样执行 AC-101/AC-104 的 `verify.cmd` |
| 5 | 多属主链无法声明 | EP-01 加有序 `resolution_by:["T04","T05","T01","T02"]`（`entry_authority.analyze` 实测的首次触达顺序） |
| 6 | 入口没人走 | T03 追加 C-02：真跑 EP-01 的 invoke `{python} -m codist.arch check ARCH-0001.md`（不带 `--json`，只读） |

rev3 钉 PRD-0001 rev17；未删任何 AC/REQ、未改 scope、未动 wiring 的 from/to 与负例。

## DRW-0008 rev4 缺口（closure L1：T03/C-02 实测退出 1）

7. `T03/C-02` 的命令指向仓库根 `ARCH-0001.md`，该文件不存在；closure L1 实测**退出 1**，期望 0。
8. `arch/ARCH-0001.md` 里没有 `codist-arch` 机器块（`E_ARCH_BLOCK_MISSING`）；即使把路径改对，入口仍会退 2。

## DRW-0008 rev4 处置

| # | 缺口 | 处置 |
|---|---|---|
| 7 | 入口命令指向不存在的文件 | 入口 `invoke`/`e2e`、11 条 wiring 的 `e2e` 与 `T03/C-02` 共 14 处命令全部收敛到真实路径 `arch/ARCH-0001.md`；`T03/C-02` 的 `expect_exit` 仍为 0，实跑 exit 0 |
| 8 | ARCH 文件缺机器块 | 给 `arch/ARCH-0001.md` 追加唯一 `codist-arch` 机器块（`codist/arch@1`、13 个组件、6 层闭集、§2.1 的 42 模块映射、`D1…D10`、`ADR-001…012`），`py -m codist.arch check arch/ARCH-0001.md` 实测 exit 0 |

rev4 钉 PRD-0001 rev17（hash 不变）；未删任何 AC/REQ、未改 scope、未动 wiring 的 from/to 与负例（`tests/fixtures/arch/bad.md`）。

## DRW-0008 rev5 缺口（第三轮，迁 `codist/drawing@7`）

9. `AC-104.3` 的检查器注入仍开口：真实 ARCH CLI 以 `(block, root)` 调用 `arch_evidence.check`，没有 ctx 注入。
10. 图纸仍钉 PRD rev17 / ARCH rev19，与当前注册的 PRD rev33 / ARCH rev20 不一致。
11. wiring 与实测调用链不一致：`arch_register#check_report`、`arch_schema#parse` 等符号在 `@7` 的解析规则下悬空。

## DRW-0008 rev5 处置

| # | 缺口 | 处置 |
|---|---|---|
| 9 | AC-104.3 注入未实现 | 只在 rev5 的 `must_not` 与 `done_when.fail` 点名 `G-3`（owner=supervisor，retire_at=M3）；不给注入证据，不用时钟扫描或 ctx builder 单测顶替 |
| 10 | pin 过期 | rev5 重钉 PRD rev33（`133accf1…`）与 ARCH rev20（`77086050…`）；scope 仍为 REQ-82..85 / AC-101..104 |
| 11 | wiring 悬空 | 按 `dispatch/A2-DRW-0008/run/08-r3-targets.out` 的实测调用链重写 wiring 与入口 e2e；撤下已移交的 `drawing` 模块声明 |

rev5 的 `drawing_hash` 前缀：`8351a14b`。本轮十条分句复跑结果见 `dispatch/A2-DRW-0008/run/03-audit-matrix.out` 的「第三轮」段（9 closed / 1 open，开的是 `G-3`）。
