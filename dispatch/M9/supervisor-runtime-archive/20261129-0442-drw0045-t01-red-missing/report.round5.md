# DRW-0045/T01 收口轮施工报告（自审通过：`pass-with-notes`）

- **Dispatch ID**: `D-f4f5c2117e25450fbc5a100f297896c4`
- **Run ID**: `b1a1fb65c90446919c0d049ee12a477c`
- **最终自审报告**: `reviews/D-f4f5c2117e25450fbc5a100f297896c4-r2.json`（第 2 轮 delta，结论 **`pass-with-notes`**，0 P0 / 0 P1，SHA-256 `0f6258cb31ae875e7976dd1611ff2ba61527c8300ee0a2e2c896e1e2a5cd4604`，可作为放行依据）

## 一、本班 4 条目标项完成情况（全部核销且基线/复审零复发）

| 原编号 | 主题 | 状态 | 实现要点与测试覆盖 |
|---|---|---|---|
| F-10（P1，回归） | 显式祖先摘要优先 | **已修并核销** | `_host_review_cmd` 与进程内 `_dp` 改为 `expected_sha if expected_sha is not None else (ps or None)`，保留回读更早祖先时的显式摘要；`test_r8_f10_f02_f11_f12_closure`（`F-10_three_round_delta_chain`）覆盖进程内与隔离子进程两条 3 轮完整 delta 链全部通过并通过 `codist.review check`。 |
| F-02（P1，R20） | 封死 `custom-cli` 参数代码加载入口 | **已修并核销** | 共享 `_UNSAFE_ARGV_SRC` 对 `custom-cli` 实行闭集安全开关（拒绝未识别开关、拒绝 `-c`/`--eval`/`--script` 及所有 shell、拒绝 Python `-m`/无脚本 stdin），对 `--flag=值`、路径开关及双参数值核验工作区路径（同时检查解析路径与词法 `abspath`），并对 `--sandbox`/`-s` 严格限定仅允许 `read-only`；覆盖单元与真实隔离子进程拒绝回执（`unsafe_channel_argv`）。 |
| F-11（P2，R18） | 进程内 runner 取消请求期全局属性替换 | **已修并核销** | 移除 `_run_review` 对 `ChannelAdapter.execute`/`review_report.prior_receipt` 的请求期替换与还原；通过 `_install_inproc_hooks` 在模块加载/初始化期持锁一次性安装基于 `ContextVar`（`_BRIDGE_CTX`）的永久分发器并保留原始关键字签名；`F-11_inproc_concurrent_overlap_and_clean_exit` 覆盖 A 进→B 进→A 出→B 出交叠隔离且结束后不留每派发包装器。 |
| F-12（P2，R21） | 高峰活跃实例关闭后回收至 256 上限内 | **已修并核销** | 抽取 `_evict_idle` 并在 `_dec_live` 同一把 `_RUN_STATES_LOCK` 锁内于递减 `live` 后同步淘汰 `live==0` 条目；`F-12_peak_257_live_shrinks_after_close` 验证 257 个同时活跃实例在高峰期全部保活、关闭后无需新注册即收缩到 `<=256`。 |

## 二、第 1 轮基线检出项处置（第 2 轮 delta 核销全部 P1 与 4/5 P2）

- **第 1 轮（baseline）**（`reviews/D-f4f5c2117e25450fbc5a100f297896c4.json`）：`fail`；4 条目标项零复发，新检出 1 P1（`F-05`）+ 5 P2（`F-01`、`F-02`、`F-03`、`F-04`、`F-06`）。
- **第 2 轮（delta）**（`reviews/D-f4f5c2117e25450fbc5a100f297896c4-r2.json`）：**`pass-with-notes`**（0 P0 / 0 P1），核销 `F-05`（P1，`--sandbox`/`-s` 仅允许 `read-only`）、`F-02`（P2，进程内 runner 独立守护线程硬超时与 `close()` 不卡死）、`F-03`（P2，恢复 `ChannelAdapter.execute(self, group, request)` 关键字参数名）、`F-04`（P2，`_refuse` 保留 `unsafe_channel_argv` 拒绝原因）、`F-06`（P2，`_snapshot_code_dir` 改为流式落临时文件并在 `extractall` 前校验字节与文件数上限）。
- **随 `pass-with-notes` 移交的 5 条 P2 备注**：`F-01`（配额耗尽且超过 32 个不同越界数字轮次后的有界溢出通知）、`F-07`（进程内测试 runner 超时/关闭后守护线程无主动取消钩子）、`F-08`（临时 tar 在 `subprocess.run` 写盘期间的实时字节截断）、`F-09`（`F-06` 容量夹具需包含 `src/codist/review.py` 先证限内成功）、`F-10`（锁外执行期间双 `HostReview` 实例对同一未改动在途请求的并发轮询顺序）。

## 三、门禁、规模与证据（先红后绿）

| 步 | 证据文件 | 退出码 | SHA-256 |
|---|---|---:|---|
| C-01（首轮红证，18 项失败，早于实现修改） | `run/workers/b1a1fb65c90446919c0d049ee12a477c/c01.log` | 1（预期） | `9be8f97f175845294902f7ec313da3c20f2c22ba23a23835781338a02e0ebf98` |
| 第 2 轮增量红证（6/6 失败，早于第 2 轮修改） | `run/workers/b1a1fb65c90446919c0d049ee12a477c/c01-r2.log` | 1（预期） | `1df71003663029249313c59e0e08cdfcbefa07abf4b97c15aba5f3bb18f9e47a` |
| C-02（`tests.test_review_bridge`，21/21 通过） | `run/workers/b1a1fb65c90446919c0d049ee12a477c/c02.log` | 0 | `7d5d8388e7421dc1e2545e145c1ccaa5338b2480adedfbce6e41cb56c0a9aabd` |
| C-03（`test_worker_contract` + `test_review_run_path`，185 通过 / 1 跳过） | `run/workers/b1a1fb65c90446919c0d049ee12a477c/c03.log` | 0 | `98b930d4c032fd5e860ca861f99547b33f7aaa14a240d824317a1dac11826acc` |
| C-04（`codist.arch check`，`findings: []`） | `run/workers/b1a1fb65c90446919c0d049ee12a477c/c04.log` | 0 | `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2` |
| 回归（`test_review_channel` + `test_worker_entry` + `test_channel_adapter`，79/79 通过） | `run/workers/b1a1fb65c90446919c0d049ee12a477c/regression.log` | 0 | `1eeb079680001028832669dbab0de05fc9a42322e41a3bce1a4ff06d0b862d8f` |

- **规模与写集**：`src/codist/review_channel.py` **1411/1415 行**（较起点 1413 行净减 2 行）、`src/codist/worker.py` **399/400 行**（净增 0、未改）、`src/codist/worker_prompt.py` **399/400 行**（净增 0、未改）；未触碰任何禁止路径或写集外文件，未执行任何 Git 写操作。
- **收口回执**：`run/workers/b1a1fb65c90446919c0d049ee12a477c/gate-results.json` 已按 4 条注册门禁落盘并通过 `worker_receipt.gate_receipts` 校验。
