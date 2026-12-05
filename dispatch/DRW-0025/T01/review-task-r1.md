# DRW-0025/T01 独立只读评审（r1）

你是独立评审者，**只读**：不运行 `unittest` / `pytest` / `discover`，不写文件、不写 Git、不写账本。
仓库根用仓库相对 POSIX 路径。只读下面列出的文件与只读命令输出，按 P0/P1/P2 给结论。

## 被评对象

T01 的交付（`DRW-0025` rev1，`drawing_hash=bfc7db20…`，`drawing.activated` seq 426）：

- `src/codist/supervisor_config.py`（新建，domain）：`agents.json` 可选 `supervisor` 段的数据模型、默认值、
  全局/项目级合并与严格校验；`task_budget_s` 按 `requirements/arch/management/code` 四类 worker_type 覆盖，
  另含 `max_duty_dispatches`、`on_breaker`、`stall_timeout_s`、`tick_s`、`heartbeat_s`。
- `src/codist/agents_config.py`（改）：只做薄委托；改后 `398` 行（基线 `400`，净增 `-2`）。
- `src/codist/config.py`（改）：`read` 视图透传 `resolved.supervisor.view()`；改后 `106` 行。
- `src/codist/supervisor.py`（新建，cli）：`python -m codist.supervisor` 六个子命令骨架；
  本轮只实现 `check-config --json`，其余子命令明确拒绝，不留假成功路径。
- `src/codist/codes.py` + `docs/DRAWING-CODES.md`：登记 5 个 M9a 督导码，两处逐条一致、每码带可执行 fix。
- `tests/test_supervisor_budget.py`：`Config.test_supervisor_section_roundtrip_and_worker_type_axis`
  （PRD AC-202/c1 的命令）与 `Config.test_supervisor_section_roundtrip`（T01 合同短名，委托长名）；
  `Config.test_invalid_supervisor_section_rejected`；`SupervisorCli.test_unknown_subcommand_rejected`。
- `tests/test_gate_decoupling.py`（按督导裁定一授权改）：只把 5 个新码加进本批增量集
  `M9_SUPERVISOR_CODES`，并让 `other_sorted` / `known_without_new` 继续排除这 5 码；
  `PRE_T1_OTHER_COUNT/DIGEST`、`PRE_T1_KNOWN_COUNT/DIGEST` 四个基线常量**未改**。

## 督导裁定（先读，作为授权凭据）

- `dispatch/DRW-0025/T01/ruling-1.md`：冻结码表只许加增量集；AC-202/c1 两个方法都实现且短名委托长名；
  `W_ARCH_PLANNED_MATERIALIZED` 放行；`codist.next` 未激活 `current_task` 不影响施工。

## 必须逐项核对

1. **配置模型是否真严**：`supervisor_config.parse_layer` 对未知键、非正整数、非法 `on_breaker`、
   `task_budget_s` 未知 worker_type 键、`max_duty_dispatches` 的 `null` 语义是否与文档/测试一致；
   是否存在 bool 被当成 int、负数绕过、空对象异常等边界。
2. **层级合并**：全局 `task_budget_s` 默认与 worker_type 覆写，项目级按 key 覆盖；项目级只写一个
   worker_type 时其他键是否仍继承全局；`max_duty_dispatches` 项目级 `null` 是否能覆盖全局数字。
3. **旧配置零改动兼容**：缺省 `supervisor` 段时 `config_digest` 是否与改动前一致；`config read` 新增
   `supervisor` 默认视图是否会造成现有消费者误判；有 supervisor 段时 digest 是否变化。
4. **薄接入与行数**：`agents_config.py` 是否只做委托、没有把 supervisor 校验收回本文件；
   改后是否 ≤400 行且净增 ≤0（实测 398）；`config.py` 是否只透传视图。
5. **CLI 骨架**：`check-config --json` 输出是否合法 JSON、是否含生效配置与 digest；
   未知子命令是否 `E_FIELD_OUT_OF_RANGE` 且不写工作区；`run/logs/queue/wait/intervene` 是否明确拒绝、
   没有假装成功；`SupervisorCli` 是否是可消费符号。
6. **码表两处一致**：5 个码在 `codes.OTHER_CODES` 与 `docs/DRAWING-CODES.md` 的 group/fix/owner 是否逐字一致；
   fix 是否可执行；`tests/test_gate_decoupling.py` 是否只加增量集、没有改基线常量或放宽断言。
7. **测试合同**：三个强制方法名是否逐字存在；短名是否委托长名而不是复制断言；C-01 红是否是
   `AssertionError`（真实接缝 `agents_config/config`，不是 ImportError/ModuleNotFoundError）；C-03 负例是否
   真验证“不写盘”；C-05 是否真检查码表与文档。
8. **证据诚实性**：`dispatch/DRW-0025/T01/run/` 的 C-01 红、C-02…C-05 输出与 `run/gates.log` 行是否对得上；
   失败重跑是否保留（02 失败、02b 成功）。不要要求“全量套件已绿”作为本轮评审前提；
   全量由督导/收口侧复跑。

## 可读证据

- `dispatch/DRW-0025/T01/run/01-c01-red.out`（C-01 真红）
- `dispatch/DRW-0025/T01/run/02b-c02-green.out`
- `dispatch/DRW-0025/T01/run/03-c03-green.out`
- `dispatch/DRW-0025/T01/run/04-c04-check-config.out`
- `dispatch/DRW-0025/T01/run/05-c05-green.out`
- `dispatch/DRW-0025/T01/run/06-targeted.out`
- `dispatch/DRW-0025/T01/run/07-arch-check.out`
- `dispatch/DRW-0025/T01/run/gates.log`
- `git diff -- src/codist/supervisor_config.py src/codist/agents_config.py src/codist/config.py src/codist/supervisor.py src/codist/codes.py tests/test_supervisor_budget.py tests/test_gate_decoupling.py docs/DRAWING-CODES.md`（只读）

## 输出（JSON，不要 markdown 围栏）

```
{"verdict":"pass|pass-with-notes|fail",
 "findings":[{"severity":"P0|P1|P2|P3","path":"仓库相对路径:行号","evidence":"...","fix":"..."}],
 "summary":"..."}
```

- 没有 finding 就 `"findings":[]`；不要为凑数列 P3。
- 每条 finding 必须能用手上的文件/只读证据证明；不要泛泛而谈。
- 重点只报 P0/P1/P2；P3 可选。
