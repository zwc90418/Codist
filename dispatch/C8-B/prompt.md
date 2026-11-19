# C8-B：7 条越层边的代码搬迁（不改 ARCH 机器块）

背景：ARCH 声明的层规则（`ARCH-0001.md` §3）允许 `cli→service/io/domain`、`service→domain/io`、`io→domain`，同层不限。源码现有 17 条越层导入，其中 **10 条**由督导在 ARCH rev21 里改**模块层声明**修正（`checklist`/`drawing_relations`/`drawing_task`/`review_model`/`sources_model` 归 `service`，`drawing_arch_pin` 归 `service`），**不在你的范围，也不许你改 ARCH**。

你只修下面 7 条——靠改层声明说不通，必须搬代码。

| # | 越层边 | 现状 | 约束 |
|---|---|---|---|
| 1 | `closure`(service) → `__main__`(cli) | `closure.py:326` 函数内 `from .__main__ import FORWARD`；`FORWARD` 是纯数据表（`__main__.py:19-36`） | 纯数据 → domain |
| 2 | `review_channel`(io) → `code_registry`(cli) | `review_channel.py:74` 顶层 `from .code_registry import is_known_reject_code` | `code_registry` 聚合 10 张码表、本身在 cli，搬不动时允许改成调用方传入（见下） |
| 3 | `drawing_checks`(service) → `code_registry`(cli) | `drawing_checks.py:27` 同一符号 | 同上 |
| 4 | `review_store`(io) → `milestones`(service) | `review_store.py:847` 函数内 `from .milestones import PLAN_SCHEMA` | 纯 schema 常量 → domain |
| 5 | `drawing_prd`(service) → `prd`(cli) | `drawing_prd.py:17` `from .prd import read_document as read_prd_document` | 若真读盘 → io；若纯解析 → domain |
| 6 | `drawing_audit`(service) → `drawing`(cli) | `drawing_audit.py:33` 导入 `CheckModule, _unreachable_ac_findings, load_checker, load_milestone_ranks, load_referenced_drawings, load_registered_entrypoints` | 装载器 → io，判定 → service |
| 7 | `plan_model`(domain) → `ledger_store`(io) | `plan_model.py:13` `from . import ledger_store`、`:47` `ledger_store.events(root)`；另有 4 个装载器 `load_prd/load_drawings/load_editorial/_machine_block` 与 `derive(root)`（`:535`） | 见下面的拆分要求 |

## #7 的硬要求（这是本轮最需要判断的一条）

`plan_model` **必须留在 domain**：`drawing_graph`（domain）与 `plan_render`（domain）都 import 它的纯函数（`qualified`/`resolve_dependency`/`compress`），改层声明会让它们变成 domain→service 新违规。

所以做法是**拆**，不是改层：
- 新建一个 io 模块（如 `src/codist/plan_inputs.py`，<400 行）承接 5 个装载器与 `ledger_store.events`；
- 把 `derive(root)` 这个**读盘入口**也移出 `plan_model`（放 `plan_inputs` 或新建 service 模块都行，你论证）；
- `plan_model` 只留纯 fold：入参是已读入的 events/prd/drawings/editorial；
- 调用方跟着改：`closure.py:97` 的 `plan_model.load_prd(root)`、`plan.py` 里的 `derive` 调用、以及相关测试；
- 判据：`git grep "ledger_store\|Path(" src/codist/plan_model.py` 应只剩类型注解，无读盘；`plan_model` 在 ARCH 里仍是 `domain`（不动 ARCH）。

## #2/#3 的两种合法收法（选一种并论证）

- A：把 `is_known_reject_code` 及其码表集合搬到能同时被 io/service 依赖的层（domain 不可能——它聚合了 `closure`/`milestones`/`plan` 等上层码表，所以基本不可行）；
- B：把 `code_registry` 里的「查询谓词」抽成一个**纯函数 + 集合参数**放进 domain（例：`codes.is_known(code, known: Iterable[str])`），`code_registry` 继续负责聚合并 re-export；`review_channel` 改为从调用方接收 `known_codes`（或在 io 侧读聚合结果，不 import cli）。

选 B 时，`review_channel` 的公开签名变化要在报告里写清、调用方全部跟改、`docs/` 若提到该签名一并改。

## 收尾必须做的三件事

1. 逐条 `git grep` 证明 7 条越层导入已消失（含"挪进函数体内躲扫描"这种假修——扫描是 AST 全量，躲不掉，别试）。
2. `& $py -m codist.arch check arch/ARCH-0001.md`：**不得新增 error**（基线唯一 error 是 `E_ARCH_PRD_NOT_LATEST`，不归你），也不得新增 `W_ARCH_LAYER_IMPORT_STALE`。
3. 从 `arch/layers-allowlist.json` 删掉你修掉的这 **7 条**边（只删这 7 行；其余 10 条由督导在 ARCH rev21 里处理，别动）。

## 硬规矩

- 只改：上述源码模块、必要的新模块、`arch/layers-allowlist.json`（只删 7 行）、对应测试、`docs/` 中提到被改签名的段落。
- **不许**改 `arch/ARCH-0001.md`、`arch/ratchet.json`、`arch/clock-allowlist.json`、`ledger/`、`prd/`、`reviews/`、`milestones/`、`drawings/`、`docs/PROGRESS.md`。
- 不写 Git；不跑全量 `unittest discover`；不 nest codex。
- 行数：已登记棘轮的文件只许减不许增（`drawing.py` 2059、`drawing_checks.py` 2362、`prd.py` 1245、`milestones.py` 948、`plan_model.py` 581、`closure.py` 956、`review_store.py` 1104、`review_channel.py` 1152、`drawing_prd.py` 181、`drawing_audit.py` 208；其余见 `arch/ratchet.json`）；新文件 <400 行。
- 行为等价：被搬符号必须是**同一个对象**（原地 `from x import y as y` re-export 要明确，别用 `x.y` 包装出新函数），并跑对应模块测试。
- 判断不了就 propose，不自裁。

## 环境与证据

`$py = "C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe"`，`$env:PYTHONPATH = ".;src"`，仓库根目录。

`run/01-grep-before.out`、`run/02-grep-after.out`、`run/03-arch-check.out`、`run/04-tests.out`（相关测试模块，不许只跑新写的）。

## 报告 `dispatch/C8-B/report.md`

首行 `STATUS: done|blocked`。先给搬迁决定表：

| 边 | 搬什么 | 从哪层到哪层 | 新位置 | 为什么这个层 | 是否改了公开签名（谁跟改） |
|---|---|---|---|---|---|

再给：`arch check` 前后 finding 差异、`git diff --stat`、测试结果、propose 项。
