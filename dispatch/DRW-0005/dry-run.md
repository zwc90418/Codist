# DRW-0005 干跑记录

## 编号缺口

1. 严格门消费者
2. M2 收口的 deferred 记录

## 处置

| # | 缺口 | 处置 |
|---|---|---|
| 1 | 严格门消费者 | 出图校验与收口默认带 --strict |
| 2 | deferred 记录 | 写 docs/closure/M2.json 的 deferred/ac_deferred |

rev1

## DRW-0005 rev2（去递归）

rev2 把 EP-01 与 T05 的 e2e 从 closure check M2 改为 --help，避免收口时自调用；无新增缺口。

## DRW-0005 rev3（@3 严判与 AC/步骤对齐）

rev3 修的是 rev2 在 @3 严判下暴露的声明/事实不一致：AC 与 steps、交付物回指、入口属主链、干跑记录、入口负例、产物闭包实现登记。

### rev3 缺口

3. T01/T02/T03/T04 认领的 command 型 AC（AC-84/AC-88/AC-81/AC-75）没有任何本任务步骤执行
4. 所有交付物没有 req_refs，traces 里的 REQ 没有交付物回指
5. EP-01 的 wiring 链穿过 T02/T03/T04 的 authority 符号（E_ENTRY_CROSS_AUTHORITY）
6. T05 认领 8 条 AC，但步骤只跑 test_m2_closure 与三个入口命令
7. 新 revision 首次注册要求干跑记录带 rev3 标记
8. W-02/W-03 的 negative 与 e2e 是同一条命令，却声明非 0 退出，与事实不符
9. T02 的 REQ-71 交付物只写了 drawing_relations.py，R1 落地的 drawing_artifact.py（L1.5 产物闭包）未登记

### rev3 处置

| # | 缺口 | 处置 |
|---|---|---|
| 3 | AC 未被本任务步骤执行 | 每个任务补 C-02：AC-84→test_milestone_l0、AC-88→test_drawing_selfproof、AC-81→test_deliverable_trace、AC-75→test_host_selfcheck |
| 4 | 交付物无 req_refs | 逐交付物补 req_refs，与 traces.req_refs 一一回指 |
| 5 | 入口链跨属主 | EP-01 只留 closure#check；新增 EP-04（T02，resolution_by=T04）承载 drawing_relations#check_relations 与 entry_authority#check，EP-05（T03）承载 prd_checks#check_consistency |
| 6 | T05 认领 AC 未执行 | T05 增补 C-02：一条步骤跑全 8 条 AC 的验收命令（unittest 多目标） |
| 7 | 干跑记录 | 本节写 rev3 标记与逐条处置 |
| 8 | 入口负例与事实不符 | W-02 负例改为 `--prd prd/nope.md`（退 3）；W-03 负例改为 `--credentials prd/nope.yaml`（退 2）；W-04/05/06 负例用 `--stage bogus`（退 3） |
| 9 | 产物闭包实现未登记 | T02 增补 D-02 `src/codist/drawing_artifact.py`（kind artifact，L1.5 产物闭包，req_refs REQ-71）；不新增 AC、不改授权 |
