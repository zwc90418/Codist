# DRW-0007 干跑记录

## 编号缺口

1. 条款切分口径
2. 存量回填规模

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 切分口径 | 列表/表格/规范性句子，排除围栏与引用块 |
| 2 | 回填规模 | 先回填高密度节，其余原子节豁免 owner/due |

rev1


## DRW-0007 rev2（证据可执行性）

把收口证据改成真实可退 0 的命令；无新增编号缺口。

## DRW-0007 rev3 缺口（升 `codist/drawing@5`，第 9 轮）

3. 七个任务的交付物都没有 `req_refs`，traces 里的 REQ-76/REQ-77 没有交付物回指（`@2` 的字段代差）
4. 七个任务认领的 AC-95/AC-96 没有被各自步骤执行（只在 T07 跑过 e2e 与 `--help`）
5. EP-01 的调用链依次穿过 T06 / T01 / T02 / T04 / T05 五个外部属主，`@4` 只能表达一个 `resolution_by`

## DRW-0007 rev3 处置

| # | 缺口 | 处置 |
|---|---|---|
| 3 | 交付物不回指 REQ | 七个任务的每个交付物补本任务 traces 的 `req_refs`（T05/T07 同时回指 REQ-76+REQ-77） |
| 4 | AC 没被执行 | 每个认领任务追加一步原样执行 `verify.cmd`：AC-95 → `tests.test_anchor_claims`，AC-96 → `tests.test_duplicate_req` |
| 5 | 多属主链无法声明 | EP-01 加有序 `resolution_by:["T06","T01","T02","T04","T05"]`（`entry_authority.analyze` 实测的首次触达顺序） |

rev3 钉 PRD-0001 rev17；未删任何 AC/REQ、未改 scope、未动 wiring 的 from/to 与负例；T07 的收口步骤保留。

