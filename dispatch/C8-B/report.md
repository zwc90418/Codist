STATUS: blocked

| 边 | 搬什么 | 从哪层到哪层 | 新位置 | 为什么这个层 | 是否改了公开签名（谁跟改） |
|---|---|---|---|---|---|
| 1 `closure → __main__` | `FORWARD` | CLI → domain | `entry_authority` | 入口名称与目标是纯声明 | 原入口按对象重导出，`closure` 改用 domain 定义 |
| 2 `review_channel → code_registry` | 拒绝码查询 | CLI → domain | `codes.is_known` | 查询只依赖注入集合 | `probe`、`reuse`、`backoff` 新增必填关键字 `known_codes: Collection[str]`。`review` CLI、离线夹具与调用方测试已更新 |
| 3 `drawing_checks → code_registry` | 接线负例的拒绝码查询 | CLI → domain | `codes.is_known` | `drawing` CLI 掌握完整并集，服务只查询传入的集合 | `run_checks`、`check_wiring_negative_codes`、`audit_block`、`audit_drawing` 新增必填关键字 `known_codes`。`drawing` CLI、体检链路与测试已更新 |
| 4 `review_store → milestones` | `PLAN_SCHEMA` | service → domain | `plan_model` | 里程碑计划的 schema 字面量 | `milestones.PLAN_SCHEMA` 按对象重导出 |
| 5 `drawing_prd → prd` | `read_document`、`read_source` | CLI → IO | `prd_registry` | 原实现读取 PRD 正文字节，再调用 domain 解析器 | `prd` 保留两个函数的对象重导出，`drawing_prd` 直接从 IO 层导入 |
| 6 `drawing_audit → drawing` | 待搬图纸、里程碑、检查器和测试目标装载器，以及不可达 AC 判定 | CLI → IO、service | 提议 `drawing_inputs` 与既有 service 判定层 | 装载事实与计算 finding 分属两层 | 原边保留，#3 的签名更新见上 |
| 7 `plan_model → ledger_store` | 已提取纯 `fold`，待搬五个装载器和 `derive(root)` | domain → IO | `plan_model.fold` 与提议的 `plan_inputs` | IO 收集事实，domain 对已读事实做纯 fold | 装载调用方仍走现有入口 |

采用方案 B。`code_registry` 继续汇总既有分表，`is_known` 直接重导出，旧的单参数 `is_known_reject_code` 委托查询并集。`review_channel` 在三个入口校验注入的登记集合覆盖本模块闭集，并保留结果侧的本模块拒绝码校验。接口说明已随源码更新，`docs/` 中未检出需更新的公开签名。

**收据**

- `run/01-grep-before.out` 和 `run/02-grep-after.out` 逐条核对七条边。AST 扫描确认五条消失，另外两条仍在。八项重导出对象同一性断言通过。
- `arch check` 前后均退出 2，均为 9 error、6 warning。基线含 `E_ARCH_PRD_NOT_LATEST`、`clock` 的 1 条 `E_ARCH_MODULE_UNMAPPED` 和 7 条 `E_ARCH_LAYER_IMPORT_INPUT`。忽略源码行号移动后 finding 完全相同，`W_ARCH_LAYER_IMPORT_STALE` 为 0。见 `run/03-arch-check.out` 与 `dispatch/C8-B/run/arch-before.out`。
- 定向套件共 730 项，726 通过。四条 `tests.review_channel` 红合同在隔离副本使用迁移前源码与测试复现。计划专测 31 项全部通过。见 `run/04-tests.out` 和 `dispatch/C8-B/run/tests-before.out`。
- 任务代码、测试及允许清单的 `git diff --stat` 为 33 文件、211 行新增、158 行删除。完整统计见 `dispatch/C8-B/run/diff-stat.out`。已登记源码的行数均未增长，允许清单只删除已消失的五行。

**Propose**

- `repair` 给 #6、#7。请督导在 ARCH rev21 的 `modules` 注册 `drawing_inputs` 和 `plan_inputs` 为 `io / existing`，与对应源码同批验收。当前 rev20 的 `arch_model.check_completeness` 会拒绝未映射的新文件，`arch_layers.check_imports` 也会拒绝它们的直接导入。隔离复现见 `dispatch/C8-B/run/arch-new-module-probe.out`。#6 的既有图纸 IO 模块 `drawing_registry` 已达 537 行棘轮上限。
- 接续时由 `plan_inputs.derive(root)` 按原顺序收集 PRD、图纸、事件和编辑判断，再委托 已提取的 `plan_model.fold`。同步迁移 `closure`、`plan` 与测试，并在 AST 确认两条边消失后删除对应的两行允许记录。
