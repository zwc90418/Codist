# B26 修复设计：让受审清单扫描尊重目标项目的忽略规则

## 1. 结论

**不要把 `.tmp` 硬编码进 `EXCLUDED_TOP_DIRS`。** 本仓 `.tmp/` 只是 Git 忽略规则的一个实例；真正产品化的修法是：

- **Git 工作树模式**：只枚举「已跟踪文件 + 未被 `.gitignore` / `.git/info/exclude` / 全局 ignores 忽略的未跟踪文件」。目标项目自己决定哪些目录不进入受审清单。
- **非 Git 回退模式**：保留现有 codist 元数据排除与 `__pycache__` 排除，不引入本仓特有的 `.tmp`、缓存名或构建目录名。
- codist 自身的 `.git/`、`.codist/`、`ledger/`、`reviews/`、`run/` 仍属工具运行期元数据，继续排除。

这样 `.tmp`、`.pytest_cache`、`.ruff_cache`、`.venv`、`node_modules`、`dist`、`build`、`*.egg-info` 等是否排除，由目标项目自己的 Git 忽略规则决定，不是 codist 替项目猜一份固定名单。

## 2. 现状与根因

- `src/codist/supervisor_bundle.py:104-124` 的 `_scan_worktree` 在 Git 模式下虽然读取了 tracked 文件，但仍然 `os.walk` 整个工作树，把所有未跟踪目录都走一遍。
- 本仓 `.tmp/codist-t10-clean-*/repo/.tmp/...` 是被 `.gitignore` 忽略的递归副本，却仍进入扫描，最终路径深 200 层、扫描 55,662 文件。
- 现有 `EXCLUDED_TOP_DIRS` 只含 `.git/.codist/ledger/reviews/run`，没有利用 Git 已有的 ignore 语义。

## 3. 推荐实现

仅改两个文件：

1. `src/codist/supervisor_bundle.py`
   - 保留 `_git_tracked` 对 tracked 文件模式的支持与拒绝。
   - 新增受限的 untracked 枚举：`git ls-files --others --exclude-standard -z`，沿用现有 `_git` 的 15s 超时、32MiB stdout 上限与错误分类。
   - Git 模式候选集 = `tracked.keys() ∪ untracked_non_excluded`；按路径排序后逐个 `_inspect_file`。
   - 不再对 Git 工作树做全量 `os.walk`。
   - 非 Git 模式继续走现有 `os.walk` 回退。
   - 继续保持 fail-closed：候选文件不可读、符号链接、非法 Git mode、文件数/字节超限都拒绝；不静默跳过。
2. `tests/test_supervisor_bundle.py`
   - 在 Git 回退用例中增加 `.gitignore`，覆盖 `.tmp/`、`.pytest_cache/`、`.venv/`、`node_modules/`、`dist/`、`build/`、`*.egg-info/` 等不同类别；创建深层忽略文件，断言 baseline 不含这些路径。
   - 同时保留未跟踪源码文件进入 baseline/changed 的断言，证明不是“只看 tracked”。
   - 增加「已跟踪文件即使命中 ignore 仍进入 baseline」断言，证明 tracked 不被 ignore 隐藏。
   - 原 `os.walk` 注入不可读目录的用例改为对真实候选路径注入不可读，保持 fail-closed 断言强度。
   - 跑 `tests.test_supervisor_bundle` 全套；不跑全仓套件。

## 4. 明确不做

- 不新增配置 schema、不新增模块、不改 PRD/ARCH/图纸/账本。
- 不硬编码 `.tmp` 或一串语言/框架缓存目录。
- 不放宽受保护路径、扫描上限、符号链接或文件类型校验。
- 不把非 Git 回退改成“猜测所有临时目录”。

## 5. 验收

- `src/codist/supervisor_bundle.py` ≤400 行。
- 新回归证明：Git 忽略目录不扫描；未跟踪源码仍扫描；tracked 不被 ignore 隐藏；候选读取失败仍拒绝。
- `tests.test_supervisor_bundle` 全绿。
- `git diff --check` 通过；只改上述两个文件。

## 6. 派工方式

官方督导当前不能启动（B26 未修），而修复 B26 本身又要经过已损坏的派工链，符合 `docs/roles/SUPERVISOR.md` §3 的降级条件。使用 codex `gpt-6.2-sol/high` 独立手工 worker；评审仍按操作员要求由 codex `gpt-6.2-astra/high` 优先。降级原因、开始时刻、提示词 SHA-256 与恢复条件记入 `dispatch/M10/status.md`。
