**结论：能收。** 本次未发现 p0/p1 阻断；T04 合同以及 W-08/W-09/W-24 均经我自跑成立。以下结论不采信 worker 回执，全部基于本机 `PYTHONPATH=src` 的实跑结果。

| 位置 | 现象 | 依据 | 建议 | 级别 |
|---|---|---|---|---|
| [plan_model.py:47-48](src/codist/plan_model.py#L47-L48) | `load_events` 只剩 `return ledger_store.events(root)`；无 `current.jsonl` 直读，无 `codist.ledger` import | AST 导入为 `['__future__','json','re','pathlib','typing','.']`；源码中无 `current.jsonl` 字面量；`git diff` 显示删除了旧解析循环 | 可补一条 AST 防回归断言 | 通过 |
| [plan.py:50-57](src/codist/plan.py#L50-L57) | 只新增“无事件→3”和“`LedgerError`→2，首行 `{code}: {detail}`”；parser/`derive` 未动 | `git diff` 仅 12 行；[plan.py:20-27](src/codist/plan.py#L20-L27) 旗标原样；`git status` 无 `plan_render.py` | 无 | 通过 |
| [test_plan_segments.py:99-114](tests/test_plan_segments.py#L99-L114) | 半账本 → 2、首行带码、无 Traceback、不重建 current | 临时根实跑：`half_exit 2`、首行 `E_SEGMENT_TAMPERED: current.jsonl seq=1: 当前段缺失`、`half_traceback False`、`half_current_recreated False` | 无 | 通过 |
| [test_plan_segments.py:116-137](tests/test_plan_segments.py#L116-L137) | no-ledger fixture → 3；合法输入无 ledger → 3；stale fixture → 2 且首行“与派生结果不一致” | `noledger_exit 3`、`noledger_validinputs_exit 3`、`stale_exit 2`；[:134-137](tests/test_plan_segments.py#L134-L137) 断言首行文案 | 见下方 no-ledger fixture 的 p3 | 通过 |
| [test_plan_segments.py:75-85](tests/test_plan_segments.py#L75-L85) | 切段前后 `derive`/`render` 逐字相同；旧读取口径会失败 | 临时根实跑 `derive_equal True`、`render_equal True`；模拟旧 `load_events` 得 `old_before True / old_after False` | 可扩到多事件、多归档段 | 通过 |
| [PRD-9999.md:3-72](tests/fixtures/stale-plan/prd/PRD-9999.md#L3-L72)、[current.jsonl:1](tests/fixtures/stale-plan/ledger/current.jsonl#L1)、[PROGRESS.md:1](tests/fixtures/stale-plan/docs/PROGRESS.md#L1) | 夹具确实“过期”而非缺输入；PRD 机器块与事件合法 | `check_structure/ids/semantics/consistency` findings `[]`；`verify_chain == 1`；`prd_hash`、`digest`、`validate_payload` 全部匹配；`--check` 返回 2 | 可把 `validate_payload`/`prd_hash` 写进测试 | 通过 |
| [test_plan_segments.py:25-37](tests/test_plan_segments.py#L25-L37)、[:188-198](tests/test_plan_segments.py#L188-L198) | 全仓扫描存在，白名单逐文件登记；`plan_model.py` 不在允许直读名单 | 专项 11 tests OK；grep 到 58 处 `current.jsonl`，均有 allowlist 或精确显示行覆盖 | 字面量扫描仍可被构造路径绕过；`test_plan.py`/`test_milestones.py` 这两个允许项可再收窄 | 通过 |
| [plan.py:51](src/codist/plan.py#L51) + [plan_model.py:328](src/codist/plan_model.py#L328) | 先 `load_events` 一次，`derive` 内又读一次 | 代码直接可见；真实账本仅 26KB，无实害 | 可让 `derive` 接收 events，避免双扫描/TOCTOU | p3 |
| [no-ledger/.gitkeep](tests/fixtures/no-ledger/.gitkeep) | fixture 只有 `.gitkeep`，其 3 来自缺 PRD/里程碑，而非账本路径 | `Get-ChildItem`；真正“合法输入 + 无 ledger”语义由 [:120-125](tests/test_plan_segments.py#L120-L125) 临时根用例覆盖 | 补最小合法 PRD/milestones，或改测名为“缺输入” | p3 |
| 空 `ledger/` 目录 | 当前落 2（`E_SEGMENT_TAMPERED`），与“没有事件→3”存在歧义 | 临时根实测 `empty_ledger_dir_exit 2`；根因在 [ledger_store.py:84-106](src/codist/ledger_store.py#L84-L106) | 图纸钉住该边界或交 T01 处理；不阻断 T04 | p3 |

自跑证据：

- `python -m unittest discover -s tests -t .` → `Ran 334 tests ... OK`
- `python -m unittest tests.test_plan_segments` → `Ran 11 tests ... OK`
- `python -m codist.plan --check` → 0；`--root tests/fixtures/stale-plan` → 2；`--root tests/fixtures/no-ledger` → 3
- 临时根 `--write` → 0，且 [PROGRESS.md](docs/PROGRESS.md) 字节相等；`--stdout` 28195 字节与源文件相等
- `python -m codist.plan --check` 后 `git status --porcelain` 仅有 T04 预期文件；`git diff --check` 无输出

REVIEW-END
