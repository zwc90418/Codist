# DRW-0009 rev3 迁移收据

按账本 seq279 授权从 `codist/drawing@4` 迁至 `@7`。验收语义不变：仍为单任务 T01、`REQ-67`、`AC-86`；复核 rev2 后确认任务 `traces.req_refs` / `traces.ac_refs`、`must_not` 与整个 `done_when` 未改。

| 改动 | 已取得的证据 |
|---|---|
| PRD / ARCH pin | PRD rev33 同步到顶层和 T01，`architecture.arch` 钉 ARCH rev19；`run/01-check-list.out` 无 pin 或 trace finding。 |
| 步骤判据 | C-01、C-02 均有 `do`、`intent=green` 和可观察 `expect`。`run/dryrun/summary.json` 记录两步的退出码；`run/dryrun/C-01.out` 有测试断言结果及生成输出 SHA-256，`run/dryrun/C-02.out` 是实际草稿 JSON。 |
| 接线负例 | `run/negatives/W-01.out`：合法参数进入 `main`，无 PRD 围栏的输入返回 `E_BLOCK_MISSING`（exit 2）。`run/negatives/W-02.out`：`main` 调用真实模型，测试从模型结果注入缺依赖，断言 `E_ENTRY_UNREACHABLE` 和 `/tasks/1/depends_on`；实际 finding 随输出落盘，exit 0 表示单测通过。`run/negatives/summary.json` 从 stdout 中的 `code` 字段提取观测码并核对闭集。 |
| 入口覆盖 | EP-01 的 `invoke`、`e2e.cmd` 与 C-02 同串；移除实际 CLI 不支持的 `--write`。`run/dryrun/C-02.out` 回显命令和实际输出；`run/01-check-list.out` 无 `E_WIRING_UNWALKED`。 |
| 交付物 / 创建声明 | D-01/D-02 保留 `REQ-67`，D-02 修补既有模型的交付物派生；D-03 声明既有 `tests/test_scaffold_gate.py` 并回指 `REQ-67`。三个交付物用 `infrastructure{owner,reason}` 登记归属，无新增施工文件，故 `created: []`。`run/01-check-list.out` 无交付物、归属或创建覆盖 finding。 |
| AC-86 | PRD 定义为 `verify.kind=command`，没有编号 case；C-01 原样执行验收命令，C-01/C-02 的 `expect` 点名 AC-86。`run/02-target-tests.out` 证明已确认 M2 产出任务、依赖、回指和交付物草稿，两次 stdout 逐字节相同，注册产物目录与里程碑表内容未变；同时验证临时根注册正反例。 |
| A2-R1-01 | C-01 直接断言真实 M2 CLI 原始 stdout，REQ-67 的交付物是 `tests/test_scaffold_gate.py`，回指 AC-86；`run/dryrun/C-02.out` 保存实际输出。离线测试覆盖按路径排序去重、合并 AC 回指和无法推导时登记缺口。临时根正例使用生成的交付物；仅按 `@7` 补 `shape` 与 `infrastructure`，草稿交付物的 AC 回指在任务 `traces.ac_refs` 中对账。 |
| A2-R1-02 | 图纸文首、C-01 的 `expect` 与 X-01 的 `assert` 均要求临时根恰好新增一条与候选匹配的 `drawing.validated`；缺依赖时报 `E_ENTRY_UNREACHABLE` 且无新事件、图纸 JSON 或索引。`run/dryrun/C-01.out` 记录正反结果，仓库图纸未执行 full 注册。 |
| A2-1r4 | `tests.test_x.TestClass.test_method` 只推导 `tests/test_x.py`；`discover -s tests` 进入 `deliverable_gaps`。C-01 共 7 项通过；C-02 的 24 个任务中 23 个有模块级交付物，唯一缺口为 AC-55。 |
| A2-R1-01 复评 r2 | `_deliverable_path` 改用与 `closure._argv` 一致的空白切分，不做转义或去引号；模块名校验不变。现有带引号参数改断言为缺口；新增 `{python} -m unittest tests\test_x` 反例，断言无 `deliverables` 且仅记录该 AC 缺口。C-01 和定向复跑均通过 8 项，C-02 仍只有 AC-55 缺口。 |

## rev3 收口处置

- **干跑门：** 仅更新 `dispatch/DRW-0009/dry-run.md` 的 rev3 段，绑定本轮实算哈希前缀 `4324391c`；rev1/rev2 的 867 字节原样保留。只读门禁退出 2，仅剩 `E_PLACEHOLDER_MISSING`（`run/01-check-list.out`）。
- **AC-86 注册：** `tests/test_scaffold_gate.py` 保留原断言，新增四个子断言。对已确认的临时 M9 调用真实 `scaffold propose`，验证骨架、只读与逐字节确定性；补成完整 `@7` 后调用 `drawing.check_file` 的 full 路径，临时账本恰好新增一条 `drawing.validated`，并与产物哈希对账。同一前置状态的临时副本只删 T02 依赖，正式入口仅报 `E_ENTRY_UNREACHABLE`（`/tasks/1/depends_on`），无新事件、图纸 JSON 或图纸索引。结果见 `run/02-target-tests.out`；W-02 仍只证明原接线和图检查，不替代注册证据。
- **签字稿归档：** 复评 r1 所核签字稿原字节保存在 `superseded-r1/DRW-0009.rev3-signed.md`（8842 字节，SHA-256 `49a6afad5163dd851d56030c8166a0bcb61449a12217eb6569c338b61b32925f`）。本轮未改图纸，复评 r2 所核的 `confirmation` 原样保留，待操作员重签。

## 未执行项

- 文首授权与历史表述按账本 seq279 人工核对；图纸校验器不判 prose。
- 未为仓库 DRW-0009 rev3 写签名、占位或评审记录；未对该图运行 full 或注册。未发起评审、未跑全量、未操作 Git。
