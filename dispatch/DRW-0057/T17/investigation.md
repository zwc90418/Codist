**结论：选路线 A；同时补一个临时只读 Git 视图。不要选 B，也不能选 C。**

- 收口已经把输入复制到 `staged`，并在 `closure.py:1073-1081` 做输入漂移检查；对收口证据再次套 `test_isolation.command()` 是接线遗漏，不是 AC-222/c2 的必要条件。
- AC-222/c2 仍由显式隔离测试自证：`tests/test_m10_runtime.py:87-211` 直接调用 `test_isolation.command()`，`tests/test_m10_runtime.py:213-217` 还验证 `closure._run_command()` 的隔离路径。
- 当前 41 条 `E_TEST_ISOLATION` 的直接发射点是 `closure.py:661-684` → `test_isolation.py:32-40`；`test_isolation.py:62-116` 又把 `ledger/`、`drawings/` 读操作和非 Python 子进程全部拒绝。
- 当前 `E_TEST_ISOLATION` 明确不可豁免：`src/codist/evidence_waiver.py:17-27` 把它列入 `NON_WAIVABLE_CODES`；因此路线 C 在现行契约下不是可执行方案。

---

## 1. 隔离门裁定

### 路线 A：收口证据不套隔离 bootstrap（推荐）

**改动：**

1. `src/codist/closure.py:741-744`
   - `_run_evidence()` 的 `state` 增加 `close_evidence=True`。
2. `src/codist/closure.py:661-684`
   - 仅当 `state["close_evidence"]` 且命令是 `{python} -m unittest ...` 时，不调用 `test_isolation.command()`。
   - 仍然保留 `_needs_isolation_for_execution()` 对会写工作树/账本命令的副本隔离。
   - 仍然使用 `cwd=staged`，并保留 `check_identity()`。
3. 测试：
   - 在 `tests/test_m10_runtime.py:213-217` 增加一个收口证据专用断言：收口模式使用 staged cwd，但普通 `_run_command(..., state={})` 仍返回隔离收据。
   - 预计生产代码净增约 6–12 行，测试约 15–25 行。

**为什么不削弱 AC-222/c2：**

- 收口证据运行在 `closure._collect()` 创建的 staged 树，不是真实工作树；复制入口在 `src/codist/closure.py:1060-1068`。
- 证据命令不能写回真实树；`closure.py:1073-1081` 会比较 staged 快照并在变更时返回 `E_HEAD_MISMATCH`。
- 独立隔离门仍由 `test_test_isolation_gate` 自证；它会直接测试真实 `ledger/`、`drawings/`、shell、非 Python 子进程和子进程继承路径。
- 因此语义是：
  - **AC-222/c2：测试自身必须证明隔离门有效。**
  - **closure check：在固定 staged 输入上执行证据，不再把证据命令本身二次包进隔离 bootstrap。**

**与 drawing check 的关系：**

- 不打架。`drawing check` 的写命令仍走 `closure.py:480-498` 的隔离副本。
- 只改变 `_run_evidence()` 的 unittest 证据路径；不改变 `drawing check --stage full` 的写隔离语义。
- 不能把条件写成“所有收口命令都跳过隔离”，必须只对 `close_evidence + unittest` 生效。

### 路线 B：修改 `test_isolation.py` 放行 staged 读 Git

**事实代价：**

- 修改 `src/codist/test_isolation.py:62-116`，至少需要：
  - 增加“只读 Git”策略参数；
  - 让 `guarded_popen()` 有条件允许 `git --no-replace-objects show`、必要的 `rev-parse`；
  - 让 `open/listdir/scandir/stat` 只对 staged 根下的 `ledger/`、`drawings/` 放行；
  - 对真实工作树根和真实 `PROJECT/ledger`、`PROJECT/drawings` 继续拒绝；
  - 对写模式、`rename/remove/mkdir/chmod/link/symlink` 继续拒绝。
- 预计 `test_isolation.py` 增加 35–60 行，隔离测试增加 40–80 行。
- 如果不新增“staged root”显式参数，而是按 `roots` 位置猜，容易把真实项目根也放行，直接削弱 AC-222/c2。
- 如果只放行 `open` 而不区分读写标志，会把“测试不能写正本”的保护一起放掉。
- `drawing check` 也会获得新的 staged 读例外，必须证明它和现有 `--stage full` 语义一致；这是额外接缝风险。

