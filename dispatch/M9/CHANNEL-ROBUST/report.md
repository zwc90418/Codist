# M9-CHANNEL-ROBUST 报告（第三版：返修）

本班职责：按 `dispatch/M9/CHANNEL-ROBUST/prompt-repair.md` 撤回上一版建在错误前提上的「agy stdin 传提示词」，把 agy 排除出只读真探针；codex 对象 `result` 与真探针骨架保留。设计背景见 `dispatch/M9/CHANNEL-ROBUST/DESIGN.md`。

## 结论

| 交付 | 状态 | 一句话 |
| --- | --- | --- |
| 一、agy 提示词走 stdin | **已撤回** | agy 的 `--print=-` 并不读 stdin；施工恢复内联 `--print=<text>`，30,000 字符上限逐字恢复 |
| 二、codex receipt 允许 `result` 是对象 | **保留** | `result` 接受 `str` 或 `dict`，`dict` 按 `ensure_ascii=False` 紧凑序列化；评审提示词改成让模型直接给对象 |
| 三、派工选组用真探针 | **保留，范围收窄** | 只有 `codex`/`custom-cli` 发真请求；`agy`/`fake`/`dsh`/`local` 仍按可执行文件判可用 |
| 四、评审作答原地修一次结构（可选） | **未做** | 见 §5，行数与回归风险不划算（理由与证据都在） |

- 定向套件：`Ran 135 tests ... OK`（`run/targeted2.out`，exit 0）。
- 全量套件：`Ran 3835 tests in 1107.029s` → `FAILED (failures=11, skipped=3)`（`run/full2.out`）。**11 条红与上一版 `run/full.out` 同一组，全部可追溯到开工前工作树**（`E_PROGRESS_STALE`、`drawings/DRW-0028.rev*` 未跟踪文件等，逐条见 §4.1），本轮改动没有新增红；其中 EP-04 的两条测试 UNC 误报已在收尾时改成正斜杠，复跑见 `run/ep04-recheck.out`。
- `codist.arch check arch/ARCH-0001.md --json`：`findings: []`（`run/arch-check2.json`），仅两条既有告警。
- 真实 agy 内联：`agy --model gemini-4-neon-high --print=请只回复这个暗号：PONG-42` → `PONG-42`，exit 0（`run/agy-inline.check.txt`）。
- 未改 `worker.py`（386 行不变）、未改 `.codist/agents.json`、未写账本事件、未动 Git。

## 1. 交付一：agy 用 stdin 传提示词——**已撤回（原推断错误）**

**如实承认**：上一版把「`--print=-` + stdin、exit 0、起了一轮、0 次 `E_FIELD_OUT_OF_RANGE`」当成「agy 从 stdin 读提示词」的证据，这个推断不成立。督导在同一台机、同一 agy 上实测四次：

1. `agy --model gemini-4-neon-high --mode plan --sandbox --print=-` + stdin 喂一句话 → 回「已进入规划模式，请问本次需要规划什么任务或阶段？」，被当成交互式 plan 会话，没有读 stdin。
2. `--print=- --print-timeout 90s` + stdin 喂「请只回复这个暗号：PONG-42」→ `jetski: no output produced — a tool required the "command" permission … auto-denied`，exit 0 但没有回答，说明它去跑工具而不是读 stdin。
3. 内联 `--print=请只回复这个暗号：PONG-42` → 回 `PONG-42`，exit 0，证明 agy 本身健康、内联提示词可用。
4. `--input-format text --print=-` + stdin → 回「你好，我在 F:\codist 就绪」，同样没有读 stdin。

上一版的真实收据 A（76,541 B 提示词、exit 0、0 次 `E_FIELD_OUT_OF_RANGE`）只是 plan 会话的通用开场与命令权限拒绝，不构成「stdin 可读」的证据，把它当证据是错的。**结论：agy 没有可用的 stdin 传提示词通路。**

**已完整撤回**（`src/codist/channel_adapter.py`，与上一版派工前逐字等价）：

1. `_native_argv` 的 agy 分支恢复 `f"--print={text}"`，`text` 参数回到签名；agy 施工仍走内联 argv。
2. 恢复 `_AGY_MAX_PROMPT = 30000` 常量与 `len(request.prompt) > _AGY_MAX_PROMPT` 判据；Windows 的 `_AGY_MAX_CMD_BYTES` 检查原样保留（超了仍 `E_FIELD_OUT_OF_RANGE`，判据未放宽）。
3. 没有开关、没有双路径：删掉 `--print=-` 分支，只留内联 argv 一条路。

