# DRW-0028/T01 收尾轮施工报告（Dispatch `D-6e270ab71364422998699b452b612ff3` / Run `7afc95e02e274a079a77d7573884d713`）

## 1. 结论摘要

- **收尾状态**：**阻塞 — `propose_pending`（`propose(repair)` / `propose(continue)`）**，已发布 `run/workers/7afc95e02e274a079a77d7573884d713/terminal.json`，未宣告 `READY_TO_ACCEPT`。
- **阻断原因与具体断言**：
  - 本轮 baseline 评审（`reviews/D-6e270ab71364422998699b452b612ff3.json`，`mode=baseline`，`round=1`，`at=2026-11-28T00:32:20+08:00`）结论为 **`fail`**，计数 **`P0=0, P1=1, P2=5, P3=0`**。
  - 唯一阻断项为 **`F-01`（`P1` / `break` / `src/codist/review_lenses.py:329`）**：`_delta` 比较的七个受保护字段不含 `severity`，导致仍为 `open` 的旧 `P1` 在 delta 中可被降为 `P3` 并通过校验，失去阻塞效力。
  - `src/codist/review_lenses.py:329` 属于此前未提交至 Git `HEAD` 的独立修图 `DRW-0036/T01` 的改动（因工作树未提交而被 `git diff HEAD` 卷入 `DRW-0028/T01` 受审 diff），且**不在本轮允许的 P1 修复写集内**（本轮指引 §1.5 明确限定仅可修 `src/codist/supervisor_preview.py`、`src/codist/supervisor.py` 与 `tests/test_supervisor_preview.py`，同时 `DRW-0028` rev7 声明 `review_lenses.py`「不改任何校验判据」）。
  - 依据硬规矩「worker 只申请，不自裁」，本轮未越权修改 `src/codist/review_lenses.py` 或任何代码文件，完整保留受审工作树、门禁证据与 `@2` 正式评审报告，发 `propose(repair)`（建议先由独立修图修复 `DRW-0036` 的 `review_lenses.py:329` `_delta` 降级漏洞，并将 `DRW-0031`–`DRW-0036` 提交基线）或 `propose(continue)`（由督导裁决下一步派工）。
- **代码侧与门禁状态**：
  - 本轮未修改任何生产代码或测试代码；未碰 `supervisor_wake.py`、`submit.py`、`review_schema.py`、`review_debt.py`、图纸、账本、注册表及任何禁写集；未执行 Git 写操作。
  - 两个目标模块实测行数均严守 `<= 400` 上限：
    - `src/codist/supervisor_preview.py`：**`392`** 行（上限 `400`）
    - `src/codist/supervisor.py`：**`395`** 行（上限 `400`）
  - 五条注册门全部符合预期（`C-01` 保留历史红证退出码 `1`，`C-02`–`C-05` 实测退出码 `0`）；`codist.arch check` 退出码 `0`（`findings=[]`）；`codist.next preflight` 退出码 `0`（`ok=true`, `blocks=[]`, `warns=[]`）。

---

## 2. 五条注册门与实测证据

### 2.1 红步骤证据表（严格六列，供机器核验）

| 门禁 | 意图 | 命令 | 退出码 | 证据文件 | SHA-256 |
|---|---|---|---|---|---|
| C-01 | red | {python} -m unittest tests.test_supervisor_preview.Preview.test_guidance_appended_without_hash_change | 1 | run/01-C-01.out | a2d5c5d2e05271ca03ac8721ebb5f0da73e1b56c65a7c6d62dceaa534ee85a11 |

### 2.2 全部五条注册门汇总（`run/workers/7afc95e02e274a079a77d7573884d713/gate-results.json`）

| 门禁 | 意图 | 退出码 | run 目录证据文件名 | SHA-256 | 说明 |
|---|---|---|---|---|---|
| C-01（历史红证） | red | `1` | `01-C-01.out` | `a2d5c5d2e05271ca03ac8721ebb5f0da73e1b56c65a7c6d62dceaa534ee85a11` | 原样保留 `dispatch/DRW-0028/T01/run/01-C-01.out`（mtime 早于实现）并按字节复制到本轮 run 目录 |
| C-02 | green | `0` | `02-C-02.out` | `b6239d210784cce97e4963e2c21627e04108ccea4a11fca0e9bc23b0d763ccaf` | `AC-201/c1` 实测通过（已镜像至 `dispatch/DRW-0028/T01/run/02-C-02.out`） |
| C-03 | green | `0` | `03-C-03.out` | `a162a2a0feeace8083c40708c109aca27318f528eac03f4ebb8452b7ac899379` | `AC-201/c2` 实测通过（已镜像至 `dispatch/DRW-0028/T01/run/03-C-03.out`） |
| C-04 | green | `0` | `04-C-04.out` | `174e8f8374f79d95e7083a66cb950e8ce25011f026cd52edd796e914361c12b6` | `W-01` 负例实测通过（已镜像至 `dispatch/DRW-0028/T01/run/04-C-04.out`） |
| C-05 | green | `0` | `05-C-05.out` | `b66b39e6868c311e14868e67a57002b9222fb1fa61ec4be020abc1065da73bc9` | `W-02` 负例实测通过（已镜像至 `dispatch/DRW-0028/T01/run/05-C-05.out`） |