**裁定：不选。**  
它把一个收口接线问题扩散成隔离器权限模型变更，改动面大，且容易造成真实正本泄漏。

### 路线 C：对 41 条 finding 使用 `evidence.waived`

**不可执行原因：**

- `E_TEST_ISOLATION` 在 `evidence_waiver.py:21` 明确属于 `NON_WAIVABLE_CODES`。
- 可豁免集合只有 `E_RUN_DEBT_EXPIRED`、`E_TEACHING_MISSING`、`E_REVIEW_DEBT_UNCONSUMED`，见 `evidence_waiver.py:17`。
- 即使先改豁免闭集，也不能“一次豁免 41 条”：
  - 每条 finding 都必须绑定独立 `finding_hash`；
  - 必须有独立性质评审；
  - 必须有操作员性质授权和独立豁免授权；
  - 必须有宿主当前树复跑；
  - 必须做制品哈希、评审摘要、复跑摘要绑定；
  - 报告必须把原 finding 单列为 waived，不能变成 verified。
- 这会直接把“工具接线错误”伪装成“纪律性缺证”，也会违反 AC-211 的硬清单和四禁区。

**裁定：拒绝。**

---

## 2. staged 没有 `.git`

### 直接原因

- `closure._collect()` 在 `src/codist/closure.py:1060-1068` 创建 staged 树。
- 文件复制来自 `ledger_store._waiver_tree(..., copy_to=staged)`。
- `.git` 被排除在快照之外：`src/codist/waiver_snapshot.py:11-14`。
- 结果是 staged 树有工作文件、账本和图纸，但没有 Git 对象库。
- T03 的冻结原状读取明确依赖 Git：`src/codist/closure_debt.py:51-59`，其中 `:54-55` 执行：

```text
git --no-replace-objects show <FROZEN_REV>:<path>
```

### 因 `.git` 必红的证据命令

当前图纸 T03 的四个命令都走 `closure_debt._frozen()`：

- `drawings/DRW-0057.md:505-510`
  - `DRW-0057/T03/C-10`
  - `tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close`
- `drawings/DRW-0057.md:516-521`
  - `DRW-0057/T03/C-11`
  - `tests.test_m10_debt.DebtClearance.test_each_due_debt_disposed`
- `drawings/DRW-0057.md:527-532`
  - `DRW-0057/T03/C-12`
  - `tests.test_m10_debt.DebtClearance.test_batch_due_shift_rejected`
- `drawings/DRW-0057.md:538-543`
  - `DRW-0057/T03/C-13`
  - `tests.test_m10_debt.DebtClearance.test_four_urgent_debts_require_separate_settlement`

它们在普通临时根上可以初始化 fixture Git；但在 closure staged 根上：

1. 外层隔离 bootstrap 先拒绝 `git` 非 Python 子进程；
2. 即使去掉 bootstrap，staged 根仍找不到 `.git`；
3. 所以 A 路线必须和 Git 视图补丁一起交付，不能只改隔离门。

### 三种办法比较

| 办法 | 改动 | 输入身份 | `E_HEAD_MISMATCH` | 裁定 |
|---|---|---|---|---|
| 复制整个 `.git` | `closure.py:1060-1068` 增加复制 | 工作文件仍是 staged 树；Git 历史来自冻结对象库 | 不影响，`.git` 本来不在快照 | 可用但偏重 |
| 证据命令改成冻结文件路径 | 改 `closure_debt.py:51-59` 与四个测试/证据命令 | 变成“预物化文件快照”，不再是 Git 对象语义 | 不影响，但需要新制品和新哈希 | 不推荐，改动大 |
| staged 内生成只读 Git 视图 | staged 下只放 `HEAD`、refs、objects，设置 `GIT_OPTIONAL_LOCKS=0` | 工作树身份仍是 staged 树；Git 只提供固定历史对象 | 不影响，Git 视图不进 `waiver_snapshot` | **推荐** |

### 可执行改法

在 `src/codist/closure.py:1060-1068` 附近增加 `_stage_git_view(root, staged)`：

- 解析 `.git` 目录或 `gitdir:` 指针；
- 在 staged 下创建只读 `.git` 视图；
- 复制冻结对象所需的 `objects`、`packed-refs`、`refs`、`HEAD`、必要 `config`；
- 设置证据环境 `GIT_OPTIONAL_LOCKS=0`；
- 不把 `.git` 纳入 `before_files`，不参与输入身份哈希；
- 不允许证据命令用 staged Git 视图写 refs、replace、index。

