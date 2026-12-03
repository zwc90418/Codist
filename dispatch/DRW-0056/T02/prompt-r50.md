# DRW-0056/T02 · R50 修复轮（按 astra-r49：P0=0 / P1=4，F 项 8/10）

本班职责：把 `dispatch/DRW-0056/T02/astra-r49.md` 的 4 条 P1 修到 P0/P1=0，`F4`/`F8` 打勾。
**上一轮 8 组反例已全部关闭，不要回退。** 判据仍按 `adjudication-r48.md` §2 的有界闭集。

## 0. 环境

```powershell
cd F:\codist
$env:TEMP='F:\codist\.tmp'; $env:TMP='F:\codist\.tmp'
$env:PYTHONPATH='F:\codist\src'
```

## 1. 四条 P1

**P1-1（F4）当前执行重放的 `prior_source` 成员资格被跳过。**
当前入口构造的 `HostBinding.prev_revs` 实际是 `()`，`prev_revs and srev not in prev_revs` 因此短路：
构造“当前 rev3、已注册前版只有 {1}、声明来源 rev2”的包，能**签发 1 次并尝试读 `.raw` 1 次**，
最后报 `/input/doc_receipt/snapshot`（同样的来源走历史判据会在 `/input/prior/prior_source/artifact_rev` 被拒）。
**要求**：把已核版本集合传进当前入口的 `HostBinding`，有 `prior_source` 就**必须**证实成员资格，
拒因落 `/input/doc_receipt/prior_source/artifact_rev`，且在签发前、零 `.raw` 读。
定位 `review_checks.py:1440`、`doc_receipt_binding.py:235`。

**P1-2（F8）历史里程碑的 `upstream_lines` 可与权威摘录不一致。**
生产端从 PRD 选出的行是 `[11]`；只把收据这一项改成 `[1,…,11]`（11 个行号在文件内且严格递增）并重绑，
历史入口因 `derive_lines=False` 只查范围与顺序 → 签发 1 次、读 `.raw` 1 次、返回 `missing_snapshot` 且 findings 为空。
**要求**：签发前用**本版受信 scope + 上游快照**推导精确行集并与收据逐项比较；无法确证就返回材料拒绝
（落 `/input/prior/upstream_lines`），**不许**用“最多 10 行”之类上限糊过去、**不许**静默降级。
删掉 `derive_lines=False` 这条捷径，生产与历史共用同一推导。
定位 `doc_materials.py:370`、`review_checks.py:1412`、`doc_receipt_binding.py:260`。

**P1-3（闭集外仍放行）三个派生字段可篡改且 `ok=True`、注册也 `pass`。**
① 主报告 `brief` 改成 `covered=0/4`（实际 4/4）；② 收据 `independence.note` 改成“作者与评审相同”；
③ `summary.inherited_count` 改成 1（实际 0）。三者只重绑收据、宿主 exec 摘要不变，重放全 `ok=True`、findings 为空。
**要求**：读后按**已验通道证明与重建证据行**复算这三类派生字段并**精确比较**（`brief` 的计数、
`independence` 的声明与 note、`summary.inherited_count` 与权威 scope 内实际继承行数），
不一致 → `E_REVIEW_RECORD_STALE` + 具体字段路径；并让**注册判定消费该核验结果**（不许只在 verify 里拦）。
定位 `doc_review.py:249/261`、`review_checks.py:1564`、`review_checks.py:1121`。

**P1-4（压行）`doc_receipt_binding.py:145/150` 两处把原先分行的赋值合并成一行**（共省 3 个物理行）。
**要求**：展开成独立赋值；**行数用职责迁移/删除已冗余的弱校验来抵**，不许再靠合并语句换行。

## 2. 预算：本轮**净零或净减**，不许抬任何上限

| 文件 | 现 | 本轮上限 |
|---|---|---|
| `doc_receipt_binding.py` | 399 | **≤399**（目标 ≤396，用于 P1-1/P1-4） |
| `doc_delta.py` | 399 | ≤399 |
| `doc_materials.py` | 398 | ≤398 |
| `doc_snapshot.py` | 393 | ≤393 |
| `review_checks.py` | 1810 | ≤1810 |
| `doc_review.py` | 400 | **=400** |
| `doc_facts.py` | 396 | ≤396 |

**不许**：一行多语句、删解释性注释/文档串、把两个语句塞进一行、抬上限、申请额度。
预算不够就**删掉被新校验取代的旧分支**（P1-1/P1-2 本来就是在替换更弱的旧检查），而不是挤压。
全量范围里另有 25 行历史多语句（`doc_review` 6 行、`review_checks` 19 行，R44–R49 累积），
**本轮不要求展开**（已记 C3 债），只展开本轮引入的那两处。

## 3. 验收（落 `run/r50/`，先红后绿）

| # | 命令 | 判据 | 证据 |
|---|---|---|---|
| C-1 | `-m unittest tests.test_doc_review_run` | `Ran N … OK`（N = 62 + 本轮新增） | `run/r50/01-doc.out` |
| C-2 | `-m unittest tests.test_m6_review` | 66 OK | `run/r50/02-m6.out` |
| C-3 | `-m unittest tests.test_review_channel tests.test_review_run_path tests.test_milestones tests.test_review_model tests.test_milestones_confirm` | 93 OK | `run/r50/03-regression.out` |
| C-4 | `-m codist.arch check arch/ARCH-0001.md --root .` | exit 0（两条预期告警） | `run/r50/04-arch.out` |
| C-5 | `git diff --check -- src/codist tests` | exit 0 | `run/r50/05-diff-check.out` |
| C-6 | 七文件行数 | 满足 §2 | `run/r50/06-budgets.out` |

红证据：`run/r50/10-red-p11.out` … `13-red-p14.out`。

## 4. 硬规矩

不 commit、不动账本/图纸/ARCH/`reviews/`/`arch/REGISTRY.json`、不跑 `arch register`、不碰
`dispatch.py`/`submit.py`/`tests/test_m10_cross_dispatch.py`、不跑评审、不开宿主 Goal。
既有断言（唯一构造点、唯一 `.raw` 读点、3b/3c、pins 顺序、字节冻结、`attempt_count`、F1–F10 已过项）必须原样通过。
每项最多试 2 次；不成就写 `blocked-r50.md`。

## 5. 报告（`dispatch/DRW-0056/T02/report-r50.md`，首行 `STATUS: done`）

逐条：R49 编号 → F 编号 → 旧行为 → 修法（函数:行）→ 新用例名 → 目标 finding 路径 → 红证据。
另附：七文件行数（附“加了几行、删了几行、删的是什么”的对照）、C-1…C-6 尾部输出、
`F1`–`F10` 打勾表（含 `F4`/`F8` 的反例复述）、以及“注册判定现在消费复核结果”的证据位置。
