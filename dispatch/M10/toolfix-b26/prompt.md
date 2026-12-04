# B26：受审清单扫描尊重目标项目 Git ignore 规则

你是本仓施工 worker。本班只修 B26，范围仅限：

- `src/codist/supervisor_bundle.py`
- `tests/test_supervisor_bundle.py`
- 证据与说明只写 `dispatch/M10/toolfix-b26/`

不碰 `prd/ arch/ drawings/ ledger/ reviews/ .codist/`，不写 Git，不跑全仓套件，不起督导进程，不调用 codex/agy 自评审。

## 事实

- `src/codist/supervisor_bundle.py:104-124` 的 `_scan_worktree` 在 Git 模式下仍 `os.walk` 整个工作树，只额外读取 tracked 模式；被 `.gitignore` 忽略的未跟踪目录也会进入扫描。
- 2026-12-04 官方督导因此扫进 `.tmp/codist-t10-clean-*/repo/.tmp/...` 递归副本，路径深 200 层、扫 55,662 文件，82 分钟单核空转。
- 目标项目可能使用 `.tmp`、`.pytest_cache`、`.ruff_cache`、`.venv`、`node_modules`、`dist`、`build`、`*.egg-info` 等任意目录；codist 不能替项目硬编码一份固定排除名单。
- 详细设计见 `dispatch/M10/toolfix-b26/design.md`。

## 要做的事

1. 修改 `_scan_worktree` 的 Git 模式：
   - 保留 `_git_tracked`，tracked 文件必须继续进入 baseline，即使它命中 `.gitignore`。
   - 用现有 `_git` 执行 `git ls-files --others --exclude-standard -z` 枚举未跟踪且未被目标项目 Git ignore 规则排除的文件。
   - Git 模式候选集 = tracked ∪ untracked_non_excluded；排序后逐个 `_inspect_file`。
   - 不再对 Git 工作树做全量 `os.walk`。
   - 非 Git 回退模式保留现有 `os.walk` 与 codist 元数据排除，不新增本仓特有目录名。
2. 保持所有 fail-closed 判据：
   - 候选文件不可读、符号链接、非法 Git mode、文件数/字节超限仍必须拒绝。
   - 不得静默跳过候选错误。
   - `MAX_SCAN_FILES`、`MAX_TOTAL_BYTES`、`MAX_FILE_BYTES` 语义不变。
3. 修改/新增离线测试：
   - Git 仓库中创建 `.gitignore`，覆盖 `.tmp/`、`.pytest_cache/`、`.venv/`、`node_modules/`、`dist/`、`build/`、`*.egg-info/` 等不同类别；创建深层忽略文件，断言 baseline 不含这些路径。
   - 未跟踪源码文件仍进入 baseline/changed。
   - 已跟踪文件即使命中 ignore 仍进入 baseline。
   - 原 `os.walk` 注入不可读目录的用例，改为对真实候选路径注入不可读，保持 fail-closed 断言强度；不要删除或弱化原测试意图。
4. 保持 `src/codist/supervisor_bundle.py` ≤400 行；不要压行删注释，优先用现有紧凑风格做等价替换。

## 证据命令

在仓库根执行，保留原始输出：

```bat
set PYTHONPATH=src
python -m unittest tests.test_supervisor_bundle -v > dispatch/M10/toolfix-b26/run/01-unittest-bundle.out 2>&1
python -m unittest tests.test_supervisor_bundle_state -v > dispatch/M10/toolfix-b26/run/02-unittest-bundle-state.out 2>&1
python -c "from pathlib import Path; print(len(Path('src/codist/supervisor_bundle.py').read_text(encoding='utf-8').splitlines()))" > dispatch/M10/toolfix-b26/run/03-line-count.out 2>&1
```

只跑上述套件，不跑 `unittest discover` 全仓。所有命令退出码与原始输出写入 `dispatch/M10/toolfix-b26/implementation.md`。

## 交付

写 `dispatch/M10/toolfix-b26/implementation.md`，包含：

- 首行 `STATUS: done` 或 `STATUS: blocked`；
- 改动文件与关键 `file:line`；
- 每个证据命令、退出码、输出路径；
- 为什么该设计不是本仓特有的固定排除名单；
- 明确没碰的目录与“没写 Git”。

**不要创建 `report.md`，不要自评审。** 督导随后会用 codex `gpt-6.2-astra/high` 独立评审；评审落盘后才会安排写正式 report。
