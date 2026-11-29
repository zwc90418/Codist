# DRW-0045/T01 收口轮施工报告（补红证与报告改形；自审通过：`pass-with-notes`）

- **Dispatch ID**: `D-512b3c0c18644bf48171c724d97a4343`
- **Run ID**: `44fa9a1cb50c4b0fb7b2407d8df15934`
- **本轮自审报告**: `reviews/D-512b3c0c18644bf48171c724d97a4343.json`（宿主桥第 1 轮 baseline，结论 **`pass-with-notes`**，0 P0 / 0 P1 / 5 P2，独立性已声明 `independence_declared=true`，coverage 4/4，SHA-256 `f28c11d1445ddb5f4b4fb3a953a832bd340b4d0c7b6a44c60a7d1e2bc49f7426`，可作为放行依据）
- **上一轮收敛自审报告（代码定稿依据）**: `reviews/D-f4f5c2117e25450fbc5a100f297896c4-r2.json`（第 2 轮 delta，结论 **`pass-with-notes`**，0 P0 / 0 P1，SHA-256 `0f6258cb31ae875e7976dd1611ff2ba61527c8300ee0a2e2c896e1e2a5cd4604`）

## 一、本轮动作（代码已收敛，`src/` 与 `tests/` 零改动）

1. **红证落地**：将首次派工（`run/workers/ca92d493986741f7abd1e0b2dcf0072a/c01.log`，退出码 1，记录 `HostReview` 实现前 6 项测试 5 Error + 1 Fail）按原字节并保留原始修改时刻（`shutil.copy2`，`mtime_ns=1795886250841329800`）复制到 `dispatch/DRW-0045/T01/run/C-01.out` 与 `run/workers/44fa9a1cb50c4b0fb7b2407d8df15934/c01.log`。经核验该文件早于全部三份实现文件（`src/codist/worker.py` `1795892882340936500`、`src/codist/worker_prompt.py` `1795895274820422300`、`src/codist/review_channel.py` `1795898214445604500`），满足先红后绿时序。
2. **报告改形与绿门禁复跑**：按机器核对格式改写 C-01 证据行；重新执行绿门禁 C-02、C-03、C-04 并生成本轮 `run/workers/44fa9a1cb50c4b0fb7b2407d8df15934/gate-results.json`；经宿主桥完成本轮自审并落盘。

## 二、4 条目标项完成情况（全部核销且复审零复发）

| 原编号 | 主题 | 状态 | 实现要点与测试覆盖 |
|---|---|---|---|
| F-10（P1，回归） | 显式祖先摘要优先 | **已修并核销** | `_host_review_cmd` 与进程内 `_dp` 改为 `expected_sha if expected_sha is not None else (ps or None)`，保留回读更早祖先时的显式摘要；`test_r8_f10_f02_f11_f12_closure`（`F-10_three_round_delta_chain`）覆盖进程内与隔离子进程两条 3 轮完整 delta 链全部通过并通过 `codist.review check`。 |
| F-02（P1，R20） | 封死 `custom-cli` 参数代码加载入口 | **已修并核销** | 共享 `_UNSAFE_ARGV_SRC` 对 `custom-cli` 实行闭集安全开关（拒绝未识别开关、拒绝 `-c`/`--eval`/`--script` 及所有 shell、拒绝 Python `-m`/无脚本 stdin），对 `--flag=值`、路径开关及双参数值核验工作区路径（同时检查解析路径与词法 `abspath`），并对 `--sandbox`/`-s` 严格限定仅允许 `read-only`；覆盖单元与真实隔离子进程拒绝回执（`unsafe_channel_argv`）。 |
| F-11（P2，R18） | 进程内 runner 取消请求期全局属性替换 | **已修并核销** | 移除 `_run_review` 对 `ChannelAdapter.execute`/`review_report.prior_receipt` 的请求期替换与还原；通过 `_install_inproc_hooks` 在模块加载/初始化期持锁一次性安装基于 `ContextVar`（`_BRIDGE_CTX`）的永久分发器并保留原始关键字签名；`F-11_inproc_concurrent_overlap_and_clean_exit` 覆盖 A 进→B 进→A 出→B 出交叠隔离且结束后不留每派发包装器。 |
| F-12（P2，R21） | 高峰活跃实例关闭后回收至 256 上限内 | **已修并核销** | 抽取 `_evict_idle` 并在 `_dec_live` 同一把 `_RUN_STATES_LOCK` 锁内于递减 `live` 后同步淘汰 `live==0` 条目；`F-12_peak_257_live_shrinks_after_close` 验证 257 个同时活跃实例在高峰期全部保活、关闭后无需新注册即收缩到 `<=256`。 |

