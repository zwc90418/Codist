# 独立评审：DRW-0054 rev1（M10A repair：督导接上重派与预检）

你是独立评审者，只读。**不要跑测试套件**（会挂死），不改文件，不写账本。

## 受审对象

- 图纸：`dispatch/DRW-0054/draft/DRAW-0054.md`（`drawing_hash` `1c4bb6ee6c19357b4cdc56ef8a457a997fb4ef4a72741cad3d8ce334cec3eeda`），rev1。
- 回执：`dispatch/DRW-0054/blocked.md`（本轮）、`dispatch/DRW-0054/blocked.md` 上一轮同目录的 r1 记录在 `console-r1.log`。
- 需求原文：`prd/PRD-0001.md` 的 `REQ-190`/`AC-216` 与 `REQ-192`/`AC-218`（**以原文为准**）。
- 调查依据：`dispatch/M10/investigation-dispatch-r1.md`。

## 本图的范围（少即是好，别要求它扩）

两个任务、都在 M10A 自己的 REQ 内：

- **T01**：常驻督导把**已存在**的显式重派入口真正用起来（`worker run --dispatch-target` 已实现并过 `judge_redispatch` 与收敛守卫）。
- **T02**：真实派工入口的仓外 TEMP 与受保护扫描（`_protected` 目前只豁免仓库顶层 `run/`）。

**明确不在本图**：清单生产者、暂停后恢复（要新 REQ，另走全量 PRD 评审）、pin/BOM 诊断、任何新 ARCH 模块、`supervisor_budget`（属主 DRW-0025）、跨里程碑追溯。**不要因为「没修清单」就扣分。**

## 必须逐条核的判据

1. **接线与真实代码一致（这是上一张图返工三次的地方，重点看）**：每条 `wiring` 的 `from`/`to`/`e2e`/`negative`/`error_code` 是否对得上真实调用路径。特别核：
   - T01 的「督导 → `worker.prepare(dispatch_target=…)` → 既有判据链」这条链，`supervisor_wake._tick` 现在**只剩 2 行额度**（398/400），图纸必须把逻辑放得下；
   - T02 的「`_protected` 收紧 / 临时目录创建侧迁出仓库 / 子进程 TEMP 在仓外」分别落在哪个函数，是否与 `src/codist/worker.py`、`channel_adapter.py`、`doctor.py` 的现状相符。
2. **8 个 case 名逐字覆盖**：`AC-216` 五条 + `AC-218` 三条（见 PRD 原文），一个不漏、不改名；`traces.ac_refs` 覆盖 `AC-216` 与 `AC-218`，`scope.req_refs` 覆盖 `REQ-190` 与 `REQ-192`。
3. **写集与行数额度**：`supervisor_wake` 398/400、`supervisor_preview` 399/400 是硬顶（只能各 +2 行内）；`worker` 457/657、`channel_adapter` 450/650 有额度；**不许新增 ARCH 模块**（会逼一次 ARCH 升版）。若某任务写集超额度，指出来。
4. **不许放宽判据**：不扩 `dispatch/**` 的错误白名单（fail-closed 要保留）、不把 `propose_pending` 当成功、不新增事件类型、不改图队列 schema、不跳过 lease/收敛守卫。
5. **自洽**：`EP-*` 的 `resolution_by` 与可达链一致；每条 authority 被 `to` 消费；`prd` 钉 rev51 hash、`architecture` 钉 ARCH rev56 hash。

## 输出

P0–P3（没有写"无"），每条：对象（图纸路径或 `文件:行`）+ 规则（引用 PRD 原文或图纸声明）+ 可执行修法。最后一句必须 **受理** 或 **暂不受理（列阻塞项）**。
