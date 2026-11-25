STATUS: done

# M9-TESTS-FIX 施工报告：修正三条随真实仓库与全局配置变化而失效的测试

## 1. 结论摘要

本轮仅修改合同指定的 `tests/` 下三个文件（未触碰 `src/` 及任何禁区目录、未改宿主 `~/.codist/agents.json`、未写 Git、未写账本），F1/F2/F3 三条红灯全部修复，四条验收命令均 `exit=0`。

## 2. 修改文件清单

| # | 文件 | 修改位置 | 改动说明 |
|---|---|---|---|
| F1 | `tests/test_review_debt.py` | `L55-L78`（`RealRepositoryDebtTest.test_real_debt_enumerates_every_drawing`） | `len(rows)` 硬编码期望 `34 → 35`；`outstanding(ROOT)` 期望列表末尾按实测顺序追加 `("ARCH-0001", 35, "placeholder")`；注释追加说明 rev35 来源（M9a：`supervisor` / `supervisor_config` 两个模块由 `planned` 转 `existing`）。 |
| F2 | `tests/test_review_debt_retro.py` | `L1101-L1110`（`RealRepositoryRetroGateTest.test_historical_records_are_consumed_under_the_reviewed_semantics`） | `outstanding(ROOT)` 期望 ID 列表末尾按实测顺序补 `"ARCH-0001"`（8 项 → 9 项）；注释写明 `ARCH-0001 rev35（M9a：两个 supervisor 模块转正）`。 |
| F3 | `tests/test_review_lenses.py` | `L21-L26`（`ReviewLenses.setUp`） | 为 `ReviewLenses` 新增 `setUp()`，隔离宿主全局配置（详见 §3）；原有用例逻辑与断言逐字未改。 |

## 3. F3 的根因与隔离手段

### 根因
- `test_baseline_rejects_each_missing_lens` 在 `L270-L273` 将临时项目配置 `<tmp>/.codist/agents.json` 覆写为 `{"defaults": {"review": {"read_only": True}}}`（不含项目级 `review` 段），意图测试「项目配置仅声明 `defaults.review.read_only` 时，回落到临时项目里的旧版 `reviewers.json`（`offline/fake-1`）并继承 `read_only="declared"`」。
- `agents_config.resolve(root)`（`src/codist/agents_config.py:72-74, 248-257`）会先读全局层 `global_path()`（`CODIST_HOME/agents.json` 或 `Path.home() / ".codist" / "agents.json"`）再合并项目层。
- 此前 `ReviewLenses` 未隔离 `CODIST_HOME` / `Path.home()`，导致开发机真实的 `~/.codist/agents.json` 里的 `review` 段（`codex/gpt-6.2-astra` 等）泄入临时夹具，使 `agents_config.resolve(root)` 选中宿主全局 `review` 组而非回落到夹具的 `reviewers.json`，随后在 `review_lenses.readonly_group` 校验中与探针结果（`offline/fake-1`）不匹配，报 `E_FIELD_OUT_OF_RANGE: /reviewer/channel: 实际送审组与探针不一致`。

### 隔离手段（参照 `tests/test_agents_config.py:20-26`）
在 `ReviewLenses.setUp(self)` 中加入：
1. 创建独立的 `TemporaryDirectory()`（经 `self.enterContext(...)` 自动清理），定义不存在配置文件的隔离目录 `self.codist_home = Path(temporary).resolve() / "codist-home"`；
2. `self.enterContext(patch.dict(os.environ, {"CODIST_HOME": str(self.codist_home)}))`：将全局配置层固定指向空的临时目录；
3. `self.enterContext(patch.object(Path, "home", side_effect=AssertionError("real home accessed")))`：在运行期硬阻断任何对宿主真实家目录的回落访问，一旦发生立即抛 `AssertionError`。

> 说明：`ReviewLenses` 中所有 CLI 调用都显式传入 `--root <tmp>`，仅走 `agents_config.resolve(root)` 读取 `global_path()` 与 `root / ".codist" / "agents.json"`，不触发 `agents_config.project_root()` 的祖先目录 `.codist`/`.git` 遍历，因此上述两项隔离已完全封闭宿主环境；宿主 `~/.codist/agents.json` 保持原样且未修改 `src/`。

## 4. 为什么这不是把断言改宽

1. **F1 / F2**：仍然保留严格的硬编码 `assertEqual` 变更探测器（总条数精确等于 `35`，未清列表精确比对 9 条有序元素与 `(id, rev, status)`），没有改成从注册表动态推导，也没有放宽为子集/长度不等式。
2. **F3**：`tests/test_review_lenses.py` 中**原有断言一条未删、未改、未放宽**。`L259-L263` 对不匹配模型与缺少只读声明的拒绝断言、`L264-L273` 对 `defaults.review.read_only` 回落 `reviewers.json` 且探针与送审组严格一致的断言、`L289-L297` 对篡改通道 `group_index` 的拒绝断言全部原封不动通过；同时新增的 `Path.home` 陷阱还收紧了测试隔离约束，确保未来不会静默依赖宿主 `~/.codist/agents.json`。

## 5. 验收结果（四条全 `exit=0`）

原始输出已落盘到 `dispatch/M9/TESTS-FIX/run/`，并由执行脚本自动追加到 `dispatch/M9/TESTS-FIX/gates.log`：

| # | 命令 | 结果 | 退出码 | 证据文件 |
|---|---|---|---:|---|
| 1 | `py -X utf8 -m unittest tests.test_review_debt tests.test_review_debt_retro tests.test_review_lenses` | `Ran 58 tests in 9.009s` — `OK` | `0` | `dispatch/M9/TESTS-FIX/run/01-unittest-f1-f2-f3.out` |
| 2 | `py -X utf8 -m unittest tests.test_agents_config` | `Ran 6 tests in 0.622s` — `OK` | `0` | `dispatch/M9/TESTS-FIX/run/02-unittest-agents-config.out` |
| 3 | `py -X utf8 -m unittest tests.test_review_record tests.test_review_record_gate tests.test_review_policy` | `Ran 59 tests in 5.069s` — `OK` | `0` | `dispatch/M9/TESTS-FIX/run/03-unittest-review-record-policy.out` |
| 4 | `py -X utf8 -m codist.review_debt check` | `评审债务清单可用：35 条，未清 9 条`（`verified 2 / superseded 12 / unconsumed 0`） | `0` | `dispatch/M9/TESTS-FIX/run/04-review-debt-check.out` |

## 6. 纪律核对

- **写范围**：仅修改 `tests/test_review_debt.py`、`tests/test_review_debt_retro.py`、`tests/test_review_lenses.py`，并写入本任务回执目录 `dispatch/M9/TESTS-FIX/{gates.log, receipt.md, report.md, run/01..04-*.out}`。
- **未触碰禁区**：未改动 `src/**`、`docs/**`、`prd/**`、`arch/**`、`drawings/**`、`ledger/**`、`reviews/**`、`~/.codist/agents.json` 及 `dispatch/M9/TESTS-FIX/prompt.md`。
- **未写 Git、未写账本事件、未跑全量测试套件**；详细行号与 SHA-256 见 `dispatch/M9/TESTS-FIX/receipt.md`。
