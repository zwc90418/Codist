STATUS: done

# M9-REVIEW-PATH 施工报告：修缺口 D-CH7（`type=code` 评审在无 `reviewers.json`、仅有 `agents.json` 的仓库可运行）

## 1. 结论摘要

本轮仅修改合同白名单内的三个文件（`src/codist/review_channel.py`、`src/codist/review.py`、新建 `tests/test_review_run_path.py`），并将验收证据落盘至 `dispatch/M9/REVIEW-PATH/`。
无 `reviewers.json`、仅有 `agents.json`（项目层 `.codist/agents.json` 或全局层 `CODIST_HOME/agents.json`）的仓库现可通过 `codist.review run --type code --task <DRW/T>` 完成通道探针、三透镜执行与 `reviews/RV-code-*.json` 落盘并通过 `codist.review check`；存在 `reviewers.json` 的仓库仍走原 `reuse + probe` 路径，校验与输出逐字节不变。

## 2. 改动行明细

| 文件 | 变更行范围（改后） | 行数 / 棘轮上限 | 改动说明 |
|---|---|---:|---|
| `src/codist/review_channel.py` | `L1-L21` | `1401 / 1415` | 精简模块 docstring（保持 R1 规模棘轮 ≤1415 行），增补 `agents.json` 回落说明；不改动任何校验逻辑。 |
| `src/codist/review_channel.py` | `L462-L471`（`_prompt_digest`） | — | 当未显式配置 `prompt` 且当前工作目录无 `src/codist/prompts/review.md` 时，回落读取包内同路径提示词文件，但仍记录相对 POSIX `prompt_path`，不写机器路径；显式配置 `prompt` 缺失仍 fail-closed。 |
| `src/codist/review_channel.py` | `L509-L524`（`default_transport`） | — | 对 `agents.json` 解析出的 `_agent_group`：`local` 返回 `ok=True`，其余通道（`fake` / `codex` / `agy` / `custom-cli` / `dsh`）复用 `channel_adapter.probe(group)`（离线无网络）；旧 `reviewers.json` 分支原样不动。 |
| `src/codist/review_channel.py` | `L929-L985`（`legacy_config_present`、`_agents_probe_data`、`probe`） | — | 新增只读函数 `legacy_config_present(root)`：检查 `Path(root)/CONFIG_NAME` 或 `Path(CODIST_HOME)/CONFIG_NAME`（未设 `CODIST_HOME` 时为 `Path.home()/".codist"/CONFIG_NAME`）任一存在即为真。`probe()` 在 `type=="code"` 且 `not legacy_config_present(root)` 时经 `_agents_probe_data` 从 `agents_config.resolve(root, include_legacy=False)` 取 `review["code"]` 组并走同一套 1–5 组上限、提示词哈希、退避冷却、串行探针与全失败 `review.failed` 逻辑；`legacy` 为真或非 `code` 类型时行为逐字节不变。**`reuse()`（现 `L1163-L1194`）一字未动。** |
| `src/codist/review.py` | `L829-L847`（`run`） | `2101 / 2102` | `args.type == "code"` 时按 `review_channel.legacy_config_present(args.root)` 选阶段：旧文件存在仍跑 `("reuse", "probe")`，不存在只跑 `("probe",)`；`L843` 的 `channel["probe"]`/`channel["reuse"]` 摘要比对加 `"reuse" in channel` 保护。其余代码一行不动。 |
| `tests/test_review_run_path.py` | `L1-L232`（新建） | `232` | 3 组离线用例（`a` / `b` / `c`），隔离 `CODIST_HOME`、封锁 `Path.home` 与 `socket.socket`，全程使用 `tests/review_fakes.FakeAdapter`。 |

## 3. 三例测试断言点（`tests/test_review_run_path.py`）

