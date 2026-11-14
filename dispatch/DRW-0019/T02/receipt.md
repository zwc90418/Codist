# DRW-0019 / T02 施工收据（D-04）：reviewer 通道

- 图纸：`drawings/DRW-0019.md` **rev4**（`revision: 4`）
- 认领：**AC-27 / AC-28**（REQ-19）
- 派工：`dispatch/DRW-0019/T02/prompt.md`；证据目录 `dispatch/DRW-0019/T02/run/`
- 交付：`src/codist/review_channel.py`（D-01）、`tests/test_review_channel.py`（D-02）、
  `tests/fixtures/review-channel/`（D-03）、`tests/review_channel/`（D-05）、本收据
- 自评审：r1…r6 六轮只读评审；**r6 `codex-r6.md` = P0 0 / P1 0 / P2 0 / P3 0，pass**

## 1. 接口实现对照（T07 消费合同，逐字）

`src/codist/review_channel.py` 只导出 T07 需要的三个符号，签名逐字如下：

```python
def probe(*, root: str, type: str, artifact: str, artifact_hash: str) -> dict: ...
def reuse(*, root: str, type: str, artifact: str, artifact_hash: str) -> dict: ...
def backoff(*, root: str, at: str = "") -> dict: ...
```

| 合同面 | 实现 | 验证 |
|---|---|---|
| 四键返回 `{ok,code,message,payload}` | `_result` / `_refuse`（`review_channel.py:124`、`:138`） | `tests/test_review_channel.py` 的 `Negatives.test_all_reject_codes_registered` + T07 的 `_check_channel_result` 真跑 |
| `ok=false` 的码必须是登记码 | `CODES = {E_DOC_BOM, E_FIELD_MISSING, E_FIELD_OUT_OF_RANGE, E_SCHEMA_UNKNOWN, E_SEGMENT_TAMPERED, E_TYPE_MISMATCH}`；导入时逐个核对 `code_registry`（`:103-108`） | 同上 |
| `root` 是唯一读取基；`artifact` 不从 root 解析 | `probe`/`reuse` 只从 `root` 读 `reviewers.json` / `review-reuse.json` / `review-clock.json` / `reviews/`；`artifact` 只参与标识与哈希，不拼 root | C-07/W-04 真 CLI；`tests` 的 `_artifact_arg()` |
| `backoff.payload.due` 是数组 | `due` 只放 `dispatch_review_id` 字符串；`_check_backoff_result` 通过 | C-08 / `Backoff.test_c1_retry_after_schedule` |
| `backoff.payload.retry_after` 恰好三段非负 int | `RETRY_AFTER = (900, 3600, 10800)`（`:93`），恒以 list 返回 | `Backoff.test_c1…` / `Negatives.test_failure_record_retry_after_must_be_canonical` |
| 签名/返回不符时 T07 exit 2 并点名接口 | 未改 `review.py`；T07 的 `_load_channel` / `_interface_problem` 原样工作 | C-07/C-08 真 CLI |

## 2. 八条步骤证据（命令逐字取自图纸）

| 步骤 | 命令 | exit | 首行/结果 | 证据 |
|---|---|---|---|---|
| C-01 red | `py -m unittest tests.review_channel.probe.Probe.test_c1_group_bounds` | **1** | `AssertionError: test_c1_group_bounds 期待 review_channel#probe 拒绝 0 组与 6 组，探针尚未实现，AC-27/c1` | `run/02-red-probe.out` |
| C-02 green | `py -m unittest tests.test_review_channel.Channel` | 0 | `Ran 5 tests` / `OK`（含 AC-27/c1–c4 与 AC-28/c4） | `run/01-tests.out` |
| C-03 red | `py -m unittest tests.review_channel.reuse.Probe.test_c1_reuse_digest` | **1** | `AssertionError: test_c1_reuse_digest 期待 review_channel#reuse 拒绝摘要不可比的复用声明，AC-28/c3` | `run/03-red-reuse.out` |
| C-04 green | `py -m unittest tests.test_review_channel.Reuse` | 0 | `Ran 1 test` / `OK`（AC-28/c3 复用声明漂移） | `run/01-tests.out` |
| C-05 red | `py -m unittest tests.review_channel.backoff.Probe.test_c1_retry_after` | **1** | `AssertionError: test_c1_retry_after 期待 review_channel#backoff 写三段 retry_after，AC-28/c1` | `run/04-red-backoff.out` |
| C-06 green | `py -m unittest tests.test_review_channel.Backoff` | 0 | `Ran 4 tests` / `OK`（覆盖 AC-28/c1 c2） | `run/01-tests.out` |
| C-07 green | `py -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok` | 0 | `review run: … report=drawing.6b23bd2f4323.report.md` | `run/05-review-run.out` |
| C-08 green | `py -m codist.review tick --root tests/fixtures/review-channel/retry-due` | 0 | `review tick: root=… due=1 landed=1 ledger=present` | `run/08-tick.ok.out` |

