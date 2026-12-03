# DRW-0056/T02 · R46 修复轮（按 astra-r44f：P0=0 / P1=3 / P2=1）

本班职责：把 `dispatch/DRW-0056/T02/astra-r44f.md` 的 **3 条 P1 + 1 条 P2** 修到 P0/P1 = 0。
**不要做第 3 步（材料派生去重）**——那是下一轮 R45，会碰同一批函数，本轮只做这四条，保持可评审。

仓库根 `F:\codist`；HEAD `129e38b6`；工作树应干净。图纸 `DRW-0056` rev5，ARCH rev70。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 四条（评审原文，逐条给判据）

**P1-1 前驱缺快照仍能掩盖非法展示行。** 合法 baseline ARCH 包，只把 `upstream_lines` 的值改成 `[0]`，
重绑收据后删规范 `.raw`：签发器只比键集 → 先签发、再读 `.raw`、遇缺件记 `missing_snapshot`。
行号从 1 起，这个矛盾读快照前就能判。**要求**：签发器里对每个值做**严格递增正整数**校验；
**优先**用权威材料派生的应有行与之**精确比较**（形态校验只是下限）。拒因定位到具体对象/字段。
新增用例：`[0]`、`[2,1]`（非递增）、`[]`（空列表但键在）三种变体，全部**零签发 / 零 `.raw` 读 / 零派发**。
定位：`doc_receipt_binding.py:220`、`review_checks.py:1608`。

**P1-2 证据分片缺路径也能拿到 `.raw` 读取凭据。** 从合法前驱收据的 `evidence_shards[0]` 删掉 `path`，
保留 `sha256` 并重绑：数量与摘要列表都没变，`check_evidence_shards` 放行；路径要到读分片时才校验，
缺 `.raw` 时根本走不到那里，于是被归成可降级的快照缺失。**要求**：签发前逐项校验分片 `path`
（非空、与生产命名函数一致）、`sha256`（hex64）、字节长度（非负整数），拒因定位到
`/input/doc_receipt/evidence_shards/{i}`。新增用例：删 `path` / `path` 改错地址 / 长度非整数 → 三项零。
定位：`doc_receipt_binding.py:113`、`review_checks.py:1529`。

**P1-3 带仓库会话的非执行重建仍会外逸 `StoreError`。** 含未指定版本跨图依赖的合法图纸包 + 损坏图纸注册表，
以 `root` + 候选 `raw` + `require_execution=False` 调用：经 `_replay_upstream_lines → _scope_and_pins →
latest_revision` 读注册表，绕过了 `_binding_materials` 的异常转换，调用方拿不到 `E_REVIEW_RECORD_STALE` 与对象路径。
**要求**：在**共用的跨图取证边界**统一转换（保留 `exc.path` / `exc.detail`），两条重放路径都要覆盖；
不要在两处各写一份转换。新增用例：同一损坏注册表分别走执行模式与非执行模式，都稳定 stale + 同一对象路径。
定位：`review_checks.py:1364`、`doc_materials.py:381`（注意 `doc_materials` **已 400 行顶死**，
只能等价改写或把逻辑搬进 `doc_receipt_binding`）。

**P2-1 主报告可声明与受信执行记录矛盾的尝试次数。** 把 `report.input.doc_receipt.attempt_count`
从 `1` 改成 `0`，重放仍 `ok=True`。**要求**：签发时按非布尔整数核对 `attempt_count == len(exits)`，
拒因定位到该字段；新增用例断言精确拒因。
定位：`doc_review.py:260`、`doc_receipt_binding.py:278`。

## 2. 预算（硬顶；`review_checks` 只 +13 行余量，`doc_materials`/`doc_review` 已 400 顶死）

| 文件 | 现 | 硬顶 | 本轮 |
|---|---|---|---|
| `doc_receipt_binding.py` | 307 | 400 | 主战场，可承接搬入 |
| `review_checks.py` | 1804 | **1817** | 只改必要处，净增尽量 ≤0 |
| `doc_materials.py` | **400** | 400 | **Δ0**（只许等价改写/搬出） |
| `doc_review.py` | **400** | 400 | **Δ0** |
| `doc_delta.py` 369 / `doc_snapshot.py` 370 / `doc_facts.py` 391 | | 400 | Δ0（除非搬入） |
| `tests/test_doc_review_run.py` | | 无硬顶 | 新增用例 |

不许压行、不许删解释性注释、不许一行多语句、不许抬任何上限。

## 3. 验收（落 `run/r46/`）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N = 43 + 本轮新增） | `run/r46/01-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/r46/02-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/r46/03-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0（两条预期告警） | `run/r46/04-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/r46/05-diff-check.out` |
| C-6 | 八文件行数 | 全在硬顶内 | `run/r46/06-budgets.out` |

先红后绿：四条各写一条红证据（`run/r46/10-red-p11.out` … `13-red-p2.out`），证明新断言在旧实现下确实红、
且不是靠“改断言”变绿。

## 4. 硬规矩

1. 不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`。
2. 不碰 `dispatch.py`/`submit.py`/`tests/test_m10_cross_dispatch.py`。
3. 除本条新增用例外，**既有断言一律不许改**；上几轮的安全断言（唯一构造点、唯一 `.raw` 读点、
   `bytearray` 不可变、pins 顺序、3b/3c 拆分）必须原样保留并通过。
4. 不跑评审（由督导另行发起 `gpt-6.2-astra`），不要在报告里写“已通过评审”。
5. 每项最多试 2 次；不成就写 `blocked-r46.md`（哪条、试过什么、判据问题还是实现问题）。

## 5. 报告（`dispatch/DRW-0056/T02/report-r46.md`，首行 `STATUS: done`）

逐条：旧行为 → 修法（函数:行）→ 新增用例名 → 目标 finding 路径 → 红证据文件。
另附：八文件行数、C-1…C-6 尾部输出、**未做清单**（明确本轮没碰第 3 步）。
