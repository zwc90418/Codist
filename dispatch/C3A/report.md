STATUS: done

任务二、三已完成。任务一已撤销两处豁免并保留严格断言，但 `DRW-0001 rev30` 的两条既有排序警告使两项测试仍失败。

## 1. 测试豁免

- `tests/test_cli_exit.py:91`：原先允许图纸检查退出 2 且码集合恰为 `{"E_OWNER_DUPLICATE"}`；现在要求图纸检查的 `E_*` / `W_*` 码集合为空，并通过原有的退出 0 和无 traceback 断言。其他命令的断言不变。`run/01-cli-exit.out`：`Ran 8`，`FAILED (failures=1)`。
- `tests/test_decision_record.py:259`：原先只断言 `E_DECISION*` findings 为空；现在断言全部 finding codes 为空，失败时保留完整 findings。`run/02-decision-record.out`：`Ran 23`，`FAILED (failures=1)`。
- 两处均未再报 `E_OWNER_DUPLICATE`。只读 list 检查复现 `W_ORDER_DECLARED_ONLY`：`/tasks/3/depends_on/0`（T05 依赖 T01）和 `/tasks/5/depends_on/0`（T07 依赖 T01）。两条边没有对应的产物消费关系；该警告来自未改动的 `src/codist/drawing_artifact.py:551`。没有恢复过滤、加例外或改图纸。

## 2. Created 覆盖文案

- `src/codist/drawing_checks.py:1161` 不再声称文件不存在，改为说明没有 `created` 覆盖、且没有满足既有路径的复用条件：本图声明且工作树中存在。只改文案，未改判据。`src/codist/drawing_codes.py:484`、`docs/DRAWING-CODES.md:447` 和 `docs/TODO.md:695` 已同步。
- `tests/test_m5b_checks.py:1070` 本来只断言拒绝码与路径，未断言旧文案；现在对未声明路径的「文件不存在」和「文件已存在」两种情况都断言完整 finding（码、级别、路径、新文案）。同模块其他码/路径断言保留。`run/03-m5b.out`：`Ran 58`，`OK`。
- 全仓检索旧文案：仅命中 `dispatch/` 的历史记录或任务输入；现行代码、测试、说明均无旧文案。保留历史原始输出。

## 3. 流程拒绝码

- `src/codist/flow_model.py:59` 通过既有常量建立 `FLOW_CODES`，`src/codist/code_registry.py:48` 将其纳入并集。新登记的是 `E_FLOW_DEAD_END`、`E_BLOCK_CODE_INVALID`，均是原有返回码，未发明新码或改变 CLI 行为。
- `flow.py` 的 `E_USAGE` 已经在注册集合中；`note.py` 用 `NoteError.kind`（`invalid_input`、`conflict`、`io`）分类，没有专用 `E_*` 码。`E_*` 白名单为空；`BLOCK_*` 是状态阻塞码，不属于扫描范围。
- `tests/test_flow_note_codes.py:14` 新增源码覆盖断言：`flow.py`、`flow_model.py`、`note.py` 内的 `E_*` 均须已登记。`run/04-codes.out`：`Ran 11`，`OK`。本仓无 `codist.code` 入口，未运行条件命令 `codist.code check`。

## 收尾验证

- `run/90-all-targeted.out`：`Ran 89`，`FAILED (failures=2)`，仅任务一上述两处。`py` 启动器未发现已安装解释器，复跑直接使用本机 Python 3.12.9，`PYTHONPATH=src`、`PYTHONIOENCODING=utf-8`。
- `run/91-drawing-list.out`：图纸 list 检查退出 0，输出上述两条警告。`run/92-review.out`：图纸评审记录检查退出 0，`records=ok`；改前基线 `run/00-review-baseline.out` 同样通过。`git diff --check` 通过。
- 独立只读 Codex 评审尝试未能初始化（Windows 拒绝访问，`run/93-codex-review.out`），没有评审结论或 P 级计数。没有跑全量、写 Git 或改图纸、账本、PRD、架构及评审记录。

## 后续

- 督导另行核对 T05、T07 是否实际消费 T01 的产物：有则补真实 `consumes`；若确为纯排序，则由督导明确裁决依赖与零 finding 验收之间的关系，不造消费关系，也不在本轮放宽断言。处置后复跑任务一。
- 在可启动的环境补独立只读 Codex 评审。

## C3A2 修正（断言分层）

- 两处断言要求零 `E_*`，并按告警码、路径和条数核对 `DRW-0001 rev30` 恰好两条既有的 `W_ORDER_DECLARED_ONLY`（T05/T07 依赖 T01）。CLI 退出 0 和无 traceback 的断言保持不变。
- `run/11-cli-exit.out`：`Ran 8`，`OK`。
- `run/12-decision-record.out`：`Ran 23`，`OK`。
- `run/13-m5b.out`：`Ran 58`，`OK`。
