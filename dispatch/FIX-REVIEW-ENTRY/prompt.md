# FIX-REVIEW-ENTRY：冷启动评审固定由督导在沙箱外发起

你是本仓施工 worker。只新增一个督导侧评审入口脚本、测试和一条派工模板说明；
不跑冷启动、不改图纸、不写 Git。修完写 `dispatch/FIX-REVIEW-ENTRY/report.md` 与
`receipt.md`，停下等 astra 复审。

## 事实（可复核）

- `docs/HANDOFF-C10.md:152` 已写明：“worker 里嵌套 `codex exec` 一定失败：Access denied
  (os error 5)，因为沙箱不允许它再起子进程。所以评审永远由你在外层发。”
- RUN10B 的 worker 仍被要求自评审，两轮都失败（`codex.ps1` 执行策略、`codex.cmd`
  `arg0` 临时目录 / app-server `os error 5`）；替代代理收不到任务正文。
- 结果：注册成功但没有任何有效评审、placeholder 债未核销；督导只能事后补 astra。
- 操作员要求修这个入口，并单独 astra 复审。

## 目标

把“冷启动评审”从 worker 的内层 codex 改成**督导在沙箱外运行的固定入口**：
一个脚本、一条模板说明；worker 不再被要求自评审。

## 合同

### 1. 新增 `scripts/review_sandbox.py`

只做“在沙箱外对一个沙箱跑只读 codex 评审”，不解析评审内容、不写账本、不改进图纸。

CLI：

```text
py scripts/review_sandbox.py --root E:\codist_run10b --prompt dispatch/RUN10B/review-task-post.md --out dispatch/RUN10B/codex-post.md --add-dir dispatch/RUN10B [--model gpt-6.2-astra] [--dry-run]
```

行为：

- `--root` 必须存在且是目录；`--prompt` 必须是存在的文件；`--out` 的父目录必须存在或是可创建。
- 构造 argv（顺序固定）：
  `codex exec -m <model> -c model_reasoning_effort=high -s read-only --skip-git-repo-check -C <root> [--add-dir <dir> ...] -o <out> -`
- 用 `subprocess.run(argv, input=prompt_bytes, check=False)` 执行，stdin 传 prompt 原文；
  返回 codex 的退出码。不要 `shell=True`。
- `--dry-run` 只打印 argv（每项一行或 JSON），退出 0，不执行。
- `--model` 默认 `gpt-6.2-astra`；`--add-dir` 可重复。
- 错误输入打印 `E_INPUT: ...` 到 stderr，退出 2。
- 不读取 `$DSH_HOME` 凭据、不写 cookie、不复制 auth。

测试里只测 `build_argv` / `validate`，不真的启动 codex。

### 2. 测试 `tests/test_review_sandbox.py`

用 `importlib` 按路径加载 `scripts/review_sandbox.py`（它不是包），至少覆盖：

1. argv 顺序：`codex exec -m ... -c ... -s read-only --skip-git-repo-check -C <root>`
   在前，`--add-dir` 按给定顺序，`-o <out> -` 在最后；
2. 多个 `--add-dir` 都出现；
3. root 不存在 / prompt 不存在时 `validate` 抛 `ValueError` 或返回错误；
4. `--dry-run` 不调用 `subprocess.run`（用 mock）。

### 3. 文档 `docs/DISPATCH-TEMPLATE.md`

在“硬规矩”前或“派发与提交合同”末尾加一条：

> **冷启动/沙箱评审**：worker 不调用 `codex exec` 自评审（内层沙箱会 `os error 5`）。
> 督导用 `py scripts/review_sandbox.py --root <沙箱> --prompt <review-task.md> --out <codex-r1.md> --add-dir <dispatch>` 在沙箱外发起只读评审；评审报告落盘后，worker 才注册/收口。

不改章节标题层级，不加空 `##`。

### 4. 验证（证据落 `dispatch/FIX-REVIEW-ENTRY/run/`）

1. `py -m unittest tests.test_review_sandbox -v` → `01-review-entry.out`
2. `py scripts/review_sandbox.py --help` → `02-help.out`
3. `py scripts/review_sandbox.py --root <临时空目录> --prompt <本 prompt> --out <临时 out> --dry-run`
   → `03-dry-run.out`（写出完整 argv，不执行）
4. `py -m codist.doctor --skills` → `04-doctor-skills.out`（证明没碰 skill）

`py` 不可用时用 Python 3.12，`PYTHONPATH=src`，收据写明。

## 边界

只改 `scripts/review_sandbox.py`、`tests/test_review_sandbox.py`、
`docs/DISPATCH-TEMPLATE.md`、`dispatch/FIX-REVIEW-ENTRY/**`；
不改 `src/codist/`、`skills/`、图纸、ledger、RUN10B 产物；不写 Git；不跑实验；
不发起评审；不嵌套 codex。

## 报告与收据

- `report.md`：首行 `STATUS: done`；≤1 屏；写清脚本职责、argv 形状、4 条命令退出码、
  没有做的事（不解析评审内容、不写账本）。
- `receipt.md`：逐条命令 + 退出码 + 行号。
