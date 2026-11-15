# DRW-0021（M7 第二张图）：派发通道、提交门、激活与干跑、教学门

你是本仓施工 worker。这一轮**只出一张图纸**（`drawings/DRW-0021.md`，rev1，`codist/drawing@7`，milestone `M7`），并按合同自评审到 findings 归零。**不写实现、不注册、不干跑、不 Git。**

## 目标（scope 已由督导定死，不许加也不许减）

本图覆盖 PRD rev32 的 **REQ-142 / REQ-143 / REQ-144 / REQ-145 / REQ-150 / REQ-152**（6 条）与它们名下的 AC。其余 M7 需求（REQ-140/141/146/147/148/149/151）归 **DRW-0020**，本图**不许**顺手带上；跨图依赖（`DRW-0020` 的收据契约 `codist/worker-receipt@1`、三事件生命周期、类型映射）必须写在正文与 `prerequisite` 里。

一句话：把「每类 worker 的通道配置与串行探针、提交合同与提交门、图纸激活与幂等、干跑只读执行、里程碑教学门」落成可施工的图纸。

## 事实（先读，别凭记忆）

- 结构样例：`drawings/DRW-0016.md`（`@7`、`architecture.layers`、`handover`、`confirmation`）。**照它的字段形状写**，不要发明字段。
- 校验与码表：`docs/DRAWING-CODES.md`（`@7` 必填字段、`deliverables`/`produces` 的 ref 语法、`traces` 覆盖规则、`new_surface`、`E_ARCH_MODULE_UNKNOWN`、`E_IMPACT_HOLD` 等）。
- 需求原文：`prd/PRD-0001.md` 的 `codist-prd` 块里 REQ-142/143/144/145/150/152 与对应 AC。
- 架构：`arch/ARCH-0001.md`（rev18）的 `submit-gate` / `agent-channels` 组件、规划模块 `submit` / `channel_probe` / `activation` / `dry_run` / `teaching`，§7.1（`drawing.activated` 与三事件）、ADR-017。
- 讨论锚点：`reqdiscuss/codist/2026-11-15-m7-worker.md#05/#06/#07/#08/#13/#14`。
- 上游 pin（照抄，别自己算）：PRD `{id:"PRD-0001", rev:32, hash:"ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a"}`；ARCH `{arch_id:"ARCH-0001", revision:18, hash:"fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a"}`。注意 `arch/REGISTRY.json` 是旧投影（只有 rev3/rev4），权威是账本 `arch.registered` seq243。

## 任务拆分（6 个任务，顺序即依赖顺序）

| 任务 | 主题 | 覆盖 |
|---|---|---|
| T01 | 通道配置与串行探针：按 `worker_type` 的组（供应商+模型+思考强度+通道，可继承全局默认）、派发前串行探针、全失败落 `dispatch.deferred`（不写 started/ended、不耗预算）、报告/收据记录实际组与提示词哈希、worker 不能选组 | REQ-145 |
| T02 | 提交合同与提交门：每类 worker 的阶段序列与越级拒绝、提交内容（制品类=草稿/评审报告/findings/收据；代码=代码+收据）、`@2` 报告与内容哈希不符不得提交、P0/P1 归零与 P2 接收、review type 与 worker_type 匹配、代码 worker 在 reviewing 补齐 code 报告 | REQ-142、REQ-143 |
| T03 | 图纸激活与幂等：`drawing.activated` 事件、幂等键 `(drawing id, revision)`、旧版本激活不放行新版本、未激活不得派代码 worker（干跑除外）、触发器可换而事件与门不变 | REQ-150 |
| T04 | 干跑只读执行：`artifact_kind=drawing`/`stage=已出图未开工`/runner 只读、豁免「必须已激活」与 current 任务前置、回报任务边界/判据映射/缺口、落 `dispatch/<图>/dry-run.md` 且绑定图纸内容哈希与 `at`、不写仓库、不提交、review 记 `not_applicable` | REQ-144 |
| T05 | 里程碑教学门：收口必须附教学增量（踩坑 → 改了哪个 skill/文档哪几行 → 复跑撞墙次数对比）与冷启动复跑证据，缺一项拒绝收口；教学债与 P2 债同等处理（owner+到期） | REQ-152 |
| T06 | 回归接线与收口：新模块进 `codist.doctor`、事件进账本闭集、`docs/WORKER.md` 与 `docs/DISPATCH-TEMPLATE.md` 的对账、交付物与证据链自洽 | 交叉 |

每个任务必须给：`kind`、`depends_on`、`order_reason`、`prerequisite`、`steps`（每步 `run.id` + `cmd` + `expect_exit` + `intent` + `expect`）、`done_when`、`expected`、`must_not`、`deliverables`（含 `produces` ref 与 `kind`）、`traces`（本图 6 条 REQ 与它们的 AC 必须全被认领）、`touches`（必须是 ARCH 已登记模块）、`declarations`。

## 硬规矩

1. 只写 `drawings/DRW-0021.md`、`dispatch/DRW-0021/**`。不碰 `prd/`、`arch/`、`ledger/`、`reviews/`、`src/`、`tests/`、`docs/`，不 Git。
2. `drawing check` 必须真跑到 **exit 0**（默认 full 阶段与 `--stage list` 都要 0）。失败改图纸，不许改校验器或加豁免。
3. `confirmation`：`by="supervisor"`、`at` 真实本地时间带 `+08:00`、`capability_ref` 引用操作员 2026-11-16 夜间授权、`reason` 一句说清范围。
4. 不许写实现代码，不许在图纸里承诺「已实现」。
5. 不许用 `ask_user_question`：卡住写 `blocked.md`（`STATUS: blocked`）然后停。

## 验收命令（真跑，输出落盘）

```bat
set PYTHONPATH=src
py -m codist.drawing check drawings/DRW-0021.md                       > run/01-drawing-check.out 2>&1
py -m codist.drawing check drawings/DRW-0021.md --stage list          > run/02-drawing-list.out 2>&1
py -m codist.arch check arch/ARCH-0001.md                             > run/03-arch-check.out 2>&1
py -m codist.doctor --skills                                          > run/04-doctor.out 2>&1
```

## 自评审（必须，评审未落盘不得写 done）

题目 `dispatch/DRW-0021/review-task-r1.md`：任务边界与 REQ/AC 覆盖、判据可执行性（命令能红能绿）、`traces` 漏挂/多挂、模块与层合法、与 PRD rev32/ARCH rev18 冲突、与 DRW-0020 的跨图依赖是否写清。然后：

```bat
Get-Content dispatch/DRW-0021/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0021/codex-r1.md -
```

P0/P1/P2 **改图纸**修完再复审（`codex-r2.md`），直到归零。

## 回执

`report.md`（首行 `STATUS: done`）写：6 个任务的 id/标题/覆盖、`drawing check` 前后退出码、上游 pin、与 DRW-0020 的跨图依赖、评审计数与落盘对应、明确没碰的目录与「没 Git」。

