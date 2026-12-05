<!-- preflight: task=M9-CHANNEL-ROBUST drawing=- stage=build write=src/codist/channel_probe.py,src/codist/channel_adapter.py,src/codist/review_channel.py,scripts/supervisor_watch.py,tests/test_channel_probe.py,tests/test_channel_adapter.py,tests/test_review_channel.py -->

# M9-CHANNEL-ROBUST：通道探针与评审作答的治本修复（第二版）

本班职责：把两个已确诊的产品缺陷修好，并给出可复核收据。设计背景见 `dispatch/M9/CHANNEL-ROBUST/DESIGN.md`（第一节的 CLI 入口解析本轮**不做**，见文末「不做清单」）。

## 0. 硬约束（先读，违反即作废）

- 行数上限：`src/codist/channel_adapter.py` **≤400 行**（现在 397 行）、`src/codist/review_channel.py` **≤1415 行**（现在 1400 行）、`src/codist/worker.py` **≤400 行**（现在 386 行）、`src/codist/channel_probe.py` **≤400 行**（现在 145 行）。超了就先压行，不许靠删测试或放宽校验腾地方。
- 不许改 `src/codist/supervisor_wake.py`、`src/codist/agents_config.py`、`src/codist/review_lenses.py`、`src/codist/worker.py` 的行为（`worker.py` 只允许零改动；若确有必要先停下来说明）。
- 不许改 `.codist/agents.json`、`prd/`、`arch/`、`drawings/`、`ledger/`、`reviews/`，不许写账本事件。
- 不许新增错误码，不许放宽门禁与评审判据。
- 既有离线用例一条都不许删、不许改成假通过；`fake`/`dsh`/`local`/`custom-cli` 通道在**没有** `CODIST_LIVE_PROBE=1` 时行为必须与现在完全一致（这是全量套件的生命线）。

## 1. 交付一：agy 评审通道用 stdin 传提示词（救活 priority=2）

现状：`_native_argv` 给 agy 拼 `--print=<整段提示词>`，于是 45 KB 评审提示词必撞 `_AGY_MAX_PROMPT = 30000`，第二路评审 100% 报 `E_FIELD_OUT_OF_RANGE`，形同虚设。

已实测的事实（不必重复调研）：

- `agy --print=-` 从 **stdin** 读提示词可用：把 6 字节提示词从 stdin 喂进去，exit 0，agy 真的起了一轮（因权限被拒才没有输出）。
- `agy --print`（不带 `=`）会把下一个参数当提示词吃掉，所以只能写 `--print=-`。

改法：agy 的 argv 末尾改成 `--print=-`，提示词由既有 `stdin.write_bytes(text)` 通路给（`channel_adapter.py` 第 240 行已经在写）。同时把「提示词长度超过 30000 就拒」的判据从「正文长度」改成「argv 长度」（stdin 不再受正文长度限制）；明确保留「argv 超 `_AGY_MAX_CMD_BYTES` 仍拒」。

## 2. 交付二：codex 的 receipt 允许 `result` 直接是 JSON 对象（消灭双重转义）

现状：`review_channel._readonly_prompt` 要求模型把三栏 JSON 「序列化成 JSON 字符串」塞进 `{"request_hash":...,"result":"<字符串>"}`；`channel_adapter` 的 `_native_terminal`（约 164 到 168 行）与 `_unwrap_codex_receipt`（约 326 到 334 行）都硬判 `isinstance(receipt["result"], str)`。被审代码里带正则和引号时，转义必漏，现场表现就是「最新候选 JSON 未闭合」。

改法：

1. `channel_adapter` 两处接受 `result` 为 `str` **或** `dict`；`dict` 时用 `json.dumps(..., ensure_ascii=False, separators=(",", ":"))` 转成字节（不许 `ensure_ascii=True`，中文要原样）。
2. `review_channel._readonly_prompt` 的 codex 说明改成：把完整三栏 JSON **对象本身**放进 receipt 的 `result` 字段，不要序列化成字符串；receipt 形如 `{"request_hash":"...","result":{"lenses":{...},"findings":[...]}}`；不要用 markdown 代码块包裹最外层。
3. 可选（行数够才做）：给 codex 的 argv 补 `--output-schema <文件>`（`codex exec --help` 已确认支持该参数），schema 固化 `request_hash` 与 `result` 的外层形状，文件写在 spool 目录里。

## 3. 交付三：派工选组用真探针（发真请求，不再只看可执行文件在不在）

现状：`channel_adapter.ChannelAdapter._availability` 只判 `_direct_executable(...)` 找到没有，不发任何请求；上游 403、配额空、模型下线全都判「可用」，要等真实派工静默半小时才发现。`worker.py` 第 241 到 242 行的选组就是读这个结果。

改法（**离线零变化**是硬条件）：

