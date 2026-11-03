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

## DRW-0005 rev5（引用既有入口：schema `@4`）

rev5 修 codex round6 的 P1：EP-04 的 `codist.drawing check` 是 DRW-0002 已登记的既有 CLI，
把 `created_by` 记成本图 T02 就是给既有入口换属主（REQ-58 的 `created_by` 仍表示创建者）。
`codist/drawing@3` 没有「引用既有入口」的表示法，所以先升 `@4`，再用引用形式重写入口面。

### rev5 缺口

14. EP-04 的 `created_by=T02` 声称本图创建了 `codist.drawing check`，但该 CLI 登记在 DRW-0002 EP-01（created_by T01），round5d/round6 的 P1 未真正关闭
15. EP-02（`codist.sources check`）与 EP-03（`codist.doctor`）是同一类问题：命令与 DRW-0002 EP-05 / EP-03 相同，却把创建者记成本图 T03/T04
16. `codist/drawing@3` 的入口只有「本图创建」一种形式，无法钉住「原图 id + 原图 revision + 原图入口 id」，也没有跨图引用校验
17. 改成引用后，EP-02/EP-03/EP-04 的 e2e 与 T05 的入口步骤若仍跑本图参数，就证明不了被引用入口本身；需要同步为原入口的 invoke
18. 首次注册必须 `@4` 会让一批「注册 `@3` 新图」的测试/夹具失效；要补合规 `@4` 夹具，不许改旧夹具期望值

### rev5 处置

| # | 缺口 | 处置 |
|---|---|---|
| 14 | EP-04 换属主 | EP-04 改为 `ref{drawing_id:"DRW-0002",revision:21,entrypoint:"EP-01"}`；创建者从原图读取（T01），本图只记 `resolution_by:["T02","T04"]` 表达能力接线；不再写 `created_by/invoke` |
| 15 | EP-02/EP-03 同类 | EP-02 改 ref DRW-0002 rev21 EP-05（原 created_by T08），EP-03 改 ref DRW-0002 rev21 EP-03（原 created_by T06）；分辨率分别记 `["T03"]` / `["T04"]`；EP-01（`codist.closure --help`）在已注册图里没有对应入口，且 T01 已经 DRW-0010 handover 承接 `closure` 模块，保留创建形式 |
| 16 | schema 缺引用表示法 | `codist/drawing@4` 增加入口 `ref` 形式与 9 条校验码（`E_ENTRY_REF_*`，8.16 组）；`@1–@3` 只读兼容、出现 `ref` 按 `E_FIELD_UNKNOWN` 拒；首次注册必须 `@4` |
| 17 | e2e/步骤不同步 | EP-02/03/04 的 e2e 改成被引用入口的原 invoke；T05 的 C-05 改 `{python} -m codist.doctor`、C-06 改 `{python} -m codist.drawing check drawings/DRW-0002.md`；C-04 不变（本来就等于原 invoke） |
| 18 | `@3` 注册夹具迁移 | `tests/drawing_support.py` 的注册夹具升 `@4`；新增引用正反例（`tests/test_entrypoint_reference.py` 与 `tests/fixtures/references/`）；旧夹具及其期望值不改 |

授权：`operator@2026-11-03T19:46+08:00:authorize-DRW-0005-rev5`（只批 rev5、只此一条
`operator.override`、只改 DRW-0005；`@4` 属工具代码）。