**回归证据**：`tests/test_channel_adapter.py` 里上一版改写过的两条既有断言恢复原状（`--print=<prompt>` 且只出现一次、含 request_hash；30,000 通过 / 30,001 被拒；Windows argv 溢出仍拒）。定向 135 例全绿（`run/targeted2.out`），真实内联验证见收据 C。

## 2. 交付二：codex receipt 的 `result` 允许是 JSON 对象

**为什么**：`_readonly_prompt` 原来要求模型把三栏 JSON「序列化成 JSON 字符串」放进 `{"request_hash":...,"result":"<字符串>"}`，被审代码里带正则/引号时转义必漏，现场表现就是「最新候选 JSON 未闭合」。`_native_terminal` 与 `_unwrap_codex_receipt` 又硬判 `isinstance(result, str)`，对象形式即使给了也收不了。

**改了什么**：

1. `channel_adapter._receipt_bytes(value)`：`str` → UTF-8 字节（空串仍拒）；`dict` → `json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")`（**不是** `ensure_ascii=True`，中文原样；非法数值/孤立代理/过深嵌套返回 `None`，仍拒收）。
2. `_native_terminal`（codex 分支）与 `_unwrap_codex_receipt` 两处都改用 `_receipt_bytes`，`str`/`dict` 都接受，其余类型仍报 `receipt_result_invalid`（`*_receipt_invalid`）。
3. `review_channel._readonly_prompt` 的 codex 说明改成：把完整三栏 JSON **对象本身**放进 receipt 的 `result`，不要序列化成字符串；receipt 形如 `{"request_hash":"...","result":{"lenses":{...},"findings":[...]}}`；不要用 markdown 代码块包裹最外层。首行的「无法写盘」保留（既有用例锁定）。
4. `channel_adapter.execute` 末尾给 codex 追加的 receipt 说明同步改成 `"result": the complete JSON object itself, not a string`，避免 prompt 前后矛盾。
5. 可选 `--output-schema` **未做**：`channel_adapter.py` 已 399/400 行，再写 schema 文件 + 拼 argv 会破行数硬上限；且真实收据 B 已证明对象通路可用，schema 只是加固，收益不抵本轮预算。记为后续项。

**真实收据 B**：`run/codex-object.{out,meta.json,receipt.json,stdout.log,stderr.log}`

- 真实 codex（`gpt-6.2-astra`、`--sandbox read-only`）只读请求：`ok=true`、`exit_code=0`、`session_terminal=succeeded`。
- `read_channel_outputs("codex", result)` 返回 `("verified_output", 51 B)`，字节就是对象本身：
  `{"ok":true,"note":"对象形式","中文":"原样"}`（sha256 `9e2c27ca…b8bf`）。
- 原始 `output.json`（`codex-object.receipt.json`）的 `result` 类型是 **dict**（不是字符串），`request_hash` 与 adapter 计算值一致；中文 **没有** 被转成 `\uXXXX`。

## 3. 交付三：派工选组用真探针

**为什么**：`ChannelAdapter._availability` 原来只判 `_direct_executable(...)` 找没找到，不发请求；上游 403、配额空、模型下线全判「可用」，要等真实派工静默半小时才发现。`worker.py:241-242` 的选组读的就是这个结果。

**改了什么**：

- `src/codist/channel_probe.py`（145 → 268 行）新增：
  - `classify_probe_error(exit_code, stderr) -> "transient" | "terminal"`：401/403/鉴权、4xx（非 429）、命令不存在、模型不存在、sandbox/ExecutionPolicy 判 `terminal`；EOF、连接重置/拒绝、超时、DNS、429、5xx 判 `transient`；判不出来按 `transient`。5xx/429 优先于文案里的次要 `not found`。
  - 常量 `PROBE_RETRIES=2`、`PROBE_BACKOFF_S=(3, 10)`、`PROBE_TIMEOUT_S=45`、`PROBE_WALL_S=180`。
  - `probe_with_retries(attempt, *, sleep=time.sleep, clock=time.monotonic)`：最多 3 次；成功即返回；`terminal` 一次即返回、不重试；`transient` 按 3 s、10 s 退避重试；单次之后整组墙钟 ≥180 s 即停。返回 `{ok, reason, latency_ms, attempts, class}`，`reason` 形如 `terminal:auth`、`transient_exhausted:timeout`（5xx/429 用 `:server`）。
  - `redact_excerpt`（家目录 → `~`、`sk-*`/Bearer/api-key/≥32 位十六进制 → `[redacted]`、压平空白、截 200 字符）与 `record_probe`（追加一行 `{at, channel, model, group_id, attempt, class, latency_ms, verdict, excerpt}`；日志写失败绝不影响判定）。
  - 墙钟只经 `codist.clock.utc_now()`（`arch/clock-allowlist.json` 为空，直接 `datetime.now` 会被 arch 判 `E_ARCH_CLOCK_READ`；已按仓规改掉）。
