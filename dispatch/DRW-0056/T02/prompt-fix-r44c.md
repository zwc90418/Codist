# DRW-0056/T02 · R44c 修复轮（按 astra-r44 的 5 条 P1，P0=0）

本班职责：把 `dispatch/DRW-0056/T02/astra-r44.md` 的 **5 条 P1 + 1 条 P2** 修到 **P0/P1 = 0**，
然后写 `report-r44.md` 收口。步骤 1、2 的既有成果**不许推翻**（38/66/93 现在全绿），只做这六条的范围。

仓库根 `F:\codist`；图纸 `DRW-0056` rev5；ARCH rev70（`doc_receipt_binding` 仍 planned，**不许**转正、**不许** `arch register`）。

## 0. 环境（照抄；你是 `-s danger-full-access`，`TemporaryDirectory` 可用）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 要修的六条（评审原文，逐条给判据）

**P1-1 前驱缺快照掩盖已知矛盾。** 合法 baseline ARCH 包，只把收据 `upstream_lines` 清成 `{}` 并重绑，
再移除规范 `.raw`：已验 PRD 整件路径已知，足以判“展示清单漏项”，但代码先签发、先读 `.raw`，
遇缺件就归 `missing_snapshot`（可降级），变化项仍可能派发。改 `shard_count` 与收据清单长度冲突也一样。
**要求**：签发前先核展示材料键集、证据分片数量、汇总摘要；新增“矛盾 + 缺件”用例，锁 **零签发 / 零 `.raw` 读 / 零派发**。
定位：`review_checks.py:1503`、`:1523`、`:1607`。

**P1-2 `SealedBytes` 可能留下可变字节。** `read_checked_json` 收到 `bytearray` 也能正常解并返回原对象，
签发器把同一个可变对象放进 frozen dataclass；reader 之后复用缓冲区，独立入口会重新解析已变的收据。
**要求**：JSON 首读边界固定成 `bytes`（摘要、解析、封存同一份不可变副本）；加一个“reader 返回并复用
`bytearray`，签发后原缓冲被改写 → 重放仍用签发时字节”的用例。定位：`doc_review.py:374`、
`doc_receipt_binding.py:291`、`review_checks.py:1472`。

**P1-3 pins 比较丢了顺序。** 交换报告 `input.pins` 两项顺序、其余不动，`_index_pins` 转字典后看不出差异，
重放按权威列表重建题面仍通过；原实现要求 `receipt_pins == pins` 且题面按列表序序列化。
**要求**：索引保留（查重、整件匹配用），但**另按权威序列逐项核对**报告、收据、显式 `expected_pins`；
新增“仅换序 → 拒”用例并断言目标 finding 路径。定位：`doc_receipt_binding.py:205`、`doc_review.py:73`。

**P1-4 跨图取证失败可逸出公开入口。** 重放带“未指定版本”的跨图依赖时，图纸注册表不可解析会让
`latest_revision` 抛 `review_store.StoreError`，`_binding_materials` 的异常列表没覆盖，调用方拿不到
`E_REVIEW_RECORD_STALE` 与 finding 路径。**要求**：取证适配层捕获它并带上对象路径与原因，交给签发器返回拒因；
新增用例（注册表不可解析 → 稳定 stale + 路径）。定位：`doc_materials.py:381`、`review_checks.py:1383`。

**P1-5 部分负例到不了目标判据。** 三组：删报告 ARCH 材料（没提供整件会话，完整报告先被拒）、
重复成功退出（只重绑收据，先命中 exec 与收据不一致）、继承项洗成 current（没传宿主 SHA 与作者，
到不了分流检查）；它们只断言通用 stale 码。**要求**：先让**未篡改对照**确实到达目标分支，
再补整件/宿主/exec 绑定，使篡改成为**唯一**矛盾，并断言**目标 finding 路径**（不再只断通用码）。
定位：`tests/test_doc_review_run.py:1439`、`:2112`、`:2368`。

