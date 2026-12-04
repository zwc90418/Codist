---
name: codist-supervisor
description: codist 施工链的「督导」片：派工、按 receipt 与证据验收、收口门、规则块与 skill 自检、会话交接。只在图纸注册后进入施工轮时加载。
---

# 督导（派工与验收）

> **一次只加载一片 skill。** 本片从“图纸已注册”讲到“里程碑收口”；
> 写图与评审结论不在本片。
>
> 角色口径的正本在 `docs/roles/SUPERVISOR.md`；本片与它冲突时以角色篇为准。

## 什么时候是这一片

`{python} -m codist.next` 说阶段是 `dispatch` 或 `close` 时。

## 开工前先自检

```bat
{python} -m codist.rules check
{python} -m codist.doctor --skills
```

- `rules check` 报 `STALE` 就停下：规则块版本/digest 与工具不一致时**不静默使用**；
  按工具给的版本重新注入，并请项目方确认（首次接入未确认不开工）。
- `doctor --skills` 逐条核对五片 skill 与路由引用的命令；`SKILL_DRIFT` = skill 指挥
  agent 调一个工具不存在的命令，必须停下修 skill，不许绕过去继续。
- 规则文件按项目实际在用的那个写（`AGENTS.md` / `CLAUDE.md` / `.cursorrules` /
  copilot 四种）；判断不了时要问人，**不默认** `AGENTS.md`。重复注入只留一份。

## 派工与验收

1. 每个施工任务一个独立会话，不看子代理继承的上下文。
2. 验收只按两样东西：`report.md`（首行 `STATUS: done`）与 `run/*.out` 证据文件；
   口头结论、聊天里的“已通过”都不算。
3. 证据命令必须真跑过；命令被改、文件被手改、码不对，一律打回。
4. 派工轮里督导不改代码、不代 worker 发起评审。

## 收口

```bat
{python} -m codist.plan --check
{python} -m codist.claims check
{python} -m codist.closure check --milestone M6
```

- `plan --check` 必须与派生结果逐字节一致（报告是生成物，不手改）。
- `claims check` 退出 0 才算条款覆盖门过。
- `closure check` 在 p1/p2 未关闭、p3 未转欠账时必须拒；被拒就回去清债，不要绕过。

## 交接

换会话不换循环：把“当时在做什么、卡在哪、下一步是谁”写进交接摘要，接班者先从账本
把事实读回来，再看摘要。不要用一对 `loop.stopped` / `loop.started` 冒充交接。

## 不该做

- 不手改账本、`REGISTRY.json`、`docs/PROGRESS.md`。
- 不在施工轮里写 Git（提交在验证之后单独做）。
- 不一次加载两片：本片结束时用 `{python} -m codist.next` 重新定位。