- `src/codist/channel_adapter.py`：
  - `ChannelAdapter(..., live_probe: bool = False)`。
  - `_availability`：可执行文件存在后，只有 `live_probe` **且通道是 `codex`/`custom-cli`** 时才调 `_live(group)` 发最小只读请求（固定提示词「只回 OK。不要调用工具、不要写文件。」、`read_only=True`、`timeout_s=PROBE_TIMEOUT_S=45` 覆盖 7200 s 施工超时、日志目录 `TemporaryDirectory` 不写仓库），按 `result.ok` 判可用；`fake`/`dsh`/`local` 与 `live_probe=False` 分支一个字没改。
  - **agy 不在真探针范围内（这是「只读模式不可探测」，不是「agy 不可用」）**：agy 只读模式（`--mode plan --sandbox`）要跑命令，headless 无法弹权限提示，必被 `auto-denied`；`run/channel-probes.jsonl` 上一轮 agy 三次尝试全是 `auto-denied`（`class=transient`）。所以 agent 无法用只读模式给 agy 做探针，agy 仍按可执行文件判可用；agy 的施工与内联提示词通路仍可用（收据 C）。
  - 每次尝试追加一行到 `run/channel-probes.jsonl`（`_PROBE_LOG`），失败再走 `probe_with_retries` 分类与重试。
  - 模块级 `_default = ChannelAdapter(live_probe=os.environ.get("CODIST_LIVE_PROBE") == "1")`，因此 `worker.py` **零改动**拿到真探针。
- `scripts/supervisor_watch.py`：起督导子进程前只加一个键 `env["CODIST_LIVE_PROBE"] = "1"`。

**离线零变化**的证据：定向 135 例全绿（`run/targeted2.out`）；`test_live_probe_only_for_native_channels_and_logs_sanitized` 明确断言 `live_probe=False`、`fake` 与 **`agy`** 都不跑 runner、不写探测日志，并断言 `agy` 在有可执行文件时仍判可用、没有时给 `executable_unavailable`。

## 4. 收据清单

| # | 收据 | 命令/对象 | 结果 | 证据 |
| --- | --- | --- | --- | --- |
| A | ~~agy stdin ≥35 KB~~ | **已作废**：agy 无 stdin 通路，见 §1 | — | `run/agy-stdin.*` 仅留作历史 |
| B | codex 对象 result | 真实 codex 只读请求 | `ok=true`；`verified_output` 51 B 对象字节；中文原样 | `run/codex-object.out`、`.meta.json`、`.receipt.json`、`.stdout.log`、`.stderr.log` |
| C | agy 内联 | `agy --model gemini-4-neon-high --print=请只回复这个暗号：PONG-42` | 回 `PONG-42`，exit 0 | `run/agy-inline.check.txt` |
| 3 | 定向测试 | `py -X utf8 -m unittest tests.test_channel_adapter tests.test_channel_probe tests.test_review_channel tests.test_worker_entry tests.test_supervisor_budget tests.test_supervisor_wake` | `Ran 135 tests ... OK`，exit 0 | `run/targeted2.out` |
| 4 | 全量测试 | `py -X utf8 -m unittest discover -s tests -t .` | `Ran 3835 tests ... FAILED (failures=11, skipped=3)`；11 条全为开工前既有，见 §4.1 | `run/full2.out` |
| 5 | 架构检查 | `py -X utf8 -m codist.arch check arch/ARCH-0001.md --json` | `findings: []`；仅既有 `W_ARCH_PLANNED_MATERIALIZED`、`W_ARCH_BUDGET_UNCALIBRATED` | `run/arch-check2.json` |
| 6 | 端口检查（本轮文件） | `py -X utf8 -m codist.portability check --paths-from <本轮 7 文件> --root F:\codist` | `清理 0 处，冻结 0 处`，exit 0 | `run/portability-mine.out` |
| 7 | EP-04 复跑 | `py -X utf8 -m unittest tests.test_contract_e2e.EightEntrypointsE2ETest.test_each_entrypoint_exits_expected` | 清理 19 处 → **17 处**；本轮 2 条 UNC 误报消失，剩 17 条为开工前 `DRW-0028.rev*` / `test_supervisor_preview.py` | `run/ep04-recheck.out` |

