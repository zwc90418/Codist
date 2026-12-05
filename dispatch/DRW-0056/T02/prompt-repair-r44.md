# DRW-0056/T02 · R44 施工合同（R43 续：督导裁定后落地单一核算）

本班职责：接着 R43 做，**R43 合同全部条款继续有效**（`dispatch/DRW-0056/T02/prompt-repair-r43.md`），
本文件只追加督导对这一处阻塞的裁定。仓库根：`F:\codist`，图纸 `DRW-0056` rev5，ARCH rev70。

## 0. 环境（照抄）

```powershell
cd F:\codist
New-Item -ItemType Directory -Force -Path F:\codist\.tmp | Out-Null
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='src'
E:\python\python.exe -X utf8 -m unittest tests.test_doc_review_run
```

## 1. 督导裁定：结构断言允许**随所有者迁移**（收紧，不放宽）

你用 `propose(fix-only)` 提的这条，裁定为**准**。理由：`SealedBytes` 的唯一构造点从
`doc_snapshot.seal_prior_bytes` 迁到 `doc_receipt_binding` 是新设计（R42 §2/§3）的**目的本身**，
断言锁的应当是“全仓只有一个构造点、且在这个核算函数里”，不是“永远在 doc_snapshot”。

授权改动 **仅限** `tests/test_doc_review_run.py` 约 6198–6205 那段结构检查，按下述四条改：

1. 扫描范围从四个旧模块**扩到包含** `src/codist/doc_receipt_binding.py`（以及本轮实际涉及的 doc_* 模块）。
2. 断言“全仓 `SealedBytes(...)` 直接构造点**恰好 1 处**”**保留**，不许放宽成“≤1”。
3. 该唯一构造点的**归属**改为 `doc_receipt_binding` 的核算函数；函数名以你实现的签名为准
   （建议保持 `seal_prior_bytes` 这个名字，减少无谓改名）。
4. **新增一条**：`doc_snapshot` 不得再保留可外传的裸三元组工厂（即旧 `seal_prior_bytes`
   与 `_prior_seal` 必须真的消失），用 AST 断言“`doc_snapshot` 里没有任何 `SealedBytes` 构造或转发工厂”。

除这四条外，**其余断言一律不许改**。若再遇到别的断言与图纸/调查冲突，继续 `propose(fix-only)` 停手。

## 2. 之后按 R43 合同继续（不要跳步）

1. **先回到步骤 1**：用真实生产包副本构造“单一矛盾”矩阵（独立入口 / 前驱入口分开），
   记录签发次数、规范 `.raw` 读数、finding 路径、派发数；新用例先红。
2. 再同批做**步骤 2**：新模块 + 两入口切换 + 退役清单（R43 §2.4）。
3. **第 3 步不做**。

## 3. 预算与硬规矩（同 R43，复述关键几条）

| 文件 | 上限 |
|---|---|
| `src/codist/doc_receipt_binding.py` | 400（新建） |
| `src/codist/review_checks.py` | 1817（现 1808，净增 ≤0） |
| `doc_delta` 390 / `doc_snapshot` 372 / `doc_review` 367 / `doc_facts` 391 / `doc_materials` 399 | 各 ≤400 |

不许压行、不许删注释、不许抬上限、不许改预算断言；不 commit；不动账本/图纸/ARCH/`reviews/`；
不碰 `dispatch.py`/`submit.py`/`tests/test_m10_cross_dispatch.py`。

## 4. 收口判据（同 R43 §6）

38 OK（含新增用例）· 66 OK · 93 OK · `arch check` exit 0（`W_ARCH_PLANNED_MATERIALIZED` 告警可接受）·
`git diff --check` exit 0 · 七个文件行数复量。

## 5. 自评审与报告

自评审同 R43 §7（`review-task-r44.md` → `astra-r44.md`，P0/P1 修到 0）。
报告写 `dispatch/DRW-0056/T02/report-r44.md`（首行 `STATUS: done`），内容按 R43 §8，
另加一节：**结构断言的四处改动原文对照**（旧断言 → 新断言，为什么这是收紧）。
