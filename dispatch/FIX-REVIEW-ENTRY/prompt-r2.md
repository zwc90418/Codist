# FIX-REVIEW-ENTRY r2：脚本必须能在 Windows 启动 codex

只改 `scripts/review_sandbox.py` 与 `tests/test_review_sandbox.py`；不改文档、不跑实验、
不写 Git。改完写 `dispatch/FIX-REVIEW-ENTRY/report-r2.md` 与 `receipt-r2.md`，停。

## 事实（可复核）

- `scripts/review_sandbox.py` 的 argv 首项是硬编码 `"codex"`。
- 在 Windows 上 `subprocess.run(["codex", ...])` 直接 `FileNotFoundError [WinError 2]`：
  npm 装的是 `codex.cmd` / `codex.ps1`，`CreateProcess` 不会按 PATHEXT 找 `.cmd`。
- 因此脚本按现状**不能**发起评审；这是入口的 P1，不是文案问题。

## 要改的

### 1. `scripts/review_sandbox.py`

- 新增 `resolve_codex() -> str`：按 `("codex.cmd", "codex.exe", "codex")` 顺序
  `shutil.which`，返回第一个绝对路径；都找不到抛 `FileNotFoundError("codex executable not found")`。
- `build_argv(..., codex: str = "codex")` 第一项用 `codex`，其余顺序不变。
- `main` 在非 `--dry-run` 时用 `resolve_codex()` 的返回值；`--dry-run` 也输出解析后的
  可执行路径（便于核对），但**不执行**。
- 错误分类：输入路径错误仍是 `E_INPUT` 退 2；`codex` 找不到或启动失败是 `E_EXEC` 退 1。
- 不读凭据、不复制 auth、不用 `shell=True`。

### 2. `tests/test_review_sandbox.py`

- `test_build_argv_keeps_option_and_add_dir_order` 增加一个 `codex="C:/tools/codex.cmd"` 的
  断言，确认第一项被替换。
- `test_dry_run_only_prints_argv` 用 `patch.object(review_sandbox, "resolve_codex", return_value="codex")`，
  保持输出与 `build_argv(..., codex="codex")` 一致。
- 新增 `test_resolve_codex_prefers_cmd_then_exe_then_bare`：用 `patch.object(shutil, "which")`
  按顺序返回，断言选第一个；全 None 时 `assertRaises(FileNotFoundError)`。
- 新增 `test_main_returns_exec_error_when_codex_missing`：patch `resolve_codex` 抛
  `FileNotFoundError`，断言返回 1，且不调用 `subprocess.run`。

### 3. 验证（证据落 `dispatch/FIX-REVIEW-ENTRY/run/`）

1. `py -m unittest tests.test_review_sandbox -v` → `05-review-entry-r2.out`
2. `py scripts/review_sandbox.py --root <临时空目录> --prompt <本 prompt> --out <临时 out> --dry-run`
   → `06-dry-run-r2.out`（应显示解析后的 codex 路径，且不生成评审文件）
3. `py -c "import subprocess; subprocess.run(['codex','--version'])"` 仍失败（记录原始错误，
   证明为什么需要 resolve）；不要把失败当脚本失败。

`py` 不可用时用 Python 3.12，收据写明。

## 边界

只改 `scripts/review_sandbox.py`、`tests/test_review_sandbox.py`、`dispatch/FIX-REVIEW-ENTRY/**`；
不改 docs、src、skill、图纸、ledger；不写 Git；不发起评审。
