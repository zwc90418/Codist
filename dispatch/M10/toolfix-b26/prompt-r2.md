# B26 R2：修复 astra-r1 的 3 条 P1 与 1 条 P2

你是本仓施工 worker。继续 B26 修复，范围仍仅限：

- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- 证据只写 `dispatch/M10/toolfix-b26/`

不碰 `prd/ arch/ drawings/ ledger/ reviews/ .codist/`，不写 Git，不跑全仓套件，不起督导，不自评审。

## 必读

- `dispatch/M10/toolfix-b26/astra-r1.md`（独立评审，FAIL）
- `dispatch/M10/toolfix-b26/design.md`
- 当前代码与测试

## 必须修复

### P1-1：Git 退出 0 但有读取告警时仍可能接受不完整清单

评审在当前仓只读执行 `git ls-files --others --exclude-standard -z` 时观察到：不可读目录产生 stderr 告警，但 Git 退出码仍为 0；现有 `_git` 成功路径丢弃 stderr。

要求：

- 未跟踪文件枚举必须拒绝任何 stderr 诊断（即使 exit 0）；错误要带 `/worktree` 或 `/artifact` 路径与有限长度的脱敏摘要。
- 不要全局改变所有 Git 命令对 stderr 的策略，避免把无害告警扩散到其他路径；只收紧未跟踪枚举。
- 增加回归：模拟或真实构造“exit 0 + stderr 告警”，断言 baseline 拒绝、不发布清单、评审调用为 0。

### P1-2：Git 路径不得硬编码排除 `__pycache__`

当前 `_is_excluded` 对所有模式排除包含 `__pycache__` 的路径，导致 tracked 文件也会被隐藏。

要求：

- Git 模式只额外排除 codist 元数据（`.git/.codist/ledger/reviews/run`）与任务协议文件；不得排除 `__pycache__`。
- `__pycache__` 排除只保留在非 Git 回退。
- 增加断言：tracked `src/__pycache__/keep.py` 进入 baseline；无 ignore 规则时未跟踪 `src/__pycache__/new.py` 也进入 baseline。

### P1-3：已枚举候选在检查时消失必须拒绝

当前 Git 枚举到路径后，如果 `_inspect_file` 因 `FileNotFoundError` 返回 `(None, 0)`，扫描层会静默跳过。

要求：

- Git 扫描层对已枚举但无法取得的候选直接拒绝本次快照；不要改变 `_inspect_file` 给其他调用方的可选文件语义。
- 增加 baseline 捕获时候选消失的回归，断言 `E_FIELD_OUT_OF_RANGE` 或等价 fail-closed 错误，且不产生可用 baseline。

### P2：文件数上限必须在构造/排序完整候选集之前生效

当前先拆分全部名字、构造集合并排序，再到第 200,001 个候选时拒绝。

要求：

- 逐条解析 NUL 分隔记录；候选并集超过 `MAX_SCAN_FILES` 时立即拒绝，只对限额内集合排序。
- 增加小限额回归，断言超限时 `_inspect_file` 尚未被调用。

## 约束

- `src/codist/supervisor_bundle.py` ≤400 行；优先等价替换，不压行删注释。
- 保持非 Git 回退、codist 元数据排除、符号链接、非法 mode、单文件/累计字节上限的 fail-closed 语义。
- 不删测试、不弱化既有断言。

## 证据

```bat
set PYTHONPATH=src
python -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b26/run/20-unittest-bundle-r2.out 2>&1
python -m unittest tests.test_supervisor_bundle_state -v > dispatch/M10/toolfix-b26/run/21-unittest-bundle-state-r2.out 2>&1
python -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines()))" > dispatch/M10/toolfix-b26/run/22-line-count-r2.out 2>&1
git diff --check -- src/codist/supervisor_bundle.py tests/test_supervisor_bundle.py > dispatch/M10/toolfix-b26/run/23-diff-check-r2.out 2>&1
```

写 `dispatch/M10/toolfix-b26/implementation-r2.md`：首行 `STATUS: done` 或 `STATUS: blocked`，逐条对应 P1-1/P1-2/P1-3/P2，给实现 `file:line`、测试名、退出码与输出路径。不要创建 `report.md`。