### 2.3 辅助检查与回归套件

- `codist.arch check arch/ARCH-0001.md --root . --json`：退出码 **`0`**，`findings=[]`（`run/workers/7afc95e02e274a079a77d7573884d713/06-arch-check.out`，SHA-256 `4f8d548e6cd517bd7680169bab70cb74b862e5a5eeecffcfd59d3966779a01d2`）
- `codist.next preflight --prompt-file dispatch/DRW-0028/T01/prompt.md --json`：退出码 **`0`**，`ok=true`, `blocks=[]`, `warns=[]`（`run/workers/7afc95e02e274a079a77d7573884d713/11-preflight.out`，SHA-256 `e05dc053ac3194ae3c3ec70bcc300bd06e4d6eef18b9a8ad95b5f5097b754684`）
- `tests.test_review_lenses`：退出码 **`0`**（`run/workers/7afc95e02e274a079a77d7573884d713/07-review-lenses.out`）
- `tests.test_supervisor_preview`：退出码 **`0`**，42/42 通过（`run/workers/7afc95e02e274a079a77d7573884d713/08-preview-full.out`）
- `tests.test_capability_claim_binding` + `tests.test_code_capability_trace`：退出码 **`0`**（`run/workers/7afc95e02e274a079a77d7573884d713/09-capability-consumers.out`）
- 附注（外围回归观察）：实测 `tests.test_ledger_view`（`run/workers/7afc95e02e274a079a77d7573884d713/10-ledger-view.out`）40/41 通过，仅 `test_excludes_closed_items_and_higher_tiers`（`tests/test_ledger_view.py:243`）因外部修图 `DRW-0032`/`DRW-0033` 在 `src/codist/review_debt.py:1172` 新增读取 `reviews/P2-DEBT.json.pending` 而触发旧白名单断言 `unexpected input: P2-DEBT.json.pending`（本轮遵守约束未修改既有用例断言与 `review_debt.py`）。

### 2.4 模块实测行数

| 模块 | 实测行数 | 上限 | 状态 |
|---|---|---|---|
| `src/codist/supervisor_preview.py` | `392` | `<= 400` | 合规（余量 8 行） |
| `src/codist/supervisor.py` | `395` | `<= 400` | 合规（余量 5 行） |

---

## 3. 受审束与本轮评审记录

- **受审束与 Diff**：
  - `dispatch/DRW-0028/T01/task.diff`：`566,986` 字节，SHA-256 `dd1c5f86425789b0a1f0861d0e1b523576c15e3dbc158ef1a25625575465b733`（`undeclared=[]`）
  - `dispatch/DRW-0028/T01/code-bundle.json`：`5,975` 字节，SHA-256 `faa0ce1caa4377499c26db2d6dc91a1c1b979e0f30b02e2d71968e272382cfe3`（`code_bundle.verify_bundle` 通过）
- **本轮评审记录**：
  - 路径：`reviews/D-6e270ab71364422998699b452b612ff3.json`（SHA-256 `245aee593606688ab66643df30b459ff9080b808ecf7e7bd2750a303e0c1b96c`）
  - 校验：`py -X utf8 -m codist.review check reviews/D-6e270ab71364422998699b452b612ff3.json --blast --json` 退出码 **`0`**，`records="ok"`
  - 命令参数：`--root . --type code --task DRW-0028/T01 --report reviews/D-6e270ab71364422998699b452b612ff3.json --dispatch-id D-6e270ab71364422998699b452b612ff3 --self-review-round 1 --at 2026-11-28T00:32:20+08:00 --json`（第 1 次因 codex 瞬态 `receipt_unverifiable` 失败，隔离空临时目录 `tmp-review-2` 第 2 次成功，运行日志 `run/workers/7afc95e02e274a079a77d7573884d713/15-review-run-2.out`）
  - **`mode`**：`baseline`（`round=1`，`at=2026-11-28T00:32:20+08:00`）
  - **计数**：**`P0=0, P1=1, P2=5, P3=0`**（共 6 条 `open`）
  - **结论**：**`fail`**（因 `F-01` 为 `P1` 阻断）

