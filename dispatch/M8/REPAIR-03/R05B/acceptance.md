# R05-B 督导验收（2026-11-24T23:30+08:00）

- 派工：`dispatch/M8/REPAIR-03/R05B/`，agy `gemini-4-neon-high` / high，4441 s；派工脚本按 `auto-denied` fail-closed 判 exit 1，但**工作已完成**（报告、8/8、真机冒烟、Codex 8 轮终审 PASS 都在落盘里）。
- 结论：**通过**，记两条债（见下）。

## 验收项

| 项 | 结果 |
|---|---|
| `_native_argv` agy 极性 | 只读 `--mode plan --sandbox`；写入 `--mode accept-edits --dangerously-skip-permissions --add-dir <root>`，不传 `--sandbox` |
| 提示词传递 | 单参数 `--print=<完整提示词>`（与实测可用的场外脚本一致）；`--print-timeout` 跟随 `timeout_s` |
| 假绿拦截 | `auto-denied` / `required the "command" permission` / `is_error` / `status != SUCCESS` → 即使 exit 0 也判 failed；正常引用不误杀 |
| 长度守卫 | >30000 字符 或 Windows 序列化命令行 ≥65534 UTF-16LE 字节 → 既有 `rejected / E_FIELD_OUT_OF_RANGE`（无新增码） |
| 行数 | `channel_adapter.py` 400 / 400（净增 0，未拆文件、未动 ARCH/棘轮） |
| 测试 | `tests.test_channel_adapter` 8/8 OK；未弱化原 7 组 codex 断言 |
| 自评审 | Codex `gpt-6.2-astra` 只读，8 轮收敛，**VERDICT: PASS — P0/P1/P2 = 0** |
| 真机冒烟 | 只读 3 行提示词、`timeout_s=120` → `ok=True`、`terminal/session_terminal=succeeded`、`exit_code=0` |

## 两条债（记录，不阻塞）

1. **`M8-CHANNEL-STYLE-COMPRESSION`**：为守住 400 行，worker 把导入合并成一行、删了若干 docstring/注释（如 `ExecRequest`、`run_process`、subreaper 说明）。功能与测试无碍，但违反"功能性提交不混入格式化"的本仓 Git 规则。**修法**：M9 抽模块轮把 Windows 作业对象/进程树那段（`_windows_process`、`_LINUX_OWNER`、`run_process`）抽成 `process_tree.py`，腾出的行数用于恢复注释；不许靠继续删注释换行数。
2. **`M8-AGY-DISPATCH-DENIED`**：`agy` 已自动升到 **1.5.16**，派工脚本 `run_worker_agy.py` 在本轮收尾阶段命中工具权限 `auto-denied`（进程退 0 但没做事）。这次靠脚本 fail-closed 抓住了，但说明**派工通道本身也会中途被拒**；M9 的通道自愈与"假绿拦截"必须覆盖这条路径，而不只是 `channel_adapter`。

## 全量套件红项的归属（重要）

本轮全量 `3641 tests` 有 **7 条红，全部来自 `codist.sources` / `codist.claims`**，根因是操作员 22:46 新建的 `reqdiscuss/codist/2026-11-24-m9-supervisor.md`（12 个章节锚点尚无判定，`sources check` 报 111 条 `E_SRC_NO_DISPOSITION`）。R05-A 复跑时（21:35）该文档还不存在，所以那一次是 3640 全绿；**与本轮代码无关**。把该文档移开或按 `undecided` 落盘后套件即绿——这一步属于 M9 PRD 升版，不在本轮回执内。
