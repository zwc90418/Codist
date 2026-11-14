# DRW-0019 / T02（rev4）：reviewer 通道——1–5 组串行探针、退避与复用

你是本仓施工 worker。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。
图纸 `drawings/DRW-0019.md` rev4 已注册；T01/T03 已完成。本任务认领 **AC-27 / AC-28**（REQ-19）。
`src/codist/review.py`（T07 已交付）现在会**惰性导入** `codist.review_channel`，你的交付物就是它。

## 一、必须实现的接口（T07 的消费合同，逐字照做）

```python
def probe(*, root: str, type: str, artifact: str, artifact_hash: str) -> dict: ...
def reuse(*, root: str, type: str, artifact: str, artifact_hash: str) -> dict: ...
def backoff(*, root: str, at: str = "") -> dict: ...
```

- `root` 是命令行原样传入的树根（配置/账本/报告的唯一读取基）；`artifact` 是仓库相对 POSIX 路径，
  **不从 root 解析**；`artifact_hash` 是 `sha256(Path(artifact).read_bytes())`。
- 返回结构三者相同：`{"ok": bool, "code": "E_...", "message": "单行", "payload": {}}`。
  `ok=false` 时 `code` 必须是 `codist.code_registry.KNOWN_REJECT_CODES` 里的码；
  `ok=true` 时 `tick` 要求 `payload.due` 是数组、`payload.retry_after` 是恰好三段非负整数秒。
- 签名/返回结构不符会让 `review run/tick` exit 2 并点名接口——不许改 `src/codist/review.py`。

## 二、要交付的东西（图里 D-01…D-05）

- `src/codist/review_channel.py`（D-01）：1–5 组串行探针、首个成功即用、全失败按
  15 分钟 / 1 小时 / 3 小时退避（只产生 `retry_after`，不造常驻调度器）、全失败落
  `review.failed`（不放行）、报告记录**实际组**与**提示词哈希**、代码评审（M8）复用同一份配置。
- `tests/test_review_channel.py`（D-02）：`Channel`（c1…c4）、`Backoff`（c1…c2）、`Reuse`（c3）
  与 `Negatives`；断言码与副作用，不依赖真实网络/墙钟（时钟可注入）。
- `tests/fixtures/review-channel/`（D-03）：0 组 / 6 组 / 探针全失败 / 可注入时钟 + 复用配置，
  外加 `ok`（run 正例根）、`retry-due`（tick 正例根，**要带账本**）、`retry-missing`（tick 负例根）。
- `tests/review_channel/probe.py`、`backoff.py`、`reuse.py`（D-05）：red 探针。
- `dispatch/DRW-0019/T02/receipt.md`（D-04）。

## 三、8 条步骤证据（图里写死，命令不许改）

```
C-01 red   py -m unittest tests.review_channel.probe.Probe.test_c1_group_bounds     expect 1
C-02 green py -m unittest tests.test_review_channel.Channel                          expect 0
C-03 red   py -m unittest tests.review_channel.reuse.Probe.test_c1_reuse_digest      expect 1
C-04 green py -m unittest tests.test_review_channel.Reuse                            expect 0
C-05 red   py -m unittest tests.review_channel.backoff.Probe.test_c1_retry_after     expect 1
C-06 green py -m unittest tests.test_review_channel.Backoff                          expect 0
C-07 green py -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok   expect 0
C-08 green py -m codist.review tick --root tests/fixtures/review-channel/retry-due    expect 0
```

**red 探针必须是"红色收据"**（仓库既定形态，见 `tests/review_debt/open_p2.py`）：先真实调用被测对象，
再 `self.fail("…尚未实现…")`，**永远 exit 1**。不要写成"实现后转绿"的回归测试——
`closure_model.py:290-318` 只允许"同命令 + 绿灯配对"的红转绿，本任务没有配对，写绿就是收口缺口。

## 四、必须真跑的"活证据"（rev4 口径）

| 编号 | 命令 | 期望 |
|---|---|---|
| EP-03 | `py -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok` | exit 0，报告落 `<root>/reviews/` |
| W-03 | `… --root tests/fixtures/review-channel/six-groups` | exit 2，首行 `E_FIELD_OUT_OF_RANGE` |
| W-04 | `… --root tests/fixtures/review-channel/config-type` | exit 2，首行 `E_TYPE_MISMATCH` |
| EP-04 | `py -m codist.review tick --root tests/fixtures/review-channel/retry-due` | exit 0 |
| W-05 | `py -m codist.review tick --root tests/fixtures/review-channel/retry-missing` | exit 2，首行 `E_FIELD_MISSING` |

