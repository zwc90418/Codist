# DRW-0057 / T13 施工合同：A 方案（树快照复跑）—— 身份 = 你实际执行的那个快照

**操作员已选定 A**：输入身份不再靠"枚举路径"，而是**把当前树复制成一次性快照、在快照里跑门、身份 = 快照全树摘要**。这样 `joinpath` 拼出来的路径、workspace 子目录里的身份文件、非 `.py` 的断言源……都不需要"猜"，因为**副本里的一切就是输入**。

**已判为单列残差、不在本班范围内**：复审第 7 条（`mint_host_run()` 同进程可伪造）。根治它要独立进程 + 一次性密钥的信任边界，已记债（owner=supervisor、到期 2026-12-15），**你不要去建进程隔离/密钥**。

## 0. 先读

1. `dispatch/DRW-0057/T12/astra-final.md`（8 条 P1 + 1 条 P2 原文，含 `file:line`）——本班的修复清单。
2. `dispatch/DRW-0057/T10/investigation.md`（路线 B 的来龙去脉）。
3. 现有实现：`src/codist/waiver_manifest.py`（120 行，现在是"按声明枚举路径"）、`closure.py` 的 `run_waiver_rerun`/`_collect`/`confirm`、`waiver_receipt_model.py`、`evidence_waiver.py`、`drawing.py` 的 `close_drawing`、`ledger_store.py` 的 `_approve_waiver`、`tests/test_m10_waiver.py`。

## 1. 写集与行数上限

| 文件 | 当前 | 上限 |
|---|---:|---:|
| `src/codist/waiver_snapshot.py` | 新建 | ≤ 100 |
| `src/codist/closure.py` | 1493 | ≤ 1554 |
| `src/codist/waiver_manifest.py` | 120 | ≤ 120（净减 ≥ 40） |
| `src/codist/waiver_receipt_model.py` | 188 | ≤ 190 |
| `src/codist/evidence_waiver.py` | 296 | ≤ 310 |
| `src/codist/drawing.py` | 1665 | ≤ 1710 |
| `src/codist/ledger_store.py` | 425 | ≤ 425（净增 0） |
| `tests/test_m10_waiver.py` | 1438 | ≤ 1560 |

**不许动**：真实账本、图纸、ARCH、`reviews/`、`docs/`、其它测试、`review.waived` 到期语义、`finding.adjudicated` v1 解释。

## 2. 实现要点

### 2.1 快照（D-78 / D-79）

`waiver_snapshot.py` 只放纯函数：`identity_digest(files)`（path→sha256 排序摘要）、`diff(before, after, writable)`、`same_snapshot(a, b)`；不读盘、不起进程、不读钟。

`closure.py` 负责 I/O：

1. 复制当前树到临时目录（排除 `.git`、`run/` 以外的临时根按现有约定、以及 `TEMP`）；
2. 全树 walk 求摘要（**包括空目录信息不用记，文件与路径必须全**）；
3. 在副本里按声明顺序跑 setup/case 与门禁，cwd = 副本；
4. 跑完再 walk 一次，`diff` 只放过显式声明的 `workspace`；
5. 收据绑定 `snapshot_digest`（不是路径清单）。

### 2.2 提交期比对（D-84）

写边界在**锁内**对当前树 walk 一次，算摘要，与收据的 `snapshot_digest` 比对；不一致/空摘要即拒。**不许**信任调用方传入的清单。

### 2.3 七条残留怎么补

| 复审项 | 要求 |
|---|---|
| #1 路径扫不到 | 快照覆盖全树，天然闭合；`waiver_manifest` 的枚举代码删掉，不许并存 |
| #2 身份文件落在 workspace 子目录 | 全树 walk + workspace 白名单显式声明；嵌套不得被父目录放行 |
| #3 非 `.py` 断言源 | 断言基线 = **性质评审落账时记录的树摘要**；任何文件变化都令基线失配 |
| #4 `depends_on` | 继任义务同时比 `depends_on` 与 `prerequisite` |
| #5 债行哈希错绑 | 评审债行必须与本次制品哈希一致；不一致即拒 |
| #6 候选映射 | 保持 T12 已闭环的做法，别改回去 |
| #8 `close_drawing` 的 `check_at` | 用最终检查时刻，不用事件 `at` |
| #9（P2）同一瞬间两个时区 | 限期判定的日期必须由同一瞬间按**同一时区**归一 |

## 3. 必须自证（命令 + 退出码 + 收据内容贴进 report）

1. `{python} -m unittest tests.test_m10_waiver -v` → 0（C-47）
2. `{python} -m unittest tests.test_m10_waiver.Waiver` → 0（C-48，含七类新反例）
3. `{python} -m unittest tests.test_m10_waiver tests.test_m10_repair tests.test_m10_debt` → 0（C-49）
4. `py -X utf8 -m codist.drawing check drawings/DRW-0057.md --root . --stage list` → pass
5. `py -X utf8 -m codist.arch check arch/ARCH-0001.md` → exit 0
6. `py -X utf8 -m codist.arch headroom` → 上表八行都不得负剩余

## 4. 停止线

- **快照复制如果让现有门禁无法运行**（比如某些测试依赖仓库绝对路径、`git` 元数据、或 `run/` 下的真实文件），不要靠"排除更多目录"绕过——那等于回到枚举；把失败命令与原因写进 `blocked.md` 上呈。
- 需要改 PRD 范围 / AC 判据 / ADR / 层级 / 两键契约 → `propose(repair)` 上呈。
- **#7（同进程伪造）明确不在本班范围**，不要建进程隔离/密钥。
- 其余不许停：预算不够就把 `waiver_manifest` 的枚举代码整段删掉腾地方。

## 5. 评审与回执

- 复审：`py -X utf8 scripts/review.py --prompt-file <review-task.md> --out <out.md> --model gpt-6.2-astra --effort high`（网络已恢复）。必须逐条回应 `dispatch/DRW-0057/T12/astra-final.md` 的 8 条 P1 + 1 条 P2（#7 只需写明"按操作员决定记债，不在本班"），复审到 `verdict: pass` 才写 `STATUS: ready`。
- 回执 `dispatch/DRW-0057/T13/report.md`：按 §2.3 逐条写"改在哪 → 为什么满足 → 哪条反例杀死变异"，再贴命令、收据、行数表、未做的事。
