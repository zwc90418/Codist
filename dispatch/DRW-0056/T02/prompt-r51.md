# DRW-0056/T02 · R51 修复轮（按 astra-r50：P0=0 / P1=2，F1–F10 已 10/10）

本班职责：把 `dispatch/DRW-0056/T02/astra-r50.md` 的 **2 条 P1** 修掉。这两条都在**注册门**（不是签发器），
签发侧 F1–F10 已 10/10，**不许回退**。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 两条 P1（都是 fail-open，按“缺证据就不许放行”修）

**P1-1 默认注册入口在引用的收据不可读时仍放行。**
真实 4/4、继承数 0 的 PRD 对照包，篡改 `independence.note` 或 `summary.inherited_count`、重绑收据、宿主 exec 摘要不变，
然后让注册入口**读得到制品、读不到所引用的收据**：两例都 `registration.verdict="pass"`、findings 空。
原因：该分支遇到 `FileNotFoundError` 后只比对 `brief` 前缀就返回。
**修法**：报告已声明 `doc_receipt` 而该收据（或 exec）不可读 → **失败关闭**，返回 `/input/doc_receipt` 的阻断 finding；
**删掉**“只比 `brief` 前缀”的那条兜底。正式注册调用走的就是这组默认参数，所以默认参数必须 fail-closed。
定位 `review_checks.py:1020`、`review_record_gate.py:187`（**该文件不在写集**：修法只能落在 `review_checks` 里，
若确实必须改它，停手写 `blocked-r51.md`）。

**P1-2 显式传入的成功复核结果可被改过的主报告复用。**
先对干净 4/4 报告取得 `ok=True`，把主报告计数改成 `covered_count=0, missing_count=4`、`brief` 改 `covered=0/4`
（收据、exec、盘上证据不动）；重新复核在 `/input/doc_receipt/covered_count` 拒了，但把**原先真实的成功结果**
传给 `gates` 却 `pass`：注册门核了收据字节，却用**改过的主报告计数**复算 `brief`。
**修法**：成功复核结果必须**绑定到实际复核过的主报告摘要**（canonical bytes 的 sha256）；
调用方传入的结果若与当前报告摘要不符 → 阻断 finding（落 `/input/doc_receipt`，消息写明“复核结果与当前报告不一致”）；
并且 `brief`/计数复算一律取**已验收据或重建行**，不取主报告自报。
定位 `review_checks.py:1042`、`:1048`。

**两条都必须先红后绿**：先用评审给的两条路径写红证据（`run/r51/10-red-p11.out`、`11-red-p12.out`），再修。

## 2. 预算：`review_checks` 净增 ≤0（现 1807，硬顶 1817）

其余文件 `Δ0`：`doc_receipt_binding` 394、`doc_delta` 399、`doc_materials` 398、`doc_snapshot` 393、
`doc_review` 400、`doc_facts` **396**。
删掉 `brief` 前缀兜底能抵掉大部分新增；不够就删别的已被取代的分支。
不许一行多语句、不许删解释性注释/文档串、不许抬上限。

## 3. 验收（落 `run/r51/`）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N = 66 + 本轮新增） | `run/r51/01-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/r51/02-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/r51/03-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0（两条预期告警） | `run/r51/04-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/r51/05-diff-check.out` |
| C-6 | 七文件行数 | 满足 §2 | `run/r51/06-budgets.out` |

**另外补一条正向用例**：报告声明了 `doc_receipt`、收据**可读且一致**时，注册判定必须仍然 `pass`
（不要把 fail-closed 修成“一律拒”）。

## 4. 硬规矩

不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`、不碰
`dispatch.py`/`submit.py`/`tests/test_m10_cross_dispatch.py`、不跑评审、不开宿主 Goal。
F1–F10 已过的断言、3b/3c、唯一构造点/唯一 `.raw` 读点全部必须原样通过。
每项最多试 2 次；不成就写 `blocked-r51.md`。

## 5. 报告（`dispatch/DRW-0056/T02/report-r51.md`，首行 `STATUS: done`）

逐条：旧行为 → 修法（函数:行）→ 新用例名 → 目标 finding 路径 → 红证据。
另附：七文件行数（加/删对照）、C-1…C-6 尾部输出、以及“默认注册入口在收据缺失时现在 fail-closed”的证据位置。
顺手修一处笔误：`report-r50.md:41` 里 `11-red-p12.out` 的 SHA-256 末尾漏了一个 `4`。
