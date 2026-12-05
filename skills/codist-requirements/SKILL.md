---
name: codist-requirements
description: codist 施工链的「记需求」片：把需求讨论落成 reqdiscuss/<项目>/ 的锚点并逐条判定，用 codist.sources 过覆盖门。只在还没有已注册 PRD、或需求要补记时加载。
---

# 记需求

> **一次只加载一片 skill。** 本片只讲“讨论怎么落成锚点”；写 PRD 是下一片
> `codist-prd`，不要在这里写 PRD 机器块。

## 什么时候是这一片

`{python} -m codist.next` 说阶段是 `prd`、而 `prd/` 里还没有已注册的 PRD 时。
已经有已注册 PRD 还要加需求，走 PRD 升版（`codist-prd`），不是本片。

## 做什么

1. **只写一处**：所有需求讨论放 `reqdiscuss/<项目>/*.md`；不放 `docs/`、`dispatch/`
   或仓库根，避免“当初说了什么”散成两处真相。
2. **`##` 小节就是锚点**：`<项目>/<文件名>#NN`。标题一旦判定就别改——改标题等于
   换锚点，旧判定作废。
3. **逐条判定到 `reqdiscuss/<项目>/coverage.json`**，只有三种：
   - `prd`：要落成需求；
   - `to_prd`：留待后续补成需求，必须写 `target`；
   - `out_of_scope`：明确不做，必须写理由——没记录的取舍，下一轮会被当成漏掉。
4. **沉默不等于同意**：`##` 小节没有判定就是没判定，不许拿“没反对”当放行。

## 过门禁

```bat
{python} -m codist.sources index --project codist
{python} -m codist.sources check --prd prd/PRD-0001.md
```

（`--project codist` 里的 `codist` 换成你的项目名；它是 `reqdiscuss/` 下的子目录名。）

`sources check` 退出 0 才算需求侧闭合。首行 `E_SRC_*` 说明还有锚点没判定或没有回指，
按码回 `coverage.json` 补，**不要**改 PRD 迁就门禁；判据方向以 `codist.sources` 的输出为准。

## 不该做

- 不在本片写 `prd/` 机器块，也不碰 `prd/REGISTRY.json`（那是 `codist-prd` 片）。
- 不删锚点、不把已判定的 `prd` 降级成未决。
- 不把“不做/暂缓”停在对话里：`out_of_scope` 也要有锚点与理由。
- 不一次加载两片：换阶段的标志是 `{python} -m codist.next` 的输出变了。