1. `channel_probe.py` 新增：
   - `classify_probe_error(exit_code, stderr) -> "transient" | "terminal"`：`transient` 命中 `EOF`、连接重置、超时、DNS、5xx、429；`terminal` 命中命令不存在、鉴权无效（401/403）、模型不存在（4xx 且非 429）、sandbox 或 ExecutionPolicy 拒绝。判不出来按 `transient`。
   - `PROBE_RETRIES = 2`、`PROBE_BACKOFF_S = (3, 10)`、`PROBE_TIMEOUT_S = 45`、`PROBE_WALL_S = 180`。
   - `probe_with_retries(attempt, *, sleep=time.sleep, clock=time.monotonic)`：同一组最多 3 次；任一次成功即成功；`terminal` 立即返回不重试；`transient` 按 3 秒、10 秒退避后重试；整组墙钟超 180 秒即返回失败。返回 `{ok, reason, latency_ms, attempts, class}`，`reason` 形如 `terminal:auth`、`transient_exhausted:timeout`。
2. `channel_adapter.ChannelAdapter` 新增构造参数 `live_probe: bool = False`。为 `True` 且通道是 `agy`/`codex`/`custom-cli` 时，`probe()` 发一个**最小只读请求**（提示词固定一句话，例如「只回 OK」；`timeout_s` 用 `PROBE_TIMEOUT_S`，不沿用 7200 秒施工超时；`read_only=True`；日志目录用系统临时目录，不许写仓库），按 `result.ok` 判可用，失败用 `classify_probe_error` 分类并走上面的重试。`fake`/`dsh`/`local` 与 `live_probe=False` 时行为一个字都不改。
3. 模块级 `_default`（第 395 行）改成 `ChannelAdapter(live_probe=os.environ.get("CODIST_LIVE_PROBE") == "1")`。这样 `worker.py` **零改动**就拿到真探针，离线套件因为不设该环境变量而完全不受影响。
4. `scripts/supervisor_watch.py` 起督导子进程前把 `CODIST_LIVE_PROBE=1` 放进子进程环境（只放这一个键，别动其它环境变量）。
5. 留证：每次探测往 `run/channel-probes.jsonl` 追加一行 `{at, channel, model, group_id, attempt, class, latency_ms, verdict, excerpt}`；`excerpt` 只留脱敏后前 200 字符，不得含 token、密钥、绝对家目录路径。这个文件不进受审束。

## 4. 交付四（可选，行数够才做）：评审作答原地修一次结构

`review_channel.review_once` 里，当已经拿到 JSON 但 `_extract_lenses` 回的是结构问题（`problem` 非空）时，在**同一通道**再发一次短请求：把原 JSON 与精确到字段的报错一起给它，只修结构，不重新读代码；拿到结果再校验一次，仍不过才换下一组。`review_channel.py` 必须仍 ≤1415 行，做不到就在报告里写明未做与原因。

## 5. 收据（必须全部给出，缺一项按未完成）

1. 真实收据 A（agy stdin）：用真实 agy 通道发一次 **≥35 KB** 的只读请求（提示词里直接塞一大段无关文本凑长度即可），把 stdout 与 stderr 存进 `dispatch/M9/CHANNEL-ROBUST/run/agy-stdin.out` 与 `.err`，并证明不再出现 `E_FIELD_OUT_OF_RANGE`。
2. 真实收据 B（codex 对象 result）：用真实 codex 通道发一次要求回 `{"request_hash":...,"result":{...}}` 的只读请求，把输出存进 `dispatch/M9/CHANNEL-ROBUST/run/codex-object.out`，并证明 `read_channel_outputs` 能取到对象形式的 `result` 字节。
3. 测试：`py -X utf8 -m unittest tests.test_channel_adapter tests.test_channel_probe tests.test_review_channel tests.test_worker_entry tests.test_supervisor_budget tests.test_supervisor_wake`，全绿并把输出存进 `dispatch/M9/CHANNEL-ROBUST/run/targeted.out`。
4. 全量：`py -X utf8 -m unittest discover -s tests -t .`，把输出存进 `dispatch/M9/CHANNEL-ROBUST/run/full.out`；有红必须写明是不是本轮引入。
5. `py -X utf8 -m codist.arch check` 输出原文，`findings` 必须为空数组；再贴五个改动文件的最终行数。
6. 报告 `dispatch/M9/CHANNEL-ROBUST/report.md`：改了什么、为什么、每项交付的证据路径、行数、未做的项与原因、剩下的风险。

## 6. 不做清单（写明，不要偷偷做）

- 不做 `cli_entry.resolve_cli`（`.ps1` 那条）：现有 `_direct_executable` 已能解析 `.cmd`，评审与施工实测都正常，本轮不扩面；作为 D-CH14 的剩余项记录。
- 不碰 D-CH52（agy 无增量输出被看门狗误杀）：2026-11-27 08:07 的 agy 施工实测 `stream.log` 每步都在增长，本轮不复现，留观察。
- 不做 `codist.review self` 入口（`src/codist/review.py` 已 2102 行棘轮上限）。

## 7. 边界

- 工作区 `F:\codist`，Python ≥3.12，入口 `py -X utf8 -m codist.<模块>`。
- 只改本文件第 1 行 write 列表里的文件；改动完就跑门禁，别动 Git（不 commit、不 reset、不 checkout）。
- 报告写完就收尾，不要开宿主 Goal、不要自循环。
