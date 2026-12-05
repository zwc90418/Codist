# B1c 派工：DRW-0013「治理、评估与评审判据」候选图纸

## 0 目标

产出可注册的 `DRW-0013` 候选（M3 治理/评估/评审判据），覆盖 PRD rev17 的
**REQ-63 / 66 / 68 / 78 / 79 / 80 / 81 / 89**。候选交督导应用/注册；**不要直接改 `drawings/**`**。

## 1 环境与边界

- 仓库根 `<仓库根>`；`$env:PYTHONPATH="<仓库根>\src"`。
- 必读：`prd/PRD-0001.md` rev17、`arch/ARCH-0001.md` rev3、`drawings/DRW-0011.md`/`DRW-0012.md`（`@6` 写法）、`src/codist/prd_revision.py`、`drawing_schema.py`、`docs/DRAWING-CODES.md`、`dispatch/M3/B1a/report.md`、`dispatch/M3/B1b/report.md`。
- **不写 Git/账本**；不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`。
- 只写 `dispatch/M3/B1c/**` 与 `dispatch/DRW-0013/dry-run.md`。

## 2 图纸要求

- `schema: codist/drawing@6`；`drawing_id: DRW-0013`；`revision: 1`；`milestone: M3`；`prd` 钉 rev17。
- `architecture.arch = {"arch_id":"ARCH-0001","revision":3,"hash":"42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab"}`。
- scope REQ-63/66/68/78/79/80/81/89；AC 按 PRD 实际（AC-82/85/87/97/98/99/100/108）。
- 模块只用 ARCH rev3 已有的：`prd_revision`、`evaluate`（M3 计划）、`arch`/`arch_*`、`checklist`、`drawing`、`sources`、`prd_duplicates`（按需）；不得发明。
- 任务建议：
  - T01 公共能力覆盖棘轮（REQ-63/AC-82，`tests.test_code_capability_trace`）；
  - T02 PRD 升版影响面七类（REQ-66/AC-85，`prd_revision scan`）；
  - T03 评估器确定性 JSON（REQ-68/AC-87，`codist.evaluate`）；
  - T04 PRD 原子性 + 架构契合（REQ-78/79，AC-97/98）；
  - T05 中间能力 + 盲抽取（REQ-80/81，AC-99/100）；
  - T06 非专家架构问答（REQ-89/AC-108）；
  - T07 集成自检（最后）。
- 每个任务：deliverables（req_refs）、expected（machine 绑真实 run；manual 有步骤）、must_not、steps、done_when.evidence、touches、traces。
- 入口：`{python} -m codist.evaluate ...`、`{python} -m codist.prd_revision scan ...`、`tests.test_code_capability_trace` 等；e2e 与 invoke 同签名；wiring 正/负例。
- `confirmation` 不写，留给督导。
- 跑 `py -m codist.drawing check --stage list dispatch/M3/B1c/DRW-0013.candidate.md --root <仓库根>`。若只剩 `E_AC_UNREACHABLE`（`evaluate`/测试未落），如实报告，不要改图，也不要放宽 strict。

## 3 codex review

写 `dispatch/M3/B1c/codex-task.md`，用：

```powershell
Get-Content dispatch/M3/B1c/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/B1c/codex.md -
```

模型 `gpt-6-astra`、强度 `high`。只读评审：scope/AC 覆盖、任务边界、评估器/影响面/评审判据、expected 绑 run、entrypoint/wiring、`@6` pin、可注册性。改到无 P0/P1。

## 4 报告

`dispatch/M3/B1c/report.md`：结论、候选路径、`check --stage list`/`--no-strict` 结果、codex P0/P1/P2、`git status`、督导注册步骤与需要先补的实现（如有）。