## 五、硬规矩

1. 只写：`src/codist/review_channel.py`、`tests/test_review_channel.py`、`tests/review_channel/`、
   `tests/fixtures/review-channel/`、`dispatch/DRW-0019/T02/`。
2. **不碰** `src/codist/review.py`、`prd/`、`arch/`、`drawings/`、`ledger/`（真实账本）、`reviews/`、`skills/`。
   夹具根里自建账本是允许的（在 `tests/fixtures/review-channel/` 内）。
3. **不许对真实仓库根跑 `codist.closure check`**（它会执行证据命令并可能写账本）。
4. 不 Git；不伪造证据；`gates.log` 只许命令/工具追加（`out=` + sha256、`ANNOTATION` 不写精确时刻）。
5. 不许 skipTest/空断言；不许真实网络调用/墙钟；时钟必须可注入。
6. 报告只能在评审产物落盘后写（`report.md` 首行 `STATUS: done`；未完成写 `blocked.md`）。
7. 卡住写 `dispatch/DRW-0019/T02/propose.md`：`propose(repair|fix-only|continue)` + 理由。

## 六、要读的文件

- `drawings/DRW-0019.md` rev4 的 T02（deliverables / must_not / traces）与 §4.1–4.2。
- `dispatch/DRW-0016/T07/receipt.md` §4（`review_channel` 消费合同，逐字）。
- `prd/PRD-0001.md` 的 REQ-19 与 AC-27 / AC-28 原文（cases 命令逐字）。
- `src/codist/review.py`（run/tick 如何调用你）、`src/codist/code_registry.py`（已知拒绝码闭集）、
  `src/codist/ledger_core.py`（`review.failed` 等事件的 payload 形状，若已定义）。

## 七、证据（每条 `> run/NN-*.out 2>&1`，追加 `gates.log`）

```bat
set PYTHONPATH=src
set PYTHONIOENCODING=utf-8
py -m unittest tests.test_review_channel -v                                          > run/01-tests.out 2>&1
py -m unittest tests.review_channel.probe.Probe.test_c1_group_bounds                 > run/02-red-probe.out 2>&1
py -m unittest tests.review_channel.reuse.Probe.test_c1_reuse_digest                 > run/03-red-reuse.out 2>&1
py -m unittest tests.review_channel.backoff.Probe.test_c1_retry_after                > run/04-red-backoff.out 2>&1
py -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/ok       > run/05-review-run.out 2>&1
py -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/six-groups > run/06-run-neg.out 2>&1
py -m codist.review run --type drawing --artifact tests/fixtures/review-channel/drawing.md --root tests/fixtures/review-channel/config-type > run/07-run-type.out 2>&1
py -m codist.review tick --root tests/fixtures/review-channel/retry-due                > run/08-tick.ok.out 2>&1
py -m codist.review tick --root tests/fixtures/review-channel/retry-missing            > run/09-tick-neg.out 2>&1
py -m unittest discover -s tests -t .                                                 > run/10-unittest-all.out 2>&1
```

口径：01/05/08/10 exit 0；02/03/04 三个 red 探针 exit 1；06/07/09 exit 2 且首行码分别
`E_FIELD_OUT_OF_RANGE` / `E_TYPE_MISMATCH` / `E_FIELD_MISSING`。

## 八、自评审（必须）

`review-task-r1.md`：让评审者只读审查——①接口签名/返回结构是否与 T07 合同逐字一致；
②1–5 组、首个成功即用、全失败不放行、三段退避是否真判；③报告是否记录实际组与提示词哈希；
④时钟是否可注入、有没有真实网络；⑤red 探针是不是红色收据（永远 fail）而不是实现后转绿；
⑥有没有碰 `review.py`、真实账本、图纸。**评审者只读、不跑测试套件。**

```bat
Get-Content dispatch/DRW-0019/T02/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0019/T02/codex-r1.md -
```

P0/P1/P2 修完再复审，直到 0/0/0。

## 九、回执

- `dispatch/DRW-0019/T02/receipt.md`：接口实现对照、8 条步骤证据 + 5 条活证据的退出码与首行码、
  探针轮次与失败原因、`retry_after` 三段值、实际组与提示词哈希、没碰的目录、没 Git。
- `dispatch/DRW-0019/T02/report.md`（首行 `STATUS: done`）：结论、证据表、全量 `Ran/OK`、评审计数、已知边界。
- 写完 report 后给督导发：
  `py scripts/send_session.py --session-id session-5e9d7bf4-5488-4182-b7fd-4454d82028e6 --text "DRW-0019/T02 done: dispatch/DRW-0019/T02/report.md"`
