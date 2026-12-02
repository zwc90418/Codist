你是本仓的独立调查 worker（只读）。任务是给督导一份**可直接执行的设计裁定**：M10A 收口时 `closure check` 报 63 个缺口，其中 41 个是 `E_TEST_ISOLATION`、17 个「实际退出 1」、4 个 `E_AC_UNREACHABLE`（后者是 T04/AC-224 还没施工，不用管）。请只诊断前两类。

## 已核事实（可直接用，不要重复验证）

- `run/m11/close-check-m10a-1.log` 是 `py -X utf8 -m codist.closure check --milestone M10A --root .` 的完整输出：`缺口 63`，分类见上。
- 我实测复现：`closure._run_command(...)` 跑 `{python} -m unittest <target>` 时，`test_isolation.command()` 会把命令包成隔离 bootstrap（`src/codist/test_isolation.py`），其 `guarded_popen` **只允许 `[sys.executable, ...]` 子进程**，任何 `git` 等非 Python 子进程被 `deny("only argument-vector Python subprocesses are supported")`；`_install()` 还把每个 root 的 `ledger/`、`drawings/` 目录下任何 `open/listdir/scandir/chdir/rename/...` 都 deny。
  实测样例：`py -I -B -X utf8 src/codist/test_isolation.py "" F:\codist -- -m unittest tests.test_m10_debt.DebtClearance.test_prd_check_green_at_close` → exit 42，stderr `E_TEST_ISOLATION: only argument-vector Python subprocesses are supported`（该用例内部要跑 `git --no-replace-objects show` 读冻结锚）。
- `closure._collect` 把工作树复制到临时目录后在那里跑证据（`_collect_fixed(staged, ...)`），而 `ledger_store._waiver_tree` 的 `EXCLUDED_DIRS` 含 `.git` —— **staged 副本没有 `.git`**，任何依赖 git 的用例在关图收口路径里必然失败。
- `test_gate_decoupling.DebtDue.test_c3` **standalone 也红**（`AssertionError: 0 != 2`），该用例被 T05/C-19 与 T08/C-32 用作证据；T03 r3 与 T14 之后没人再跑它。
- 其余「退出 1」的证据命令：
  - `tests.test_m10_preflight.Preflight.test_preflight_reports_each_item`（DRW-0048/T04/C-01 与 DRW-0054/T02/C-02 共用）
  - `tests.test_m10_runtime.RuntimeDefects.test_digest_reproducible`（DRW-0057/T02/C-06，同时是 AC-222/c1 的证据）
  - 另有 AC-218/c1 走同一条 preflight 用例。
- 相关契约：AC-222/c2 = "测试不得读 ledger 与 drawings 正本，隔离门拦住状态依赖用例"；AC-211（REQ-185）提供 `evidence.waived` 永久豁免（需独立性质评审 + 操作员授权 + 宿主复跑 + 哈希绑定）；AC-214（REQ-188）提供 `finding.adjudicated@2`（只对**门禁误报**）。四禁区不许碰：不改 PRD/AC、不删改 ADR/层级/技术选型、不收窄范围/豁免 P2/改 REQ-39 上限、不二次 argue。

## 你要回答的（结论先行，每条给文件行号与可执行改法）

1. **隔离门该不该作用在收口证据上？** 读 `closure._run_command`/`_run_evidence`/`_collect_fixed` 与 `test_isolation.command`，判断当前实现是"有意"还是"接线遗漏"；给出三条路线的**事实代价**（各要改哪些文件、约多少行、会不会削弱 AC-222/c2、会不会让 `closure check` 与 `drawing check` 的证据语义打架）：
   - 路线 A：收口证据不套隔离 bootstrap（改动在 `closure.py`，但要写清"AC-222/c2 的隔离门仍由测试自证"如何成立）；
   - 路线 B：隔离门放行"只读 git + staged 副本内的 ledger/drawings 读"（改 `test_isolation.py`，要写清哪些 deny 必须保留）；
   - 路线 C：对这批 finding 走 `evidence.waived`（要写清 41 条是否可作为"纪律缺证"一次性豁免、需要什么形态的独立性质评审与授权、会不会违四禁区）。
   推荐一条，并说明**为什么另外两条不该选**。
2. **staged 副本没有 `.git`**：列出因它而必红的证据命令（用 `run/m11/close-check-m10a-1.log` 的 case 名反查命令即可，不必全跑），给出最省的办法（复制 `.git`？证据命令改用冻结对象路径？在 staged 里生成只读 git 视图？），并说明每种办法对"输入身份=树快照"与 `E_HEAD_MISMATCH` 的影响。
3. **7 条「退出 1」**：逐个给根因（`test_m10_preflight.Preflight.test_preflight_reports_each_item`、`test_m10_runtime.RuntimeDefects.test_digest_reproducible`、`test_gate_decoupling.DebtDue.test_c3`，以及它们各自从哪次受理后开始红：T03 r3？T14？更早？）。**必须给出证据**（`git log` 只读、文件 mtime、测试断言原文、相关实现行号），不要猜。
4. **任务拆分**：每条修复各自应该是一个什么任务（kind、写集、行数预算、依赖、要覆盖哪些 C-id），以及**施工顺序**；哪些必须并进 T04（它还没开工），哪些要新开 repair/fix-only 任务并走 `drawing amend --reason repair`。
5. **风险**：最可能让 M10A 收口再次失败的 3 件事与早期信号。

## 约束

- **只读**：不改文件、不跑会写盘的命令；可以跑**只读**的 `unittest` 到 stdout（不写仓库），可以 `grep`/`read`/`git log`/`git show`。**不要**跑 `closure`/`drawing`/`milestones` 的写命令，也不要跑 `test_isolation` 之外的收口命令。
- 报告不要写盘：把完整报告作为**最终回答正文**输出，督导会用 `-o` 落到 `dispatch/DRW-0057/T17/investigation.md`。
- 每条裁定都要"哪个文件、哪一行、改成什么、多少行"，不要写"建议考虑"。
