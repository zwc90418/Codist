STATUS: READY_TO_ACCEPT

# DRW-0028/T04 施工报告（Dispatch `D-89aacbbd95e644f982e900095500214d` / Run `9a78d113f7d3466b82cb5ab09c1d0fab`）

## 1. 结论摘要

- **收尾状态**：**`READY_TO_ACCEPT`**（无阻断）。
- **本轮交付**：
  - 修改 `src/codist/worker.py`（`cli` 层，实测 **`399` 行** ≤ 400 行，较 400 行基线净减 1 行）：暴露契约符号 `WorkerBriefDenylist`，将 `dispatch/briefs/**`（大小写不敏感匹配）纳入 `_protected` 禁写集与 `_prepare` 的 `run_dir` 护栏，拒绝托管 worker 对简报目录的任何写入、修改、删除、符号链接/junction 或输出重定向并报 `BLOCK_WORKER_DENYLIST`；督导侧经 `BriefWriter` 写简报与 `codist.review run` / `reviews/*.report.md` 既有放行行为均不受影响。
  - 修改 `src/codist/supervisor_brief.py`（`io` 层，实测 **`400` 行** ≤ 400 行，仅导入 `domain` 层与 stdlib，零 `service`/`cli` 导入）：新增 `brief_wake_lock`（进程内按 resolved root 的 `WeakValueDictionary` 线程锁 + 跨进程锁定 `run/supervisor/budget.lock`），与 `SupervisorBudget.write_wake` / `evaluate` 共享同一互斥锁，并在 `BriefWriter._write_rendered` 校验便携性与 ≤30 行后进入互斥临界区，保障简报归档与 `wake_packet.json` 写入区间严格串行无交叠且 fail-closed 拒写零副作用。
  - 修改 `src/codist/supervisor.py`（`cli` 层，实测 **`398` 行** ≤ 400 行，未改 `src/codist/supervisor_wake.py`，全部 `add_argument` 保持显式声明）：`_BriefHook._block_code` 补齐对 `dispatch.ended` 的 `blocked_code` 与 `excerpt.suggested_action`（`BLOCK_*`）识别，并在 `supervisor.brief.written` 运维日志记录 `after_wake` 写序字段，收口 `on_tick` 中 `wake_packet.json` 与简报落盘的严格先后串行顺序。
  - 扩展 `tests/test_supervisor_briefs.py`：新增 `Brief.test_worker_write_briefs_dir_rejected`（AC-203/c4 / EP-05）与 `Brief.test_brief_wake_non_overlapping_and_worker_link_rejected`（W-06 符号链接/junction 拦截、`--run-dir` 越权拦截、`stage=close` / `BLOCK_WORKER_DENYLIST` / `breaker` 串行写序验证及 4 线程并发竞争互斥实测）。
- **七门与检查全部达标**：
  - `C-01` 红证 `run/01-C-01.out`（先于源码修改捕获，mtime 严格早于所有实现文件，退出码 `1`，SHA-256 `066abed1b318138b2d0a07fae26c898c4b14cdd0550469451b4933aafee8d500`）。
  - `C-02`–`C-07`（覆盖 `EP-01`–`EP-05` 及 `AC-203/c1`、`AC-203/c4`、`W-06`）全部退出 `0`；`codist.arch check` 退出 `0` 且 `findings=[]`；`tests.test_supervisor_briefs`、`tests.test_worker_entry` 及全部邻近回归测试全绿通过。
- **独立评审通过**：
  - 评审报告：`reviews/D-89aacbbd95e644f982e900095500214d.json`（`schema=codist/review@2`，`mode=baseline`，`round=1`，`at=2026-11-28T04:20:27+08:00`，通道 `codex/custom/gpt-6.2-astra`）。
  - 计数与结论：**P0 = `0`、P1 = `0`、开放 P2 = `0`**（含 1 条非阻断 P3 建议 `F-ARCH-001`），三透镜 verdict 均为 `accepted`，结论 **`pass-with-notes`**，`submit._release_basis` 校验通过。

---

## 2. 注册门、`codist.arch check`、回归与实测行数

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_briefs.Brief.test_worker_write_briefs_dir_rejected | 1 | run/01-C-01.out | 066abed1b318138b2d0a07fae26c898c4b14cdd0550469451b4933aafee8d500 |

