# 第 8 轮 blocked（fix-round-2026-11-04a）：M2 彻底收口停在哪、要 operator 定什么

> **结论先行**
>
> - **已交付且干净**：P0 工具（`discover` 证据口径 + `codist.drawing audit` 只读体检单）；`DRW-0009` rev2（seq117/118，audit 4 → 0）、`DRW-0004` rev3（seq119/120，audit 22 → 0）。账本 116 → **120**（4 条事件），全量测试绿，六道门禁全 exit 0。
> - **停下的是“能不能在现有契约下把这 4 张图降到 0”**，不是没时间：`@4` 的 `E_ENTRY_CROSS_AUTHORITY` 只允许**两个属主**（`created_by` + 一个字符串 `resolution_by`），`DRW-0007/0008/0010` 的入口忠实串起 3–7 个任务的模块；`DRW-0003` 有一条**可行但改图语义**的 ref 路（codex round8 已独立验证），需要你点头。
> - **`DRW-0002` rev22 比预想更堵**：除了里程碑 scope 门，**首次注册新 revision 必须 `@4`**（`E_CHECK_MISSING /schema`），只改 handover 的补丁版在现有契约下注册不了。
> - **M2 没有重新收口**（P3 未做）：4 张图仍是 `@2`，此时写新的 `milestone.closed` 会把“未彻底”冻结成既成事实，还要再要 override 才能继续。
> - **没有伪造、没有硬注册**：`DRW-0002` 的工作树改动已 `git restore` 回滚，账本无事件；4 张未升级的图**没有开始动**（不留半张图）。

## 1. B-1：多属主表达（3 张必卡 + 1 张有条件的路）

| 图（milestone） | 入口（`created_by`） | 链上外部属主 | 该码 / 总 findings |
|---|---|---|---|
| DRW-0003（M2） | EP-01 `codist.closure check`（T02） | T03 / T04 / T05 / T06（4 个） | 8 / 43 |
| DRW-0007（M2） | EP-01 `codist.claims`（T03） | T01 / T02 / T04 / T05 / T06（5 个） | 5 / 29 |
| DRW-0008（M2） | EP-01 `codist.arch check`（T03） | T01 / T02 / T04 / T05（4 个） | 7 / 26 |
| DRW-0010（M2） | EP-01 `codist.arch_cli rebuild`（T01） | T02 / T03（2 个） | 5 / 23 |

判据：`entry_authority.py::check` 的 `allowed = {created_by}` 加**至多一个字符串** `resolution_by`；`drawing_schema._SPECS["entrypoints"]` 把 created 形式的 `resolution_by` 钉成 `is_str`（只有 `ref` 形式是数组）。REQ-58 的原文口径是“双属主（解析归 A、行为归 B）”。

**codex round8 的独立结论**（`round8-codex.md`，P1 第 4 条）：
- 把 `resolution_by` 扩成数组，相对现行 REQ-58/AC-74 就是**放宽“属主数量上限”**，不是纯类型补齐，需要需求授权与契约版本化（不能在本轮“不动 PRD”的边界内做）；而且不能直接复用 `_resolution_issue`（它只看入口的直接边，`entry_authority.chain` 却看整条传递链，DRW-0010 填 T01/T02/T03 会把 T02/T03 判成“凑数”）。
- `DRW-0003` 另有一条**不需要扩契约**的路：它那 4 类跨属主符号实际由 DRW-0002 已登记的 `codist.drawing check` / `codist.prd_revision scan` 入口行使，可以改成 `ref{DRW-0002, 21, EP-01/EP-02}` + `resolution_by` 数组，EP-01 只留 T02 的符号、`resolution_by:"T05"`，EP-02 留 T02+T01、`resolution_by:"T01"`；codex 在内存里试过“跨属主 / 引用 / orphan 都消失”。**代价**：要把 `closure#main → drawing#frozen_guard` 这类跨属主边从原链上拿掉（改成引用入口），也就是**改这张图记录调用链的方式**；如果那些边确实代表真实调用，就必须保留，光加 ref 不能豁免原链。
- `DRW-0007/0008/0010` 的跨属主符号是同一条**本图** CLI 的内部调用，没有可引用的外部入口，codex 也没找到保持原声明的合规路。

**请选**：

