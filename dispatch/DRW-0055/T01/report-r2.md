# DRW-0055 / T01 / revision 1 — r2 回执

**结论：通过。** 已恢复旧布局 `code` 直调探针的原校验。`tests.test_worker_contract` 共 182 项，181 通过、原有 1 项跳过、0 失败；未修改测试或夹具。图纸 C-01～C-05 全绿，架构没有新增红项。

## 严格校验收回到哪里

- `src/codist/review_channel.py:377`：仅非 `code` 的旧布局探针执行 `config_findings`。该入口允许省略已有默认处理的 `name`、`timeout_s`；若显式提供，仍验证值。其他拒绝条件仍生效，例如旧配置的字符串 `priority` 仍报 `E_TYPE_MISMATCH`，不调用探针、不回退 agents。
- 这两处兼容不是为夹具造例外：`tests/test_worker_contract.py:2360` 实际直调 `type="prd"`。仅分隔 `code` 仍会使它失败；恢复既有名称和超时默认行为后，未修改的用例验证了共享串行探针确实调用两次、实际组 ID 一致。
- `code` 直调恢复第 378 行的旧 schema 检查，原有严格校验仍在 `reuse`（第 446 行）和原来的配置解析入口。非 `code` 的 `reuse` 仍为中性结果，不读复用声明。

## 182 项与其他门禁

`-m unittest -v tests.test_worker_contract`：`test_review_and_worker_share_probe ... ok`；`Ran 182 tests in 30.283s`，`OK (skipped=1)`，exit 0。跳过的是 `Teaching.test_c5` 的 `root-external symlink` 子用例（`symlink unavailable`）。修复前单跑共享探针用例，复现 `shared.call_count` 为 1、预期 2。

| 门禁 | 实跑结果 | 退出码 |
|---|---|---:|
| `tests.test_agents_config tests.test_review_channel tests.test_review_run_path` | 54 项通过 | 0 |
| 图纸原命令 C-01 / C-02 / C-03 / C-04 / C-05 | 分别 5 / 8 / 9 / 20 / 3 项通过 | 各 0 |
| `-m codist.drawing check drawings/DRW-0055.md --root . --stage list` | `pass` | 0 |
| `-m codist.arch check arch/ARCH-0001.md` | 只报原有三条 `E_ARCH_RATCHET_GROWTH` | 2 |

原有棘轮红：`channel_adapter.py 450→475`、`supervisor_judge.py 506→706`、`worker.py 457→464`；另有原有 `W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated`。本机 `py -X utf8` 启动器未登记解释器（两个字面门禁命令均 exit 112）；以上结果用现有 Python 3.12.14、`-X utf8` 和 `PYTHONPATH=src` 实跑。C-01～C-05 从图纸取原命令，只解析 `{python}` 占位符。

## code 路径等价性

基线为 r1 前的 `e734a301:src/codist/review_channel.py`：

- **直调、旧布局**：旧第 372 行先执行 `_artifact_problem`，第 375–376 行 `_read_json` 后立即透传读盘问题。旧第 378 行是 `if schema_problem := _schema_problem(data, CONFIG_SCHEMA): return _refuse(schema_problem[0], schema_problem[1])`，r2 第 378 行逐字相同。旧第 384–403 行依次校验组结构、取得提示词/计划哈希、校验复用绑定、检查失败退避并串行探针；r2 的 `code` 跳过非 `code` 严格分支，保持这些调用的原先顺序。schema 缺失/未知仍是 `E_FIELD_MISSING`/`E_SCHEMA_UNKNOWN`，组结构错误仍按原条件返回 `E_FIELD_MISSING`、`E_TYPE_MISMATCH` 或 `E_FIELD_OUT_OF_RANGE`，不会提前因缺名称或超时返回严格校验错误。
- **旧布局正式运行**：旧第 446 行是 `if findings := config_findings(data): return _findings_refusal(findings)`，r2 第 446 行逐字相同；新参数默认关，缺字段与坏值的严格错误不变。`src/codist/review.py:831` 与基线相同，仍先 `reuse` 再 `probe`；没有旧布局时仍只走 `probe`。agents 路由原第 364–367 行调用 `resolve(..., include_legacy=False)` 并按请求类型取组，r2 不改变 r1 的分组或缺组指引；缺组仍报 `E_FIELD_MISSING`。这里比对的是校验点、错误码和顺序，不声称 r1 新增的配置布局或文案与旧版逐字相同。
- **复核**：内存中执行基线与当前函数，对比 13 组 `code` 输入的完整返回和调用序列，全部相同。覆盖旧直调带默认字段、坏制品哈希、坏 JSON、缺/未知 schema、缺组/越界/坏组、缺绑定，及旧 `reuse` 的缺字段、绑定漂移、成功；另用假已解析 agents 输入核对无旧配置的下游调用顺序。`review.py` 与基线逐字比对相同；C-01 另实跑真实 agents 解析路径。

## 行数与未动项

- `src/codist/review_channel.py`：1402 → 1402，净增 0；`src/codist/agents_config.py`：383 → 383（上限 400），字节未变。PowerShell 逐行计数和 Python `splitlines()` 结果一致；`git diff --check` exit 0。
- 本轮写集只有 `src/codist/review_channel.py` 和本回执。四套测试源码的 SHA-256 与开工前一致；未改其他生产模块、图纸、PRD、架构、账本、评审、其他派工文件或 `.codist/agents.json`。未手造 `reviewers.json`，未改 Git 索引或已有工作区变更。
