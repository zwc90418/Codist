# DRW-0057 / T12 施工合同：AC-211 收尾（输入身份口径 + 四类新反例）

**为什么还有一棒**：T11 已把路线 B 落地（新模块、瘦身 397→285、三栏与摘要合规），但第三次独立复审（`dispatch/DRW-0057/T11/astra-final.md`）仍判 `fail`。8 条 P1 全部收敛成**同一族**：输入身份不完整，或可被调用方自证。

**督导已经替你定了口径**（这属实现级判据，不改 PRD/REQ/AC，所以不需要上呈；照做即可，不要自己改口径）：

1. 输入清单分两层：**identity**（测试源码、门脚本、PRD/图纸/finding、声明夹具；记录路径的**存在与缺失**两种状态，目录记逐文件摘要）与 **workspace**（setup 允许写的工作目录/临时根；显式声明为可变，不参与失效判定）。
2. 执行**前后**各取一次 identity，任一变化即作废；只在跑后盖章不算。
3. 断言完整性以"**性质评审落账时记录的断言源码摘要**"为基线；没有基线即拒，不许只看 skip/告警。
4. **原 finding 必须由宿主从当前运行债行/门禁结果重算**；调用方传入的哈希只是"期望"，不构成证据；债行不存在即拒。
5. 候选/正本映射显式化：门读的路径必须真实存在，且"读的是候选"要在清单里声明，**不许读候选、按正本算账**。
6. 写边界用**锁内重算的当前 identity 摘要**与收据比对（不信任传入清单）；空清单直接拒。
7. 授权到期按**最终检查时刻的时钟**判断；事件的 `at` 只当事件时间，不许同时充当 `check_at`。

## 0. 先读

1. `dispatch/DRW-0057/T11/astra-final.md`（8 条 P1 原文，含 `file:line`）。
2. `dispatch/DRW-0057/T10/investigation.md`（路线 B 的来龙去脉）。
3. `drawings/DRW-0057.md`（rev8）的 T12 段：C-44…C-46、D-69…D-77、`must_not`。
4. 现有实现：`src/codist/waiver_receipt_model.py`（170 行）、`src/codist/evidence_waiver.py`（285 行）、`closure.py` 的 `_collect`/`run_waiver_rerun`/`confirm`、`drawing.py` 的 `_waiver_run`/`record_evidence_waiver`、`ledger_store.py` 的 `_approve_waiver`、`closure_debt.py` 的 `check`、`tests/test_m10_waiver.py`。

## 1. 写集与行数上限

| 文件 | 当前 | 上限 |
|---|---:|---:|
| `src/codist/waiver_manifest.py` | 新建 | ≤ 120 |
| `src/codist/waiver_receipt_model.py` | 170 | ≤ 190 |
| `src/codist/evidence_waiver.py` | 285 | ≤ 310 |
| `src/codist/closure.py` | 1500 | ≤ 1554 |
| `src/codist/drawing.py` | 1680 | ≤ 1710 |
| `src/codist/ledger_store.py` | 415 | ≤ 425 |
| `src/codist/closure_debt.py` | 430 | ≤ 430（净增 0） |
| `src/codist/closure_model.py` | 930 | ≤ 935 |
| `tests/test_m10_waiver.py` | 1323 | ≤ 1443 |

**不许动**：真实账本、图纸、ARCH、`reviews/`、`docs/`、其它测试、`review.waived` 到期语义、`finding.adjudicated` v1 解释。

## 2. 八条 P1 怎么落地（按复审原文对齐）

| 复审项 | 落地点 | 要求 |
|---|---|---|
| 清单漏"缺失"状态（`closure.py:986/1063`、`drawing.py:1199`、`ledger_store.py:71`） | D-69 新模块 + D-72/D-73/D-74 | 清单记 `{存在: false}`；收集后出现即失效；反向误拒（PRD 声明 `assets/proof.txt` 但里程碑清单不含）也要修 |
| setup 暂改已声明 JSON（`closure.py:627/1038/1053`） | D-69 + D-72 | 用"执行前后 identity 两次比对"挡住；workspace 与 identity 分明 |
| 断言无评审基线（`waiver_receipt_model.py:140/147/158`） | D-71 | 基线来自评审原件记录的断言摘要 |
| 跨图继任漏 `prerequisite`/`traces.prd`（`waiver_receipt_model.py:105/113`） | D-70 | 比全义务字段，含 PRD pin |
| 原 finding 自证（`waiver_receipt_model.py:69`、`drawing.py:1196`、`evidence_waiver.py:174`） | D-73 | 宿主重算，债行缺失即拒 |
| 候选/正本错位（`closure.py:1017/1027/1046/1054`） | D-72 | staging 到门读的路径并声明 |
| `HostRun` 可伪造（`waiver_receipt_model.py:21`、`ledger_store.py:27/69`） | D-74 | 锁内重算 identity 摘要比对；空清单拒 |
| 授权中途到期（`drawing.py:1181`、`ledger_store.py:71/74/253`） | D-74 | `check_at` 用最终检查时刻 |
| 销债"今天"判限期 AC（P2，`closure_debt.py:250/270`） | D-75 | 按核验瞬间复现 |

## 3. 四类新反例（D-77，必须真的会红）

1. **缺失输入在收集后出现**：取证时不存在、跑绿后创建 → 签发/注册/写边界都拒。
2. **setup 暂改身份文件**：setup 写一个 identity 文件再恢复原字节 → 收据作废（摘要变了）。
3. **评审后改断言再签收据**：评审落账后把唯一断言换成 `pass` → 拒（基线不符）。
4. **伪造 `HostRun`**：同进程构造带旧收据/空清单的对象 → 写边界拒。

每条都要断言"具体拒绝码 + 零业务事件"，并区分"零业务写入"与 `capability.denied` 审计留痕。

## 4. 必须自证（命令 + 退出码 + 收据内容贴进 report）

1. `{python} -m unittest tests.test_m10_waiver -v` → 0（C-44，AC-211 c1–c6）
2. `{python} -m unittest tests.test_m10_waiver.Waiver` → 0（C-45，五组收据 + 四类新反例）
3. `{python} -m unittest tests.test_m10_waiver tests.test_m10_debt` → 0（C-46）
4. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
5. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
6. `py -X utf8 -m codist.arch headroom` → 上表九行都不得负剩余

## 5. 停止线

- 需要改 PRD 范围 / AC 判据 / ADR / 层级方向 / 已发事件两键契约 → 只交 `propose(repair)` + 反例，由督导上呈。
- 需要把"合法场景"以"暂不支持"结案 → 同上。
- 对同一失败结论第二次 argue → 禁止。
- **其余不许停**：预算不够就按"D-69 只放清单规则、别把收据逻辑搬进去"来省行。

## 6. 评审与回执

- 复审：`py -X utf8 scripts/review.py --prompt-file <review-task.md> --out <out.md> --model gpt-6.2-astra --effort high`；网络已恢复。必须逐条回应 `dispatch/DRW-0057/T11/astra-final.md` 的 8 条 P1 与 1 条 P2（改在哪一行、哪条反例锁死），复审到 `verdict: pass` 才写 `STATUS: ready`。
- 回执 `dispatch/DRW-0057/T12/report.md`：按 §2 的九条逐条写"改在哪 → 为什么满足 → 哪条反例杀死变异"，再贴命令、收据、行数表、未做的事。
