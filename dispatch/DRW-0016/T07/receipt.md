# DRW-0016 / T07 收据：`codist.review` 唯一入口、type 闭集与能力表（AC-152 / REQ-127）

> D-05。逐条命令与退出码、能力表全表、对 `review_channel` 的接口合同、只读证据。
> 证据原文在 `dispatch/DRW-0016/T07/run/NN-*.out`；`gates.log` 只由
> `run/_gate.py` 追加（每条含 exit 与落盘文件的 sha256）。

## 1. 交付物

| 交付 | 路径 | 说明 |
|---|---|---|
| D-01 | `src/codist/review.py` | 七个子命令；`review#main`；惰性导入 `review_channel` |
| D-02 | `src/codist/review_schema.py` | type 闭集、`CAPABILITIES`、`check_type` / `check_capability` / `check_write_target` |
| D-03 | `tests/test_m6_review.py` | `ReviewEntry.test_c1…test_c4`（AC-152 的四个 case） |
| D-04 | `tests/fixtures/review/` | 只新增 `prd/ arch/ milestones/ drawing/ custom/ readonly/`；`p2-debt/` 未动 |
| D-05 | 本文件 | `dispatch/DRW-0016/T07/receipt.md` |
| red 探针 | `tests/review/main/probe.py`（+ `tests/review/__init__.py`、`main/__init__.py`） | C-01 的红收据 |
| FORWARD | `src/codist/__main__.py` | `"review": ("codist.review", …)` |

## 2. 逐条命令与退出码（最终证据）

环境：`F:\codist`，`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`，解释器 `py`（3.12.9）。
行格式：`# label exit=N out=run/NN-*.out sha256=... cmd=...`。

| # | 命令 | 期望 | 实际 | out / sha256 |
|---|---|---|---|---|
| 01 | `py -m unittest tests.review.main.probe` | 1（red） | **1** | `run/01-red-probe.out` `e216925bcbe0fd527114bc863dd988663487230c15200cb547ec6d572c37bb6a` |
| 02 | `py -m unittest tests.test_m6_review.ReviewEntry -v` | 0 | **0** | `run/02-review-entry.out` `8e938f67ec949046e0d406490afaaf0f4ced0ddb6f051db04c2dbcd8d2e9105a` |
| 03 | `py -m codist.review check --type drawing --root tests/fixtures/review/drawing` | 0 | **0** | `run/03-check-drawing.out` `3a09c002257d03bdf71da6ec396ed54d3420888d0e51a0fa395e08eb6cc9e232` |
| 04 | `py -m codist.review check --type custom --root tests/fixtures/review/custom` | 非零 | **2** | `run/04-check-custom.out` `7e2bbdefcd0912d86f0ee213890d3c964625bc3f8d53c96a4b49f9c02b2b55db` |
| 05 | `py -m codist.review status --root tests/fixtures/review/drawing` | 0 | **0** | `run/05-status.out` `77315a27e1a96e8326fe279e1676dd29bc6f7c5a0ae0fe7756e0e0e4acf47c4a` |
| 06 | `py -m codist.doctor --skills` | 0 | **0** | `run/06-skills.out` `7ce186686c14033011b0eaf97ce8780786dfb4f87c4371a8a6a85b1150f7247d` |
| 07 | `py -m codist.drawing check drawings/DRW-0016.md --stage list` | 0 | **0** | `run/07-drawing16.out` `9f56e761d79bfdb34304a012586cb04d16b435ef6130091a97702e559260a2f2` |
| 08 | `py -m codist.drawing check drawings/DRW-0019.md --stage list` | 0 | **0** | `run/08-drawing19.out` `9f56e761d79bfdb34304a012586cb04d16b435ef6130091a97702e559260a2f2` |
| 09 | `py -m codist.prd check prd/PRD-0001.md` | 0 | **0** | `run/09-prd.out` `623acac4b034d81d037c21c1b21d4556d683e945124be348abb77c05ddfa6fa2`（仅既有 warning） |
| 10 | `py -m codist.plan --check` | 0 | **0** | `run/10-plan.out` `684c17438316d28aa2febc78956ebfdaa24c11051793f7e0b94807805fbd683c` |
| 11 | `py -m codist.claims check` | 0 | **0** | `run/11-claims.out` `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`（空输出） |
| 12 | `py -m codist.drawing registry rebuild --check` | 0 | **0** | `run/12-registry.out` `ef091cbba6fa89ccd7fdda7423190858df6c33cf4bca0cea62e7429fbda62ba2` |
| 13 | `py -m unittest discover -s tests -t .` | 0 | **0** | `run/13-unittest-all.out` `2064a1b76445773e902aa867d71fd3040f8b4477bd913ad36af0ac8dbc91e736`；`Ran 2749 tests` / `OK`（389.373s） |