**P2-1（也修）签发失败仍生成“重建收据缺应审项”。** 入口还没读分片就报该 finding，而调用方的 `expected_missing`
只说明“该项应缺”，不能证明包实际怎样记录。**要求**：签发失败只回具体绑定拒因；`
重建 finding 留给真正检查过分片的路径，需要报告预期缺口时标明来源。定位：`review_checks.py:1463`。

## 2. 预算（不许压行、不许删注释、不许一行多语句；不够就**搬**）

| 文件 | 现 | 硬顶 | 余量 |
|---|---|---|---|
| `doc_receipt_binding.py` | 292 | 400 | **+108**（优先把核算逻辑搬到这里） |
| `review_checks.py` | 1803 | **1817** | +14（净增按 ≤0 把握，别把它当垃圾桶） |
| `doc_delta.py` | 369 | 400 | +31 |
| `doc_snapshot.py` | 370 | 400 | +30 |
| `doc_facts.py` | 391 | 400 | +9 |
| `doc_review.py` | 399 | 400 | **+1**（只许等价改写，加行必须同时删等量行） |
| `doc_materials.py` | 400 | 400 | **0**（只许搬出，不许加） |

不许改预算断言、不许改 `arch/ratchet.json`、不许抬任何上限。

## 3. 硬规矩

1. 不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`。
2. 不碰 `src/codist/dispatch.py`、`submit.py`、`tests/test_m10_cross_dispatch.py`。
3. 除 P1-5 授权的负例重绑与新增用例外，**其余断言一律不许改**；R44 §1 的四条结构断言改动保持原样。
4. 不许 expected-failure、不许跳过、不许“只为过测试”的特判。
5. 每条 P1 先落红再修（红证据进 `run/r44/21-red-p11…26-red-p21.out`），修完复跑。
6. 每条最多试 2 次；不成就写 `blocked-r44c.md`（哪条 P1、试过什么、你判断是判据问题还是实现问题）。

## 4. 收口判据（逐条落新证据）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N ≥ 38，含本轮新增） | `run/r44/31-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/r44/32-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/r44/33-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0（两条预期告警） | `run/r44/34-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/r44/35-diff-check.out` |
| C-6 | 七文件行数 | 全部在硬顶内 | `run/r44/36-budgets.out` |

## 5. 自评审（全绿之后，必须带 `--timeout 1800`）

`review.py` 默认 `--timeout 300`，上一轮就是因此被切断、`astra-r44.md` 落了 0 字节（缺陷 B10）。**必须显式给足**：

```powershell
E:\python\python.exe -X utf8 scripts/review.py --prompt-file dispatch\DRW-0056\T02\review-task-r44c.md `
  --out dispatch\DRW-0056\T02\astra-r44c.md --model gpt-6.2-astra --effort high --repo . --timeout 1800 --retries 2
```

`review-task-r44c.md` 由你写，必须包含：本轮六条 P1/P2 的**旧行为 → 新行为 → 新用例名 → 目标 finding 路径**、
每条的 `file:line`、以及“请核对是否还留有可绕过的第二条路径 / 负例是否真的到达目标分支”。
**P0/P1 必须修到 0**；修完覆盖同名证据再评一次，**最多两轮**；两轮不收敛写 `blocked-r44c.md`。

## 6. 报告（`dispatch/DRW-0056/T02/report-r44.md`，首行 `STATUS: done`）

按 R43 §8 七节写，另加三节：

1. **`## 上一轮 blocked 的归因`**：66/93 的假红各由哪个沙箱拒绝造成、本轮哪条证据推翻、`test_c4` 的 rev70 记录为何现在存在。
2. **`## astra-r44 的五条 P1 与非阻断 P2`**：逐条“旧行为 → 修法 → 新用例 → 目标路径”。
3. **`## 结构断言的四处改动原文对照`**（R44 §1 授权的那四条，旧断言 → 新断言，为什么是收紧）。