- **例 a（`test_a_agents_only_code_review_runs_and_binds_bundle`）**：
  - 覆盖项目层（`<repo>/.codist/agents.json`）与全局层（`CODIST_HOME/agents.json`，与本仓真实形态一致）两种无 `reviewers.json` 场景；断言 `legacy_config_present(repo)` 为 `False`。
  - 对 `review_channel.reuse` 设 `AssertionError` 陷阱并验证未被调用；`FakeAdapter` 被调用 1 次且 `request.read_only is True`；退出码 `0`。
  - 断言 CLI JSON 输出 `set(payload["channel"]) == {"probe"}`。
  - 断言落盘报告中 `input.artifact.path == "dispatch/DRW-0001/T01/code-bundle.json"`、`sha256` 与 `bytes_len` 精确等于 `code-bundle.json` 实际字节；`input.materials["diff"]` 与 `input.materials["file:dispatch/DRW-0001/T01/task.diff"]` 均等于 `task.diff` 的 SHA-256。
  - 追加调用 `review check --type code --root <repo>` 断言退出码 `0`。
- **例 b（`test_b_legacy_reviewers_json_still_runs_reuse_and_probe`）**：
  - 使用含 `reviewers.json` + `review-reuse.json` 的 `reuse-config` 夹具，断言 `legacy_config_present(repo)` 为 `True`。
  - 用 `wraps` 监视 `review_channel.reuse` 与 `review_channel.probe`，断言二者均被调用恰好 1 次，输出含 `{"reuse", "probe"}`，且 `probe`/`reuse` 的 `config_sha256`、`probe_sha256`、`prompt_sha256` 完全相等，并通过 `review check`。
  - 额外验证仓库根无 `reviewers.json` 但 `CODIST_HOME/reviewers.json` 存在时 `legacy_config_present` 仍返回 `True`。
- **例 c（`test_c_agents_group_probe_mismatch_still_rejected`）**：
  - 在无 `reviewers.json`、仅有 `agents.json` 的仓库里让 `probe` 返回与 `agents.json` 不一致的模型名：断言 `reuse` 未被调用、命令退出码 `2`、stderr 含 `E_FIELD_OUT_OF_RANGE` 与 `实际送审组与探针不一致`、finding 路径 `/reviewer/channel`、`FakeAdapter.calls == []`、无报告落盘。
  - 额外验证仅有 `agents.json` 但缺 `read_only` 凭据时仍以 `E_FIELD_OUT_OF_RANGE`（`read_only: true`）拒绝；`agents.json` 未配置任何 `review` 组时仍以 `E_FIELD_MISSING` fail-closed 拒绝。

## 4. 为什么这不是放松门禁

1. **权威收敛而非降级（PRD AC-193 / R4 单一事实来源）**：`review-reuse.json` 与 `review_channel.reuse()` 的职责是防止旧版 `reviewers.json` 体系下代码评审另起第二份通道配置产生漂移。AC-193 已规定 `agents.json` 是评审与 worker 的唯一配置权威，旧版 `reviewers.json` / `review-reuse.json` 仅作只读兼容并计划在 M9 退役。当仓库不存在任何旧版 `reviewers.json` 时，已经不存在“两份旧配置之间漂移”的攻击面，跳过旧文件检查转而由 `agents.json` 直接驱动探针是按 PRD 落地权威收敛，而非放宽约束。
2. **旧布局门禁零松动**：只要仓库根或 `CODIST_HOME` 任一处存在 `reviewers.json`，`legacy_config_present()` 即返回 `True`，仍严格走 `("reuse", "probe")` 与 `config_sha256`/`probe_sha256` 双向一致性核验，`reuse()` 校验语义一字未改。
3. **无旧文件时的所有核心门禁全部保持 fail-closed**：
   - `agents.json` 缺 `review.code` 组 → `E_FIELD_MISSING` 拒绝；组数越界（非 1–5 组）或字段非法 → `E_FIELD_OUT_OF_RANGE` / `E_TYPE_MISMATCH` 拒绝；
   - 探针仍按优先级串行探测，全失败仍不放行并落 `review.failed` 与三段退避（15m/1h/3h）；
   - `review_lenses.readonly_group()` 对「`agents.json` 送审组与探针 `actual_group` 逐字段一致」及「只读凭据（`read_only: true` 或只读 `argv`）」的硬校验原封不动，例 c 已离线证实失配与缺凭据均在调用适配器前被拒；
   - `code_bundle` 字节绑定、三透镜校验、发布不覆盖锁与 `review check` 回验全部一字未动。

