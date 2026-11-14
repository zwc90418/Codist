---
name: codist-prd
description: codist 施工链的「出 PRD」片：写 PRD 机器块并注册，随后过架构与里程碑两道注册门（出图之前都归本片）。只在 PRD/架构/里程碑还没注册时加载。
---

# 出 PRD（以及出图之前的架构与里程碑门）

> **一次只加载一片 skill。** 本片覆盖从“锚点已判定”到“里程碑已确认”的这一段；
> 出图是下一片 `codist-drawing`。

## 什么时候是这一片

`{python} -m codist.next` 说阶段是 `prd` / `arch` / `milestones` 时。已经拿到图纸
阶段就换 `codist-drawing`，不要在这里改图。

## 1. PRD

1. 输入只有 `reqdiscuss/<项目>/*.md` 与它的 `coverage.json`；先跑
   `{python} -m codist.sources check --prd prd/PRD-0001.md`，确认需求侧闭合。
2. 写 `prd/PRD-0001.md`：正文后面跟一个 `codist-prd` 机器块（schema 以校验器的
   报错为准，不要抄别的文件里的版本号）。每条需求要有来路，每条验收要有可执行的
   `verify`。
3. 过门禁并注册：

```bat
{python} -m codist.sources baseline --write
{python} -m codist.sources check --prd prd/PRD-0001.md
{python} -m codist.prd check prd/PRD-0001.md
{python} -m codist.prd register prd/PRD-0001.md
```

`prd check` 与 `sources check` 都退出 0 才允许 `register`。`E_SRC_COVERAGE_OPEN` =
还有锚点没判定；`E_AC_UNVERIFIABLE` = 某条验收的 `verify` 形状不对。按码改产物。

**改了内容之后重签**：`confirmation` 绑的是需求与验收的内容摘要，正文一改就失效：

```bat
{python} -m codist.prd confirm prd/PRD-0001.md
```

它只重算摘要、不改内容；要改内容仍然走升版与影响面，不是只重签。

## 2. 架构

```bat
{python} -m codist.arch check arch/ARCH-0001.md
{python} -m codist.arch register arch/ARCH-0001.md
```

架构回答：语言与运行时、复用哪些成熟件、前后端边界、API 与错误模型、扩展点、分层
与依赖方向。注册后图纸必须钉住它的 `rev` 与 `hash`。

## 3. 里程碑

1. 写 `docs/MILESTONES.draft.md`：每个 REQ 只能归一个里程碑，且全部 REQ 都要有归属。
2. 过门禁并确认：

```bat
{python} -m codist.milestones check docs/MILESTONES.draft.md
{python} -m codist.milestones confirm docs/MILESTONES.draft.md
{python} -m codist.plan --write
{python} -m codist.plan --check
```

## 不该做

- 不把 PRD 正文搬进图纸，也不在 PRD 里写实现步骤。
- 不手改 `prd/REGISTRY.json` 或账本；注册只由工具写。
- 不为过门禁删验收、缩 `out_of_scope` 或把 `verify` 改成永远退 0 的命令。
- 不一次加载两片：本片到 `plan --check` 退出 0 为止，后面换 `codist-drawing`。
