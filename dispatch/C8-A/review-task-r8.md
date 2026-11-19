# 评审任务：C8-A r8+r9 复审

先读 `dispatch/C8-A/codex-r7.md`、`report-r8.md`、`report-r9.md`。只读；可跑单个测试模块；不跑全量。

本轮的改动：
- `src/codist/arch.py`：`arch_register` 改为子命令内延迟导入；`check` 先验 `clock.py` 封印（经 `arch_clock.check_seal`），失败按原格式报 `E_ARCH_CLOCK_STRUCTURE` 退出 2。
- `arch_clock`：裸名 `clock` 只在目录/链接时算遮蔽；docstring 写了封印边界（运行期 monkeypatch/exec/sys.modules/sitecustomize/__pycache__ 不在能力内）。
- `drawing_codes.py`：`E_ARCH_CLOCK_STRUCTURE` 的 `fix` 文案、`W_ARCH_RATCHET_APPROVED` 文案、`terminal_rows()` 增加历史码展示；文件从 812 行压到 761 行（基线 768，只许减）。

## 请确认

1. r7 的 P1-1 是否真的关掉：`import codist.arch` 不带 `codist.clock`；`arch check` 在 `clock.py` 缺失/语法坏/字节不符时的行为（退出码、JSON 码、stderr）。有没有别的入口（`python -m codist prd`/`milestones`/`drawing`）在验封前就导入 `clock`，从而同样给不出结构码？哪些入口属于这个门的覆盖范围、哪些不属于，说清楚。
2. 延迟导入是否引入了新问题：模块级常量/类型注解/`from __future__` 依赖是否还在；`arch` 的每个子命令是否都还能用；有没有把循环导入或重复导入引入。
3. 封印检查的 root 来源（`--root`）与 `check_seal` 的路径拼接是否一致（例如 `--root` 指向别的树时，验的是那棵树的 `clock.py`，而不是工作区那份）。
4. `drawing_codes.py` 压到 761 行有没有丢语义：`terminal_rows()` 是否仍返回 `DRAWING_CODES ∪ OTHER_CODES ∪ {历史码}`，历史码是否仍**不在** `KNOWN_REJECT_CODES`（新图纸闭集），文档逐行投影是否仍一致。
5. P3-1 的正例（普通文件 `clock` 共存）是否真的不会遮蔽 Python 导入（`clock` 无扩展名文件不会被 import，确认）。
6. 回归面：`arch.py` 110 行（+5 以内）、`arch_clock.py` 121 行、`arch check` 除 4 条已知临时红外无变化；8 条限期条目行为不变。

## 输出

`## P0|P1|P2|P3-N` + 证据 + 最小改法；最后一行 `REVIEW: pass` 或 `REVIEW: blocked`。
