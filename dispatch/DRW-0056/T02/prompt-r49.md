# DRW-0056/T02 · R49 实施轮（按 R48 调查的 PATCH PLAN，把 F1–F10 补齐）

本班职责：**照 `dispatch/DRW-0056/T02/investigation-r48.md` §PATCH_PLAN 原样落地**，
把 `astra-r47` 的 #2–#10 九条修到 `F1`–`F10` 全绿。`#1` 已由督导裁定关闭（`adjudication-r48.md` §1），
**不要**为它加“ARCH 未变项继承记录”。

先读三份：`investigation-r48.md`（§CLASSIFICATION / §PRESIGN_FACTS / §PATCH_PLAN）、
`adjudication-r48.md`、`astra-r47.md`。HEAD `c597cc2f` 之后工作树应干净。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 九条（对应调查的 F 编号，逐条先红后绿）

| R47 | F | 要做的事 |
|---|---|---|
| #2 | F8 | 无版本跨图选版与显式版本走**同一个“已登记”集合**（投影 ∪ 已验账本注册事件），只在确证声明版本不存在后才选最新版 |
| #3 | F10 | `read_prior_bytes` 把 reader 返回值**单次冻结**成同一份 `bytes`，长度/摘要/返回值都取自它 |
| #4 | F4 | `prior_source` 的 `1 <= artifact_rev < rev`、成员资格、双 `hex64` 校验**前移到签发前**，拒因落 `/input/{doc_receipt\|prior}/prior_source/<字段>` |
| #5 | F6 | 单片覆盖整件时 `sha256 == artifact.sha256`；行区间 `1 <= start_line <= end_line`；两处归 `doc_delta.check_content_shards` 的共用函数 |
| #6 | F9 | 证据分片逐项核 `shard_id/index/total/path/sha256/bytes_len>=2/计数和`，并与 `summary`、`doc_receipt.{covered_count,missing_count}` 交叉核对 |
| #7 | F5+F7 | 答卷/分片/事实/快照路径必须落在**本版** `evidence_root(identity)`；`exits[*].ok` 严格布尔；`reviewer.channel` 与末片证明用 `canonical_bytes` 比较 |
| #8 | F1+F3 | 签发前调用 `review_schema.validate_report`；`conclusion == verdict`（**两个入口都判**，不只历史）；`input.rubric == RUBRIC` |
| #9 | F3 | 显式传了 `prior_artifact_raw` 却不可解析 → 立即拒 `/input/prior/artifact`，**不许**回退事件分支；删掉 `:1615` 的裸 `decode` 早于机器块核验 |
| #10 | — | 展开 `review_checks.py:1648` 的一行多语句；AST 排版用例的扫描范围扩到**两个预算模块**（`doc_receipt_binding` + `review_checks`）的改动行 |

**判据**：每条都要一条“未改实现时先红”的证据（`run/r49/10`–`18`）与一条修后绿的正例/反例；
反例必须断言**具体 finding 路径**（不要只断通用 stale 码）。

## 2. 预算（调查已算过，按它执行；不许压行/一行多语句/删注释/抬上限）

| 文件 | 现 | 目标 | 硬顶 |
|---|---|---|---|
| `doc_receipt_binding.py` | 395 | ~390（先搬出/删重 33 行再新增 28 行） | 400 |
| `review_checks.py` | 1811 | ~1800 | 1817 |
| `doc_delta.py` | 369 | ~397 | 400 |
| `doc_materials.py` | 391 | ~399 | 400 |
| `doc_snapshot.py` | 370 | ~392 | 400 |
| `doc_facts.py` | 396 | 396 | 400 |
| `doc_review.py` | 400 | **400（Δ0）** | 400 |

## 3. 验收（落 `run/r49/`）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N = 53 + 本轮新增） | `run/r49/01-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/r49/02-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/r49/03-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0（两条预期告警） | `run/r49/04-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/r49/05-diff-check.out` |
| C-6 | 八文件行数 | 满足 §2 | `run/r49/06-budgets.out` |

## 4. 硬规矩

不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`、不碰
`dispatch.py`/`submit.py`/`tests/test_m10_cross_dispatch.py`、不跑评审、不开宿主 Goal。
既有安全断言（唯一构造点、唯一 `.raw` 读点、3b/3c、pins 顺序、`bytearray` 冻结、`attempt_count`）
必须原样通过。每项最多试 2 次；不成就写 `blocked-r49.md`。

## 5. 报告（`dispatch/DRW-0056/T02/report-r49.md`，首行 `STATUS: done`）

逐条：R47 编号 → F 编号 → 旧行为 → 修法（函数:行）→ 新用例名 → 目标 finding 路径 → 红证据文件。
另附：八文件行数、C-1…C-6 尾部输出、**`F1`–`F10` 逐条打勾表**（哪条由哪个函数保证），
以及“本轮没有为 R47 #1 增加继承记录”的确认。
