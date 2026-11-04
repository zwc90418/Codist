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

