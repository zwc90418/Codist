# DRW-0028 T03：四类停机触发与按日归档的晨报

## 0. 起点（先读完再动手）

- 本任务新建 `src/codist/supervisor_brief.py`（io 层，硬上限 400 行）并在 `src/codist/supervisor.py`
  （现约 395 行，硬上限 400 行）里接入四类触发的意图登记与收尾后落盘；测试新建在 `tests/test_supervisor_briefs.py`。
- 依赖已经齐了：`T02` 已 accepted，跨图依赖 `DRW-0025` 的 T05 与 T06 也已 accepted，而且跨图依赖的运行时判定刚由
  独立图修好（`_dep_done` 现在认别的图的任务号）——所以本任务能自动起来，不需要谁手工激活。

## 1. 本轮要做的事

1. **先建红证**：新建 `tests/test_supervisor_briefs.py`，按图纸 C-01 构造四类场景（熔断、`BLOCK_*` 停机、
   队列跑空、里程碑 `stage=close`）并注入可控时钟，断言在途轮未收尾前零文件、收尾后生成归档简报。
   此时先不改实现，实跑一次把失败输出落盘成红证，然后才动 `src/`。
2. 新建 `supervisor_brief.py`：四类触发意图登记 + 在途轮收尾后按注入时钟原子落盘
   （同日二次起递增编号、绝不覆盖前次）+ 单次 ≤30 行五项正文 + 内置脱敏与终盘 fail-closed 扫描。
   只许导入 domain 与 io 层，**绝不导入 service 或 cli 层**（含 `supervisor_wake` 与 cli 层的便携性扫描）。
3. 在 `supervisor.py` 的 `on_tick` 编排：只登记触发意图，落盘必须严格在在途轮收尾之后；先腾再增，守住 ≤400 行。
4. 补 C-03（同日多次触发递增编号）与 C-04（不含凭据、token、本机绝对路径与主机名，残留即拒写）两组用例。
5. 跑 `codist.arch check` 与相邻模块回归，退出码如实记录；跑一轮 baseline 评审（新派发），`--timeout` 按默认。
6. P0 与 P1 清零即发 `READY_TO_ACCEPT`，开放 P2 逐条列进交督导落账的清单。

## 2. 红证据行怎么写（前两张图都栽过，照这五条抄）

1. 严格六列，不许加列：`| C-01 | red | <命令原文> | 1 | run/01-C-01.out | <64 位 sha256> |`。
2. 证据格只写 `run/<文件名>.out`，文件放在**本任务目录下的 `run/`**；不许写仓库根的 `run/workers/...`，不许裸文件名。
3. 同一行只许出现一个整数格（退出码）与一个 64 位哈希格，不许加步骤序号等第二个整数。
4. **先捕获红证再改实现**；红证文件事后不要覆盖（覆盖会让修改时间晚于实现改动，验收判红证失效）。
5. 报告里若还有第二张汇总表，那张表的 C-01 行也必须写成 `run/01-C-01.out`。

## 3. 本轮不许做

- 不许改 `supervisor_wake.py` 的既有行为（只能调用其公开函数）；不许改图纸、账本、评审记录、派发事实。
- `supervisor_brief.py` 不许导入任何 service 与 cli 层模块；不许把脱敏交给 cli 层的便携性扫描。
- 不许改既有用例断言（只许新增 `tests/test_supervisor_briefs.py`）。
- 测试一律用夹具根与注入时钟，**不要往仓库真实的归档目录写文件**（那会把在途派的禁改快照判红）。
- 不许执行任何 Git 写操作——提交由督导做。

## 4. 必报

- 红证与绿证的命令、退出码、证据文件名；C-03、C-04 的退出码；`codist.arch check` 的 `findings`。
- `supervisor_brief.py` 与 `supervisor.py` 的实测行数。
- 本轮评审记录路径、`mode`、P0 与 P1 与开放 P2 的计数、结论；开放 P2 逐条清单。

## 只读引用

- drawings/DRW-0028.md
- src/codist/supervisor.py
- supervisor_wake.py
- reviews/P2-DEBT.json
