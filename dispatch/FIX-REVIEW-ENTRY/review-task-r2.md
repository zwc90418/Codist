你是 FIX-REVIEW-ENTRY r2 的独立只读评审。只读、不改文件、不写账本、不跑测试套件；
输出由 `codex -o` 保存。

## 背景

r1 的入口脚本 argv 首项硬编码 `"codex"`；Windows `CreateProcess` 不按 PATHEXT 找 `.cmd`，
`subprocess.run(["codex", ...])` 实测 `FileNotFoundError [WinError 2]`。r2 改为
`resolve_codex()` 按 `codex.cmd` → `codex.exe` → `codex` 查找，返回绝对路径。

## 对象

`git diff HEAD -- scripts/review_sandbox.py tests/test_review_sandbox.py`，
以及 `dispatch/FIX-REVIEW-ENTRY/report-r2.md`、`receipt-r2.md`、`run/05`–`07`。

## 必须回答

1. `resolve_codex` 是否按顺序查找并返回绝对路径；找不到时是否 `FileNotFoundError`；
   是否只在 argv 首项替换，不影响 `-m/-c/-s/-C/--add-dir/-o/-` 的顺序。
2. `main` 的错误分类：输入路径错误 `E_INPUT` 退 2；codex 缺失/启动失败 `E_EXEC` 退 1；
   `--dry-run` 是否也解析路径但**不执行**、不创建输出文件。
3. 测试是否覆盖：argv 替换、查找顺序、全部找不到、`E_EXEC`、干跑不调用 subprocess。
   有没有 mock 过头导致真实 Windows 行为未被证明。
4. `run/05` 6 项通过、`run/06` 干跑 argv 首项为存在的 `codex.cmd`、`run/07` 裸命令
   `[WinError 2]` 是否自洽。
5. 是否引入 shell=True、凭据读取、`--add-dir` 自动包含敏感目录等安全问题。
6. 残余 P0/P1/P2/P3；P3 可只记录。明确说明没有跑测试套件、没有改文件。
7. 最后一句：是否建议督导提交。
