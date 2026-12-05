STATUS: blocked

# M9A-FIXTURE 阻塞报告：Part B 已修绿，Part A 卡在 `existing → planned` 静态顶层导入冲突

PROPOSE: repair

## 结论

1. **Part B（`tests/test_agents_config.py`）已完成并转绿**（`Ran 6 tests in 0.601s — OK`，证据见 `dispatch/DRW-0025/T01FIX/run/01-test-agents-config.out`）。
2. **Part A（`tests/test_t12fix2_write_isolation.py` / `tests/closure_copy_support.py`）在当前 `write=` 约束下无法满足 `code == 0` / `gaps == []`**：
   - 按任务书推导并删除副本中的 `src/codist/supervisor.py` 与 `src/codist/supervisor_config.py` 后，`arch_model.check_completeness(..., allow_planned_on_disk=False)` 确实清零（`[]`）；
   - **但**已标 `existing` 的 M8 模块 `src/codist/agents_config.py`（已被工作树里的 DRW-0025/T01 修改）在**模块顶层**无条件执行 `from . import ..., supervisor_config, ...`（第 17 行，并在第 50/178/263 行直接引用 `supervisor_config`）；
   - 同时 `src/codist/ledger.py:9` 与 `src/codist/review.py:22` 在模块顶层无条件导入 `agents_config`，而 `closure._env(copy)` 把子进程 `PYTHONPATH` 指向 `<copy>/src`；
   - 因此删掉 `<copy>/src/codist/supervisor_config.py` 后，M6 证据清单里所有调用 `codist.ledger` / `codist.review` 的命令（如 `T03/C-03`、`T07/C-03` 等）在 import 阶段立即以 `ImportError: cannot import name 'supervisor_config' from 'codist'` 退出 1（证据见 `dispatch/DRW-0025/T01FIX/run/02-m6-prune-blocker.out`）。
3. 按硬规矩 #1（`只改 write= 里列的三个文件；要动别的，先写 blocked.md + PROPOSE: repair 并停手`）与 AGENTS.md（`worker 只申请，不自裁`），本轮**未碰 `src/` `prd/` `arch/` `drawings/` `ledger/` `reviews/`，未写 Git，未建 `report.md`**，也未在副本里做绕过 `check_completeness` 或手改副本 `agents_config.py` 的 hack。

## 重要运维提醒（关于 `~/.codist/agents.json`）

- 复核 Part B 失败根因时发现：**原未修的 `test_config_cli_resolves_current_to_project_root_from_other_cwd`**（第 311–320 行）在 Windows 上运行时，由于 `TemporaryDirectory()` 位于 `%TEMP%`（即 `%USERPROFILE%\AppData\Local\Temp\...`，是真实 `$HOME` 的子目录），`agents_config.project_root("current", None)` 沿 `start.parents` 向上遍历时越过临时目录，命中真实 `C:\Users\cui\.codist`（与被 patch 成 `fake_home/.codist` 的 `global_directory` 不相等），从而把真实 `$HOME` 误判为项目根并向真实 `~/.codist/agents.json` 写入了 `{"max_self_review_rounds":5}\n`（29 字节）。
- **本轮严格遵守硬规矩 #3，未修改/删除 `~/.codist/agents.json`**。请在确认后由操作员自行恢复真实的 `~/.codist/agents.json` 运维配置。
- 修复后的 `tests/test_agents_config.py` 在该断言块里隔离了 `self.root.parent.resolve().parents`（沙箱之外的宿主机祖先目录）上的 `.git`/`.codist` 探测，原断言（`code == 2`、空 stdout、`E_FIELD_MISSING` / `E_CAPABILITY`）一字未改；复跑前后 `~/.codist/agents.json` 的时间戳与字节数均无变化（见 `run/01-test-agents-config.out`）。

## 阻塞点明细（卡在哪个对象的哪条规则）

