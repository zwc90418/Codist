# B26 P2 加固：Git 枚举前排除 codist 元数据与任务 review-runs

你是本仓施工 worker。继续 B26，范围仍仅限：

- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- 证据只写 `dispatch/M10/toolfix-b26/`

不碰 `prd/ arch/ drawings/ ledger/ reviews/ .codist/`，不写 Git，不跑全仓套件，不起督导，不自评审。

## 必读

- `dispatch/M10/toolfix-b26/astra-r2.md`（PASS，但有一条 P2）
- 当前代码与测试

## 只修这一条 P2

当前未跟踪枚举命令：

```text
git ls-files -z --others --exclude-standard
```

会在任何路径过滤之前遍历整个工作树；如果未被项目 ignore 的 `ledger/`、`run/`、`.codist/`、`reviews/` 或当前任务 `dispatch/<task>/review-runs/` 不可读，Git 可能 exit 0 + stderr，导致 baseline 被拒绝。

要求：

1. 未跟踪枚举命令增加根锚定 Git pathspec：
   - 正向 `.`；
   - 对 `EXCLUDED_TOP_DIRS` 的每个目录加 `:(exclude)<dir>`；
   - 若有 task，再加 `:(exclude)dispatch/<task>/review-runs`。
2. 仍保留对其余 stderr 的拒绝；indexed 枚举策略不变。
3. `_is_excluded` 的运行时过滤继续保留，不能只依赖 pathspec。
4. 增加回归，断言未跟踪枚举 argv 包含全部元数据 exclude 与当前任务 review-runs exclude；同时保留 r2 的“范围内 stderr 仍拒绝”回归。
5. 真实仓库 baseline 复跑仍需成功、`.tmp` 条目为 0、无 stderr 阻断。

## 约束

- `src/codist/supervisor_bundle.py` ≤400 行；优先等价替换，不压行删注释。
- 不改其他语义，不删测试，不弱化 r1/r2 回归。

## 证据

```bat
set PYTHONPATH=src
python -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b26/run/30-unittest-bundle-p2.out 2>&1
python -m unittest tests.test_supervisor_bundle_state -v > dispatch/M10/toolfix-b26/run/31-unittest-bundle-state-p2.out 2>&1
python -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines()))" > dispatch/M10/toolfix-b26/run/32-line-count-p2.out 2>&1
git diff --check -- src/codist/supervisor_bundle.py tests/test_supervisor_bundle.py > dispatch/M10/toolfix-b26/run/33-diff-check-p2.out 2>&1
```

写 `dispatch/M10/toolfix-b26/implementation-p2.md`：首行 `STATUS: done` 或 `STATUS: blocked`，给实现 `file:line`、测试名、退出码与输出路径。不要创建 `report.md`。