> 并行施工提示（2026-11-27 09:17）：`run/arch-check-concurrent-red.{out,json}` 是**另一个并行会话**（`run/workers/6ca3f2dc…`，`DRW-0028/T01`）在 09:14 把 `src/codist/ledger_view.py` 改到 404 行后重跑 arch check 的结果（`E_ARCH_RATCHET_NEW`），不是本轮引入；本轮 09:00 的 `run/arch-check2.json` 仍是 `findings: []`。处理方式见 `run/arch-check-context.md`：等该会话收口后重跑，本轮不越权改它的文件。

### 4.1 全量 11 条红的归属（逐条）

> 本节表格里的「本轮」指上一版施工轮（codex 对象 result + 真探针那次）；本次返修只撤回 agy stdin、收窄探针范围并改测试，没有新增失败。

| 失败 | 直接原因 | 是否本轮引入 | 证据 |
| --- | --- | --- | --- |
| `test_cli_exit.test_clean_copy_commands_succeed` | `E_PROGRESS_STALE`（`docs/PROGRESS.md` 与派生结果逐字节不一致） | 否：未改 `docs/`、`ledger/`、`drawings/` | `run/full.out` |
| `test_contract_e2e...test_each_entrypoint_exits_expected`（EP-04） | `portability` 报 `E_PORT_PATH`：`drawings/DRW-0028.rev*.json`、`drawings/archive/DRW-0028.rev*.md`、`tests/test_supervisor_preview.py` | 否：这些文件都是开工前就存在的未跟踪文件；首跑里本轮两条测试的 UNC 误报已修 | 首跑清理 19 处含本轮 2 条；`run/ep04-recheck.out` 复跑为 17 处、已无本轮文件 |
| `test_contract_e2e.RealRepoE2ETest.test_plan_check_is_green` | `E_PROGRESS_STALE` | 否 | `run/full.out` |
| `test_install_clean_env...test_editable_install_then_plan_write_and_check` | 生成的 PROGRESS 是 `rev5`，仓库里是 `rev1` | 否：开工前 PROGRESS 已落后于图纸注册 | `run/full.out` |
| `test_install_clean_env.RealRepoPlanCheckTest.test_plan_check_is_green` | `E_PROGRESS_STALE` | 否 | `run/full.out` |
| `test_m5_gates.test_plan_check` | `E_PROGRESS_STALE` | 否 | `run/full.out` |
| `test_m5_progress.test_write_then_check_matches_real_progress` | `rev5` vs `rev1` | 否 | `run/full.out` |
| `test_negative_cli.test_install_clean_env_has_no_skips` | 上面 `test_install_clean_env` 两例失败的级联（它起子进程跑那两例） | 否（级联） | `run/full.out` |
| `test_plan_segments.test_current_segment_references_have_explicit_repository_allowlist` | `tests/test_supervisor_preview.py:934/2467` 未登记 `current.jsonl` 引用 | 否：该文件非本轮产生、非本轮修改 | `run/full.out` |
| `test_portability.test_all_is_clean_and_frozen_count_is_not_zero` | `codist.portability: file is unreadable: run/supervisor/wake_packet.json`（该跟踪文件开工前已被删，`git status` 基线即 `D`） | 否：`run/` 不在本轮 write 列表；本轮唯一的 portability 误报已修 | `run/full.out` |
| `test_t12fix2_write_isolation.test_m6_check_adds_no_prd_resigned_to_copy_ledger` | 里程碑就绪判定：`review.py 未映射为 existing`、`AC-42`、`DRW-0019/T03/C-07` 退出非 0 | 否：与本轮四个模块无关，是 arch/图纸注册状态 | `run/full.out` |

**本轮对全量红的唯一贡献**：首跑 EP-04 里 `tests/test_channel_adapter.py:604` 与 `tests/test_channel_probe.py:125` 两条 UNC 误报（测试字符串里的 `\\x` / `\\repo` 被 portability 当 UNC 路径）。已把测试字符串改成正斜杠；`--paths-from` 只扫本轮 7 个文件时 `清理 0 处`，EP-04 复跑清理数 19→17。除此之外没有新增红、没有把既有红改成绿。

> 注：`PYTHONPATH` 用绝对路径 `F:\codist\src`（本仓 `codist` 未装进 site-packages；用相对 `src` 会让部分起子进程的用例找不到模块，这是既有约定，与 patch 无关）。

## 5. 交付四（可选）未做：评审作答原地修一次结构

**未做，原因三条**：