预算：

- `src/codist/closure.py`：约 20–40 行；
- `tests/test_m10_debt.py`：约 10–20 行，增加“无工作树正本、只读冻结对象可读”的负例；
- 依赖路线 A 先完成。

**输入身份结论：**

- 输入身份仍是“工作树文件快照 + 明确绑定的冻结 Git 对象”；
- 不是实时工作树；
- `E_HEAD_MISMATCH` 仍由：
  - `closure.py:1068` 的 staged 账本事件比较；
  - `closure.py:1073-1081` 的快照漂移检查；
  - `ledger_store.py:71-79` 的文件快照比较；
 共同保证。

---

## 3. 7 条实际退出 1

这里的 7 条是 7 个 finding，不是 7 个不同测试函数；实际只有 3 个红测试。

### A. `test_preflight_reports_each_item`

**涉及 finding：**

- `AC-218/c1`
- `DRW-0048/T04/C-01`
- `DRW-0054/T02/C-02`

**证据：**

- 当前测试断言在 `tests/test_m10_preflight.py:121-159`。
- 失败断言是 `:157`：要求失败详情包含 `hint`；`review-model` 的 hint 是 `"codex"`。
- 当前实现 `src/codist/doctor.py:174-182`：
  - `:177` 收集 group；
  - `:179` 只输出 `effective review for worker (code)`；
  - `:181` 失败时没有输出候选 channel 名。
- `run/m11/full-suite2-failures.json:751-756` 已记录精确失败：
  - `sub: (check='review-model')`
  - `AssertionError: 'codex' not found ...`

**根因：**

不是隔离门，也不是 Git。是 `doctor._review_check()` 的诊断文案失去候选通道名，测试仍要求可执行诊断包含 `codex`。

**改法：**

- `src/codist/doctor.py:179-181`
- 将失败详情改成包含候选 channel，例如：

```text
effective review for worker (code); candidates=codex; at least 1 available channel required
```

- 保留现有 `fix` 文案，不改退出码。
- 预算：3–8 行。
- 不要把测试的 `"codex"` hint 改成 `"code"`；那会削弱 AC-218/c1 的可执行诊断。

**时间判断：**

- `tests/test_m10_preflight.py` mtime：`2026-11-29 20:48:15 -05:00`。
- `DRW-0054/T02/report.md:3,36` 明确记录该用例曾退出 0。
- 因此它不是 T03 r3 或 T14 引入；是后续 doctor 配置/文案变更后的回归。
- 当前测试文件未被 Git 跟踪，`git log` 不能证明精确引入提交；只能用报告和 mtime 做下界证据。

---

### B. `test_digest_reproducible`

**涉及 finding：**

- `AC-222/c1`
- `DRW-0057/T02/C-06`

**证据：**

- 测试主体在 `tests/test_m10_runtime.py:29-85`。
- 测试在 `:62-63` 先写入一个旧版 `milestone.closed`；
- `:67-72` 要求 replay 不追加第二条事件；
- 旧版兼容判定在 `src/codist/closure_model.py:872-880`；
- `historical_digest_basis()` 在 `closure_model.py:919-924` 已支持 `"legacy"`。
- 当前 `confirm()` 的重复判断在 `src/codist/closure.py:1393-1400`，后续现行逻辑只按当前 `digest` 精确匹配，而不是调用兼容判定。
- `run/m11/append_status_close_survey.py:20-22` 给出精确症状：期望 1 条事件，实际 2 条，多出 `actor=codist.closure` 的事件。
- `DRW-0057/T02/report.md:9` 记录过该命令退出 0。

**根因：**

`check` 能识别旧版 `legacy_digest`，但 `confirm` 的幂等分支没有复用同一历史兼容判定，因而把旧关闭事件误认为需要再写一条当前事件。

**改法：**

- `src/codist/closure.py:1393-1400`
- 把“已有 close 事件”的判断从：

```python
existing["payload"].get("evidence_digest") == digest
```

改为：

```python
_matches(data, existing["payload"].get("evidence_digest"))
```