| 项 | 事实 |
|---|---|
| 阻塞对象 | `src/codist/agents_config.py`（ARCH rev34 `status: "existing"`）→ `src/codist/supervisor_config.py`（ARCH rev34 `status: "planned"`，`target_state[M9]`） |
| 触发路径 | `MilestoneCheckOnCopyTest` → `closure.main(["check", "--milestone", "M6", "--root", copy, "--json"])` → `_env(copy)` 设 `PYTHONPATH=<copy>/src` → M6 证据运行 `codist.ledger` / `codist.review` → `from . import agents_config` → `from . import supervisor_config` → `ImportError` |
| 冲突规则 | 任务书要求：`不许改 src/ 一个字节` + `不许改 arch/` + `删除副本里 src/codist/<module>.py` + `保留 code == 0 / gaps == [] 全部硬断言` |
| 复现证据 | `dispatch/DRW-0025/T01FIX/run/02-m6-prune-blocker.out`（ARCH rev34，推导剔除 `supervisor` 与 `supervisor_config` 后 `check_completeness == []`，随后 `codist.ledger --help` 与 `codist.review --help` 均 exit 1 报 `ImportError`） |

## 请求督导裁决（可执行下一步）

请督导在以下方案中拍板一项：

1. **方案 A（推荐，按既往 M7/M8 惯例升 ARCH 版转正）**：
   - 升一版 ARCH（rev35），将已落盘且被 `existing` 模块强依赖的 `supervisor` / `supervisor_config` 从 `planned` 转正为 `existing`（同 ARCH rev30 做法：`rev29 的 13 个 planned 模块已有 10 个落盘，本版转正`）。
   - 优点：零 `src/` 妥协、零副本 hack，`MilestoneCheckOnCopyTest` 在未删文件的真实副本上直接全绿；未来 M9 T02–T08 若还有 `existing → planned` 导入也不会反复爆 `ImportError`。
2. **方案 B（扩展 `write=` 授权改 `src/codist/agents_config.py`）**：
   - 将 `src/codist/agents_config.py` 加入 `write=`，把 `supervisor_config` 改为可选/延迟导入（缺失且配置不含 `supervisor` 段时回退空默认对象），再配合本轮的 `tests/closure_copy_support.py` 删副本 `planned` 模块与反向证明。
   - 风险：仅为测试夹具给生产代码引入缺失回退分支，且后续 M9 任务若让其他 `existing` 模块导入未转正的 `supervisor_*` 模块，会再次命中同款 `ImportError`。
3. **方案 C（扩展 `write=` 授权改 `src/codist/closure.py` 门禁口径）**：
   - 调整 `closure.check_debt_tables` 对已收口历史里程碑复跑时的 `check_completeness` 口径（此前任务书明确不倾向门禁让步，仅列作备选）。

## 本轮实际改动清单

| 文件 | 状态 | 说明 |
|---|---|---|
| `tests/test_agents_config.py` | 已修改（在 `write=` 内） | 隔离 `test_config_cli_resolves_current_to_project_root_from_other_cwd` 中临时沙箱之上的宿主机祖先 `.git`/`.codist` 探测，避免 Windows `%TEMP% ⊂ $HOME` 泄漏；断言原样保留；6/6 OK |
| `tests/test_t12fix2_write_isolation.py` | 未改动 | 等待 Part A 方案裁决 |
| `tests/closure_copy_support.py` | 未创建 | 等待 Part A 方案裁决 |
| `src/` `prd/` `arch/` `drawings/` `ledger/` `reviews/` / Git | **零改动** | 严格遵守硬规矩 |
| `dispatch/DRW-0025/T01FIX/run/01-test-agents-config.out` | 已落盘 | `tests.test_agents_config` 6/6 OK + `~/.codist/agents.json` 前后未变收据 |
| `dispatch/DRW-0025/T01FIX/run/02-m6-prune-blocker.out` | 已落盘 | 推导剔除 `supervisor` / `supervisor_config` 后 `check_completeness == []` 与 `codist.ledger`/`codist.review` 报 `ImportError` 的原始收据 |
