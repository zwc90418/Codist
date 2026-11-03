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

## DRW-0005 rev4（P1 收口：EP-05 与 REQ-62 的入口层）

rev4 修 rev3 注册后 codex round5d 的 P1（EP-05 是既有入口换属主；它实际承载 `prd_checks.check_consistency`，不是 REQ-62 的交付物追溯），并修两条 P2（W-04/W-05/W-06 的负例、`drawing_selfproof.py` 交付物）。

### rev4 缺口

10. EP-05 的 invoke 与 DRW-0002 EP-08 完全相同，created_by 记 T03 只是给既有入口换属主（round5d P1）
11. EP-05 实际执行 `prd_checks.check_consistency`，不是 REQ-62 的交付物追溯（后者在 `drawing_selfproof.check_deliverable_trace`，属 T02）；本图没有为它建入口面
12. W-04/W-05/W-06 的 negative 用 `--stage bogus`，失败在参数解析阶段（round5d P2）
13. `src/codist/drawing_selfproof.py` 未进本图交付物清单（round5d P2）

### rev4 处置

| # | 缺口 | 处置 |
|---|---|---|
| 10 | EP-05 换属主 | 删除 EP-05 与 T05 的 `prd check` 入口 e2e：`codist.prd check` 是 DRW-0002 EP-08 / DRW-0004 EP-02 已登记的既有入口，本图不重复登记；`prd_checks` 也不再作为本图的架构模块 |
| 11 | REQ-62 没有入口面 | T02 增补 D-03 `drawing_selfproof.py`（req_refs REQ-62/REQ-69）与 C-03 `tests.test_deliverable_trace`（AC-81 移到 T02）；W-05 改接 EP-04 → `drawing_selfproof#check_deliverable_trace`，入口层由 `codist.drawing check drawings/DRW-0005.md --stage list` 真实调用该检查器 |
| 12 | 负例只证参数解析 | 新增三份夹具 `tests/fixtures/wiring/{relation-defect,trace-defect,cross-authority}.md`：合法参数下分别被 E_MODULE_UNREACHABLE / E_AC_NOT_EXECUTED / E_ENTRY_CROSS_AUTHORITY 拒绝（exit 2）；断开对应检查器后同一命令 exit 0 |
| 13 | drawing_selfproof 未登记 | T02 D-03 写进交付物清单；架构模块补 `drawing_selfproof`（domain），由 W-05 接线触达 |

注：`prd_checks.py` 改登记为 T03 的 infrastructure 交付物（owner=T03，理由写清入口属 DRW-0002），不再冒充 REQ-62 的入口面。
