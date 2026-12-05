# DRW-0025/T01 独立只读评审（r2：r1 修复复核）

你是独立评审者，**只读**：不运行 `unittest` / `pytest` / `discover`，不写文件、不写 Git、不写账本。
仓库根用仓库相对 POSIX 路径。只读文件与 `git diff`，按 P0/P1/P2 给结论。

## 背景

r1 结论 `fail`：P0=0、P1=1、P2=3、P3=0。已按 r1 逐条修复，请复核：

1. **P1（supervisor.py:51）项目根解析不一致**：已把根解析上移到
   `agents_config.project_root(project, root)`；`config.py` 与 `supervisor.py` 现在共用同一函数。
   新增 `SupervisorCli.test_check_config_uses_project_root_from_nested_directory`：
   从项目子目录调用 `check-config --json` 与 `config read`，两者 supervisor 视图一致；不存在的 `--root` 返回
   `E_FIELD_OUT_OF_RANGE`。
2. **P2（tests/test_supervisor_budget.py:226）C-05 不写盘证据不足**：
   `test_unknown_subcommand_rejected` 现在先 `os.chdir(self.root)`，`snapshot()` 同时记录文件与目录，
   未知子命令前后逐项比较。
3. **P2（tests/test_supervisor_budget.py:133）旧 digest 只由同一实现比较**：
   `test_supervisor_section_roundtrip_and_worker_type_axis` 现在先断言旧配置的固定 digest
   `22b00b7b31865e11df0182b888becf81695c798d65a8b83b56426d2746161313`，再断言加 supervisor 段会改变、
   删除后恢复原值。
4. **P2（supervisor_config.py:10）worker_type 硬编码**：
   `supervisor_config.WORKER_TYPES` 增加“与 `worker_config._TYPE_MAP` 对齐”的说明；接缝测试
   现在比较 `set(merged.task_budget_s) - {"default"}` 与 `agents_config.WORKER_TYPES`，
   并断言 `supervisor_config.WORKER_TYPES == agents_config.WORKER_TYPES`。

## 被评对象（T01 全量）

- `src/codist/supervisor_config.py`（新建，domain）
- `src/codist/agents_config.py`（改，**400 行整**，基线 400，净增 0）
- `src/codist/config.py`（改，91 行）
- `src/codist/supervisor.py`（新建，cli）
- `src/codist/codes.py` + `docs/DRAWING-CODES.md`（5 个 M9a 督导码）
- `tests/test_supervisor_budget.py`（新建）
- `tests/test_gate_decoupling.py`（按裁定一：只加 `M9_SUPERVISOR_CODES` 增量集，`PRE_T1_*` 未改）
- 授权：`dispatch/DRW-0025/T01/ruling-1.md`

## 本轮重点

1. 四条 r1 finding 是否**真修**，不是改文案；r2 仍要能复现的边界：
   - 子目录调用、无 `--root`、`--root` 不存在；
   - 未知子命令不写工作区（文件 + 目录）；
   - 旧配置固定 digest 是否仍有意义（缺省 supervisor 不改变摘要）；
   - worker_type 轴不再是测试自说自话。
2. 新改动是否引入回归：`agents_config.py` 仍 ≤400 且净增 ≤0；`config.py` 是否只做视图透传；
   `project_root` 上移是否改变 `config` 原行为；`supervisor.py` 是否仍无假成功路径。
3. 码表/文档是否仍逐字一致；`test_gate_decoupling` 是否仍只加增量集、没有动四个基线常量。
4. 只报 P0/P1/P2；P3 可选。没有新问题就 `pass`。

## 可读证据（只读）

- `dispatch/DRW-0025/T01/run/01-c01-red.out`（C-01 真红）
- `dispatch/DRW-0025/T01/run/02c-c02-green.out`
- `dispatch/DRW-0025/T01/run/03b-c03-green.out`
- `dispatch/DRW-0025/T01/run/04b-c04-check-config.out`
- `dispatch/DRW-0025/T01/run/05b-c05-green.out`
- `dispatch/DRW-0025/T01/run/06b-targeted.out`
- `dispatch/DRW-0025/T01/run/07b-arch-check.out`
- `dispatch/DRW-0025/T01/run/gates.log`
- `git diff -- src/codist/agents_config.py src/codist/config.py src/codist/supervisor.py src/codist/supervisor_config.py src/codist/codes.py tests/test_supervisor_budget.py tests/test_gate_decoupling.py docs/DRAWING-CODES.md`

## 输出（JSON，不要 markdown 围栏）

```
{"verdict":"pass|pass-with-notes|fail",
 "findings":[{"severity":"P0|P1|P2|P3","path":"仓库相对路径:行号","evidence":"...","fix":"..."}],
 "summary":"..."}
```

- 没有 finding 就 `"findings":[]`；不要为凑数列 P3。
- 只报你能用手上文件/只读证据证明的事。