> 口径说明：C-02/C-04/C-06 的单类退出码由 `tests.test_review_channel` 的整模块
> 28 tests 覆盖（`run/01-tests.out`，`Ran 28 tests / OK`）；红探针永远是红色收据
> （先真实调用、再 `self.fail`，exit 1），不随实现转绿。

## 3. 五条活证据（EP / W）

| 编号 | 命令 | exit | 首行码 / 输出 | 证据 |
|---|---|---|---|---|
| EP-03 / C-07 | `py -m codist.review run --type drawing --artifact …/drawing.md --root …/ok` | 0 | `review run: … report=drawing.6b23bd2f4323.report.md` | `run/05-review-run.out` |
| W-03 | `… --root tests/fixtures/review-channel/six-groups` | **2** | `E_FIELD_OUT_OF_RANGE: /channel/probe: …实际 6 组…` | `run/06-run-neg.out` |
| W-04 | `… --root tests/fixtures/review-channel/config-type` | **2** | `E_TYPE_MISMATCH: /channel/reuse: /channels/0/priority …` | `run/07-run-type.out` |
| EP-04 / C-08 | `py -m codist.review tick --root …/retry-due` | 0 | `review tick: … due=1 landed=1 ledger=present` | `run/08-tick.ok.out` |
| W-05 | `py -m codist.review tick --root …/retry-missing` | **2** | `E_FIELD_MISSING: /channel/backoff: …retry_after 缺段…实际 [900, 3600]` | `run/09-tick-neg.out` |

## 4. 报告里的实际组与提示词哈希（AC-27/c4）

`tests/fixtures/review-channel/ok/reviews/drawing.6b23bd2f4323.report.md` 的
`channel.probe` 原文：

- `actual_group.name = "c1"`，`actual_group_index = 0`
- `attempts = [{name: "c1", ok: true, latency_ms: 11, …}]`（首个成功即停，c2 未探）
- `config_sha256 = d82abf223a0955d2eed737d79874c14c39ce3f09cc35d8daf39291ae0af0d145`
- `probe_sha256 = ac52f2ad491cd411788a37668ac4c6e214dce2fa5773d869b08c8ec307620316`
- `prompt_path = src/codist/prompts/review.md`
- `prompt_sha256 = 10f066a967f75a5c71bf722d6a6450264f184b4d822888fcedca9558abc9b80e`
- `reuse.config_sha256` / `probe_sha256` 与 probe 同值；`shared=true`、
  `dedicated_config=false`

`review.py` 的报告格式由 T07 持有；T02 只保证 `probe.payload` / `reuse.payload`
带这些字段，c4 测试从报告正文的 fenced JSON 解析后断言（不是只看退出码）。

## 5. retry_after 三段、全失败记录与“不放行”

- `RETRY_AFTER = (900, 3600, 10800)` 秒 = 15 分钟 / 1 小时 / 3 小时。
- `retry-due` 夹具的失败记录：
  `reviews/drawing.b6671f68a356.8f8bd69e48cb5171.a1.review.failed.json`
  - `type=review.failed`、`reason=no_channel`、`attempt=1`、`at=2026-11-14T10:00:00+08:00`
  - `retry_after=[900, 3600, 10800]`、`released=false`
  - `review_id=drawing.b6671f68a356`（制品路径 + 内容哈希）
- EP-04 `tick` 落账事件：
  `review.requested`，`review_id=drawing.b6671f68a356.dc97a0f25e01.a1`
  （`dispatch_review_id` = base + 配置摘要 + attempt；旧请求不会吞下一轮）。
- 每轮全失败**一份**记录（文件名带 attempt），`O_EXCL` 创建；同内容重放幂等，
  不同内容拒绝覆盖；未到点 `probe` 以 `E_FIELD_OUT_OF_RANGE` 拒绝且不写第二条。

## 6. 探针轮次与失败原因

- `all-failed/reviewers.json` 两组：c1 `probe_timeout`、c2 `provider_unreachable`；
  `probe` 串行探完两组（`attempts` 两条），全失败 → `E_FIELD_MISSING` + 记录，
  `review run` 退 2、不写报告、不落 `review.requested`。
- `ok/reviewers.json` 两组：c1 `ok=true` 立即采用，c2 未探。
- `six-groups` 6 组在探针前被拒；`zero-groups` 0 组同样（类测试覆盖）。
- `config-type` 的 `priority="1"` 由 `reuse` 报 `E_TYPE_MISMATCH`（不是 probe 先拒，
  W-04 的边真正走到 reuse）。