01 的旧行 `7f6137…` 是 `_gate.py` 修 `-m` 标签前的同一条红收据；01b 是修工具后的最终行
（`gates.log` 中保留两条，均 exit=1）。

C-01/C-02/C-03 与图里写死的一致：
`tests.review.main.probe`（1）、`tests.test_m6_review.ReviewEntry`（0）、
`codist.review check --type drawing --root tests/fixtures/review/drawing`（0）。

## 3. 能力表（唯一权威：`review_schema.CAPABILITIES`）

| 子命令 | 允许角色 | 可写目标 | 是否落账 | 落哪种事件 | 默认 actor |
|---|---|---|---|---|---|
| `run` | `reviewer` / `supervisor` | `report` | 否 | — | `reviewer` |
| `check` | `operator` / `reviewer` / `supervisor` / `worker` | 无 | 否 | — | `reviewer` |
| `status` | 同上 | 无 | 否 | — | `reviewer` |
| `request` | `supervisor` | `ledger` | 是 | `review.requested` | `supervisor` |
| `tick` | `supervisor` | `ledger` | 是 | `review.requested` | `supervisor` |
| `argue` | `worker` | `ledger` + `argue` | 是 | `finding.disputed` | `worker` |
| `waive` | `supervisor` | `ledger` + `waiver` | 是 | `review.waived` | `supervisor` |

- 落账类子命令的角色**不另写一份**：`review_schema._ledger_roles(event)` 直接取
  `ledger_core.allowed_roles(event)`（REQ-03），导入时校验非空。
- `artifact` 永远不在任何能力的 `writes` 里；`check_write_target(name, "artifact")`
  对七个子命令一律返回 `E_CAPABILITY`。
- 越权时先按同一张表拒绝，再尽力写一条 `capability.denied`（复用
  `Ledger._record_denial`）。审计失败不掩盖原 `E_CAPABILITY`。
- type 闭集：`prd | arch | milestones | drawing`；`custom` 在 argparse 里保留字段位，
  运行时由 `check_type()` 明确拒绝（`E_FIELD_OUT_OF_RANGE`），未知值同样拒绝。

## 4. 对 `review_channel` 的消费合同（DRW-0019/T02 实现）

惰性导入 `codist.review_channel`；`run` 调 `probe` 再调 `reuse`，`tick` 调 `backoff`。
缺失模块/函数/签名不符/返回结构不符 → **exit 2**，首行 `E_FIELD_MISSING: …` 并点名接口；
接口内部抛异常 → exit 3（`E_INTERNAL`）。不抛裸 `ImportError`、不静默放行。

```python
def probe(*, root: str, type: str, artifact: str, artifact_hash: str) -> dict: ...
def reuse(*, root: str, type: str, artifact: str, artifact_hash: str) -> dict: ...
def backoff(*, root: str, at: str = "") -> dict: ...
```

- `root`：命令行原样传入的树根（`--root`，缺省 `"."`），是配置/账本/报告的唯一读取基。
- `artifact`：命令行原样传入的仓库相对 POSIX 路径；**不从 root 解析**。
- `artifact_hash`：`sha256(Path(artifact).read_bytes())`（当前工作目录解析）。
- 返回结构（三者相同）：

```json
{"ok": true|false, "code": "E_...", "message": "单行说明", "payload": {}}
```

  - `ok=false`：`code` 必须是 `codist.code_registry.KNOWN_REJECT_CODES` 里的码，
    `message` 必须单行；CLI 原样输出 `E_<CODE>: /channel/<name>: <message>` 并 exit 2。
  - `ok=true` 时 `payload` 是字典：`run` 把 `probe.payload` / `reuse.payload` 写进报告；
    `tick` 要求 `payload.due` 是数组（每项非空 `review_id` 字符串或含非空
    `review_id` 的对象），`payload.retry_after` 是**恰好三段非负整数秒**。
  - `tick` 有 `due` 项但 `<root>` 下没有账本 → `E_LEDGER_MISSING` / 2，不静默丢任务。

## 5. 只读证据

1. **能力表在一处判定**：`review_schema.CAPABILITIES` + `check_type` /
   `check_capability` / `check_write_target`；`review.py` 只消费这些判定，
   四个落账命令还从 `ledger_event(name)` 取事件、从 `check_write_target` 取写入许可。
2. **报告只写 `<root>/reviews/` 的直接子文件**：`run` 的默认名是
   `<artifact stem>.<body-sha12>.report.md`；`--report` 指向制品/账本/子目录/容器外
   都在碰盘前拒绝（`test_c3` 逐项断言）。
3. **无删除/覆盖**：`rg "unlink|os\.remove|rmtree|os\.replace" src/codist/review.py`
   只命中 docstring 里的历史说明。报告用 `os.open(..., O_CREAT|O_EXCL)` 独占创建；
   argue 证据用 `os.link(pending, target)` no-clobber 发布；`pending` 作为恢复材料保留。
