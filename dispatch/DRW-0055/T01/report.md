# DRW-0055 / T01 / revision 1 施工回执

**结论：C-01～C-05 全绿，交督导发起独立评审。** 没有旧文件时，四种非 code 评审按自己的 `review.<type>` 走 agents 探针，缺组即拒绝。旧布局仍优先；非 code 不读取、不证明配置复用。图纸 list 通过，架构仅原有三条棘轮红。

**额外回归 — propose(fix-only)**：图纸要求的 worker 首成功、deferred、选组不符、越权拒绝四例全绿。额外跑完整 `Channels` 为 9 通过、1 失败：`tests/test_worker_contract.py:2342` 的共享探针夹具漏填旧格式必填的 `name` 和 `timeout_s`。旧直调探针曾接受这份夹具；现在严格校验在旧探针入口，探针没有被调用（共享调用数 1，预期 2）。仅在内存给夹具补齐这两字段，原用例即 exit 0，仍断言共享串行探针和组 ID 相同。建议督导另批该夹具补齐，不放宽生产校验；本轮未改该文件。

## 逐项证据

- **C-01 平铺兼容**：`src/codist/agents_config.py:147`、`src/codist/agents_config.py:233` 把平铺归入 code，保留未声明 review 时的 defaults 和整段项目覆写。`tests/test_agents_config.py:43` 对照平铺与 `review.code` 的有效组、双哈希和实际组，复跑既有 D-CH7 报告/制品绑定、配置 CLI、轮次上限及 worker 默认组。**反证**：第 148 行改回平铺广播，非 code 空组断言失败。
- **C-02 分组与探针绑定**：`src/codist/agents_config.py:139` 只接受 `review_schema.TYPES`，共用组数、字段和优先级校验。`src/codist/review_channel.py:373` 放行无旧文件的 agents 路径。`tests/test_review_channel.py:154` 验 PRD 按优先级失败→成功→停，code 不串组，核对配置、计划哈希及实际组 ID；`tests/test_agents_config.py:92` 验未知键、空组、超长组、坏/重复优先级在探针前拒绝，保留脱敏。**反证**：恢复非 code 强制旧路，PRD 缺旧文件即红；移除类型键闭集检查，未知键未拒即红。
- **C-03 旧布局两态**：`src/codist/review_channel.py:373` 有旧文件仍走旧路，`src/codist/review_channel.py:378` 在探针前复用原严格校验，避免移除非 code 复用校验时放过坏配置。`tests/test_review_channel.py:186` 枚举全部类型，核对旧模型、旧字节与计划哈希；坏配置全部拒绝，删临时旧文件后才选各自 agents 组；复跑旧 code 绑定与 AC-193/c6 只读兼容。**反证**：强制忽略旧路，实际组从 `fake-1` 错选 `agents-prd`；把第 378 行退回只验 schema，坏 priority 用例实际调用探针。
- **C-04 缺组明确拒绝**：`src/codist/review_channel.py:366` 只索引请求类型；第 367 行返回 `E_FIELD_MISSING`，指向项目根 `.codist/agents.json` 的 `review.prd`。`tests/test_review_channel.py:819` 对两种 code-only 配置验证无探针、无成功收据。**反证**：加 code 回退会错误调用探针；删第 367 行的具体修复指引，`review.prd` 提示断言失败。
- **C-05 复用只属于 code**：`src/codist/review_channel.py:444` 跳过非 code 的旧文件读取，仅回中性结果；`src/codist/agents_config.py:186` 的旧布局也只检查 code 声明。`tests/test_review_channel.py:547` 经真实 `review run` 验证 PRD 在旧布局和 agents 布局均不受声明缺失/漂移影响，报告保留制品和通道收据哈希，不声称独立实评；`tests/test_review_channel.py:591` 保留旧 code 声明缺失/漂移拒绝。**反证**：移除第 444 行读盘守卫，非 code 读盘断言失败；第 186 行改为校验 PRD 声明，漂移夹具报 `E_FIELD_OUT_OF_RANGE`。

九项反证均实跑变红；只在内存替换对应函数，未在工作树留存反证改动。

## 行数与写集

| 文件 | 改前 | 改后 | 上限 |
|---|---:|---:|---:|
| `src/codist/review_channel.py` | 1402 | 1402 | 1402 |
| `src/codist/agents_config.py` | 372 | 383 | 400 |

PowerShell 逐行计数与 Python `splitlines()` 一致；`review_channel.py` 的 Python AST 语句数为 1940→1940。D-01/D-02 为上述实现，D-03/D-04 为两份测试改动，D-05 的 `tests/test_review_run_path.py` 只读复跑。

## 套件与门禁

`py` 未发现已注册解释器；图纸内的 `{python}`、图纸与架构检查统一使用本地 Python 3.12.14（`-X utf8`、`PYTHONPATH=src`）。`TEMP/TMP` 指向工作区，避免系统临时目录的 Windows 目录句柄权限错误。

| 图纸命令 | unittest 输出 | 退出码 |
|---|---|---:|
| C-01 | Ran 5 tests — OK | 0 |
| C-02 | Ran 8 tests — OK | 0 |
| C-03 | Ran 9 tests — OK | 0 |
| C-04 | Ran 20 tests — OK | 0 |
| C-05 | Ran 3 tests — OK | 0 |

- `unittest tests.test_agents_config tests.test_review_channel tests.test_review_run_path`：Ran 54 tests — OK，exit 0。既有 `tests.test_worker_contract.Channels.test_c1～test_c4`：Ran 4 tests — OK，exit 0。
- `-m codist.drawing check drawings/DRW-0055.md --root . --stage list`：`pass`，exit 0。
- `-m codist.arch check arch/ARCH-0001.md`：exit 2；改前与改后同为三条 `E_ARCH_RATCHET_GROWTH`（`channel_adapter.py 450→475`、`supervisor_judge.py 506→706`、`worker.py 457→464`），`arch.line_limit: 400`，原有 `W_ARCH_BUDGET_UNCALIBRATED /drivers/7/calibrated`。无新增红项。
- `git diff --check`（四个源码/测试文件）：exit 0。

## 未动项

未改图纸、PRD、架构棘轮、账本、真实评审产物、项目 agents 配置、其他派工文件或合同禁止的模块。未创建项目 `reviewers.json`；测试只复制既有旧布局夹具到临时项目。未动探针调度、退避、发布与报告只读边界；未做真实 PRD 跑评审或注册、未发起独立评审、未改 Git 索引。
