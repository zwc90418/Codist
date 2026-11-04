# B1a 派工：DRW-0011「M3 施工闭环」候选图纸

## 0 角色与目标

你是 codist 被督导派工的施工会话，**只做 B1a**。目标：产出一份可注册的 `DRW-0011` **候选图纸**
（M3「施工闭环」），覆盖 PRD rev17 的 **REQ-06 / REQ-07 / REQ-09 / REQ-10**（AC-10…AC-15）。
候选交督导应用/注册；**不要直接改 `drawings/**`**。

## 1 环境

- 仓库根 `<仓库根>`；`$env:PYTHONPATH="<仓库根>\src"`。
- 必读：`prd/PRD-0001.md` rev17（REQ-06/07/09/10 与 AC-10…AC-15）、`arch/ARCH-0001.md`（rev3，M3 计划模块 `flow_model/flow/dispatch/note/evaluate`）、`drawings/DRW-0004.md`（rev5，`@5` 写法参考）、`drawings/DRW-0010.md`（`@5` 参考）、`src/codist/drawing_schema.py`（`@6`/`arch` pin）、`src/codist/flow*` 不存在时按需求写 `produces/consumes` 计划、`docs/DRAWING-CODES.md`、`dispatch/M3/ROADMAP-2026-11-04.md` B1/B2/B3、`dispatch/M3/A5/supervisor-verify.md`。
- 不读/打印凭据；不重启 DSH。

## 2 硬边界

- **不写 Git**；**不写账本**；**不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`**。
- 候选写到 `dispatch/M3/B1a/DRW-0011.candidate.md`（整份 md）；干跑写 `dispatch/DRW-0011/dry-run.md`。
- 只改 `dispatch/M3/B1a/**`、`dispatch/DRW-0011/dry-run.md`。
- 不放宽检查；不删 AC/交付物/步骤；不伪造 run。

## 3 图纸要求

- `schema: codist/drawing@6`；`drawing_id: DRW-0011`；`revision: 1`；`milestone: M3`；`prd` 钉 PRD-0001 rev17（hash `fbf19548…`）。
- `architecture.arch = {"arch_id":"ARCH-0001","revision":3,"hash":"42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab"}`。
- `scope.req_refs` = `["REQ-06","REQ-07","REQ-09","REQ-10"]`；`ac_refs` 覆盖 AC-10…AC-15（按 PRD 实际）。
- `architecture.modules` 只列 ARCH rev3 里存在的 M3 模块：`flow_model`、`flow`、`dispatch`、`note`（必要时 `dsh_bridge`/`ledger_core` 等已存在模块）；层/组件按 ARCH，不得发明模块。
- 任务建议（可调整）：
  - `T01` 状态机与合法出口（REQ-06/AC-10、AC-11）；
  - `T02` 失败四档与 8 个 blocked 码（REQ-07/AC-12）；
  - `T03` dispatch 事件与一次派工（REQ-09/AC-14）；
  - `T04` note/inbox 与 5 秒接手（REQ-10/AC-15）；
  - `T05` 集成自检（跑 T01–T04 的 e2e，`E_INTEGRATION_NOT_LAST`）。
- 每个任务：`title`、`kind`、`depends_on`、`prerequisite`、`deliverables`（带 `req_refs`）、`expected`（machine/manual 按 AC 实际；machine 必须绑真实 `run`）、`must_not`、`steps`（`run.id`/cmd/expect_exit）、`done_when.evidence`、`touches`、`traces`。
- `architecture.entrypoints`：至少 `{python} -m codist.flow check --dead-ends`、`--ladder`，以及 dispatch/note 的真实 CLI；`created_by` 是本图真实任务；`e2e` 与 `invoke` 同签名；`wiring` 正/负例齐全。
- `handover`：本图与 M1/M2 已注册图的移交/接收关系按实际写；不确定就留空，不要编。
- `confirmation` 先不写（督导注册时签）。
- 跑 `py -m codist.drawing check --stage list dispatch/M3/B1a/DRW-0011.candidate.md --root <仓库根>`，应 `pass` / exit 0；把 findings 清零。

## 4 codex review

写 `dispatch/M3/B1a/codex-task.md`，用：

```powershell
Get-Content dispatch/M3/B1a/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/B1a/codex.md -
```

模型 `gpt-6-astra`、强度 `high`，不是 `gpt-6-astra-high`。让 codex 只读评审：scope/AC 是否覆盖、任务边界与顺序、交付物回指、expected 是否真绑 run、入口/接线、`@6`/ARCH pin、是否可注册。有 findings 就改，重复到无 P0/P1。

## 5 报告

`dispatch/M3/B1a/report.md`：结论、候选路径、`check --stage list` 结果、codex P0/P1/P2、`git status`（不得有 drawings/prd/reqdiscuss/arch/ledger 改动）、给督导的注册步骤。

## 6 验收

1. 候选 `check --stage list` exit 0。
2. codex 无 P0/P1。
3. 无 Git/账本/图纸/PRD/reqdiscuss/arch 改动。