- **A（只做 0003）**：授权按上面对 `DRW-0003` 做“引用既有入口 + 扁平接线”重构（一张 override、一次注册），`DRW-0007/0008/0010` 走 C 认账。
- **B（扩契约）**：授权改 `resolution_by` 的表达力（**需要需求授权（改 REQ-58/AC-74 的属主上限口径）与契约版本化（新 schema 版本），不是纯类型补齐**），再改 `entry_authority` / `check_selfproof` 的消费者、按整条可达链核属主；这是需求级决定，不是本轮边界内的工具改动。改完 3 张图各一条 override。
- **C（认账）**：`DRW-0007/0008/0010`（以及不选 A 时的 0003）留 `@2`，写进 `docs/TODO.md`（已有 owner/到期），M2 的“全 `@4`”收口顺延 8b。

## 2. B-2：`DRW-0002` rev22 的三道门，不是一道

原计划只改 handover 的 `capability_ref`（`prd_checks` 移交 T03：`#REQ-62` → `#REQ-70`）。实测与 codex 复现都表明还有两道：

1. `E_TRACE_OUT_OF_SCOPE /scope/req_refs/24`：`_check_scope_within_milestone` 只对已登记 `(id,rev,hash)` 免判，rev22 必须 `scope ⊆ M1`，而 scope 里有今天归 M2 的 REQ-73；
2. 删掉 scope 的 REQ-73 与 `T11.traces` 的 REQ-73/AC-92 后，`E_TRACE_EMPTY` 与 `E_TRACE_AC_UNCOVERED` 接着报（T11 会失去全部 traces/AC）；
3. 再往后，`register_check` 还会报 `E_CHECK_MISSING /schema`：**首次注册的新 revision 必须 `@4`**——也就是说这个“补丁版”还得先做一次完整的 `@4` 升版（而 `DRW-0002` 按 `@4` 体检有 128 条 findings，包含与 B-1 同类的跨属主问题）。

**结论**：现有授权下没有“只改 capability_ref 就能注册”的路。**请选**：① 把该修正并入将来一次获授权的 `DRW-0002` 完整升版（同时处理 scope、AC 覆盖、T11 真实职责与 `@4`）；② 继续开着（`docs/TODO.md` 已有 owner/到期）；③ 其他。**本轮不动 scope、不写事件**。

## 3. 与授权时间戳有关的事实（不阻塞，请知悉）

授权记录写 `operator@2026-11-03T22:00+08:00`；实际事件时间是 `2026-11-03T13:50:06.781Z`（= 北京 21:50:06）与 `2026-11-03T14:01:28.792Z`（= 22:01:28），即第一条早于 `capability_ref` 里写的时刻。`capability_ref` 按指令逐字保留，没有改写成更早的时间。若这不可接受，请在下一轮给出正确时间戳。

## 4. 本轮已完成的边界（可复核）

| 项 | 事实 |
|---|---|
| 账本 | 116 → **120**：seq117 override / 118 validated（DRW-0009 rev2）、seq119 override / 120 validated（DRW-0004 rev3）；seq108 与 seq111–116 一字未动；`ledger verify --full` exit 0 |
| 事件预算 | 授权 7 条 override + 1 条重收口，已用 2 条 override + 2 条 validated；剩 5 条 override 未用 |
| 未动的对象 | `drawings/DRW-0005.md`、`drawings/DRW-0001.md`、`prd/**`、`docs/plan.milestones.json`、`reqdiscuss/**`；`DRW-0002/0003/0007/0008/0010` 仍 `@2` |
| 测试 | 全量绿；9 张图 `--stage list` 全 `[]` |
| 提交 | `21352a0`（P0 工具）、`d51b046`（DRW-0009 rev2）、`02b4b47`（DRW-0004 rev3）、`fa066dc` / `4b82af9` / `b41b68e` / `7479e2a`（round8/8b/8c/8d 的 P1 修复，见报告 §7） |

## 5. 下一轮从哪里继续

1. 拿到 B-1 的决定：若 A，按 `DRW-0003` 重接入口/接线 → audit 0 → 一条 override；若 B，先出需求/契约授权，再改工具与三张图；若 C，只做文档认账。
2. 拿到 B-2 的决定：并入 `DRW-0002` 的下一次完整升版（一条 override + 一次注册）。
3. 全部完成、且 `audit` 对 M2 七张图全 0 之后，再跑 `closure check --milestone M2` 与 `closure confirm`（届时才写新的 `milestone.closed`），核对 `event_digest_matches:true`。
4. 可复用材料：`dispatch/M2/audit/*.before.json`（6 张图按 `44ce146` 原文的 `@4` 体检单）、`.tmp-drawlib.py`、`.tmp-reg.py`（均在 gitignore 内）。
