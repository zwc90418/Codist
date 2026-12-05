# DRW-0020（M7 第一张图）：worker 运行时基础——类型映射、三轴、预算、收据、权限边界

你是本仓施工 worker。这一轮**只出一张图纸**（`drawings/DRW-0020.md`，rev1，`codist/drawing@7`，milestone `M7`），并按合同自评审到 findings 归零。**不写实现、不注册、不干跑、不 Git。**

## 目标（scope 已由督导定死，不许加也不许减）

本图覆盖 PRD rev32 的 **REQ-140 / REQ-141 / REQ-146 / REQ-147 / REQ-148 / REQ-149 / REQ-151**（7 条）与它们名下的 AC。其余 M7 需求（REQ-142/143/144/145/150/152）归 **DRW-0021**，本图**不许**顺手带上；跨图依赖写在正文里。

一句话：把「四类 worker 的类型映射、三轴派发且 stage 由工具给、三层预算与三事件生命周期、类型 md 注入、收据契约、权限与自评审边界」落成可施工的图纸。

## 事实（先读，别凭记忆）

- 结构样例：`drawings/DRW-0016.md`（12 任务、`@7`、含 `architecture.layers`、`handover`、`confirmation`）。**照它的字段形状写**，不要发明字段。
- 校验与码表：`docs/DRAWING-CODES.md`（尤其 `@7` 的必填字段、`deliverables`/`produces` 的 ref 语法、`traces` 覆盖规则、`new_surface`/`E_ARCH_MODULE_UNKNOWN` 相关小节）。
- 需求原文：`prd/PRD-0001.md` 的 `codist-prd` 块里 REQ-140/141/146/147/148/149/151 与对应 AC。
- 架构：`arch/ARCH-0001.md`（rev18）里新组件 `worker-runtime` 与规划模块 `worker_config` / `worker_receipt` / `worker_runtime`；§2.3、§7.1、§9.1、ADR-017。
- 讨论锚点：`reqdiscuss/codist/2026-11-15-m7-worker.md#03/#04/#09/#10/#11/#12/#15`。
- 上游 pin（照抄，别自己算）：PRD `{id:"PRD-0001", rev:32, hash:"ce1a577a3623609536b749c899088957d0ac68cfba977a96a9d339e2cde0076a"}`；ARCH `{arch_id:"ARCH-0001", revision:18, hash:"fed7b623684d4364120008a86bd2ecce82fcc261815e078742d5bf58adf4bd5a"}`。注意 `arch/REGISTRY.json` 是旧投影（只有 rev3/rev4），权威是账本 `arch.registered` seq243；可用 `PYTHONPATH=src py -c "from codist import review_store; print(review_store.registered_content_hash('.','arch','ARCH-0001',18))"` 复核。

## 任务拆分（6 个任务，顺序即依赖顺序；可按事实调整粒度，但不许并成 1–2 个）

| 任务 | 主题 | 覆盖 |
|---|---|---|
| T01 | 类型映射与 `worker/` 配置目录：四类闭集 → `{artifact_kind, 写权}`、`worker/<type>.md` 的加载口径、doctor 漂移判定 | REQ-140、REQ-147 |
| T02 | 三轴派发与 stage 来源：`--worker-type/--artifact-kind/--stage`、stage 只能由工具给、`BLOCK_ROUTE_MISMATCH` 且不写 `dispatch.started`、operator 直接 CLI 被拒并留 `capability.denied` | REQ-141 |
| T03 | 三事件生命周期与三层预算：`dispatch.requested/started/ended`、`dispatch.deferred` 不写 started/ended、无 started 的 ended 拒、按类型墙钟预算、历史两事件只回放不追溯 | REQ-146 |
| T04 | 收据契约 `codist/worker-receipt@1`：字段闭集、与 requested 配置摘要的一致性、确定性序列化、缺字段即拒 | REQ-148 |
| T05 | 权限与自评审边界：worker 只做三件事（干活 / `propose(repair\|fix-only\|continue)` / `note`）、不许改已注册制品与评审报告、不许 waive、自评审的通道/模型/rubric 由配置决定 | REQ-149、REQ-151 |
| T06 | 回归接线与收口：新模块进 `codist.doctor`、事件进账本闭集、`docs/WORKER.md` 教学、交付物与证据链自洽 | 交叉 |