## 7. 证据命令与全量

| # | 命令 | exit | 期望 |
|---|---|---|---|
| 01 | `py -m unittest tests.test_review_channel -v` | 0 | 28 tests OK |
| 02 | `py -m unittest tests.review_channel.probe.Probe.test_c1_group_bounds` | **1** | red 收据 |
| 03 | `py -m unittest tests.review_channel.reuse.Probe.test_c1_reuse_digest` | **1** | red 收据 |
| 04 | `py -m unittest tests.review_channel.backoff.Probe.test_c1_retry_after` | **1** | red 收据 |
| 05 | `py -m codist.review run --type drawing --artifact … --root …/ok` | 0 | report 落盘 |
| 06 | `… --root …/six-groups` | **2** | `E_FIELD_OUT_OF_RANGE` |
| 07 | `… --root …/config-type` | **2** | `E_TYPE_MISMATCH` |
| 08 | `py -m codist.review tick --root …/retry-due` | 0 | due=1 landed=1 |
| 09 | `py -m codist.review tick --root …/retry-missing` | **2** | `E_FIELD_MISSING` |
| 10 | `py -m unittest discover -s tests -t .` | 0 | **Ran 2777 tests in 337.897s / OK** |

哈希清单：`run/gates.log`（`out=` + sha256，ANNOTATION 不含精确时刻）。

## 8. 自评审轮次

| 轮 | 结论 | 修了什么 |
|---|---|---|
| r1 | fail 0/1/3 | 失败记录写入边界（链接/硬链接/临时文件）、缺时钟不写不可读记录、幂等键含完整 artifact、退避秒数必须等于固定三段 |
| r2 | fail 0/1/2 | 目录替换后的清理/发布复检、不同制品 due 不合并、同一轮重复 tick 不重复派发 |
| r3 | fail 0/1/3 | 每轮新文件 + `O_EXCL`（无 replace/临时文件）、attempt 级 dispatch id、red 探针陈旧断言 |
| r4 | fail 0/1/1 | 配置身份进入 dispatch id；真实目录替换测试；POSIX/Windows 租约 |
| r5 | fail 0/1/1 | POSIX `O_NOFOLLOW` + `fstat` identity；latest 键含 config identity |
| r6 | **pass 0/0/0** | 无待修；`codex-r6.md` |

评审者只读、未跑测试套件、未对仓库根跑 `closure check`。

## 9. 边界与移交

1. **`review.failed` 尚非账本事件**：`ledger_core.EVENT_TYPES` / `ledger_shapes`
   没有它，`Ledger.append` 会抛“未登记事件”。T02 无权改账本；按 M6 §4.3 形状落
   `reviews/*.review.failed.json` + `ok=false` 不放行。事件登记见
   `dispatch/DRW-0019/T02/propose.md` 第一项 `propose(repair)`。
2. **并发 tick 原子去重属 T07**：`backoff` 能给出 attempt/config 级幂等 id，但
   “查—写”分别在 `backoff` 与 `review.py:command_tick`；T02 不改 `review.py`。
   第二项 `propose(repair)` 请 T07 在 `ledger.locked()` 内查重后追加。串行重复
   tick 已由 `Backoff.test_c1` 断言不再追加。
3. **真实通道传输**：M6 不连网；默认 `TRANSPORT` 只认夹具声明，未配置即
   `transport_unavailable` 全失败不放行；M7/M8 替换 `TRANSPORT`。
4. **`probe` 的时钟**：T07 合同没有 `at` 形参，时点只来自
   `<root>/review-clock.json`；缺时钟时全失败拒绝且不写 `at=""` 记录。
5. **W-04 的夹具分支**：`config-type` 用 `priority` 字符串（wiring 的“或”分支），
   `channels` 对象分支未单造夹具；严格校验对两者都报 `E_TYPE_MISMATCH`。
6. **全失败记录为文件而非账本事件**：见 1；`backoff` 只读 reviews 侧记录，
   不越权写账本。

## 10. 没碰的目录 / 没 Git

- 未修改 `src/codist/review.py`（mtime 15:32，早于本 worker 开工；T07-fix 的并行改动）。
- 未写 `prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`（真实仓库）、
  `skills/`。
- 只写：`src/codist/review_channel.py`、`tests/test_review_channel.py`、
  `tests/review_channel/`、`tests/fixtures/review-channel/`、
  `dispatch/DRW-0019/T02/`。
- 夹具账本只在 `tests/fixtures/review-channel/{ok,all-failed,retry-due}/ledger/`。
- 未执行 Git 命令；未对真实仓库根跑 `codist.closure check`。
