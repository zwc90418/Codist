# B1b 派工：DRW-0012「变更与依赖」候选图纸

## 0 角色与目标

产出可注册的 `DRW-0012` 候选（M3 变更与依赖），覆盖 PRD rev17 的 **REQ-34/35/36/38/40**
（AC-44/50/51/52/53/56）。候选交督导应用/注册；**不要直接改 `drawings/**`**。

## 1 环境与边界

- 仓库根 `<仓库根>`；`$env:PYTHONPATH="<仓库根>\src"`。
- 必读：`prd/PRD-0001.md` rev17、`arch/ARCH-0001.md` rev3、`drawings/DRW-0004.md` rev5（`@5` 写法）、`drawings/DRW-0011.md` rev1（`@6` 写法）、`src/codist/drawing_schema.py`、`drawing.py`（amend/冻结）、`plan_model.py`、`docs/DRAWING-CODES.md`、`dispatch/M3/B1a/report.md`（`@6` 经验）。
- **不写 Git/账本**；不改 `drawings/**`、`prd/**`、`reqdiscuss/**`、`arch/**`。
- 只写 `dispatch/M3/B1b/**` 与 `dispatch/DRW-0012/dry-run.md`。

## 2 图纸要求

- `schema: codist/drawing@6`；`drawing_id: DRW-0012`；`revision: 1`；`milestone: M3`；`prd` 钉 rev17（`fbf19548…`）。
- `architecture.arch = {"arch_id":"ARCH-0001","revision":3,"hash":"42e3bd4fedbabed54f88930ecc1fb9856e445ee4866349c7a27f9e3fa9d3eeab"}`。
- scope REQ-34/35/36/38/40；AC 按 PRD 实际（AC-44/50/51/52/53/56）。
- 模块只用 ARCH rev3 里存在的：`drawing`、`drawing_registry`、`drawing_schema`、`plan_model`、`declarations`（按需，不得发明）。
- 任务建议：
  - T01 已受理冻结 + 升版不许丢（REQ-34/AC-44）；
  - T02 scope 增删留痕 + removed_refs（REQ-35/AC-52）；
  - T03 跨图依赖 `DRW-xxxx/Txx` + 未知图/任务拒绝（REQ-36/AC-53）；
  - T04 `drawing amend --reason repair --of <rev>` 差集门 + rev n+1/registry/validated（REQ-38/AC-50/51）；
  - T05 skip/resume（superseded/deferred、自动改指、依赖 skipped 拒绝）（REQ-40/AC-56）；
  - T06 集成自检（最后，覆盖各入口 e2e）。
- 每个任务：deliverables（req_refs）、expected（machine 绑真实 run；manual 有步骤）、must_not、steps、done_when.evidence、touches、traces。
- entrypoints：`{python} -m codist.drawing amend ...`、`close/reopen`（已存在）、必要的只读检查；e2e 与 invoke 同签名；wiring 正/负例。
- `confirmation` 不写，留给督导。
- 跑 `py -m codist.drawing check --stage list dispatch/M3/B1b/DRW-0012.candidate.md --root <仓库根>`，尽量 `pass`；若只剩 `E_AC_UNREACHABLE`（实现模块未落），如实报告，不要改图。

## 3 codex review

写 `dispatch/M3/B1b/codex-task.md`，用：

```powershell
Get-Content dispatch/M3/B1b/codex-task.md -Raw -Encoding UTF8 | codex exec -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C <仓库根> -o dispatch/M3/B1b/codex.md -
```

模型 `gpt-6-astra`、强度 `high`。只读评审：scope/AC 覆盖、任务边界、amend/冻结/依赖/skip-resume 的判据、expected 绑 run、entrypoint/wiring、`@6` pin、可注册性。改到无 P0/P1。

## 4 报告

`dispatch/M3/B1b/report.md`：结论、候选路径、`check --stage list` 结果、codex P0/P1/P2、`git status`、督导注册步骤。