每个任务必须给：`kind`（build/test/integration 等，照 `@7` 闭集）、`depends_on`、`order_reason`、`prerequisite`、`steps`（每步一个 `run.id` + `cmd` + `expect_exit` + `intent` + `expect`）、`done_when`、`expected`、`must_not`、`deliverables`（含 `produces` 的 ref 与 `kind`）、`traces`（逐条 REQ/AC，**本图 7 条 REQ 与它们的 AC 必须全被某个任务认领**）、`touches`（模块名，必须是 ARCH 已登记的模块）、`declarations`（该任务需要的声明；没有就 `[]` 并说明）。

`deliverables` 里的文件路径要落在真实目录（`src/codist/*.py`、`tests/*.py`、`docs/*.md`、`worker/*.md`）；**当前不存在的模块**按 `@7` 的 `new_surface` 写法声明，别伪造已有符号。命令里用 `{python}` 占位，**不要**写机器绝对路径。

## 硬规矩

1. 只写 `drawings/DRW-0020.md`、`dispatch/DRW-0020/**`。不碰 `prd/`、`arch/`、`ledger/`、`reviews/`、`src/`、`tests/`、`docs/`，不 Git。
2. `drawing check` 必须真跑到 **exit 0**（默认 full 阶段；`--stage list` 也要 0）。失败就改图纸，不许改校验器、不许加豁免。
3. `confirmation`：`by="supervisor"`、`at` 真实本地时间带 `+08:00`、`capability_ref` 引用操作员 2026-11-16 夜间授权（签图纸/里程碑/架构、按最优方式代决）、`reason` 一句说清本图范围。
4. 不许写实现代码，不许在图纸里承诺「已实现」；本图是施工说明。
5. 不许用 `ask_user_question` 或任何要人回答的工具：卡住写 `blocked.md`（`STATUS: blocked`）然后停。

## 验收命令（真跑，输出落盘）

```bat
set PYTHONPATH=src
py -m codist.drawing check drawings/DRW-0020.md                       > run/01-drawing-check.out 2>&1
py -m codist.drawing check drawings/DRW-0020.md --stage list          > run/02-drawing-list.out 2>&1
py -m codist.arch check arch/ARCH-0001.md                             > run/03-arch-check.out 2>&1
py -m codist.doctor --skills                                          > run/04-doctor.out 2>&1
```

## 自评审（必须，评审未落盘不得写 done）

题目 `dispatch/DRW-0020/review-task-r1.md`，要求评审者只读回答：任务边界与 REQ/AC 覆盖、判据是否可执行（命令能红能绿）、`traces` 有无漏挂/多挂、模块与层是否合法、与 PRD rev32/ARCH rev18 的口径冲突、跨图依赖是否写清。然后：

```bat
Get-Content dispatch/DRW-0020/review-task-r1.md -Raw -Encoding UTF8 | codex exec --skip-git-repo-check -m gpt-6-astra -c model_reasoning_effort="high" -s read-only -C F:\codist -o dispatch/DRW-0020/codex-r1.md -
```

P0/P1/P2 **改图纸**修完再复审（`codex-r2.md`），直到归零。P3 记录不改。

## 回执

`report.md`（首行 `STATUS: done`）写：6 个任务的 id/标题/覆盖 REQ-AC、`drawing check` 前后退出码与修复了哪几条 finding、上游 pin 值、评审计数与 `codex-r*.md` 对应、明确没碰的目录与「没 Git」。评审没跑完只写 `blocked.md`。

