# B26 独立评审：Git ignore 语义的受审清单扫描

你是独立只读 reviewer。只读评审，不改仓库，不跑测试套件，不写 Git。

## 评审输入

- 设计：`dispatch/M10/toolfix-b26/design.md`
- 派工合同：`dispatch/M10/toolfix-b26/prompt.md`
- worker 交付：`dispatch/M10/toolfix-b26/implementation.md`
- 代码：`src/codist/supervisor_bundle.py`
- 测试：`tests/test_supervisor_bundle.py`
- 证据：`dispatch/M10/toolfix-b26/run/`

## 重点判据

1. Git 模式是否只枚举「tracked + untracked 且未被 `--exclude-standard` 排除」的候选；是否还有全量 `os.walk` 漏网。
2. tracked 文件即使命中 `.gitignore` 是否仍进入 baseline；未跟踪源码是否仍进入 baseline/changed。
3. `.tmp`、缓存、虚拟环境、`node_modules`、构建产物等是否由目标项目自己的 Git ignore 规则决定，而不是 codist 硬编码。
4. 非 Git 回退是否保持原行为；codist 元数据排除是否仍有效。
5. fail-closed 是否保持：候选不可读、符号链接、非法 Git mode、文件数/字节超限不得静默跳过。
6. 原 `os.walk` 不可读目录测试改为候选不可读后，断言强度是否保持；有没有删测试或弱化判据。
7. `supervisor_bundle.py` 是否 ≤400 行；是否只改合同允许的两个文件。
8. 是否引入性能退化的明显风险（例如每个文件一次 Git 进程、无界 stdout、排序/候选集失控）。

## 输出

写 `dispatch/M10/toolfix-b26/astra-r1.md`，首行给 `PASS` 或 `FAIL`，然后逐条列 P0/P1/P2/P3；没有问题的维度写“无”。每条 finding 必须给 `file:line`、可复现理由与最小修法。不要只复述 worker 结论。
