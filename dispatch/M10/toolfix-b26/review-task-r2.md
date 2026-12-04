# B26 R2 独立复审

你是独立只读 reviewer。只读评审，不改仓库，不跑测试套件，不写 Git。

## 输入

- r1 评审：`dispatch/M10/toolfix-b26/astra-r1.md`
- R2 合同：`dispatch/M10/toolfix-b26/prompt-r2.md`
- R2 回执：`dispatch/M10/toolfix-b26/implementation-r2.md`
- 代码：`src/codist/supervisor_bundle.py`
- 测试：`tests/test_supervisor_bundle.py`
- 证据：`dispatch/M10/toolfix-b26/run/19-*` 至 `run/24-*`

## 必查 r1 四条

1. **P1-1**：未跟踪枚举是否拒绝 exit 0 + stderr 告警；是否只收紧未跟踪枚举而没有误伤 indexed 命令；错误是否脱敏且有界。
2. **P1-2**：Git 模式是否不再硬编码排除 `__pycache__`；tracked 与 untracked 的 `__pycache__` 路径是否都按项目 Git 规则进入 baseline/changed；非 Git 回退是否仍排除。
3. **P1-3**：Git 已枚举候选在检查时消失是否拒绝；其他调用方的可选文件语义是否未被改变。
4. **P2**：候选数上限是否在排序和 `_inspect_file` 前生效；tracked 单独超限与加入 untracked 后超限是否都有回归。

## 同时检查 R2 引入的新风险

- `_git_candidates` 的 NUL 解析、tracked/untracked 去重与优先级是否正确。
- `_is_excluded` 的 `git_mode` 参数是否在所有调用点一致，尤其 `_extract_snapshot`。
- `_task_lock` 内联与 `ensure_host_review_hook` 改 def 是否保持原语义。
- 非 Git `_walk_files` 剪枝、链接检查、onerror fail-closed 是否保持。
- 源文件是否 ≤400 行；是否只改合同允许的两个文件。
- 真实仓库 baseline 证据 `run/24-real-baseline-r2.out` 是否显示无 `.tmp`、无 stderr 阻断且耗时合理。

## 输出

写 `dispatch/M10/toolfix-b26/astra-r2.md`，首行 `PASS` 或 `FAIL`，逐条列 P0/P1/P2/P3；没有问题的维度写“无”。每条 finding 给 `file:line`、可复现理由与最小修法。不要只复述 worker 结论。