## 三、自审结论与随附备注

- **本轮宿主桥自审（第 1 轮 baseline）**（`reviews/D-512b3c0c18644bf48171c724d97a4343.json`）：**`pass-with-notes`**（0 P0 / 0 P1），三透镜（`arch` / `biz` / `break`）全部 `accepted`，覆盖 `REQ-182` 与 `AC-208/c1..c4` 全部四面。
- **随 `pass-with-notes` 移交的 5 条 P2 备注**：`F-01`（轮询阶段文件签名变但请求字节完全相同时的重复投递提示）、`F-02`（注入测试 runner 产出的极简报告缺少 `rubric` 时的前置结构校验）、`F-03`（进程内测试 runner 超时/关闭后守护线程无主动取消钩子）、`F-04`（临时 tar 在 `git archive` 写盘期间的实时字节截断，R21）、`F-05`（冷恢复回执文案建议与下一轮 `prior_unconfirmed` 分支一致性）。

## 四、门禁、规模与证据（先红后绿）

| 步 | 证据文件 | 退出码 | SHA-256 |
|---|---|---:|---|
| C-01 | run/C-01.out | 1 | ebdacc66f235fe4e6217305af4d007b0561663cf92ae0b3bcb0db8b58b880805 |
| C-02 | run/workers/44fa9a1cb50c4b0fb7b2407d8df15934/c02.log | 0 | a17b8db3e49d3cb688267b4f3681de89827d79be33da7db4ae035afa9796e5f0 |
| C-03 | run/workers/44fa9a1cb50c4b0fb7b2407d8df15934/c03.log | 0 | d2613eede8f14e6b64abf722903cd7cadfec80f0a358cc8b118e4a47aeb21c31 |
| C-04 | run/workers/44fa9a1cb50c4b0fb7b2407d8df15934/c04.log | 0 | 4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2 |

门禁说明：
- **C-01**：历史首次红证，原字节复制自 `run/workers/ca92d493986741f7abd1e0b2dcf0072a/c01.log` 并保留原修改时间，未重跑，退出码 1，与 `run/workers/44fa9a1cb50c4b0fb7b2407d8df15934/c01.log` 及回执摘要完全一致。
- **C-02**：`tests.test_review_bridge` 21/21 通过（退出码 0）。
- **C-03**：`tests.test_worker_contract` + `tests.test_review_run_path` 185 通过 / 1 跳过（退出码 0）。
- **C-04**：`codist.arch check arch/ARCH-0001.md --root . --json`，`findings: []`（退出码 0）。
- **规模与写集**：`src/codist/review_channel.py` **1411/1415 行**、`src/codist/worker.py` **399/400 行**、`src/codist/worker_prompt.py` **399/400 行**；本轮对 `src/` 与 `tests/` 零修改，未触碰任何禁止路径或写集外文件，未执行任何 Git 写操作。
- **收口回执**：`run/workers/44fa9a1cb50c4b0fb7b2407d8df15934/gate-results.json` 已按 4 条注册门禁落盘并通过 `worker_receipt.gate_receipts` 校验。