- 保持旧事件 digest 不被重写；
- 只有输入事实真的改变且旧 digest 既不匹配 current 也不匹配 legacy 时才追加新事件。
- 预算：2–5 行。
- 增加/保留 `tests/test_m10_runtime.py:62-72` 这条回归，不改断言。
- 依赖：无；可与隔离修复并行。

**时间判断：**

- `tests/test_m10_runtime.py` mtime：`2026-11-30 22:27:27 -05:00`。
- T02 回执在 `2026-11-30 21:40:16 -05:00` 仍记录 C-06 退出 0。
- 当前红项在 T03 r3 之前已存在，不归因 T14。

---

### C. `DebtDue.test_c3`

**涉及 finding：**

- `DRW-0057/T05/C-19`
- `DRW-0057/T08/C-32`

**证据：**

- 测试由 `git blame` 追到 `11e531f9`，时间为 `2026-11-22 02:49:11 +08:00`，不是 T03/T14 新建。
- 当前断言在 `tests/test_gate_decoupling.py:751-798`：
  - `:784-786` 要求 closure check 返回 2 和 `E_ARCH_MODULE_UNMAPPED`；
  - `:795-798` 再验证删除未转正源码后返回 0。
- 当前生产检查点在 `src/codist/closure.py:783-795`，其中 `:793` 仍声明 `allow_planned_on_disk=False`。
- `src/codist/arch_model.py:85-98` 仍把未映射落盘模块判为 `E_ARCH_MODULE_UNMAPPED`。
- `run/m11/append_status_close_survey.py:20-22` 记录实际症状：期望退出 2，实际退出 0。
- T03 r3 的工作树修改时间：
  - `src/codist/closure_debt.py`：`2026-12-01 16:50:02 -05:00`
  - `tests/test_gate_decoupling.py`：`2026-12-01 02:04:40 -05:00`
- `dispatch/DRW-0057/T03/astra-r3.md:5` 已记录 T03 r3 曾越界修改 `src/codist/closure.py`，而 T03 r3 的工作范围改变了收口债务判定面。

**根因裁定：**

这是 T03 r3 之后产生的消费者/判定面漂移，不是隔离门问题，也不是 T14 引入。

**施工改法：**

不得直接把 `tests/test_gate_decoupling.py:785` 的期望从 2 改成 0；那会删除原有“closure 不能放过未映射落盘模块”的负例。

应新开 repair：

1. 先恢复/固定 closure 的 ARCH 完备性判定：
   - 检查 `src/codist/closure.py:783-795`；
   - 保证已注册 ARCH 快照仍调用 `arch_model.check_completeness(..., allow_planned_on_disk=False)`；
   - 保证结果进入 `findings`，而不是只由 `closure_debt` 消费。
2. `tests/test_gate_decoupling.py:784-786` 保持不变。
3. 若 T03 新增 `closure_debt` 作为独立前置，则另加独立 `tests/test_m10_debt.py` 断言，不替代旧 closure 负例。
4. T05/C-19 与 T08/C-32 的证据命令仍保持原命令；修复后重新验收，不改 PRD/AC。

预算：

- `src/codist/closure.py`：预计 8–20 行；若当前路径只是接线漂移，可能仅 3–8 行；
- `tests/test_gate_decoupling.py`：不改既有断言，最多增加 10–20 行接缝测试；
- `tests/test_m10_debt.py`：若补独立前置测试，约 15–25 行。

**时间判断：**

- 该测试本身早于 T03/T14；
- 当前红因 T03 r3 改变收口判定面而出现；
- T14 不是起因，T14 之后也没有足够证据证明它被重新跑绿。

---

## 4. 任务拆分与顺序

### Task 1：收口证据边界修复

- **kind**：`fix-only`
- **写集**：
  - `src/codist/closure.py`
  - `tests/test_m10_runtime.py` 或新增 `tests/test_closure_evidence_boundary.py`
- **改动预算**：生产 6–12 行，测试 15–25 行
- **依赖**：无
- **覆盖**：全部 41 条 `E_TEST_ISOLATION`；重点 AC-222/c2、DRW-0057/C-07
- **要点**：只跳过 close-evidence 的 unittest bootstrap；普通 `_run_command` 隔离行为不变。
- **图纸动作**：新开 `DRW-0057` repair task，`drawing amend --reason repair`。

### Task 2：staged 只读 Git 视图

