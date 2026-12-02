# T02 施工合同（DRW-0054 / T02 / revision 1）

本班职责：按图纸 `drawings/DRW-0054.md` 的 T02 段（REQ-192 / AC-218）施工，交付代码 + 离线证明 + `report.md`。**不是**「你的目标」，也不许开宿主 Goal；写完回执即回 idle。

## 0. 先读这些（按序）

1. `drawings/DRW-0054.md` 第 13–21 行（T02 正文，三段的每一句都是验收项）与第 480–600 行的 T02 机器块（C-01..C-08、D-01..D-05、X-01..X-08）。
2. `dispatch/DRW-0054/T01/report-r8.md` 与 `astra-r8.md`（T01 已受理，注意它把 `_tick`/judge 改成了什么，别把 T01 的语义改回去）。
3. `src/codist/worker.py` 的 `_prepare`/`_dispatch_route`、`src/codist/channel_adapter.py` 的 spool/日志/`_MAX_RECORD_BYTES` 路径、`tests/test_m10_preflight.py`（只读）、`tests/test_channel_adapter.py` 第 157、350 行附近。

## 1. 要做的事（图纸 T02 正文，逐条落地）

**A. 预检后、探针前的可枚举性检查（`worker.py`）**
- CLI `worker run` 与常驻 `worker.prepare` 共用 `_prepare`：`doctor.preflight` 逐项校验并给 fix；**通过后立刻**复用 `_protected` 做受保护树可枚举性检查，**早于**配置选组/探针、返回 `PreparedRun`、预算扣次、`start_dispatch` 的 `requested/started`。
- `_protected` 仅容忍仓库顶层 `run/` 的枚举错误；`dispatch/**/channel-*` 不可枚举 → `WorkerError` 返回 `BLOCK_WORKER_DENYLIST` 与路径。CLI 保留原码；常驻 ops 保留**内层码**（不要把外层唤醒触发器当扫描码）。
- 准备期拒绝：零探针、零子进程、零新增派工事件。
- 保留既有执行前后的指纹扫描与失败边界；不略过扫描、不扩白名单、不擅自清理历史遗留目录。

**B. 仓外 spool（`channel_adapter.py`）**
- 非 fake adapter 使用经验证的仓外可写 TEMP：用子进程环境给出的仓外目录，未提供则复用既有仓外 TEMP 解析；**在创建侧**拒绝仓内 spool 父路径 → 既有 `E_FIELD_OUT_OF_RANGE`，不调 runner。
- `prompt.txt`、`output.json` 等瞬态文件只进每轮私有仓外 spool，成功或失败都按所有权清理。
- 探针与执行只给子进程注入仓外 `TEMP/TMP/TMPDIR`，**不改父环境**。
- **持久日志兼容布局**：相对 `request.log_dir` 固定为 `channel-<轮次标识>/stdout.log` 与 `channel-<轮次标识>/stderr.log`；仓内 `channel-*/` 只放这两个可枚举普通文件，不做 spool。`worker._execute` 按同一组持久路径实时 drain（按偏移追加、最终补读，异常也保留已有证据），不引用已清理的外部路径；`tests/test_m10_preflight.py` 的既有 glob 消费者保持只读。

**C. 输出交付（`channel_adapter.py`）**
- runner 返回后、清理前：custom-cli 复用适配器现有 `_MAX_RECORD_BYTES`（1 MiB = 1,048,576 字节）。在本轮 spool 内按既有安全规则只打开普通文件（拒绝链接与特殊文件）；最多读上限 + 1 字节作超限探测，不循环追写者、不等补齐。
- 有效输出以**原字节**放入 `ExecResult.output_bytes`，由现有 `read_channel_outputs` 优先返回 `output_file`；`review_channel.review_once` 不改；未写或空白仍走既有 stdout 路径。
- 超限**只把这一条输出候选**标 `output_file_too_large` 并丢弃字节，**不改写进程执行终态**；不截断、不回退 stdout；同批其它候选（如 `lens-answer.json`）照常交付；一条都不剩才算该通道没有答案；保留日志且照常清理。
- Codex 仍在清理前完成既有终态、请求绑定与收据校验，通过 `last_message` 与 `receipt_hash` 交付，不在真实执行返回后找旧路径。

## 2. 必跑的 8 条证据（命令照抄，退出码必须 0）

测试方法名与类名以图纸 C-01..C-08 为准：

```
py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring.DispatchWiring.test_dispatch_spool_is_external_and_logs_remain_readable
py -B -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_reports_each_item
py -B -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_preflight_blocks_channel
py -B -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_dispatch_injects_external_temp_and_effective_line_limit
py -B -X utf8 -m unittest tests.test_m10_preflight.Preflight.test_invalid_env_rejected_before_fake_or_io
py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring.DispatchWiring.test_dispatch_scan_denies_unreadable_nonruntime
py -B -X utf8 -m unittest tests.test_m10_dispatch_wiring.DispatchWiring.test_dispatch_rejects_unsafe_spool_parent
py -B -X utf8 -m unittest tests.test_channel_adapter
```

再加回归：`tests.test_m10_dispatch_wiring`（现有 36 项必须仍绿）、`tests.test_m10_preflight`（只读跑，必须仍绿）、`tests.test_worker_contract`、`tests.test_channel_adapter`。
`tests.test_supervisor_wake` 已有两条**与本任务无关**的既有失败，不要修、可在回执里标注。

## 3. 预算与写集（硬约束）

| 文件 | 现 | 上限 |
|---|---:|---:|
| `src/codist/worker.py` | 458 | **489** |
| `src/codist/channel_adapter.py` | 449 | **475** |
| `tests/test_m10_dispatch_wiring.py` | 1039 | 追加 ≤225 行 |
| `tests/test_channel_adapter.py` | — | 迁移第 157、350 行旧路径断言 |

**可写**：上述四个文件。**禁写**：`supervisor_*.py`、`plan_model.py`、`ledger_*.py`、`submit.py`、`doctor.py`、`review_channel.py`、`tests/test_m10_preflight.py`、ARCH、图纸、账本、`dispatch/**`（除本任务 `report.md`）、`run/**` 的既有文件。
若你认为必须超上限或改禁写模块：**停手**，在回执里写 `propose(repair|fix-only|continue)` + 理由与需要的行数，不要硬写。

`arch check` 当前有两条**已知红**（不得去"修"）：`supervisor_judge 506→706`、`worker 457→458`（棘轮登记由督导随 ARCH 升版结算，与你无关）。

## 4. 自评审与回执

- 先自跑全部证据，再尝试独立评审：`codex exec -m gpt-6.2-astra -c 'model_reasoning_effort="high"' -s read-only -C F:\codist -o dispatch/DRW-0054/T02/astra-self.md -`（提示从 stdin 传）。若因只读沙箱报 `failed to initialize in-process app-server client: 拒绝访问 (os error 5)`，**如实记录**，不要停手、不要改用可写沙箱跑评审。
- **评审落盘后**才写回执：`dispatch/DRW-0054/T02/report.md`（只写这一个路径，不要写仓库根、不要写 `T01/`）。
- 回执格式：结论先行 → C-01..C-08 逐条「改哪行 / 断言 / 反证（删掉哪行会变红）」→ 行数表 → 套件输出（含退出码）→ 出界项确认未动 → 未决问题。
- 禁止在评审落盘前写"已通过验收"；`gates.log` 只许工具追加，不许手写。