4. **链接/硬链接/目录替换**：`_is_reparse_link`、`_bind_directory`、`_dir_changed` 拒
   junction/symlink；目标硬链接由 `st_nlink`/`samefile` 拒；`test_c3` 有
   “首次绑定前 junction”“发布时 rename reviews”“硬链接到另一文件”三个受控回归。
5. **并发**：`argue` 在 `Ledger.locked()` 内完成 `verified_events()` 幂等查找、
   `append(..., locked=True)`、pending 写入与 `os.link` 发布；`test_c3` 用独立进程
   持真实账本锁，断言 B 退 4 且不改 A 的 `.pending`/旧反证。
6. **越权留痕**：四个落账命令的越权申请在正常账本上各写一条 `capability.denied`
   （`test_c3` 断言 4 条、attempted_type 集合、无目标事件）；审计失败仍返回原
   `E_CAPABILITY` / 2 / `--json`。
7. **口径**：`--artifact` 的读取函数 `artifact_bytes(value)` 签名不含 root；c2 用
   `inspect.signature` 与独立 sha256 断言锁定；相对 `--root` 有成功写报告回归。

## 6. 退出码矩阵

| 情况 | 退出 | 首行 |
|---|---|---|
| 成功（`run/check/status/request/tick/argue/waive`） | 0 | 人类文本或 `--json` 的单个 JSON |
| 业务/输入拒绝（type、能力、路径、容器、payload、账本拒绝、缺接口） | 2 | `E_<CODE>: …`（stderr） |
| 内部故障（通道抛异常、报告写失败、非账本异常、审计外的未预期 OSError） | 3 | `E_INTERNAL: …` |
| 账本锁冲突 | 4 | `E_LEDGER_BUSY: …` |
| argparse 用法错误 | 2 | `E_FIELD_MISSING: /argv: …` |

`--json`：成功路径 stdout 只一个 JSON；拒绝路径 stdout 一个 JSON 数组；账本拒绝、
内部故障、用法错误同样输出 JSON；诊断在 stderr（首行仍是 `E_<CODE>:`）。

## 7. 能力基线追加（docs/capability-baseline.json）

- 只追加 **24** 条：`cli:codist.review`、7 个子命令、16 个旗标；均为
  `claimed_by=AC-152`、`owner=supervisor`、`due=M6`、`kind=cli`。
- 既有 366 条**内容与顺序未变**；`ratchet.total=390`。
- `content_hash(items)` = `170a4c03fc88a585cf048638ac4cf4a2422f194fcdfefebab8a8c9c9a45117f0`，
  已同步 `tests/test_code_capability_trace.py::FROZEN_BASELINE_DIGEST`；
  `tests/test_capability_claim_binding.py` 的两处计数断言改为 390。
- 生成器：`run/_update_baseline.py`（先验证既有文件是规范序列化、`missing=0`，
  只追加；`--write` 才落盘）。

## 8. 已知边界 / 交下游

- **`review_channel` 本轮不存在**：`run`/`tick` 在真实仓库上会按合同退 2 并点名缺接口；
  DRW-0019/T02 按 §4 实现后即可消费。EP-03 的 `--root` 是相对路径，报告只拼一次 root。
- **报告命名**：`<stem>.<body-sha12>.report.md`（content-addressed）。T08/T09 定
  `codist/review@2` 时可替换；当前不覆盖既有报告，内容不同则拒绝。
- **`tick` 与账本**：有到期项但 `<root>` 无账本 → 2；无到期项且无账本 → 0（不创建账本）。
  DRW-0019/T02 的 `retry-due` 夹具需要带账本才能落 `review.requested`。
- **`check` / `status` 边界**：T07 只校验占位/记录的 type 与形状；报告三轴/coverage/stale
  归 T08/T09，开放 finding/债归 T12。
- **`waive`**：执行角色是 `supervisor`（REQ-03 账本能力表），operator 授权来源写在
  `payload.authorization`；直接以 `--actor operator` 调用会被能力表拒绝。
- **`.pending`**：argue 成功后仍保留为恢复材料（隐藏文件，`status` 不计数）；同字节重试
  幂等，不同字节拒绝而不覆盖。
- **skill**：`skills/codist-review/SKILL.md` 当前没有 `codist.review` 命令引用；
  `doctor --skills` 31 条引用全部支持（c4）。按“本轮不改 skills”，若要补 review 命令
  面，另提 `propose(continue)`（见 `propose.md`）。
- 未碰 `prd/ arch/ drawings/ ledger/ reviews/ skills/`；未对真实仓库根跑
  `codist.closure check`；未引入 `ledger` / `codist.ledger` 依赖。
