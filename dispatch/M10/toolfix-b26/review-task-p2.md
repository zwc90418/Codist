# B26 P2 加固独立复审

你是独立只读 reviewer。只读评审，不改仓库，不跑测试套件，不写 Git。

## 输入

- r2 评审：`dispatch/M10/toolfix-b26/astra-r2.md`
- P2 合同：`dispatch/M10/toolfix-b26/prompt-p2.md`
- P2 回执：`dispatch/M10/toolfix-b26/implementation-p2.md`
- 代码：`src/codist/supervisor_bundle.py`
- 测试：`tests/test_supervisor_bundle.py`
- 证据：`dispatch/M10/toolfix-b26/run/29-*` 至 `run/34-*`

## 必查

1. 未跟踪枚举是否从仓库根传入 `-- .`，并对 `EXCLUDED_TOP_DIRS` 每个目录与当前任务 `review-runs` 加 `:(exclude)` pathspec。
2. 是否仍保留运行时 `_is_excluded` 过滤，以及对其余 stderr 的拒绝。
3. indexed 枚举是否不受影响；tracked 元数据仍被运行时排除；嵌套 `src/ledger` 等合法路径是否仍纳入。
4. 有 task / 无 task 两种 argv 是否都有回归。
5. r1/r2 的 candidate limit、消失候选、`__pycache__`、stderr 拒绝回归是否仍保留。
6. 源文件是否 ≤400 行；真实仓库 baseline 是否成功、`.tmp` 为 0、stderr 为 0。

## 输出

写 `dispatch/M10/toolfix-b26/astra-r3.md`，首行 `PASS` 或 `FAIL`，列 P0/P1/P2/P3。每条 finding 给 `file:line`、理由与最小修法。