### 2.2 全部七条注册门汇总（`run/workers/9a78d113f7d3466b82cb5ab09c1d0fab/gate-results.json`）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_briefs.Brief.test_worker_write_briefs_dir_rejected | 1 | run/01-C-01.out | 066abed1b318138b2d0a07fae26c898c4b14cdd0550469451b4933aafee8d500 |
| C-02 | green | {python} -m unittest tests.test_supervisor_briefs.Brief.test_worker_write_briefs_dir_rejected | 0 | 02-C-02.out | aa35039836e6bd638122331aec0e690370b21cff37e073b0ee75eb82506fcfde |
| C-03 | green | {python} -m unittest tests.test_supervisor_briefs.Brief.test_brief_wake_non_overlapping_and_worker_link_rejected | 0 | 03-C-03.out | 8ec471796f71a32fa88d706509f28937423a05da8122c30c5e1442935dd6232b |
| C-04 | green | {python} -m unittest tests.test_supervisor_preview.Preview.test_guidance_appended_without_hash_change | 0 | 04-C-04.out | 2d5253b9f1fe618e75556e247055dda72f251e608b2d6c142c08af2f5ebe823e |
| C-05 | green | {python} -m unittest tests.test_supervisor_preview.Preview.test_first_attempt_not_blocked | 0 | 05-C-05.out | dffe011119dbe0f61987b4d902e2c6b1e34e6e98c81f554022362ff7ab6746d3 |
| C-06 | green | {python} -m unittest tests.test_supervisor_preview.Preview.test_custom_prompt_recorded | 0 | 06-C-06.out | e60f9878da6a4ddf52515e26914dbf86c094d99e4ec5f7fe12d0930efddf65f2 |
| C-07 | green | {python} -m unittest tests.test_supervisor_briefs.Brief.test_four_triggers_after_inflight_finish | 0 | 07-C-07.out | fc47e985a441f441ced9a6c2584fe462a15bcf33c9cf5c265a54834be4c9efea |

### 2.3 架构检查、回归与实测行数

- `codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**，`findings=[]`（证据：`run/workers/9a78d113f7d3466b82cb5ab09c1d0fab/08-arch-check.out`，SHA-256 `eeca0a7940ec741857fe93404ab9c4c78ad136dd681ddf7fb5bc288c214378e4`）。
- `tests.test_supervisor_briefs` 全模块回归（6/6 OK）：退出码 **`0`**（证据：`run/workers/9a78d113f7d3466b82cb5ab09c1d0fab/09-briefs-full.out`，SHA-256 `4a60ae9a58722b3368cc4d38be05095e711d24b3e759da7fc89a7885a4215529`）。
- `tests.test_worker_entry` 既有 worker 禁写集与放行回归：退出码 **`0`**（证据：`run/workers/9a78d113f7d3466b82cb5ab09c1d0fab/10-worker-entry.out`，SHA-256 `b4dcac2b9ab78cf98c6551675918dbe262867a371caa6fb4b87b187ec9287133`）。
- 邻近全套回归（`test_supervisor_preview`、`test_capability_claim_binding`、`test_code_capability_trace`、`test_supervisor_queue`、`test_supervisor_loop`、`test_supervisor_wake`、`test_supervisor_budget.Breaker`、`test_supervisor_budget.Config`）：退出码 **`0`**（证据：`run/workers/9a78d113f7d3466b82cb5ab09c1d0fab/11-neighbor-reg.out`，SHA-256 `b5fcfb4b008248a30923345e3a280e206f5c2a15e261fd7a119c8497577dcf91`）。
- 实测行数：
  - `src/codist/worker.py`：**`399` 行**（上限 `≤ 400` 行，较 400 行基线净增 `-1` 行）
  - `src/codist/supervisor_brief.py`：**`400` 行**（上限 `≤ 400` 行）
  - `src/codist/supervisor.py`：**`398` 行**（上限 `≤ 400` 行）
- 受审束：`dispatch/DRW-0028/T04/code-bundle.json`（`4,494` 字节，SHA-256 `16949385a968f5f50dd313ff6ec5043465c9929511cc05a11bde8ece02a85f42`，经 `code_bundle.verify_bundle` 校验通过）；`dispatch/DRW-0028/T04/task.diff`（`32,431` 字节，SHA-256 `5cbc67ae35b41300900a328a0336b22e537c582b0dc407eb36c9533db18e12d4`）。

---

## 3. 本轮评审记录摘要

- **最终评审记录路径**：`reviews/D-89aacbbd95e644f982e900095500214d.json`（SHA-256 `02184a1142a17176e0b57a642bafe2b33b3ad4d6a14248442b188991b3bdfaef`）
- **评审模式与轮次**：`mode = baseline`、`self_review_round = 1`、`at = 2026-11-28T04:20:27+08:00`
- **评审通道与独立性**：`codex / custom / gpt-6.2-astra`（`effort=high`，`read_only=declared`，`independence_declared=true`）
- **问题计数**：**P0 = `0`**、**P1 = `0`**、**开放 P2 = `0`**、P3 = `1`（`F-ARCH-001`，关于 `supervisor_brief` 调用 `supervisor_budget` 私有锁辅助函数的解耦建议；当前 `io -> domain` 依赖方向已由 `codist.arch check` 确认 `findings=[]`）
- **透镜裁定**：`arch=accepted`、`biz=accepted`、`break=accepted`
- **评审结论**：**`pass-with-notes`**（可作为放行依据）

---

## 4. 开放 P2 逐条清单（交督导落账）

- 无（本轮开放 P2 = `0`）。

---

## 5. 收尾状态与纪律核验

- **收尾状态**：**`READY_TO_ACCEPT`**（无阻断）。
- **纪律核验**：
  - `src/codist/supervisor_wake.py` 零改动；
  - `src/codist/supervisor_brief.py` 零 `service`/`cli` 导入、零系统墙钟调用；
  - 全部测试在临时夹具根与注入时钟下离线运行，未向真实仓库 `dispatch/briefs/` 写入文件；
  - 未触碰任何禁止写集文件（未改动账本、注册表、已签确认或任何 `forbidden` 路径），未执行任何 Git 写操作。