1. **行数**：`review_channel.py` 现在 1401 行，棘轮上限 1415，只剩 14 行。把「检测结构问题 → 同通道再发短请求 → 重校验 → 仍不过才换组」写进 `review_once` 至少需要 ~14 行，还要一个构造修复提示词的 helper，正好顶格或超限，没有余量做必要的失败分支。
2. **回归风险**：`tests/test_review_channel.py` 有多组用例故意喂结构不合格的作答并断言「fallback 到 priority=2」；它们的 fake `execute` 每次都在同一个 `req.log_dir/<name>` 上 `mkdir()`，一旦同一组被调用第二次就会 `FileExistsError`，要改一大片既有用例（等于修改既有门禁证据的形态），违背「既有用例不许改成假通过」。
3. 三个已确诊缺陷都不依赖它：对象 `result` 通路 + 提示词改法已经从源头消除双重转义；结构自修只是额外兜底。

**建议后续**：若要继续，给 `review_once` 抽一个独立的 `_repair_structural(...)` 并允许注入 sleep/重试，把 fake 的 spool 目录改成按 attempt 唯一；届时先补「结构错→修一次→过」与「修一次仍错→换组」两条离线用例。

## 6. 行数（最终）

| 文件 | 行数 | 上限 | 结论 |
| --- | --- | --- | --- |
| `src/codist/channel_adapter.py` | 399 | 400 | 未超（撤回 agy stdin 后仍 399） |
| `src/codist/channel_probe.py` | 268 | 400 | 未超 |
| `src/codist/review_channel.py` | 1401 | 1415 | 未超（棘轮值同 `arch/ratchet.json`） |
| `scripts/supervisor_watch.py` | 123 | — | — |
| `src/codist/worker.py` | 386 | 400 | 本轮**零改动**（工作树里那条 ` M` 是开工前既有改动） |
| `tests/test_channel_adapter.py` | 654 | — | 新增 2 组用例（codex 对象 result、真探针）；本轮补 agy 排除断言 |
| `tests/test_channel_probe.py` | 157 | — | 新增 14 例（分类 3 + 重试 8 + 留证 3） |

## 7. 不做清单（按派工书）

- **不做 `cli_entry.resolve_cli`（`.ps1` 那条）**：现有 `_direct_executable` 已能解析 `.cmd`，评审与施工实测正常；本轮不扩面，作为 **D-CH14 的剩余项**记录。`scripts/review.py` 里的 `.cmd` 判断也因此未收敛到统一解析器。
- **不碰 D-CH52**（agy 无增量输出被看门狗误杀）：2026-11-27 08:07 的 agy 施工实测 `stream.log` 每步都在增长，本轮不复现，留观察。上一版真实 agy 收据（已作废，见 §1）里 `agent_response` 12.3 s 才出事件，也说明“无增量”不是稳定复现。
- **不做 `codist.review self` 入口**：`src/codist/review.py` 已 2102 行棘轮上限。

## 8. 剩下的风险

1. **真探针判据是 `result.ok`（含 receipt 校验）而不是“HTTP 200”**：`codex`/`custom-cli` 若只回 OK 不给 receipt 会被判不可用并重试 3 次（最多 ~148 s 墙钟），派工选组会变慢、也可能比“可执行文件存在”更严；`agy` 与其它通道仍只判可执行文件存在，上游 403/配额空对它们仍是盲区。首个真实派工建议盯一次 `run/channel-probes.jsonl` 的 `verdict/class`。
2. **分类器是启发式**：靠状态码 + 文案关键字；判不出来按 `transient`（最多多等 13 s）。若 wrapper 把 stderr 吞掉，鉴权失败可能被当 transient 多试两次；反之文案里同时出现 5xx 与 `not found` 时按 5xx 处理（已加用例锁住）。
3. **agy 无法做只读探针**：`review` 的 agy 通道实际不可用（只读模式必被命令权限拒，`run/channel-probes.jsonl` 三次尝试全 `auto-denied`）；评审通道由督导另行处理，本轮不改配置。agy 施工仍走内联 argv，正文上限 30,000 字符保留。
4. **探测留证文件在仓库 `run/`**：按派工书要求落 `run/channel-probes.jsonl`，不进受审束；单行 JSON 追加无锁，跨进程并发探测理论上可能交错（同进程内串行；文件只用于排查）。
5. **`_receipt_bytes` 对“字符串里带孤立代理”的报错文案**由 `*_encoding_error` 变为 `*_receipt_invalid`（仍拒收，不是新错误码；无既有用例锁定该文案）。
6. **真实 live probe 没有整轮督导实测**：本轮用离线用例锁住重试/分类/脱敏；真实请求只有 codex 有收据（B），agy 的只读探针不可用，施工/内联由收据 C 证明可跑；督导里的选组效果留待下一次真实派工观察。