---

## 4. 阻断项与开放 P2 逐条清单

### 4.1 阻断 P1（1 条，超出本轮写集）

| 编号 | 级别 | 文件与行 | 一句话现象 | 归属与处置建议 |
|---|---|---|---|---|
| `F-01` | `P1` | `src/codist/review_lenses.py:329` | delta 可把仍 open 的旧 P1 降为 P3 而通过校验，使未修复的问题失去阻塞效力（`_delta` 比较的七个字段不含 `severity`）。 | 属未提交独立修图 `DRW-0036/T01` 代码且不在本轮允许写集内；`propose(repair)` 另开/回修 `review_lenses.py` `_delta` 禁止 open finding 降级，并提交前置修图后重审收口 `DRW-0028/T01`。 |

### 4.2 开放 P2 逐条清单（5 条，供督导落账）

| 编号 | 级别 | 文件与行 | 一句话现象 |
|---|---|---|---|
| `F-02` | `P2`（R21） | `src/codist/supervisor_preview.py:262` | 图纸正文直接调用 `read_bytes`，遇到非普通文件（如 POSIX FIFO）时预检和常规首派可能无限阻塞等待读取，且缺少与注册表一致的字节上限与普通文件类型检查。 |
| `F-03` | `P2` | `src/codist/review_debt.py:1630` | `close_p2` 委托 `set_status` 对已过期的 `waived` 条目直接返回原记录而不核销为 `closed`，导致即使问题已修，收口门仍阻塞（属未提交外部修图 `DRW-0032`/`DRW-0033` 改动）。 |
| `F-04` | `P2` | `src/codist/worker_prompt.py:184` | `_rotate_file` 先替换发布新指导文件再执行 `post_commit` 校验，后验失败时既不恢复旧指导也不标记写入已提交，未获成功回执的新指导实际上已生效。 |
| `F-05` | `P2`（R21） | `src/codist/worker.py:269` | `_round_report` 在遍历 `reviews/` 期间把每个匹配报告的完整字节与 JSON 解析树留在 `matched` 列表中，单文件上限无法约束收尾阶段总内存（属未提交外部改动）。 |
| `F-06` | `P2`（R6） | `src/codist/worker_prompt.py:352` | `review_debt._project_pending` 的 `JSONDecodeError` 穿过 `ledger_close._read_p2_cached` 落入 `project_drawing_tasks` 的 `ValueError` 分支，被误归因为当前图纸路径 `/drawings/<id>.rev<n>` 而非损坏的 `P2-DEBT.json.pending`。 |

---

## 5. Proposal（`propose_pending`）

- **状态文件**：`run/workers/7afc95e02e274a079a77d7573884d713/terminal.json`（`terminal_state="propose_pending"`）
- **申请动作**：`propose(repair)`（优先）或 `propose(continue)`
- **理由**：
  1. `DRW-0028/T01` 自身交付物（`supervisor_preview.py` 392 行、`supervisor.py` 395 行、`tests/test_supervisor_preview.py`）的五条注册门全符合预期（`C-01` 历史红证 `1`，`C-02`–`C-05` 全 `0`），`arch check` 零发现，**本任务自有模块无任何 P0/P1**。
  2. 唯一阻断 `P1`（`F-01`，`src/codist/review_lenses.py:329`）以及 `F-03`（`review_debt.py:1630`）、`F-05`（`worker.py:269`）均源自此前已收口但未提交至 Git `HEAD` 的独立修图（`DRW-0031`–`DRW-0036`）被 `git diff HEAD` 卷入受审 diff，且 `review_lenses.py` 既不在本轮允许写集内，亦受 `DRW-0028` rev7「不改任何校验判据」约束。
  3. 建议督导：① 针对 `F-01`（`src/codist/review_lenses.py:329`）立项独立 repair 图补齐 `_delta` 对 `severity` 降级的校验（并同步把 `DRW-0031`–`DRW-0036` 及后续 repair 改动提交至 Git 基线，避免跨图 diff 污染）；② 之后复跑 `DRW-0028/T01` 收尾评审，预期 `P0=0, P1=0`，按新判据将开放 P2 落账并收口 `DRW-0028/T01`。