## 5. 验收结果与证据（`dispatch/M9/REVIEW-PATH/run/`）

| # | 命令 | 结果 | 退出码 | 证据文件 |
|---|---|---|---:|---|
| 1 | `py -X utf8 -m unittest tests.test_review_run_path` | `Ran 3 tests in 0.323s` — `OK` | `0` | `dispatch/M9/REVIEW-PATH/run/01-unittest-review-run-path.out` |
| 2 | `py -X utf8 -m unittest tests.test_review_channel tests.test_review_report tests.test_review_lenses` | `Ran 47 tests in 16.281s` — `OK` | `0` | `dispatch/M9/REVIEW-PATH/run/02-unittest-review-channel-report-lenses.out` |
| 3 | `py -X utf8 -m unittest tests.test_review_record tests.test_review_record_gate tests.test_review_policy tests.test_review_gate_roots` | `Ran 64 tests in 5.609s` — `OK` | `0` | `dispatch/M9/REVIEW-PATH/run/03-unittest-review-record-policy-roots.out` |
| 4 | `py -X utf8 -m unittest tests.test_m6_review tests.test_code_bundle tests.test_submit_review_report` | `Ran 85 tests in 23.262s` — `OK` | `0` | `dispatch/M9/REVIEW-PATH/run/04-unittest-review-adjacent.out` |
| 5 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md` | 仅既有 `W_ARCH_BUDGET_UNCALIBRATED`，无 error（棘轮与层依赖全绿） | `0` | `dispatch/M9/REVIEW-PATH/run/05-arch-check.out` |

> **说明 1（`tests.test_review` 模块名）**：仓库中不存在 `tests/test_review.py`（直接传 `tests.test_review` 会报 `ModuleNotFoundError: No module named 'tests.test_review'`）；因此第 2 条运行 `tests.test_review_channel tests.test_review_report tests.test_review_lenses`，并补跑第 4 条覆盖 `tests.test_m6_review`、`tests.test_code_bundle`、`tests.test_submit_review_report`。

> **说明 2（给督导的全量套件预警 — `propose(fix-only)`，本轮未越权修改）**：实测 `py -X utf8 -m unittest tests.test_agents_config` 有 1 处既有测试断言随本次语义变化露出：
> - 位置：`tests/test_agents_config.py:172`（`AgentsConfig.test_configured_review_limit_blocks_next_run_before_channel`）
> - 现象：`AssertionError: 1 != 2`（`self.assertEqual(channel.call_count, 2)`）
> - 根因：该用例构造的是无 `reviewers.json`、仅有 `.codist/agents.json` 的夹具并 mock 了 `review._invoke_channel`；旧实现无条件执行 `("reuse", "probe")` 两次调用，本轮按 D-CH7 改为无旧文件仅跑 `("probe",)` 后实际调用次数为 `1`。
> - 处置：`tests/test_agents_config.py` 不在本任务写白名单内，严守规则未修改；建议督导在全量验收前将该行断言更新为 `self.assertEqual(channel.call_count, 1)`。

## 6. 纪律核对

- **写范围**：仅修改 `src/codist/review.py`、`src/codist/review_channel.py`，新建 `tests/test_review_run_path.py`，并写入本任务回执目录 `dispatch/M9/REVIEW-PATH/{gates.log, receipt.md, report.md, run/01..05-*.out}`。
- **未触碰禁区**：未创建 `reviewers.json`，未修改 `docs/`、`prd/`、`arch/`、`drawings/`、`reviews/`、`ledger/`、`tests/test_agents_config.py`；未写 Git、未写账本、未跑全量测试套件。
