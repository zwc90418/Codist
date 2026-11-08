# 你这一轮的活：DRW-0016 / T06（基础设施，不承载 REQ）

你是**施工 worker**，不是督导。工作区 `F:\codist`（Windows，Python 3.12，只用标准库）。

## 先读（只读，不要改）

1. `F:\codist\drawings\DRW-0016.md` —— 找 **T06**，它的 `scope` / `created` / `touches` / `steps` / `done_when` 是合同。T06 是**基础设施任务**：不认领任何 AC（`traces` 里出现的 REQ-110/AC-134 只是复跑前提，不属于你）。
2. `F:\codist\dispatch\AUDIT-2026-11-08\MERGED.md` 的 **N1**（影响面通道④在 `milestone_confirm` 走不通）。
3. `F:\codist\src\codist\arch_impact.py`（`grant_allows` 与通道判定）与 `milestones.py` 里调用它的地方。

## 要修的问题（N1）

`grant_allows` 需要一个 milestone id 才能匹配「独立任务授权」，但 `milestones confirm` 调它时传的是 `None`，于是**通道④（操作员授权的独立任务）在里程碑确认这个阻断点上根本无法命中**——授权写在 `arch/grants/*.json` 里也不生效，只能被迫把影响面降级成 `minor` 绕过去。

## 要实现什么

- 让 `milestones confirm` 在判定影响面时**把当前里程碑 id 传下去**（`--milestone` 或从被确认的 plan/doc 里取，按 `milestones.py` 现有形参决定），使 `arch/grants/*.json` 里针对该里程碑的授权真的能命中。
- 授权命中时：`gate` 记成 `grant`（或现有等价字段），并在留痕里写清 `grant_id` / 授权来源 / 到期；**不得**把它记成「影响面为 none」。
- 授权不命中（过期、里程碑不匹配、对象不匹配）时：仍然 fail-closed 拒，并且报错要能看出是「授权没命中」而不是「没有授权」。
- 到期判定用可注入时钟（`--now`），不要读真实时钟。

## 实现要求

- 补回归测试：至少 3 条——① 有效授权命中 → 通过并留痕；② 过期授权 → 拒；③ 里程碑不匹配 → 拒。放在 `tests/` 里你自己新建的文件（别改既有测试文件）。
- 现有 287+ 个测试不许回归：跑一遍相关面（`tests.test_arch_impact*`、`tests.test_milestone*`、`tests.test_impact*`，以实际存在为准）。

## 硬规矩

- **不许改**：`prd/`、`arch/`、`docs/`、`drawings/`、真实 `ledger/`、`reviews/`、`dispatch/AUDIT-2026-11-08/`、其它 T0x 目录。
- 只能写：`src/codist/`、`tests/`、`dispatch/DRW-0016/T06/`。
- 不要 `git commit` / `git add`；不要自己判自己通过。
- 卡住写 `dispatch/DRW-0016/T06/proposal.md`：一行 `propose(repair | fix-only | continue)` + 理由 + 需要的决定，然后停。

## 退出条件（实际跑，输出贴进 result.md）

```
$env:PYTHONPATH='F:\codist\src'
py -3 -m unittest discover -s tests -p "test_arch_impact*.py" -t .
py -3 -m unittest discover -s tests -p "test_milestone*.py" -t .
py -3 -m codist.impact check --root . --now 2026-11-08T21:00:00+08:00
py -3 -m codist.milestones check --root .
```

全部 exit 0。结果写进 `F:\codist\dispatch\DRW-0016\T06\result.md`，最后 ≤15 行回复我。
