# C8-C：8 处「判定取墙钟默认值」真债（把时间从 CLI 显式传下去）

背景：`arch/clock-allowlist.json` 现在只剩 8 条 `due: 20` 的限期例外，全是「检查/判定函数在没收到日期时自己读 `date.today()`」。操作员 2026-11-19 裁定这批**真债真修**（不是豁免）。读钟的唯一合法点是 `src/codist/clock.py`（已按字节封印，别改它）。

8 条（`git grep -n "date.today()" src/codist` 可核对）：

| 文件:行 | 现状 |
|---|---|
| `checklist.py:1209` | 八问检查的历史默认日期 |
| `checklist.py:1228` | 八问验证的历史默认日期 |
| `drawing_task.py:61` | 图纸任务检查默认日期 |
| `drawing_task.py:379` | 同上 |
| `portability.py:119` | 可移植性扫描默认日期 |
| `prd.py:210` | PRD 检查默认日期 |
| `prd.py:777` | PRD CLI 默认日期 |
| `arch_impact.py:88` | CLI 进入判定前取默认时间 |

## 要做的

1. 每处把「默认值 = 墙钟」改成**必填参数**（`today: date` / `at: datetime` 等，跟现有命名走），函数体内不再读钟。
2. 由**入口**（cli 层或调用方）用 `clock.utc_now()` 取一次，显式传下去；同一次判定内多处需要日期时只取一次并复用（不要每个函数各取一次）。
3. 调用方（含测试夹具）全部跟改；`date` 类型不一致的地方（有的用 `datetime`、有的用字符串）按现有约定统一，别引入第二种表示。
4. 删掉 `arch/clock-allowlist.json` 里这 8 条（删完应为空数组 `[]`）。
5. 复跑并贴出：`& $py -m codist.arch check arch/ARCH-0001.md` 不再有 `E_ARCH_CLOCK_READ`（其它已知临时红：`E_ARCH_PRD_NOT_LATEST`、`clock` 未归层 4 条，不归你）；相关测试全绿。

## 硬规矩

- 只改：`src/codist/checklist.py`、`drawing_task.py`、`portability.py`、`prd.py`、`arch_impact.py`、`arch/clock-allowlist.json`、调用方（cli 入口，如 `src/codist/__main__.py` 不需要动就别动）、对应测试。
- 不碰 `clock.py`、ARCH、ratchet、ledger、reviews、milestones、drawings、PROGRESS；不写 Git；不跑全量 discover；不 nest codex。
- 行数只减不增（这些文件都在棘轮基线里；`prd.py` 1245、`checklist.py` 1245、`drawing_task.py` 546、`portability.py`、`arch_impact.py`——以 `arch/ratchet.json` 为准）。
- 不许把 `date.today()` 挪进另一个文件（扫描是 AST 全量，挪了照样红，而且是把债搬家）。
- 判断不了就 propose。

环境：`$py = "C:\Users\cui\AppData\Local\Programs\Python\Python312\python.exe"`，`$env:PYTHONPATH=".;src"`。

## 报告 `dispatch/C8-C/report.md`

首行 `STATUS: done|blocked`。表格：`文件:行 | 新签名 | 谁传进来 | 传的是什么`；再加 `arch check` 前后 finding 差异、`arch/clock-allowlist.json` 删除后内容、测试命令与结果、`git diff --stat`。