- **kind**：`fix-only`
- **写集**：
  - `src/codist/closure.py`
  - `tests/test_m10_debt.py`
- **改动预算**：生产 20–40 行，测试 10–20 行
- **依赖**：Task 1
- **覆盖**：DRW-0057/T03/C-10..C-13、AC-223/c1..c4
- **要点**：只复制冻结对象所需 Git 视图；禁止 refs/index/replace 写入；设置 `GIT_OPTIONAL_LOCKS=0`。
- **图纸动作**：新开 repair task，`drawing amend --reason repair`。
- **不能并入 T04**：T04 的写集是 AC-224、C-40/C-41 和教学交付；Git 视图属于 closure/T03 证据链。

### Task 3：preflight 诊断文案

- **kind**：`fix-only`
- **写集**：
  - `src/codist/doctor.py`
  - 可选 `tests/test_m10_preflight.py`
- **改动预算**：3–8 行生产，测试不超过 10 行
- **依赖**：无，可与 Task 1 并行
- **覆盖**：AC-218/c1、DRW-0048/T04/C-01、DRW-0054/T02/C-02
- **图纸动作**：`DRW-0048`/`DRW-0054` 各开 repair；不要把它塞进 T04 的 AC-224 施工。

### Task 4：历史 digest 幂等

- **kind**：`fix-only`
- **写集**：
  - `src/codist/closure.py`
  - `tests/test_m10_runtime.py`
- **改动预算**：生产 2–5 行，测试 5–15 行
- **依赖**：无，可与 Task 1 并行
- **覆盖**：AC-222/c1、DRW-0057/T02/C-06
- **图纸动作**：`DRW-0057` 新开 repair task。

### Task 5：恢复 closure ARCH 负例接缝

- **kind**：`repair`
- **写集**：
  - 首选 `src/codist/closure.py`
  - `tests/test_gate_decoupling.py` 只允许增加接缝测试，不改 `:784-786` 既有断言
  - 如需独立债务前置测试，再写 `tests/test_m10_debt.py`
- **改动预算**：生产 8–20 行；测试 10–30 行
- **依赖**：先读取 T03 r3 的最终收据，确认当前判定面；不得直接改测试期望
- **覆盖**：DRW-0057/T05/C-19、T08/C-32
- **图纸动作**：`DRW-0057` `drawing amend --reason repair`。
- **施工顺序**：Task 1 → Task 2；Task 3/4 可并行；Task 5 在 T03 r3 repair 定界后执行；最后才重跑 M10A closure check。

### T04 应承接的内容

只把以下内容并入当前 T04：

- AC-224/c1..c4；
- DRW-0057/T04/C-14..C-17；
- C-40/C-41；
- `docs/teaching/M10A.json`。

不要把以下内容塞进 T04：

- 隔离 bootstrap；
- staged Git 视图；
- preflight 文案；
- digest 幂等；
- T05/T08 的 `test_gate_decoupling` 兼容修复。

---

## 5. 三个最大风险与早期信号

1. **路线 A 误把真实工作树也放行**
   - 早期信号：`test_test_isolation_gate` 仍然绿，但 evidence 命令的 cwd 不是 staged；或 `closure.py:1079-1081` 没有触发漂移保护。
   - 防线：增加测试断言真实 root 的 `ledger/`、`drawings/` 未被命令访问；只给 `_run_evidence` 设置 `close_evidence=True`。

2. **Git 视图不是冻结对象，而是当前工作树/当前 HEAD**
   - 早期信号：C-10..C-13 在 staged 中出现 `fatal: not a git repository`、`unknown revision`，或冻结对象内容随当前 HEAD 变化。
   - 防线：固定 `FROZEN_REV`，只读对象视图；保留 `--no-replace-objects`；加缺对象负例，禁止回退到 live 表。

3. **只修了测试表面，未修生产接缝**
   - 早期信号：C-01/C-06/C-19 单测退出 0，但下一次 `closure check` 仍出现相同的 `E_TEST_ISOLATION` 或 17 个退出 1；或者把 `test_c3` 期望改成 0 后，`E_ARCH_MODULE_UNMAPPED` 负例消失。
   - 防线：每个 repair 必须同时保留原负例、正例和 closure 真实命令；最终以 `run/m11/close-check-m10a-1.log` 的 41/17 分类归零为验收，不以单测数量代替收口证据。